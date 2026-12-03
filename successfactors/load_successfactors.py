"""Hire the HHM Consulting staff into SAP SuccessFactors Employee Central through the OData API.

    export SF_API_HOST=<api host> SF_COMPANY_ID=<company id> SF_USERNAME=<user> SF_PASSWORD=<password>
    python3 successfactors/load_successfactors.py --template-user <userId> --dry-run   # show what would be sent
    python3 successfactors/load_successfactors.py --template-user <userId>             # hire the five people
    python3 successfactors/load_successfactors.py --verify                             # read them back
    python3 successfactors/load_successfactors.py --template-user <userId> --data full-scale/successfactors --add-missing
                                                       # hire the full-scale dataset's people who aren't employees yet

Personal information can only be added for an employee, so each person is hired: PerPerson,
EmpEmployment (which creates the user), EmpJob, PerPersonal and PerEmail, upserted in that order through
POST /odata/v2/upsert.
The fields an instance requires on a job and on personal information differ between instances, so they
are copied from an existing employee, the template: the job fields of the template's hire record (its
company, department, job code, hire event reason and so on), and its nationality and preferred
language. Set NATIONALITY or PREFERRED_LANGUAGE to override those two. An instance with position
management requires a position on every job: --copy-position gives everyone the template's, which works
when that position is open to several people.

Each person's user id is the first letter of the first name and the last name, such as dokafor, with a
number after it when another person in the file, or a user in the instance, has that id or username
already. The script stops if one of the people already has an employment, so it never overwrites an
employee: --add-missing hires only the others, and finishes anyone a run left without an email address,
and --force loads them all anyway. After loading, it reads each person's name and email
back, as --verify does. --workers hires several people at a time. The business email type is looked up from
the ecEmailType picklist (external code "B"), or taken from BUSINESS_EMAIL_TYPE.

Basic authentication is used for simplicity; the user needs permission to hire through the API (User,
employment, job, personal and email information). Standard library only.
"""

import argparse
import base64
import csv
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))

# Job fields never copied from the template: the record's identity, its system and computed fields (which
# SuccessFactors does not accept in an upsert), and the position, which belongs to the template alone.
SKIP_JOB = {"__metadata", "userId", "startDate", "endDate", "seqNumber", "position", "event", "operation",
            "objectId", "effectiveLatestChange", "emplStatus", "countryOfCompany",
            "createdBy", "createdDateTime", "createdOn", "lastModifiedBy", "lastModifiedDateTime", "lastModifiedOn"}


def env(name):
    # Stray quotes, spaces or a line break from copying a value make SuccessFactors refuse the sign-in
    # as badly formatted (LGN0020), so they are taken off.
    value = os.environ.get(name, "").strip().strip("'\"").strip()
    if not value:
        sys.exit(f"Set {name}.")
    return value


class Client:
    def __init__(self):
        host = env("SF_API_HOST").removeprefix("https://").removeprefix("http://").split("/")[0]
        self.base = f"https://{host}/odata/v2"
        company, username = env("SF_COMPANY_ID"), env("SF_USERNAME")
        # The user is <username>@<companyID>; a username given with its company already is used as it is.
        user = username if username.endswith("@" + company) else f"{username}@{company}"
        print(f"Signing in to {host} as {user}.")
        self.auth = "Basic " + base64.b64encode(f"{user}:{env('SF_PASSWORD')}".encode()).decode()

    def call(self, method, path, body=None):
        data = json.dumps(body).encode() if body is not None else None
        for attempt in range(1, 4):
            req = urllib.request.Request(self.base + path, data=data, method=method, headers={
                "Authorization": self.auth, "Accept": "application/json", "Content-Type": "application/json"})
            try:
                with urllib.request.urlopen(req, timeout=60) as resp:
                    return json.loads(resp.read() or b"{}")
            except urllib.error.HTTPError as e:
                sys.exit(f"{method} {path.split('?')[0]} failed: HTTP {e.code}\n{e.read().decode(errors='replace')}")
            except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
                # A dropped connection or a slow handshake: sent again, an upsert writes the same record.
                if attempt == 3:
                    sys.exit(f"{method} {path.split('?')[0]} failed three times: {e}")

    def query(self, entity, filter_, extra=""):
        path = f"/{entity}?$format=json&$filter={urllib.parse.quote(filter_)}{extra}"
        return self.call("GET", path)["d"]["results"]

    def query_each(self, entity, field, values, extra=""):
        """The rows whose field is one of the values, 40 values a request so that the URL stays short."""
        rows = []
        for start in range(0, len(values), 40):
            rows += self.query(entity, " or ".join(f"{field} eq '{v}'" for v in values[start:start + 40]), extra)
        return rows


