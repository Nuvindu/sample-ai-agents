"""Generate every load file of the HHM Consulting dataset from data.py and documents.py.

    python3 tools/generate.py

The output is deterministic, and the script checks the numbers the agents' answers rely on.
"""

import csv
import json
import os
import shutil
from datetime import date, datetime, timedelta, timezone

import data
import documents

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def out(*parts):
    path = os.path.join(ROOT, *parts)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    return path


def write_json(path, value):
    with open(path, "w") as fh:
        json.dump(value, fh, indent=2, ensure_ascii=False)
        fh.write("\n")


def write_csv(path, header, rows):
    with open(path, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(header)
        w.writerows(rows)


# =============================================================================================
# Salesforce: Account (clients), Contact (each client's main contact), Opportunity (engagements)
# =============================================================================================

def salesforce():
    accounts, contacts, opps = [], [], []

    def contact(ref, code, first, last, title):
        # The first 35 contacts, already loaded, have their own numbers in the 555-01xx range; the range
        # has only 100, so later contacts have a number in it with an extension of their own.
        n = len(contacts)
        phone = "555-%04d" % (101 + n) if n < 35 else "555-01%02d ext. %d" % (36 + (n - 35) % 64, 200 + n - 35)
        contacts.append({"attributes": {"type": "Contact", "referenceId": ref}, "AccountId": "@Acc" + code,
                         "FirstName": first, "LastName": last, "Title": title,
                         "Email": data.email(first, last, data.DOMAINS[code]), "Phone": phone})

    for code, name, industry, kind, first, last, title, domain in data.ALL_CLIENTS:
        accounts.append({"attributes": {"type": "Account", "referenceId": "Acc" + code}, "Name": name,
                         "Industry": industry, "Type": kind, "Website": f"https://{domain}",
                         "NumberOfEmployees": data.EMPLOYEES[code]})
    # The original contacts first, in their original order, then the background ones.
    for clients, more, first_n in ((data.CLIENTS, data.MORE_CONTACTS, 1),
                                   (data.BULK_CLIENTS, data.BULK_MORE_CONTACTS, len(data.MORE_CONTACTS) + 1)):
        for code, name, industry, kind, first, last, title, domain in clients:
            contact("Con" + code, code, first, last, title)
        for n, (code, first, last, title) in enumerate(more, first_n):
            contact(f"Con{code}_{n}", code, first, last, title)
    for n, (code, name, stage, amount, close, desc) in enumerate(data.ALL_ENGAGEMENTS, 1):
        source, step = data.ENGAGEMENT_DETAILS[name]
        opps.append({"attributes": {"type": "Opportunity", "referenceId": f"Opp{n}"}, "AccountId": "@Acc" + code,
                     "Name": name, "StageName": stage, "Type": data.opportunity_type(code, close),
                     "LeadSource": source, "Amount": amount, "CloseDate": close.isoformat(),
                     **({"NextStep": step} if step else {}), "Description": desc})
    # Built from the full lists, so the kept records match the ones already loaded, then trimmed to the 50.
    accounts = [a for a in accounts if a["attributes"]["referenceId"].removeprefix("Acc") in data.KEEP_CLIENTS]
    contacts = [c for c in contacts if c["Email"] in data.KEEP_CONTACTS]
    opps = [o for o in opps if o["Name"] in data.KEEP_ENGAGEMENTS]
    objects = (("Account", accounts), ("Contact", contacts), ("Opportunity", opps))
    for name, recs in objects:
        write_json(out("salesforce", f"{name}.json"), {"records": recs})
    write_json(out("salesforce", "plan.json"), [
        {"sobject": s, "saveRefs": True, "resolveRefs": s != "Account", "files": [f"{s}.json"]} for s, _ in objects])
    names = {"@Acc" + c[0]: c[1] for c in data.ALL_CLIENTS}
    for file, recs in (("accounts.csv", accounts), ("contacts.csv", contacts), ("opportunities.csv", opps)):
        keys = []
        for r in recs:
            keys += [k for k in r if k != "attributes" and k not in keys]
        rows = [[names[r[k]] if k == "AccountId" else r.get(k, "") for k in keys] for r in recs]
        write_csv(out("salesforce", "csv", file), ["Account Name" if k == "AccountId" else k for k in keys], rows)
    records_list(accounts, contacts, opps)
    return dict(objects)


def _md_table(headers, rows):
    def cell(v):
        return f"{v:,.2f}" if isinstance(v, (int, float)) else str(v).replace("|", "\\|")
    return "\n".join(["| " + " | ".join(headers) + " |", "| " + " | ".join("---" for _ in headers) + " |"]
                     + ["| " + " | ".join(cell(c) for c in row) + " |" for row in rows])


def records_list(accounts, contacts, opps):
    """SALESFORCE-RECORDS.md: every Salesforce record, written from the same data as the load files."""
    name = {"@" + a["attributes"]["referenceId"]: a["Name"] for a in accounts}
    lines = ["# HHM Consulting: Salesforce records", "",
             f"All {len(accounts) + len(contacts) + len(opps)} records. `tools/generate.py` writes this file, so "
             "regenerate it rather than edit it. The current clients are the first six Accounts; the rest are past "
             "clients and prospects with an open opportunity.", "",
             f"## Account ({len(accounts)})", "",
             _md_table(["Name", "Industry", "Type", "NumberOfEmployees", "Website"],
                       [[a["Name"], a["Industry"], a["Type"], str(a["NumberOfEmployees"]), a["Website"]] for a in accounts]), "",
             f"## Contact ({len(contacts)})", "",
             _md_table(["Name", "Account", "Title", "Email", "Phone"],
                       [[f"{c['FirstName']} {c['LastName']}", name[c["AccountId"]], c["Title"], c["Email"], c["Phone"]]
                        for c in contacts]), "",
             f"## Opportunity ({len(opps)})", "",
             _md_table(["Name", "StageName", "Type", "LeadSource", "Amount", "CloseDate", "NextStep", "Description"],
                       [[o["Name"], o["StageName"], o["Type"], o["LeadSource"], o["Amount"], o["CloseDate"],
                         o.get("NextStep", ""), o["Description"]] for o in opps])]
    with open(os.path.join(ROOT, "SALESFORCE-RECORDS.md"), "w") as fh:
        fh.write("\n".join(lines) + "\n")


# =============================================================================================
# PostgreSQL: client payments and consultants
# =============================================================================================

def _sql(v):
    if v is None:
        return "NULL"
    if isinstance(v, (int, float)):
        return repr(v)
    if isinstance(v, list):
        return "ARRAY[" + ", ".join(_sql(x) for x in v) + "]::TEXT[]"
    if isinstance(v, date):
        return "'" + v.isoformat() + "'"
    return "'" + str(v).replace("'", "''") + "'"


def _insert(table, rows):
    cols = list(rows[0])
    return (f"INSERT INTO {table} ({', '.join(cols)}) VALUES\n"
            + ",\n".join("  (" + ", ".join(_sql(r[c]) for c in cols) + ")" for r in rows) + ";\n")


SCHEMA = """\
-- HHM Consulting: client payments and consultants.
-- Generated by tools/generate.py. Run against an empty database:
--   createdb hhm_consulting && psql -d hhm_consulting -f postgresql/hhm_consulting.sql
--
-- client_id and client_ids hold Salesforce Account Ids, and opportunity_id an Opportunity Id. This file
-- ships placeholders (001A01 to 001A06, 006A01 onwards); after the Salesforce import, the id link SQL
-- (salesforce/load_salesforce.py --link-sql, or postgresql/link_salesforce_ids.py) swaps in the real Ids.
-- Every table has a growing integer key and an updated_at column that a trigger moves on update.

BEGIN;

DROP TABLE IF EXISTS transactions, consultants CASCADE;

CREATE OR REPLACE FUNCTION set_updated_at() RETURNS trigger AS $$
BEGIN
  NEW.updated_at := clock_timestamp();
  RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Client payments.
CREATE TABLE transactions (
  id              SERIAL PRIMARY KEY,
  transaction_id  TEXT NOT NULL UNIQUE,
  client_id       TEXT NOT NULL,          -- Salesforce Account Id
  opportunity_id  TEXT,                   -- Salesforce Opportunity Id; empty for work billed outside an engagement
  amount          NUMERIC(12,2) NOT NULL,
  date            DATE NOT NULL,
  method          TEXT NOT NULL,          -- 'bank transfer' or 'card'
  updated_at      TIMESTAMPTZ(3) NOT NULL DEFAULT clock_timestamp()
);

-- Which clients each consultant looks after.
CREATE TABLE consultants (
  id              SERIAL PRIMARY KEY,
  employee_id     TEXT NOT NULL UNIQUE,   -- SAP SuccessFactors personIdExternal
  name            TEXT NOT NULL,
  email           TEXT NOT NULL UNIQUE,   -- the work email, as in SAP SuccessFactors
  practice_area   TEXT NOT NULL,
  client_ids      TEXT[] NOT NULL,        -- Salesforce Account Ids, published as a JSON list
  updated_at      TIMESTAMPTZ(3) NOT NULL DEFAULT clock_timestamp()
);

DO $$
DECLARE t TEXT;
BEGIN
  FOREACH t IN ARRAY ARRAY['transactions', 'consultants'] LOOP
    EXECUTE format('CREATE TRIGGER %I_updated_at BEFORE UPDATE ON %I FOR EACH ROW EXECUTE FUNCTION set_updated_at()', t, t);
    EXECUTE format('ALTER TABLE %I REPLICA IDENTITY FULL', t);
  END LOOP;
END $$;

"""


def postgresql():
    tables = [
        ("transactions", [dict(transaction_id=t, client_id=c,
                               opportunity_id=data.opportunity_code(data.PAYMENT_ENGAGEMENTS[t])
                               if t in data.PAYMENT_ENGAGEMENTS else None,
                               amount=a, date=d, method=m)
                          for t, c, a, d, m in data.SQL_TRANSACTIONS]),
        ("consultants", [dict(employee_id=e, name=n, email=data.email(*n.split(" ", 1)), practice_area=p,
                              client_ids=list(codes))
                         for e, n, p, codes in data.CONSULTANTS]),
    ]
    body = SCHEMA + "".join(f"-- {t}: {len(r)} rows\n" + _insert(t, r) + "\n" for t, r in tables) + "COMMIT;\n"
    with open(out("postgresql", "hhm_consulting.sql"), "w") as fh:
        fh.write(body)
    records_list_pg(dict(tables))
    return dict(tables)


def records_list_pg(tables):
    """POSTGRESQL-RECORDS.md: every row, with the Salesforce client and engagement each payment is for."""
    def money(v):
        return f"{v:,.2f}"
    lines = ["# HHM Consulting: PostgreSQL records", "",
             f"All {sum(len(r) for r in tables.values())} rows. `tools/generate.py` writes this file, so regenerate it "
             "rather than edit it. Client and engagement are the Salesforce Account and Opportunity the ids point at.", "",
             f"## `transactions` ({len(tables['transactions'])})", "",
             "Only the payments whose client and engagement are still in Salesforce. A won engagement is paid in "
             "parts after the win, starting with a deposit. A row with no engagement is a discovery workshop billed "
             "on its own.", "",
             _md_table(["transaction_id", "Client", "Engagement", "amount", "date", "method"],
                       [[r["transaction_id"], data.CLIENT[r["client_id"]],
                         data.PAYMENT_ENGAGEMENTS.get(r["transaction_id"], "(workshop)"), money(r["amount"]),
                         r["date"].isoformat(), r["method"]] for r in tables["transactions"]]), "",
             f"## `consultants` ({len(tables['consultants'])})", "",
             _md_table(["employee_id", "name", "email", "practice_area", "Clients"],
                       [[r["employee_id"], r["name"], r["email"], r["practice_area"],
                         ", ".join(data.CLIENT[c] for c in r["client_ids"])] for r in tables["consultants"]])]
    with open(os.path.join(ROOT, "POSTGRESQL-RECORDS.md"), "w") as fh:
        fh.write("\n".join(lines) + "\n")


# =============================================================================================
# Google Calendar
# =============================================================================================

def _esc(text):
    return text.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")


def _fold(line):
    if len(line.encode()) <= 75:
        return line
    parts, cur = [], b""
    for ch in line:
        b = ch.encode()
        if len(cur) + len(b) > (75 if not parts else 74):
            parts.append(cur.decode())
            cur = b""
        cur += b
    parts.append(cur.decode())
    return "\r\n ".join(parts)


def calendar():
    fmt = "%Y%m%dT%H%M%SZ"
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", f"PRODID:-//{data.FIRM}//Appointments//EN", "CALSCALE:GREGORIAN",
             "METHOD:PUBLISH", "X-WR-CALNAME:HHM Appointments", "X-WR-TIMEZONE:UTC"]
    for uid, summary, start, end, desc in data.APPOINTMENTS:
        # Google's own import drops attendees and attachments, so every event also names its people in its
        # text; google-calendar/load_calendar.py adds them through the API.
        lines += ["BEGIN:VEVENT", f"UID:{uid}@{data.DOMAIN}", "DTSTAMP:20261127T090000Z",
                  f"DTSTART:{start.astimezone(timezone.utc).strftime(fmt)}",
                  f"DTEND:{end.astimezone(timezone.utc).strftime(fmt)}",
                  f"SUMMARY:{_esc(summary)}", f"DESCRIPTION:{_esc(desc)}", "LOCATION:Online"]
        # The client link is titled with the company's name and points at its website until the loader
        # swaps in the Salesforce record. Google keeps the calendar itself as an imported event's organizer.
        code = data.APPOINTMENT_CLIENTS.get(uid)
        lines += [f"ATTENDEE;CN={name}:mailto:{mail}" for name, mail in data.ATTENDEES[uid]]
        if code:
            lines.append(f'ATTACH;FMTTYPE=text/html;X-TITLE="{data.CLIENT[code]}":https://{data.DOMAINS[code]}')
        lines.append("END:VEVENT")
    lines.append("END:VCALENDAR")
    with open(out("google-calendar", "hhm-appointments.ics"), "w", newline="") as fh:
        fh.write("\r\n".join(_fold(l) for l in lines) + "\r\n")
    return len(data.APPOINTMENTS)


