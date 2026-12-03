# HHM Consulting: the full-scale dataset

HHM Consulting at full size: 520 staff, 408 of them consultants in three practices, working for 45 current clients, 70 past clients and 35 prospects. The records are as of November 27, 2026. They are written to files only, and nothing is loaded yet.

They have the same fields as the story dataset, so the RML mappings in [../rml/](../rml/) and the source settings in [../LOAD.md](../LOAD.md) read them. Load them instead of the story dataset, not beside it: both use the placeholder ids 001A01 and 006A01 onwards, and the story's five people are staff here too, with other clients. The agents' answers in [../AGENTS.md](../AGENTS.md) hold only for the story dataset.

| Source | Records | Files |
| --- | --- | --- |
| SAP SuccessFactors | 520 people | `successfactors/people.csv`, `successfactors/odata/` |
| Salesforce | 859: 150 Accounts, 268 Contacts and 441 Opportunities (302 won, 40 open) | `salesforce/*.json`, `salesforce/csv/` |
| PostgreSQL | 1,331: 923 `transactions` and 408 `consultants` | `postgresql/hhm_consulting.sql` |

## How the records link

- **SAP SuccessFactors to PostgreSQL:** each `consultants` row has the `employee_id` and `email` of a person in SAP SuccessFactors. The other 112 staff, such as HR, finance and IT, are in SAP SuccessFactors only.
- **PostgreSQL to Salesforce:** `consultants.client_ids` holds the Accounts whose opportunities each consultant has worked on, `transactions.client_id` the Account that paid, and `transactions.opportunity_id` the won Opportunity the payment is for, empty for a discovery workshop billed on its own.
- **Within Salesforce:** every Contact and Opportunity points at its Account.
- **Teams:** a lead partner and a manager from the practice pitch every opportunity, and a won engagement adds a consultant, one more from 30,000.00 and another from 80,000.00, and a business analyst from 25,000.00. Nobody works on an opportunity from before they joined, by their SAP SuccessFactors start date. Each Opportunity's Description names its lead partner.
- **Payments:** each won engagement is paid in three parts (30%, 40%, 30%) or, from 50,000.00, four quarters, from a week after the win to the last day of the work. Only payments up to November 27, 2026 are in, so the current clients' engagements are part paid. Clients under 40 people pay by card.

Like the story dataset, PostgreSQL holds placeholder ids until the Salesforce import gives the real ones; the id link SQL from `salesforce/load_salesforce.py --link-sql` swaps them in, once the loader is pointed at this folder's files.

## Questions that check the links

| Question | Sources | Answer |
| --- | --- | --- |
| Who works with Sundial Leisure Centres, and when did each of them join HHM? | Salesforce, PostgreSQL, SAP SuccessFactors | 5 people: Aaron Tran, March 26, 2012; Pedro Grover, July 4, 2016; Georgia Rasmussen, July 18, 2016; Clara Yamamoto, November 20, 2023; Laszlo Bauer, January 15, 2024. |
| How much has Turnstone Hotels paid HHM, and for what? | PostgreSQL, Salesforce | 27,500.00 in all: discovery workshop 2,000.00; team structure review 12,000.00; pay and benefits review 13,500.00. |
| Which consultants joined HHM on or after June 22, 2026, and which clients are they working with? | SAP SuccessFactors, PostgreSQL, Salesforce | Pania Barros (June 22, 2026): Gannet Inns, Ouzel Bookshops; Teresa Sharma (July 6, 2026): Yellowhammer Publishing, Pennyroyal Marine; Bianca Santos (July 13, 2026): Alder Publishing; Mira Forde (August 3, 2026): Jasper Hardware, Rudder Builders. |
| Which of Xavier Vance's clients paid HHM in November 2026, and how much? | PostgreSQL, Salesforce | 40,950.00 from 4 clients: Quill Removals 12,250.00; Chiffchaff Hostels 3,450.00; Foxtail Metalworks 12,800.00; Cinnabar Builders 12,450.00. |

`tools/generate_full_scale.py` writes every file here, so regenerate them rather than edit them.
