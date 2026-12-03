"""Load the HHM Consulting appointments into Google Calendar through the Calendar API.

    export GOOGLE_CLIENT_ID=<oauth client id> GOOGLE_CLIENT_SECRET=<oauth client secret>
    export GOOGLE_REFRESH_TOKEN=<refresh token with the calendar scope>
    python3 google-calendar/load_calendar.py            # create "HHM Appointments" and import the events
    python3 google-calendar/load_calendar.py --salesforce-links   # link each client to its Salesforce record
    python3 google-calendar/load_calendar.py --delete   # delete the "HHM Appointments" calendar

It reads google-calendar/hhm-appointments.ics, creates the calendar when the account has none of that
name, and imports each event by its UID, with its attendees (the consultant and the client's contact)
and a link to the client titled with the company's name, so running it again updates the events rather than
adding copies. An import sends no invitations. The client link is the client's website, or, with
--salesforce-links and the SALESFORCE_* settings of salesforce/load_salesforce.py, the client's
Salesforce record. It prints the calendar id, which the
google.calendar integration takes as `calendarId`.
The refresh token needs the `calendar` scope; the integration itself only reads.
Standard library only.
"""

import argparse
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
API = "https://www.googleapis.com/calendar/v3"
NAME = "HHM Appointments"


def env(name):
    value = os.environ.get(name)
    if not value:
        sys.exit(f"Set {name}.")
    return value


def call(method, url, token=None, body=None, form=None):
    headers = {"Authorization": "Bearer " + token} if token else {}
    data = None
    if body is not None:
        data, headers["Content-Type"] = json.dumps(body).encode(), "application/json"
    elif form is not None:
        data = urllib.parse.urlencode(form).encode()
    try:
        with urllib.request.urlopen(urllib.request.Request(url, data=data, method=method, headers=headers)) as r:
            raw = r.read()
            return json.loads(raw) if raw else None
    except urllib.error.HTTPError as e:
        sys.exit(f"{method} {url.split('?')[0]} failed ({e.code}): {e.read().decode()}")


def access_token():
    return call("POST", "https://oauth2.googleapis.com/token", form={
        "client_id": env("GOOGLE_CLIENT_ID"), "client_secret": env("GOOGLE_CLIENT_SECRET"),
        "refresh_token": env("GOOGLE_REFRESH_TOKEN"), "grant_type": "refresh_token"})["access_token"]


def find_calendar(token):
    page = None
    while True:
        url = f"{API}/users/me/calendarList?minAccessRole=owner" + (f"&pageToken={page}" if page else "")
        result = call("GET", url, token)
        for c in result.get("items", []):
            if c.get("summary") == NAME:
                return c["id"]
        page = result.get("nextPageToken")
        if not page:
            return None


def read_events():
    with open(os.path.join(HERE, "hhm-appointments.ics"), newline="") as fh:
        lines = fh.read().split("\r\n")
    unfolded = []
    for line in lines:
        if line.startswith(" ") and unfolded:
            unfolded[-1] += line[1:]
        elif line:
            unfolded.append(line)
    events, current = [], None
    for line in unfolded:
        if line == "BEGIN:VEVENT":
            current = {}
        elif line == "END:VEVENT":
            events.append(current)
            current = None
        elif current is not None:
            key, value = line.split(":", 1)
            if key.startswith("ATTENDEE"):
                name = key.split("CN=", 1)[1].split(";")[0] if "CN=" in key else None
                current.setdefault("ATTENDEES", []).append({"email": value.removeprefix("mailto:"), "displayName": name})
                continue
            if key.startswith("ATTACH"):
                title = key.split('X-TITLE="', 1)[1].split('"')[0]
                current.setdefault("ATTACHMENTS", []).append({"fileUrl": value, "title": title, "mimeType": "text/html"})
                continue
            current[key.split(";")[0]] = (value.replace("\\n", "\n").replace("\\,", ",")
                                          .replace("\\;", ";").replace("\\\\", "\\"))
    return events


def when(stamp):
    # 20261201T093000Z -> 2026-12-01T09:30:00Z
    return {"dateTime": f"{stamp[0:4]}-{stamp[4:6]}-{stamp[6:8]}T{stamp[9:11]}:{stamp[11:13]}:{stamp[13:15]}Z",
            "timeZone": "UTC"}


def salesforce_links():
    """Each client's Salesforce record URL, by company name, read with salesforce/load_salesforce.py."""
    sys.path.insert(0, os.path.join(HERE, "..", "salesforce"))
    import load_salesforce
    org = load_salesforce.Org()
    accounts = load_salesforce.load("Account")
    found = load_salesforce.existing_accounts(org, accounts)
    return {name: f"{org.instance}/lightning/r/Account/{record_id}/view" for name, record_id in found.items()}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--delete", action="store_true", help=f'delete the "{NAME}" calendar')
    parser.add_argument("--salesforce-links", action="store_true", help="link each client to its Salesforce record")
    args = parser.parse_args()
    links = salesforce_links() if args.salesforce_links else {}

    token = access_token()
    calendar = find_calendar(token)
    if args.delete:
        if calendar:
            call("DELETE", f"{API}/calendars/{urllib.parse.quote(calendar)}", token)
            print(f'Deleted "{NAME}".')
        else:
            print(f'There is no "{NAME}" calendar.')
        return

    if calendar:
        print(f'Using the existing "{NAME}" calendar.')
    else:
        calendar = call("POST", f"{API}/calendars", token, {"summary": NAME, "timeZone": "UTC",
                                                            "description": "HHM Consulting sample appointments"})["id"]
        print(f'Created "{NAME}".')
    for e in read_events():
        body = {"iCalUID": e["UID"], "summary": e["SUMMARY"], "description": e.get("DESCRIPTION", ""),
                "location": e.get("LOCATION", ""), "start": when(e["DTSTART"]), "end": when(e["DTEND"]),
                "attendees": e.get("ATTENDEES", []),
                "attachments": [dict(a, fileUrl=links.get(a["title"], a["fileUrl"])) for a in e.get("ATTACHMENTS", [])]}
        call("POST", f"{API}/calendars/{urllib.parse.quote(calendar)}/events/import?supportsAttachments=true", token, body)
        print(f"Imported: {e['DTSTART'][9:11]}:{e['DTSTART'][11:13]} {e['SUMMARY']}")
    print(f"Calendar id: {calendar}")


if __name__ == "__main__":
    main()
