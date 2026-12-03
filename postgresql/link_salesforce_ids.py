"""Put the real Salesforce Account Ids into the PostgreSQL tables, after the Salesforce import.

    python3 postgresql/link_salesforce_ids.py <org alias> > /tmp/hhm-link-ids.sql
    psql -d hhm_consulting -f /tmp/hhm-link-ids.sql

hhm_consulting.sql ships placeholder client ids (001A01 to 001A06) and engagement ids (006A01 onwards).
This script looks up each client's Account Id and each engagement's Opportunity Id by name with the
Salesforce CLI (`sf`) and prints the UPDATE statements that swap them in. The names come from
salesforce/Account.json and Opportunity.json, whose referenceIds carry the placeholders.
Standard library only.
"""

import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    if len(sys.argv) != 2:
        sys.exit("Usage: python3 postgresql/link_salesforce_ids.py <org alias>")
    with open(os.path.join(HERE, "..", "salesforce", "Account.json")) as fh:
        codes = {r["Name"]: r["attributes"]["referenceId"].removeprefix("Acc") for r in json.load(fh)["records"]}
    names = ", ".join("'" + n.replace("'", "\\'") + "'" for n in codes)
    try:
        result = subprocess.run(["sf", "data", "query", "--target-org", sys.argv[1], "--json",
                                 "--query", f"SELECT Id, Name FROM Account WHERE Name IN ({names})"],
                                capture_output=True, text=True)
    except FileNotFoundError:
        sys.exit("Install the Salesforce CLI (sf) first.")
    if result.returncode != 0:
        sys.exit(result.stderr or result.stdout)
    found = {r["Name"]: r["Id"] for r in json.loads(result.stdout)["result"]["records"]}
    missing = sorted(set(codes) - set(found))
    if missing:
        sys.exit("Not in the org: " + ", ".join(missing) + ". Import salesforce/plan.json first.")
    print("BEGIN;")
    for name, code in codes.items():
        print(f"UPDATE transactions SET client_id = '{found[name]}' WHERE client_id = '{code}';  -- {name}")
        print(f"UPDATE consultants SET client_ids = array_replace(client_ids, '{code}', '{found[name]}') "
              f"WHERE '{code}' = ANY(client_ids);")
    with open(os.path.join(HERE, "..", "salesforce", "Opportunity.json")) as fh:
        opps = {r["Name"]: "006A%02d" % int(r["attributes"]["referenceId"].removeprefix("Opp"))
                for r in json.load(fh)["records"]}
    names = ", ".join("'" + n.replace("'", "\\'") + "'" for n in opps)
    result = subprocess.run(["sf", "data", "query", "--target-org", sys.argv[1], "--json",
                             "--query", f"SELECT Id, Name FROM Opportunity WHERE Name IN ({names})"],
                            capture_output=True, text=True)
    if result.returncode != 0:
        sys.exit(result.stderr or result.stdout)
    found = {r["Name"]: r["Id"] for r in json.loads(result.stdout)["result"]["records"]}
    for name, code in opps.items():
        if name in found:
            print(f"UPDATE transactions SET opportunity_id = '{found[name]}' WHERE opportunity_id = '{code}';  -- {name}")
    print("COMMIT;")


if __name__ == "__main__":
    main()