def odate(d):
    return f"/Date({int(datetime(d.year, d.month, d.day, tzinfo=timezone.utc).timestamp() * 1000)})/"


def people(folder):
    with open(os.path.join(folder, "people.csv")) as fh:
        return [dict(row, startDate=date.fromisoformat(row["startDate"])) for row in csv.DictReader(fh)]


def template(client, user_id, copy_position=False):
    """The job fields of the template's hire record, and its nationality and preferred language."""
    jobs = client.query("EmpJob", f"userId eq '{user_id}'", "&fromDate=1900-01-01&$orderby=startDate%20asc&$top=1")
    if not jobs:
        sys.exit(f"No job information for the template user {user_id}.")
    job = {k: v for k, v in jobs[0].items()
           if k not in SKIP_JOB and "EntryDate" not in k and not k.startswith("timeIn")
           and v is not None and not isinstance(v, (dict, list))}
    if copy_position and jobs[0].get("position"):
        # An instance with position management requires one; a position open to several people can be shared.
        job["position"] = jobs[0]["position"]
    employment = client.query("EmpEmployment", f"userId eq '{user_id}'", "&$select=personIdExternal")
    personal = client.query("PerPersonal", f"personIdExternal eq '{employment[0]['personIdExternal']}'") if employment else []
    fields = {k: v for k, v in (personal[0] if personal else {}).items()
              if ("lang" in k.lower() or "nationality" in k.lower()) and isinstance(v, str) and v}
    if os.environ.get("NATIONALITY"):
        fields["nationality"] = os.environ["NATIONALITY"]
    if os.environ.get("PREFERRED_LANGUAGE"):
        fields["nativePreferredLang"] = os.environ["PREFERRED_LANGUAGE"]
    return job, fields


def business_email_type(client):
    if os.environ.get("BUSINESS_EMAIL_TYPE"):
        return os.environ["BUSINESS_EMAIL_TYPE"]
    result = client.call("GET", "/Picklist('ecEmailType')?$expand=picklistOptions&$format=json")
    for option in result["d"]["picklistOptions"]["results"]:
        if option.get("externalCode") == "B":
            return str(option["id"])
    sys.exit("No ecEmailType option with external code B; set BUSINESS_EMAIL_TYPE to the business email type id.")


def user_id(person):
    """The person's user id: the first letter of the first name and the last name, such as dokafor."""
    return (person["firstName"][0] + person["lastName"]).lower()


def user_ids(client, persons, hired):
    """A user id for each person: the one an employee already has, or their user_id with a number after it
    when another person in the file, or a user in the instance, has it already. SuccessFactors makes the
    user id the username too, so a username taken counts as well."""
    ids = {h["personIdExternal"]: h["userId"] for h in hired}
    others = set()
    while True:
        used, new = set(ids.values()), {}
        for p in persons:
            if p["personIdExternal"] in ids:
                continue
            base, n = user_id(p), 1
            uid = base
            while uid in used or uid in others:
                n += 1
                uid = f"{base}{n}"
            used.add(uid)
            new[p["personIdExternal"]] = uid
        wanted = sorted(new.values())
        found = ({u["userId"] for u in client.query_each("User", "userId", wanted, "&$select=userId")}
                 | {u["username"] for u in client.query_each("User", "username", wanted, "&$select=username")})
        if not found:
            return {**ids, **new}
        others |= found


def records(person, uid, job, personal_fields, email_type):
    pid, start = person["personIdExternal"], person["startDate"]
    stamp = f"datetime'{start.isoformat()}T00:00:00'"
    meta = lambda uri, kind: {"uri": uri, "type": f"SFOData.{kind}"}
    return [
        ("PerPerson", {"__metadata": meta(f"PerPerson('{pid}')", "PerPerson"), "personIdExternal": pid}),
        ("EmpEmployment", {"__metadata": meta(f"EmpEmployment(personIdExternal='{pid}',userId='{uid}')", "EmpEmployment"),
                           "personIdExternal": pid, "userId": uid, "startDate": odate(start),
                           "firstDateWorked": odate(start)}),
        ("EmpJob", {"__metadata": meta(f"EmpJob(seqNumber=1L,startDate={stamp},userId='{uid}')", "EmpJob"),
                    **job, "userId": uid, "startDate": odate(start)}),
        ("PerPersonal", {"__metadata": meta(f"PerPersonal(personIdExternal='{pid}',startDate={stamp})", "PerPersonal"),
                         "personIdExternal": pid, "startDate": odate(start), "firstName": person["firstName"],
                         "lastName": person["lastName"], **personal_fields}),
        ("PerEmail", {"__metadata": meta(f"PerEmail(emailType='{email_type}',personIdExternal='{pid}')", "PerEmail"),
                      "personIdExternal": pid, "emailType": email_type, "emailAddress": person["email"],
                      "isPrimary": True}),
    ]