# =============================================================================================
# SAP SuccessFactors
# =============================================================================================

def _odate(d):
    return f"/Date({int(datetime(d.year, d.month, d.day, tzinfo=timezone.utc).timestamp() * 1000)})/"


def successfactors():
    rows, perperson, perpersonal, peremail = [], [], [], []
    for pid, first, last, title, start in data.PEOPLE:
        mail = data.email(first, last)
        rows.append([pid, first, last, mail, start.isoformat(), title])
        perperson.append({"__metadata": {"uri": f"PerPerson('{pid}')", "type": "SFOData.PerPerson"},
                          "personIdExternal": pid})
        perpersonal.append({"__metadata": {"uri": f"PerPersonal(personIdExternal='{pid}',startDate=datetime'{start.isoformat()}T00:00:00')",
                                           "type": "SFOData.PerPersonal"},
                            "personIdExternal": pid, "startDate": _odate(start), "firstName": first, "lastName": last})
        peremail.append({"__metadata": {"uri": f"PerEmail(emailType='${{BUSINESS_EMAIL_TYPE}}',personIdExternal='{pid}')",
                                        "type": "SFOData.PerEmail"},
                         "personIdExternal": pid, "emailType": "${BUSINESS_EMAIL_TYPE}", "emailAddress": mail,
                         "isPrimary": True})
    write_csv(out("successfactors", "people.csv"),
              ["personIdExternal", "firstName", "lastName", "email", "startDate", "jobTitle (reference only)"], rows)
    write_json(out("successfactors", "odata", "1-PerPerson.json"), perperson)
    write_json(out("successfactors", "odata", "2-PerPersonal.json"), perpersonal)
    write_json(out("successfactors", "odata", "3-PerEmail.json"), peremail)
    return len(rows)


