# HHM Consulting: the full-scale dataset

HHM Consulting at full size: 520 staff, 408 of them consultants in three practices, working for 45 current clients, 70 past clients and 35 prospects. The records are as of November 27, 2026. They are written to files only, and nothing is loaded yet.

They have the same fields as the story dataset, so the RML mappings in [../rml/](../rml/) and the source settings in [../LOAD.md](../LOAD.md) read them. Every source holds the story dataset too, as the firm does: Salesforce its records, with reference ids after the full-scale ones; PostgreSQL its payments, named by those same ids, with its three consultants' story clients added to their full-scale ones; SAP SuccessFactors its five people; the Drive its documents; and the calendar its appointments. Load these files instead of the story dataset's, not beside them: both use the placeholder ids 001A01 and 006A01 onwards. The agents' answers in [../AGENTS.md](../AGENTS.md) that count the whole firm, such as November's payments or a consultant's workload, hold only for the story dataset.

| Source | Records | Files |
| --- | --- | --- |
| SAP SuccessFactors | 520 people | `successfactors/people.csv`, `successfactors/odata/` |
| Salesforce | 859: 150 Accounts, 268 Contacts and 441 Opportunities (302 won, 40 open), and the story dataset's 18 Accounts, 14 Contacts and 18 Opportunities | `salesforce/*.json`, `salesforce/csv/` |
| PostgreSQL | 1,346: 923 `transactions` and the story dataset's 15, and 408 `consultants` | `postgresql/hhm_consulting.sql` |
| Google Drive | 113 PDFs: 20 statements of work, 5 proposals, 19 interim findings and 5 close-out reports in `Client Documents/<client>/`, 44 meeting notes in `Meeting Notes/<client>/`, 9 policies in `Policies/`, and the story dataset's 11 client documents and meeting notes | `google-drive/` |
| Google Calendar | 264 events: 247 from November 2, 2026 to December 18, 2026, 224 with clients and 23 internal, and the story dataset's 17 | `google-calendar/hhm-appointments.ics` |

For now the Drive holds the documents and meeting notes of 25 clients, so that it stays small: the current clients whose interim findings are written, and Lapwing Theatres; the past clients with the most recent close-out reports; and the prospects whose proposals come soonest. The calendar keeps every client's meetings, so only these clients' meetings have notes. The Drive also holds the story dataset's documents, so the answers in AGENTS.md that read it still find them, with the story's one-page Fees and payments and Leave policies as summaries beside the full ones. Every dated or numbered thing in the documents names its engagement or client, as the calendar names its events, so no two documents give one thing different dates or figures; the policies set HHM's standard terms, which a statement of work can vary, as the story's do. The documents run to several pages each: a close-out report five or six, a policy four to six, a statement of work four or five, a proposal or an interim findings report three, and a meeting's notes one or two.

[DATA-STRUCTURES.md](DATA-STRUCTURES.md) describes each structure and its fields, the keys that link them, and one client followed through all five sources.

## How the records link

