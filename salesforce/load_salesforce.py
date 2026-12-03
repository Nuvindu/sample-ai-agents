"""Load the HHM Consulting Salesforce records through the REST API, signed in with the OAuth client
credentials flow, or with a refresh token when SALESFORCE_REFRESH_TOKEN is set (such as one from the web
server flow).

    export SALESFORCE_BASE_URL=https://<domain>.my.salesforce.com
    export SALESFORCE_CLIENT_ID=<consumer key> SALESFORCE_CLIENT_SECRET=<consumer secret>
    export SALESFORCE_REFRESH_TOKEN=<refresh token>                       # optional
    python3 salesforce/load_salesforce.py --dry-run                       # sign in and show what would be loaded
    python3 salesforce/load_salesforce.py --link-sql /tmp/hhm-link-ids.sql  # load, and write the PostgreSQL id links
    python3 salesforce/load_salesforce.py --update                        # bring loaded records up to date
    python3 salesforce/load_salesforce.py --add-missing                   # add records the org does not have yet
    python3 salesforce/load_salesforce.py --delete                        # remove the dataset's records again
    python3 salesforce/load_salesforce.py --data full-scale/salesforce --link-sql /tmp/hhm-link-ids-full-scale.sql
                                                                          # load the full-scale dataset instead

For the client credentials flow, the connected app needs it enabled, with a Run As user who can create
and delete Accounts, Contacts and Opportunities; a refresh token signs in as the user who granted it. It loads Account.json, Contact.json and Opportunity.json in
that order, through the composite tree API, swapping each @reference for the Id it was given. It stops
if any of the dataset's Accounts already exist, so it never loads twice; with --link-sql it then only
writes the id links. --update writes the files' field values onto records already in the org (Accounts
and Opportunities found by name, Contacts by email), such as after columns are added, and --add-missing
creates the records the org does not have yet, such as after the dataset grows. Records go 200 to a
request, the composite API's limit. Deleting an Account
also deletes its Contacts and Opportunities.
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
OBJECTS = ["Account", "Contact", "Opportunity"]


def env(name):
    value = os.environ.get(name)
    if not value:
        sys.exit(f"Set {name}.")
    return value


class Org:
    def __init__(self):
        base = env("SALESFORCE_BASE_URL").rstrip("/")
        grant = {"grant_type": "client_credentials", "client_id": env("SALESFORCE_CLIENT_ID"),
                 "client_secret": env("SALESFORCE_CLIENT_SECRET")}
        if os.environ.get("SALESFORCE_REFRESH_TOKEN"):
            grant.update(grant_type="refresh_token", refresh_token=env("SALESFORCE_REFRESH_TOKEN"))
        form = urllib.parse.urlencode(grant).encode()
        token = self._call(urllib.request.Request(base + "/services/oauth2/token", data=form, method="POST"))
        self.instance = token["instance_url"]
        self.headers = {"Authorization": "Bearer " + token["access_token"], "Content-Type": "application/json"}
        # The newest numbered version; some orgs also list a "latest" alias last.
        self.version = [v["url"] for v in self.get("/services/data/") if v["url"].rsplit("/", 1)[-1].startswith("v")][-1]

    @staticmethod
    def _call(request):
        try:
            with urllib.request.urlopen(request) as response:
                body = response.read()
                return json.loads(body) if body else None
        except urllib.error.HTTPError as e:
            sys.exit(f"{request.get_method()} {request.full_url.split('?')[0]} failed ({e.code}): {e.read().decode()}")

    def request(self, method, path, body=None):
        data = json.dumps(body).encode() if body is not None else None
        return self._call(urllib.request.Request(self.instance + path, data=data, method=method, headers=self.headers))

    def get(self, path):
        return self.request("GET", path)

    def query(self, soql):
        return self.get(f"{self.version}/query?q=" + urllib.parse.quote(soql))["records"]


def load(folder, name):
    with open(os.path.join(folder, f"{name}.json")) as fh:
        return json.load(fh)["records"]


def soql_list(values):
    return ", ".join("'" + v.replace("\\", "\\\\").replace("'", "\\'") + "'" for v in values)


def existing_accounts(org, accounts):
    names = [a["Name"] for a in accounts]
    return {r["Name"]: r["Id"] for r in org.query(f"SELECT Id, Name FROM Account WHERE Name IN ({soql_list(names)})")}


def existing_opportunities(org, account_ids):
    """The org's Opportunities on these Accounts, by name; read by Account, since 220 names make a query too long."""
    if not account_ids:
        return {}
    return {r["Name"]: r["Id"] for r in org.query(
        f"SELECT Id, Name FROM Opportunity WHERE AccountId IN ({soql_list(account_ids)})")}