# =============================================================================================
# The numbers the agents' answers rely on
# =============================================================================================

def check():
    month = data.ASKED.month
    received, won = {}, {}
    for eid, name, area, codes in data.CONSULTANTS:
        received[name] = sum(a for _, c, a, d, _ in data.SQL_TRANSACTIONS
                             if c in codes and (d.year, d.month) == (data.ASKED.year, month))
        won[name] = sum(1 for c, _, s, _, close, _ in data.SF_ENGAGEMENTS
                        if c in codes and s == "Closed Won" and close.month == month)
    assert received == {"Daniel Okafor": 16500, "Sara Lindgren": 12000, "Mateo Silva": 2000}, received
    assert won == {"Daniel Okafor": 2, "Sara Lindgren": 1, "Mateo Silva": 0}, won
    assert sum(received.values()) == 30500

    now = data.at(11, 15)
    busy = {e[4].split(".")[0].removeprefix("Consultant: ") for e in data.APPOINTMENTS if e[2] <= now < e[3]}
    assert {c[1] for c in data.CONSULTANTS} - busy == {"Mateo Silva"}, busy

    # Workload: current clients, and open opportunities with their value. A current client's opportunity
    # belongs to its consultant; any other names its consultant in the description.
    owner = {code: name for _, name, _, codes in data.CONSULTANTS for code in codes}
    workload = {name: [len(codes), 0, 0] for _, name, _, codes in data.CONSULTANTS}
    for code, _, stage, amount, _, desc in data.SF_ENGAGEMENTS:
        if not stage.startswith("Closed"):
            who = desc.split("Consultant: ")[1].rstrip(".") if "Consultant: " in desc else owner[code]
            workload[who][1] += 1
            workload[who][2] += amount
    assert workload == {"Daniel Okafor": [3, 6, 69500], "Sara Lindgren": [2, 4, 40500],
                        "Mateo Silva": [1, 4, 44500]}, workload

    # Every attendee is an SAP employee or a kept Salesforce Contact, so each event links to known people.
    contacts = {data.email(c[4], c[5], c[7]): c[0] for c in data.ALL_CLIENTS}
    contacts |= {data.email(m[1], m[2], data.DOMAINS[m[0]]): m[0] for m in data.ALL_MORE_CONTACTS}
    assert all(contacts.get(mail) in data.KEEP_CLIENTS for mail in data.KEEP_CONTACTS), data.KEEP_CONTACTS
    known = {data.email(p[1], p[2]) for p in data.PEOPLE} | data.KEEP_CONTACTS
    unknown = [mail for people in data.ATTENDEES.values() for _, mail in people if mail not in known]
    assert not unknown and set(data.ATTENDEES) == {a[0] for a in data.APPOINTMENTS}, unknown
    assert set(data.APPOINTMENT_CLIENTS) <= {a[0] for a in data.APPOINTMENTS}
    assert set(data.APPOINTMENT_CLIENTS.values()) <= data.KEEP_CLIENTS
    assert all(data.ATTENDEES[uid][0][1].endswith("@" + data.DOMAIN) for uid in data.ATTENDEES)
    # Every SAP person attends at least one meeting, so each employee record links into the calendar.
    attending = {mail for people in data.ATTENDEES.values() for _, mail in people}
    assert all(data.email(p[1], p[2]) in attending for p in data.PEOPLE)
    # Next Tuesday holds only client meetings.
    assert all(a[0] in data.APPOINTMENT_CLIENTS for a in data.APPOINTMENTS if a[2].date() == data.TUESDAY)

    # The new columns: each payment's engagement is its client's, every contact's phone is its own, and the
    # lead sources and types are Salesforce's standard values.
    by_name = {e[1]: e for e in data.ALL_ENGAGEMENTS}
    for t, c, *_ in data.TRANSACTIONS:
        if t in data.PAYMENT_ENGAGEMENTS:
            assert by_name[data.PAYMENT_ENGAGEMENTS[t]][0] == c, t
    assert set(data.ENGAGEMENT_DETAILS) == set(by_name)
    assert {s for s, _ in data.ENGAGEMENT_DETAILS.values()} <= {"Web", "Phone Inquiry", "Partner Referral", "Other"}
    assert set(data.EMPLOYEES) == {c[0] for c in data.ALL_CLIENTS}
    # No new next step is dated in the next 10 days, beyond the three milestones already known.
    dated = [n for n, (_, step) in data.ENGAGEMENT_DETAILS.items() if step and any(
        m in step for m in ("November 28", "November 29", "November 30", "December 1", "December 2",
                            "December 3", "December 4", "December 5", "December 6", "December 7"))]
    assert sorted(dated) == sorted(["Brightline Couriers: delivery cost review", "Juniper Bakery: second shop plan",
                                    "Pellow Outdoor Gear: team structure review"]), dated

    # Payment history: none of it after the story's November payments, every earlier engagement paid no
    # more than its amount, and fully paid once its final instalment is due. PostgreSQL ships the 15 whose
    # client and engagement are still in Salesforce.
    assert len(data.SQL_TRANSACTIONS) + len(data.CONSULTANTS) == 18, len(data.SQL_TRANSACTIONS)
    assert all(c in data.KEEP_CLIENTS for _, c, *_ in data.SQL_TRANSACTIONS)
    assert all(data.PAYMENT_ENGAGEMENTS[t] in data.KEEP_ENGAGEMENTS
               for t, *_ in data.SQL_TRANSACTIONS if t in data.PAYMENT_ENGAGEMENTS)
    assert [t for t, *_ in data.TRANSACTIONS] == sorted(t for t, *_ in data.TRANSACTIONS)
    assert all(d <= data.PAID_UP_TO for _, _, _, _, d, _ in data.PAYMENT_HISTORY)
    paid = {}
    for t, _, name, a, _, _ in data.PAYMENT_HISTORY:
        if name:
            paid[name] = round(paid.get(name, 0) + a, 2)
    for name, total in paid.items():
        assert total <= by_name[name][3], name
    assert {n for n, total in paid.items() if total < by_name[n][3]} == data.PART_PAID & set(paid), paid
    assert {"Bramble Kitchenware: export markets plan", "Greywater Logistics: management team review"} <= data.PART_PAID
    # Every won engagement before the story has payments, unless its deposit is not due yet; and every
    # payment's client is a Salesforce Account.
    story = {e[1] for e in data.ENGAGEMENTS[:6]}
    assert {e[1] for e in data.ALL_ENGAGEMENTS if e[2] == "Closed Won" and e[1] not in story
            and e[4] + timedelta(days=7) <= data.PAID_UP_TO} == set(paid)
    assert all(c in data.CLIENT for _, c, *_ in data.TRANSACTIONS)

    # Meeting notes: one for every client meeting held before today, and none for a meeting still to come.
    held = {a[0] for a in data.APPOINTMENTS if a[0] in data.APPOINTMENT_CLIENTS and a[3].date() < data.ASKED}
    assert set(data.MEETING_NOTES) == held, (set(data.MEETING_NOTES) ^ held)
    assert {data.APPOINTMENT_CLIENTS[u] for u in data.MEETING_NOTES} == {c for _, _, _, codes in data.CONSULTANTS for c in codes}

    # Leave cover: Daniel's open opportunities that close during the leave, January 18 to 29, 2027.
    during = [name for code, name, stage, _, close, desc in data.SF_ENGAGEMENTS
              if not stage.startswith("Closed") and date(2027, 1, 18) <= close <= date(2027, 1, 29)
              and (desc.split("Consultant: ")[1].rstrip(".") if "Consultant: " in desc else owner[code]) == "Daniel Okafor"]
    assert during == ["Ardent Logistics: warehouse cost review", "Northlight Signs: production scheduling"], during

    # The full lists hold 500 records, trimmed to 50 for Salesforce; only the three story engagements were
    # won this month.
    accounts, contacts = len(data.ALL_CLIENTS), len(data.ALL_CLIENTS) + len(data.ALL_MORE_CONTACTS)
    assert (accounts, contacts, len(data.ALL_ENGAGEMENTS)) == (100, 180, 220)
    kept = (len(data.SF_CLIENTS), len(data.KEEP_CONTACTS), len(data.SF_ENGAGEMENTS))
    assert kept == (18, 14, 18) and {e[0] for e in data.SF_ENGAGEMENTS} <= data.KEEP_CLIENTS, kept
    # Salesforce records are matched by name (Accounts, Opportunities) and email (Contacts), so each is unique,
    # and no background contact shares a name with a person already in the dataset.
    assert len({c[1] for c in data.ALL_CLIENTS}) == accounts
    assert len({e[1] for e in data.ALL_ENGAGEMENTS}) == len(data.ALL_ENGAGEMENTS)
    people = [f"{c[4]} {c[5]}" for c in data.ALL_CLIENTS] + [f"{m[1]} {m[2]}" for m in data.ALL_MORE_CONTACTS]
    people += [f"{p[1]} {p[2]}" for p in data.PEOPLE]
    assert len(set(people)) == len(people), [p for p in people if people.count(p) > 1]
    # The background engagements are all closed, before November 2026, and after the consultant started.
    started = {f"{p[1]} {p[2]}": p[4] for p in data.PEOPLE}
    for code, name, stage, _, close, desc in data.BULK_ENGAGEMENTS:
        assert stage.startswith("Closed") and close < date(2026, 11, 1), name
        assert close > started[desc.split("Consultant: ")[1].rstrip(".")], name
    won_now = [e[1] for e in data.SF_ENGAGEMENTS if e[2] == "Closed Won" and (e[4].year, e[4].month) == (2026, month)]
    assert len(won_now) == 3, won_now
    soon = [e[1] for e in data.SF_ENGAGEMENTS if not e[2].startswith("Closed")
            and data.ASKED < e[4] <= date(2026, 12, 7)]
    assert sorted(soon) == ["Juniper Bakery: second shop plan", "Pellow Outdoor Gear: team structure review"], soon
    return received, won