def upsert(client, kind, record):
    result = client.call("POST", "/upsert?$format=json", [record])
    status = result.get("d", [{}])[0]
    if status.get("status") != "OK":
        return f"{kind} failed: {status.get('message', '').strip()}"
    return None


def hire(client, person, uid, job, personal_fields, email_type):
    """Upsert one person's records in order, stopping at the first that fails."""
    who = f"{person['personIdExternal']} {person['firstName']} {person['lastName']} ({uid})"
    for kind, record in records(person, uid, job, personal_fields, email_type):
        error = upsert(client, kind, record)
        if error:
            return f"{who}: {error}"
    return f"{who}: hired"


def verify(client, persons):
    ids = [p["personIdExternal"] for p in persons]
    names = {r["personIdExternal"]: f"{r['firstName']} {r['lastName']}" for r in client.query_each(
        "PerPersonal", "personIdExternal", ids, "&$select=personIdExternal,firstName,lastName")}
    emails = {r["personIdExternal"]: r["emailAddress"] for r in client.query_each(
        "PerEmail", "personIdExternal", ids, "&$select=personIdExternal,emailAddress")}
    for pid in ids:
        print(f"{pid}: {names.get(pid, '(no personal information)')}, {emails.get(pid, '(no email)')}")
    missing = [pid for pid in ids if pid not in names or pid not in emails]
    print(f"{len(ids) - len(missing)} of {len(ids)} people have their name and email"
          + (f"; missing: {', '.join(missing)}." if missing else "."))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--template-user", metavar="USER_ID", help="an existing employee whose job fields are copied")
    parser.add_argument("--dry-run", action="store_true", help="read the template and print the records, sending nothing")
    parser.add_argument("--force", action="store_true", help="load even if one of the people already has an employment")
    parser.add_argument("--copy-position", action="store_true",
                        help="give everyone the template's position, for an instance that requires one")
    parser.add_argument("--verify", action="store_true", help="only read the people back")
    parser.add_argument("--add-missing", action="store_true", help="hire only the people who aren't employees yet")
    parser.add_argument("--data", metavar="DIR", default=HERE, help="the folder with people.csv; this script's own by default")
    parser.add_argument("--workers", type=int, default=1, metavar="N", help="hire N people at a time (default 1)")
    args = parser.parse_args()

    persons, client = people(args.data), Client()
    if args.verify:
        verify(client, persons)
        return
    if not args.template_user:
        sys.exit("Give --template-user: the user id of an existing employee, such as one you can see in People Profile.")
    ids = [p["personIdExternal"] for p in persons]
    hired = client.query_each("EmpEmployment", "personIdExternal", ids, "&$select=personIdExternal,userId")
    if hired and not (args.force or args.add_missing):
        sys.exit("Already employees: " + ", ".join(f"{h['personIdExternal']} ({h['userId']})" for h in hired)
                 + ". Loading would overwrite them: --add-missing hires only the others, and --force loads them "
                 "all, only if they are this dataset's own people.")
    if args.add_missing:
        # A person's email address is upserted last, so anyone hired without one was left part hired.
        done = {e["personIdExternal"] for e in client.query_each(
            "PerEmail", "personIdExternal", [h["personIdExternal"] for h in hired], "&$select=personIdExternal")}
        to_hire = [p for p in persons if p["personIdExternal"] not in done]
        part = len(hired) - len(done)
        print(f"{len(done)} of {len(persons)} people are hired with their details; hiring the other {len(to_hire)}"
              + (f", {part} of them part hired by an earlier run." if part else "."))
    else:
        to_hire = persons
    # People already hired keep their user id, so loading them again writes the same employment.
    uids = user_ids(client, persons, hired)
    job, personal_fields = template(client, args.template_user, args.copy_position)
    email_type = business_email_type(client)
    print(f"Template {args.template_user}: job fields {', '.join(sorted(job))}; personal fields {personal_fields}")

    if args.dry_run:
        for person in to_hire:
            print(f"\n-- {person['firstName']} {person['lastName']}")
            for kind, record in records(person, uids[person["personIdExternal"]], job, personal_fields, email_type):
                print(f"{kind}: {json.dumps(record)}")
        return
    with ThreadPoolExecutor(max(1, args.workers)) as pool:
        for line in pool.map(lambda p: hire(client, p, uids[p["personIdExternal"]], job, personal_fields, email_type),
                             to_hire):
            print(line, flush=True)
    print("Read back:")
    verify(client, persons)


if __name__ == "__main__":
    main()
