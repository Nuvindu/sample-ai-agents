# HHM Consulting: load the sample data

Run every command from this folder (`hhm-consulting`). The load files are generated from `tools/data.py`:

```bash
python3 tools/generate.py
```

It rewrites every file below and checks the numbers the agents' answers rely on, such as each consultant's payments in November 2026. The records are as of Friday, November 27, 2026, and the appointments are on Tuesday, December 1.

| System | Files | What goes in |
| --- | --- | --- |
| Salesforce | `salesforce/` | 50 records: 18 Accounts, 14 Contacts, 18 Opportunities ([SALESFORCE-RECORDS.md](SALESFORCE-RECORDS.md)) |
| PostgreSQL | `postgresql/hhm_consulting.sql` | 18 records: `transactions` (15 payments), `consultants` (3) ([POSTGRESQL-RECORDS.md](POSTGRESQL-RECORDS.md)) |
| Google Drive | `google-drive/` | 13 PDFs: 4 in `Client Documents/`, 7 meeting notes in `Meeting Notes/<client>/`, 2 in `Policies/` |
| Google Calendar | `google-calendar/hhm-appointments.ics` | 17 appointments, October 19 to December 4: 15 with clients (5 on Tuesday, December 1) and 2 internal |
| SAP SuccessFactors | `successfactors/` | 5 employees |

## 1. Salesforce

Use an org you can throw away, such as a Developer Edition, with the Salesforce CLI (`sf`) signed in:

```bash
sf data import tree --target-org <alias> --plan salesforce/plan.json
```

Or load through the REST API with no CLI, with a connected app that has the client credentials flow enabled, or with a refresh token from the web server flow (set `SALESFORCE_REFRESH_TOKEN` as well):

```bash
export SALESFORCE_BASE_URL=https://<domain>.my.salesforce.com
export SALESFORCE_CLIENT_ID=<consumer key> SALESFORCE_CLIENT_SECRET=<consumer secret>
python3 salesforce/load_salesforce.py --dry-run
python3 salesforce/load_salesforce.py --link-sql /tmp/hhm-link-ids.sql
```

It refuses to load twice; `--update` writes the files' values onto records already loaded, such as after new fields are added, `--add-missing` creates only the records the org does not have yet, such as after the dataset grows, and `--delete` removes the dataset's Accounts with their Contacts and Opportunities. `--link-sql` writes the SQL for step 2's id swap, so `link_salesforce_ids.py` isn't needed.

For change data capture, enable Account, Contact and Opportunity under **Setup > Change Data Capture**. The same records are in `salesforce/csv/` for the Data Import Wizard.

## 2. PostgreSQL

```bash
createdb hhm_consulting
psql -d hhm_consulting -f postgresql/hhm_consulting.sql
```

The tables ship placeholder Salesforce ids: client ids `001A01` to `001A06` (the current clients) and engagement ids `006A01` onwards. After step 1, swap in the real Account and Opportunity Ids:

```bash
python3 postgresql/link_salesforce_ids.py <alias> > /tmp/hhm-link-ids.sql
psql -d hhm_consulting -f /tmp/hhm-link-ids.sql
```

For change data capture, the database needs `wal_level = logical`, as the context engine repository's `integrations/ballerina/database.postgresql/README.md` describes.

## 3. Google Drive

Make a folder named **HHM Consulting** in Drive and upload the three folders in `google-drive/`, `Client Documents`, `Meeting Notes` and `Policies`, into it as they are, giving each meeting's notes the name `google-drive/names.json` lists for it: the meeting's own name. Or do it through the Drive API, with a refresh token that has the `drive` scope:

```bash
export GOOGLE_DRIVE_CLIENT_ID=<oauth client id> GOOGLE_DRIVE_CLIENT_SECRET=<oauth client secret> GOOGLE_DRIVE_REFRESH_TOKEN=<refresh token>
python3 google-drive/load_drive.py
```