def main():
    # Only what this script writes: the loader scripts beside these files stay.
    for sub in ("salesforce/Account.json", "salesforce/Contact.json", "salesforce/Opportunity.json",
                "salesforce/plan.json", "salesforce/csv", "postgresql/hhm_consulting.sql",
                "google-drive/Client Documents", "google-drive/Policies", "google-drive/Meeting Notes",
                "google-drive/names.json", "google-calendar/hhm-appointments.ics",
                os.path.join("successfactors", "odata")):
        path = os.path.join(ROOT, sub)
        if os.path.isdir(path):
            shutil.rmtree(path)
        elif os.path.exists(path):
            os.remove(path)
    sf = salesforce()
    pg = postgresql()
    files = documents.write_all(os.path.join(ROOT, "google-drive"))
    events = calendar()
    people = successfactors()
    received, won = check()
    print("Salesforce: " + ", ".join(f"{k} {len(v)}" for k, v in sf.items()))
    print("PostgreSQL: " + ", ".join(f"{k} {len(v)}" for k, v in pg.items()))
    print(f"Google Drive: {len(files)} files")
    print(f"Google Calendar: {events} events")
    print(f"SuccessFactors: {people} people")
    print("Checked: " + ", ".join(f"{n} won {won[n]}, received {received[n]:,}" for n in received))


if __name__ == "__main__":
    main()
