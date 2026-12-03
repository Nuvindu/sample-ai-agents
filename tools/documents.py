"""The Google Drive files, all under one HHM Consulting folder in Drive:

  Client Documents/            statements of work, findings and proposals for clients
  Meeting Notes/<client>/      the notes of each client meeting held so far, named as the meeting
  Policies/                    fees and payments, leave

A meeting's name has a colon, which some file systems refuse, so a notes file is saved with " -" in its
place, and names.json records the Drive name each such file is given: the meeting's own name.
"""

import json
import os
from datetime import datetime, timezone

import data
from data import FIRM
from pdfgen import Document


def _ts(y, m, d):
    return datetime(y, m, d, 17, 0, tzinfo=timezone.utc)


class _Doc(Document):
    """A Document that also keeps its text as Markdown."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.markdown = []

    def title_block(self, title, subtitle=None):
        self.markdown += [f"**{title}**", ""] + ([f"*{subtitle}*", ""] if subtitle else [])
        super().title_block(title, subtitle)

    def heading(self, text, *args, **kwargs):
        self.markdown += [f"**{text}**", ""]
        super().heading(text, *args, **kwargs)

    def paragraph(self, text, *args, **kwargs):
        self.markdown += [text, ""]
        super().paragraph(text, *args, **kwargs)

    def bullets(self, items, *args, **kwargs):
        self.markdown += [f"- {item}" for item in items] + [""]
        super().bullets(items, *args, **kwargs)

    def key_values(self, pairs, *args, **kwargs):
        self.markdown += [f"- {key}: {value}" for key, value in pairs] + [""]
        super().key_values(pairs, *args, **kwargs)

    def table(self, headers, rows, *args, **kwargs):
        self.markdown += (["| " + " | ".join(headers) + " |", "| " + " | ".join("---" for _ in headers) + " |"]
                          + ["| " + " | ".join(row) + " |" for row in rows] + [""])
        super().table(headers, rows, *args, **kwargs)


def _save(doc, root, rel):
    path = os.path.join(root, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    doc.save(path)
    return rel, "\n".join(doc.markdown).strip()


# =============================================================================================
# Client Documents
# =============================================================================================

def brightline_sow(root):
    d = _Doc("Statement of work: Brightline Couriers", FIRM, header=f"{FIRM} | Client document", created=_ts(2026, 10, 12))
    d.title_block("Statement of work: Brightline Couriers delivery cost review",
                  "HHM Consulting for Brightline Couriers. Signed on October 12, 2026.")
    d.key_values([("Client contact", "Arjun Mehta, Operations Director"), ("Consultant", "Daniel Okafor"),
                  ("Fee", "30,000.00, paid in four parts of 7,500.00"), ("Phase 1 report due", "December 4, 2026")])
    d.heading("Objective")
    d.paragraph("Cut Brightline Couriers' delivery costs by 10% within twelve months.")
    d.heading("Phases")
    d.bullets(["Phase 1: find the savings, and report them by December 4, 2026.",
               "Phase 2: put the agreed savings in place, from January to March 2027."])
    return _save(d, root, "Client Documents/Brightline Couriers - statement of work.pdf")


def brightline_findings(root):
    d = _Doc("Interim findings: Brightline Couriers", FIRM, header=f"{FIRM} | Client document", created=_ts(2026, 11, 20))
    d.title_block("Interim findings: Brightline Couriers delivery cost review",
                  "Prepared by Daniel Okafor on November 20, 2026.")
    d.table(["Area", "Saving found", "Status"],
            [["Route planning", "4%", "Agreed with the operations team"],
             ["Fuel cards", "3%", "Agreed in principle; the finance team is confirming the data"]],
            widths=[0.3, 0.2, 0.5])
    d.paragraph("Savings found so far: 7%, against the 10% target. Still to review: vehicle maintenance and "
                "subcontracted deliveries.")
    return _save(d, root, "Client Documents/Brightline Couriers - interim findings.pdf")


def pellow_sow(root):
    d = _Doc("Statement of work: Pellow Outdoor Gear", FIRM, header=f"{FIRM} | Client document", created=_ts(2026, 11, 25))
    d.title_block("Statement of work: Pellow Outdoor Gear team structure review",
                  "HHM Consulting for Pellow Outdoor Gear. For signing on November 30, 2026.")
    d.key_values([("Client contact", "Rosa Delgado, HR Director"), ("Consultant", "Mateo Silva"),
                  ("Fee", "12,000.00, invoiced in two parts after signing"),
                  ("Discovery workshop", "2,000.00, held and paid in November, billed separately")])
    d.heading("Objective")
    d.paragraph("A clear team structure for Pellow Outdoor Gear's head office and four stores, with each role and "
                "reporting line written down.")
    d.heading("Phases")
    d.bullets(["Interviews with managers and store leads, in December 2026.",
               "The new structure and role descriptions, by January 29, 2027."])
    return _save(d, root, "Client Documents/Pellow Outdoor Gear - statement of work.pdf")


def juniper_proposal(root):
    d = _Doc("Proposal: Juniper Bakery", FIRM, header=f"{FIRM} | Client document", created=_ts(2026, 11, 23))
    d.title_block("Proposal: a second shop for Juniper Bakery",
                  "HHM Consulting for Ivy Chen, Owner. To be presented on December 3, 2026.")
    d.key_values([("Consultant", "Sara Lindgren"), ("Fee", "9,000.00"), ("Length", "Six weeks from signing")])
    d.heading("What we will do")
    d.bullets(["Check demand in the three areas Juniper Bakery is considering.",
               "Shortlist sites and compare their rent and footfall.",
               "Build an opening budget for the second shop."])
    return _save(d, root, "Client Documents/Juniper Bakery - proposal.pdf")


# =============================================================================================
# Policies
# =============================================================================================

def fees_policy(root):
    d = _Doc("Fees and payments", FIRM, header=f"{FIRM} | Policy", created=_ts(2026, 1, 12))
    d.title_block("Fees and payments", "HHM Consulting policy. Owner: Helena Voss, Managing Partner.")
    d.bullets(["Invoices are due 30 days after they are issued.",
               "Clients pay by bank transfer or card.",
               "Larger engagements are invoiced in parts, as the statement of work sets out.",
               "Every payment is recorded in the payments system on the day it arrives."])
    return _save(d, root, "Policies/Fees and payments.pdf")


def leave_policy(root):
    d = _Doc("Leave", FIRM, header=f"{FIRM} | Policy", created=_ts(2026, 1, 12))
    d.title_block("Leave", "HHM Consulting policy. Owner: Anita Shah, HR Manager.")
    d.bullets(["The managing partner approves leave.",
               "Book leave at least two weeks ahead, and put it on your calendar.",
               "Hand any client meetings that fall during your leave to another consultant."])
    return _save(d, root, "Policies/Leave.pdf")


# =============================================================================================
# Meeting Notes
# =============================================================================================

def _role(name, mail):
    for pid, first, last, title, _ in data.PEOPLE:
        if f"{first} {last}" == name:
            return f"{name}, {title}, HHM Consulting"
    for code, company, _, _, first, last, title, _ in data.CLIENTS:
        if f"{first} {last}" == name:
            return f"{name}, {title}, {company}"
    for code, first, last, title in data.MORE_CONTACTS:
        if f"{first} {last}" == name:
            return f"{name}, {title}, {data.CLIENT[code]}"
    return name


def meeting_notes(root, uid):
    """One meeting's notes, in Meeting Notes/<client>/; returns its path, its text and its Drive name."""
    _, summary, start, end, _ = next(a for a in data.APPOINTMENTS if a[0] == uid)
    notes, client = data.MEETING_NOTES[uid], data.CLIENT[data.APPOINTMENT_CLIENTS[uid]]
    d = _Doc(summary, FIRM, header=f"{FIRM} | Meeting notes | {client}", created=end)
    d.title_block(f"Meeting notes: {summary}",
                  f"{start:%A, %B} {start.day}, {start.year}, {start:%H:%M}-{end:%H:%M} UTC, online.")
    d.key_values([("Attendees", "; ".join(_role(name, mail) for name, mail in data.ATTENDEES[uid])),
                  ("Notes by", data.ATTENDEES[uid][0][0])])
    d.heading("Discussed")
    d.bullets(notes["discussed"])
    d.heading("Decided")
    d.bullets(notes["decided"])
    d.heading("Actions")
    d.table(["Owner", "Action"], [list(a) for a in notes["actions"]], widths=[0.3, 0.7])
    rel, text = _save(d, root, f"Meeting Notes/{client}/{summary.replace(':', ' -')}.pdf")
    return rel, text, summary


ALL = [brightline_sow, brightline_findings, pellow_sow, juniper_proposal, fees_policy, leave_policy]


def write_all(root):
    """Writes every PDF and names.json; returns each file's path under root and its text as Markdown."""
    files, names = [fn(root) for fn in ALL], {}
    for uid in sorted(data.MEETING_NOTES, key=lambda u: next(a[2] for a in data.APPOINTMENTS if a[0] == u)):
        rel, text, drive_name = meeting_notes(root, uid)
        files.append((rel, text))
        names[rel] = drive_name
    with open(os.path.join(root, "names.json"), "w") as fh:
        json.dump(names, fh, indent=2, ensure_ascii=False)
        fh.write("\n")
    return files