It prints the **HHM Consulting** folder id for the source's `folderId`. Running it again replaces the files instead of adding copies, and `--delete` removes the folder.

## 4. Google Calendar

Create a calendar named **HHM Appointments**, then import `google-calendar/hhm-appointments.ics` into it (**Settings > Import & export**). The import drops guests, so each event names its consultant and client in its description.

Or create the calendar and import the events through the Calendar API, with a refresh token that has the `calendar` scope:

```bash
export GOOGLE_CLIENT_ID=<oauth client id> GOOGLE_CLIENT_SECRET=<oauth client secret> GOOGLE_REFRESH_TOKEN=<refresh token>
python3 google-calendar/load_calendar.py
```

It also adds each event's attendees (the consultant and the client's contact) and a link to the client titled with the company's name, which Google's own import drops and the calendar mapping turns into links. With `--salesforce-links` and the `SALESFORCE_*` settings from step 1, the client link is the client's Salesforce record. It prints the calendar id for the source's `calendarId`. Running it again updates the events instead of adding copies, and `--delete` removes the calendar.

## 5. SAP SuccessFactors

Personal information can only be added for an employee, so the script hires each person: PerPerson, EmpEmployment (which creates the user), EmpJob, PerPersonal and PerEmail. The job and personal fields an instance requires differ, so they are copied from an existing employee, the template: pick an active employee hired with a plain hire event, such as one from People Profile.

```bash
export SF_API_HOST=<api host> SF_COMPANY_ID=<company id> SF_USERNAME=<user> SF_PASSWORD=<password>
python3 successfactors/load_successfactors.py --template-user <userId> --dry-run
python3 successfactors/load_successfactors.py --template-user <userId> --copy-position
python3 successfactors/load_successfactors.py --verify
```

- The API host is the data center's, such as `api68sales.successfactors.com` for data center 68.
- `--copy-position` gives everyone the template's position, for an instance with position management, which requires one on every job. Pick a template whose position already holds more than one person.
- The people get user ids made from their names (`hvoss`, `dokafor`, `slindgren`, `msilva`, `ashah`) and keep the person ids 1001 to 1005.
- The script stops if any of them is already an employee, so it never overwrites one; `--force` loads them anyway, such as to finish a run that stopped partway.
- Set `NATIONALITY` or `PREFERRED_LANGUAGE` to override the two personal fields the template gives.

## 6. Connect the engine

Add one source per system, with these audiences, so each agent reads only what [AGENTS.md](AGENTS.md) allows. Register each structured source's mapping from [rml/](rml/) for content type `application/json`, so its records become graph nodes linked across the sources. In the console it is the **Mapping file** under the source form's collapsed **RML Mapping** section. Left empty, the engine has a model write a mapping of its own, which names each row by its key and links it to nothing in the other sources:

| Source | Integration | Settings | Mapping | Audiences |
| --- | --- | --- | --- | --- |
| HHM Salesforce | `salesforce` | Objects: `Account` (`Name`, `Industry`, `Type`, `Website`, `NumberOfEmployees`), `Contact` (`FirstName`, `LastName`, `Title`, `Email`, `Phone`, `AccountId`), `Opportunity` (`Name`, `AccountId`, `StageName`, `Type`, `LeadSource`, `Amount`, `CloseDate`, `NextStep`, `Description`) | `rml/salesforce.rml.ttl` | `consultant`, `hr`, `management` |
| HHM Payments | `database.postgresql` | Tables `transactions` and `consultants`, each with primary key `id` and updated-at column `updated_at` | `rml/postgresql.rml.ttl` | `hr`, `management` |
| HHM Drive | `google.drive` | The **HHM Consulting** folder, with `Client Documents`, `Meeting Notes` and `Policies` under it | None (text) | `consultant`, `management` |
| HHM Calendar | `google.calendar` | The **HHM Appointments** calendar | `rml/calendar.rml.ttl` | `consultant`, `management` |
| HHM People | `sap.successfactors` | The 5 employees | `rml/successfactors.rml.ttl` | `hr`, `management` |