def existing_contacts(org, account_ids):
    if not account_ids:
        return {}
    return {r["Email"]: r["Id"] for r in org.query(
        f"SELECT Id, Email FROM Contact WHERE AccountId IN ({soql_list(account_ids)})")}


def write_link_sql(path, accounts, ids_by_name, opps, opp_ids_by_name):
    lines = ["-- Swaps the placeholder ids in hhm_consulting.sql for this org's Account and Opportunity Ids.", "BEGIN;"]
    for a in accounts:
        code, real = a["attributes"]["referenceId"].removeprefix("Acc"), ids_by_name[a["Name"]]
        lines += [f"UPDATE transactions SET client_id = '{real}' WHERE client_id = '{code}';  -- {a['Name']}",
                  f"UPDATE consultants SET client_ids = array_replace(client_ids, '{code}', '{real}') WHERE '{code}' = ANY(client_ids);"]
    for o in opps:
        code = "006A%02d" % int(o["attributes"]["referenceId"].removeprefix("Opp"))
        lines.append(f"UPDATE transactions SET opportunity_id = '{opp_ids_by_name[o['Name']]}' "
                     f"WHERE opportunity_id = '{code}';  -- {o['Name']}")
    with open(path, "w") as fh:
        fh.write("\n".join(lines + ["COMMIT;"]) + "\n")
    print(f"Wrote the PostgreSQL id links to {path}.")


def insert(org, sobject, records, refs):
    body = []
    for r in records:
        r = dict(r)
        for key, value in r.items():
            if isinstance(value, str) and value.startswith("@"):
                r[key] = refs[value[1:]]
        body.append(r)
    for start in range(0, len(body), 200):
        result = org.request("POST", f"{org.version}/composite/tree/{sobject}", {"records": body[start:start + 200]})
        if result.get("hasErrors"):
            sys.exit(f"{sobject} failed: {json.dumps(result['results'], indent=2)}")
        refs.update({r["referenceId"]: r["id"] for r in result["results"]})
    print(f"Created {len(body)} {sobject} records.")


def add_missing(org, data, found):
    """Create the records the org does not have yet; the ones it has are left as they are."""
    refs = {a["attributes"]["referenceId"]: found[a["Name"]] for a in data["Account"] if a["Name"] in found}
    insert(org, "Account", [a for a in data["Account"] if a["Name"] not in found], refs)
    account_ids = [refs[a["attributes"]["referenceId"]] for a in data["Account"]]
    have = existing_contacts(org, account_ids)
    insert(org, "Contact", [c for c in data["Contact"] if c["Email"] not in have], refs)
    have = existing_opportunities(org, account_ids)
    insert(org, "Opportunity", [o for o in data["Opportunity"] if o["Name"] not in have], refs)
    return {a["Name"]: refs[a["attributes"]["referenceId"]] for a in data["Account"]}