- **SAP SuccessFactors to PostgreSQL:** each `consultants` row has the `employee_id` and `email` of a person in SAP SuccessFactors. The other 112 staff, such as HR, finance and IT, are in SAP SuccessFactors only.
- **PostgreSQL to Salesforce:** `consultants.client_ids` holds the Accounts whose opportunities each consultant has worked on, `transactions.client_id` the Account that paid, and `transactions.opportunity_id` the won Opportunity the payment is for, empty for a discovery workshop billed on its own.
- **Within Salesforce:** every Contact and Opportunity points at its Account.
- **Teams:** a lead partner and a manager from the practice pitch every opportunity, and a won engagement adds a consultant, one more from USD 30,000.00 and another from USD 80,000.00, and a business analyst from USD 25,000.00. Nobody works on an opportunity from before they joined, by their SAP SuccessFactors start date. Each Opportunity's Description names its lead partner.
- **Payments:** each won engagement is paid in three parts (30%, 40%, 30%) or, from USD 50,000.00, four quarters, from a week after the win to the last day of the work. Only payments up to November 27, 2026 are in, so the current clients' engagements are part paid. Clients under 40 people pay by card.
- **Google Calendar to SAP SuccessFactors and Salesforce:** every event's attendees are SAP SuccessFactors staff and Salesforce Contacts, by email, and a client event's attachment is titled with the Account's name. Each engagement in progress has a kick-off a week after the win, a workshop a quarter of the way through, a steering call every two weeks, an interim findings review at the midpoint and a final presentation on the last day; each open opportunity has the meeting its NextStep names.
- **Google Drive to the others:** a client document or a meeting's notes names its client and engagement in its title and its folder, so it meets the Salesforce Account and Opportunity by name, and a meeting's notes are named as its calendar event. A document's fee, team, invoices and dates are the Opportunity's, the PostgreSQL payments' and the calendar's, and the policies set out the rules the records follow, such as how an engagement is staffed and invoiced.

Like the story dataset, PostgreSQL holds placeholder ids until the Salesforce import gives the real ones; the id link SQL from `salesforce/load_salesforce.py --link-sql` swaps them in, once the loader is pointed at this folder's files. The Drive and Calendar loaders take this folder's files the same way: `google-drive/load_drive.py --data full-scale/google-drive` and `google-calendar/load_calendar.py --data full-scale/google-calendar`.

## Questions that check the links

| Question | Sources | Answer |
| --- | --- | --- |
| Who works with Sundial Leisure Centres, and when did each of them join HHM? | Salesforce, PostgreSQL, SAP SuccessFactors | 5 people: Aaron Tran, March 26, 2012; Pedro Grover, July 4, 2016; Georgia Rasmussen, July 18, 2016; Clara Yamamoto, November 20, 2023; Laszlo Bauer, January 15, 2024. |
| How much has Turnstone Hotels paid HHM, and for what? | PostgreSQL, Salesforce | USD 27,500.00 in all: discovery workshop USD 2,000.00; team structure review USD 12,000.00; pay and benefits review USD 13,500.00. |
| Which consultants joined HHM on or after June 22, 2026, and which clients are they working with? | SAP SuccessFactors, PostgreSQL, Salesforce | Pania Barros (June 22, 2026): Gannet Inns, Ouzel Bookshops; Teresa Sharma (July 6, 2026): Yellowhammer Publishing, Pennyroyal Marine; Bianca Santos (July 13, 2026): Alder Publishing; Mira Forde (August 3, 2026): Jasper Hardware, Rudder Builders. |
| Which of Xavier Vance's clients paid HHM in November 2026, and how much? | PostgreSQL, Salesforce | USD 40,950.00 from 4 clients: Quill Removals USD 12,250.00; Chiffchaff Hostels USD 3,450.00; Foxtail Metalworks USD 12,800.00; Cinnabar Builders USD 12,450.00. |
| Which clients have an interim findings review between November 30, 2026 and December 4, 2026, and how much has each paid so far? | Google Calendar, Salesforce, PostgreSQL | 3: Lapwing Theatres, November 30 at 10:30, USD 11,100.00 of USD 37,000.00; Chiffchaff Hostels, December 2 at 12:00, USD 3,450.00 of USD 11,500.00; Sundial Leisure Centres, December 4 at 13:00, USD 9,300.00 of USD 31,000.00. |
| What had the online sales plan for Alder Publishing found by its interim findings review, and how much had the client paid by then? | Google Drive, PostgreSQL | On November 2, 2026: ways to raise online sales by 25% against a 31% target (search 15%, checkout 10%), with range still under review. Paid by then: USD 27,000.00 of USD 54,000.00. |

`tools/generate_full_scale.py` writes every file here but DATA-STRUCTURES.md, so regenerate them rather than edit them, and update DATA-STRUCTURES.md by hand when the records change.