Then give each agent a token with one audience: the Client Delivery agent `consultant`, the HR agent `hr`, and the Practice Management agent `management`. On a local engine, add an entry for each to `engine/.context-engine/static-tokens.json`, with a random token of at least 16 characters (`openssl rand -hex 16`), and restart the engine:

```json
{"token": "<client delivery token>", "issuer": "static://local", "subject": "client-delivery-agent", "kind": "user",
 "email": "client-delivery-agent@hhmconsulting.example", "groups": ["consultant"], "bootstrapActions": ["context.read"]},
{"token": "<hr token>", "issuer": "static://local", "subject": "hr-agent", "kind": "user",
 "email": "hr-agent@hhmconsulting.example", "groups": ["hr"], "bootstrapActions": ["context.read"]},
{"token": "<practice management token>", "issuer": "static://local", "subject": "practice-management-agent", "kind": "user",
 "email": "practice-management-agent@hhmconsulting.example", "groups": ["management"], "bootstrapActions": ["context.read"]}
```

The Mesa Verde loading guide, `samples/mesaverde-it-portal/LOAD-AND-TEST.md` in the context engine repository, shows the whole token file, and each integration's configuration file in full.

People are addressed by email in every mapping (`http://context-engine.invalid/hhm/person/{email}`), so a calendar attendee lands on the Salesforce Contact or the SAP employee with that email. A source registered with an earlier version of these mappings must be given the new mapping and synced again, since already-indexed records keep the addresses they were built with.

## 7. Ask as an agent

Each agent has a script in [agents/](agents/) that asks the engine through its MCP endpoint: it calls the `get_context` tool with the agent's token, so the answers come only from what the agent's audience may read. With no question given, it asks the agent's questions in [AGENTS.md](AGENTS.md).

| Agent | Script | Token variable | Token group |
| --- | --- | --- | --- |
| Client Delivery agent | `agents/client_delivery_agent.py` | `HHM_CLIENT_DELIVERY_TOKEN` | `consultant` |
| HR agent | `agents/hr_agent.py` | `HHM_HR_TOKEN` | `hr` |
| Practice Management agent | `agents/practice_management_agent.py` | `HHM_PRACTICE_MANAGEMENT_TOKEN` | `management` |

The scripts need Python 3.11 or later and the MCP Python SDK (`pip install mcp==2.3.0`), or the engine's own environment, `engine/.venv/bin/python` in the context engine repository. They share the client in `agents/mcp_agent.py`.

```bash
export HHM_HR_TOKEN=<the HR agent's token>
export CONTEXT_ENGINE_MCP_URL=http://127.0.0.1:8001/v1/mcp   # optional; this is the default
python3 agents/hr_agent.py                                    # the HR questions in AGENTS.md
python3 agents/hr_agent.py "Which clients does Sara Lindgren look after?"
python3 agents/hr_agent.py --details                          # with the statements and evidence
```

The other agents run the same way with their own token. `--search agentic` follows links across records, for an engine that offers it, and takes 40–90 s a question; `--json` prints the tool's JSON as it is; `--help` lists every option.

An engine behind the API Platform gateway, such as one in WSO2 Cloud, takes the engine's API key instead of the token, sent as `X-API-Key`:

```bash
export CONTEXT_ENGINE_API_KEY=<the engine's API key>
export CONTEXT_ENGINE_MCP_URL=https://<engine host>/v1/mcp
python3 agents/hr_agent.py
```

There, the engine answers every key holder as one read-only API caller in the `console-user` group, not as the agent, so every script reads every source with `console-user` among its audiences. Keeping each agent to its own sources needs its token on an engine that isn't behind the gateway.

[agents/README.md](agents/README.md) has the details: every option, what the scripts print, and what to do when one can't connect.