def update(org, data, accounts_found):
    """Write the files' field values onto the records already in the org."""
    contact_ids = existing_contacts(org, list(accounts_found.values()))
    opp_ids = existing_opportunities(org, list(accounts_found.values()))
    ids = {"Account": lambda r: accounts_found.get(r["Name"]),
           "Contact": lambda r: contact_ids.get(r["Email"]),
           "Opportunity": lambda r: opp_ids.get(r["Name"])}
    for sobject in OBJECTS:
        body = [{"attributes": {"type": sobject}, "id": ids[sobject](r),
                 **{k: v for k, v in r.items() if k not in ("attributes", "AccountId")}} for r in data[sobject]]
        missing = [r for r in body if not r["id"]]
        if missing:
            sys.exit(f"{len(missing)} {sobject} records are not in the org; load them first.")
        result = []
        for start in range(0, len(body), 200):
            result += org.request("PATCH", f"{org.version}/composite/sobjects",
                                  {"allOrNone": False, "records": body[start:start + 200]})
        failed = [r for r in result if not r["success"]]
        print(f"Updated {len(body) - len(failed)} of {len(body)} {sobject} records.")
        if failed:
            sys.exit(json.dumps(failed, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--dry-run", action="store_true", help="sign in and show what would be loaded")
    parser.add_argument("--delete", action="store_true", help="delete the dataset's Accounts, with their Contacts and Opportunities")
    parser.add_argument("--link-sql", metavar="PATH", help="write the SQL that puts this org's Ids into PostgreSQL")
    parser.add_argument("--update", action="store_true", help="write the files' field values onto the loaded records")
    parser.add_argument("--add-missing", action="store_true", help="create the records the org does not have yet")
    parser.add_argument("--data", metavar="DIR", default=HERE,
                        help="the folder with Account.json, Contact.json and Opportunity.json; this script's own by default")
    args = parser.parse_args()

    data = {name: load(args.data, name) for name in OBJECTS}
    org = Org()
    print(f"Signed in to {org.instance} (API {org.version.rsplit('/', 1)[-1]}).")
    found = existing_accounts(org, data["Account"])

    if args.delete:
        if not found:
            print("None of the dataset's Accounts are in the org.")
            return
        ids = list(found.values())
        result = org.request("DELETE", f"{org.version}/composite/sobjects?allOrNone=false&ids=" + ",".join(ids))
        failed = [r for r in result if not r["success"]]
        print(f"Deleted {len(ids) - len(failed)} Accounts, with their Contacts and Opportunities.")
        if failed:
            sys.exit(json.dumps(failed, indent=2))
        return

    if found:
        if args.add_missing:
            if args.dry_run:
                print(f"{len(found)} of {len(data['Account'])} Accounts are in the org; would add the rest, with "
                      "their Contacts and Opportunities. Nothing was changed.")
                return
            found = add_missing(org, data, found)
        elif len(found) != len(data["Account"]):
            sys.exit(f"Only {len(found)} of the dataset's {len(data['Account'])} Accounts are in the org; "
                     "use --add-missing to add the rest, or --delete to load it again.")
        if args.update:
            update(org, data, found)
        elif not args.link_sql and not args.add_missing:
            sys.exit("The dataset is already in the org: use --update to bring it up to date, --add-missing to add "
                     "new records, or --delete to load it again.")
        if args.link_sql:
            write_link_sql(args.link_sql, data["Account"], found, data["Opportunity"],
                           existing_opportunities(org, list(found.values())))
        return

    if args.dry_run:
        print("Would create: " + ", ".join(f"{len(data[n])} {n}" for n in OBJECTS) + ". Nothing was changed.")
        return

    refs = {}
    for name in OBJECTS:
        insert(org, name, data[name], refs)
    if args.link_sql:
        write_link_sql(args.link_sql, data["Account"], {a["Name"]: refs[a["attributes"]["referenceId"]] for a in data["Account"]},
                       data["Opportunity"], {o["Name"]: refs[o["attributes"]["referenceId"]] for o in data["Opportunity"]})


if __name__ == "__main__":
    main()
