# HHM Consulting full scale: data structures

HHM Consulting at full size, as the files in this folder hold it: 520 staff, 408 of them consultants in three practices, working for 45 current clients, 70 past clients and 35 prospects. The records are as of Friday, November 27, 2026. The Salesforce Ids are the placeholders the files use, `001A01` to `001A150` for Accounts and `006A01` to `006A441` for Opportunities, and all names are fictional.

The fields are the story dataset's ([../DATA-STRUCTURES.md](../DATA-STRUCTURES.md)), so the same RML mappings read both. Two links work differently at this size: a consultant's `client_ids` list every client they have worked for, not only their current ones, and an Opportunity's `Description` names its lead partner.

| System | Structures | Records | Files |
| --- | --- | --- | --- |
| [Salesforce](#salesforce-clients-and-engagements) | Account, Contact, Opportunity | 859: 150, 268 and 441 | `salesforce/*.json`, `salesforce/csv/` |
| [PostgreSQL](#postgresql-client-payments-and-consultants) | `transactions`, `consultants` | 1,346: 938 and 408 | `postgresql/hhm_consulting.sql` |
| [SAP SuccessFactors](#sap-successfactors-staff) | Employees | 520 | `successfactors/people.csv`, `successfactors/odata/` |
| [Google Drive](#google-drive-client-documents-meeting-notes-and-policies) | Client documents, meeting notes, policies | 113 PDFs: 100 for 25 clients and the policies, 13 from the story dataset | `google-drive/` |
| [Google Calendar](#google-calendar-appointments) | Appointments | 264 events: 247 and 17 from the story dataset | `google-calendar/hhm-appointments.ics` |

Fields in **bold** point at another structure. Each section ends with its links, [How they connect](#how-they-connect) puts them together, and [One client across the systems](#one-client-across-the-systems-lapwing-theatres) follows Lapwing Theatres through all five.

## Salesforce: clients and engagements

859 records: 150 Accounts, 268 Contacts and 441 Opportunities.

### Account and Contact

**Fields:** Account `Id`, `Name`, `Industry`, `Type`, `Website`, `NumberOfEmployees` · Contact `FirstName`, `LastName`, `Title`, `Email`, `Phone`, **`AccountId` → Account**

| Accounts | How many | Ids | `Type` | What makes them so |
| --- | --- | --- | --- | --- |
| Current clients | 45 | `001A01` to `001A45` | `Customer - Direct` | An engagement in progress on November 27, 2026 |
| Past clients | 70 | `001A46` to `001A115` | `Customer - Direct` | Won engagements, all finished |
| Prospects | 35 | `001A116` to `001A150` | `Prospect` | No engagement won |

Salesforce has no field that tells a current client from a past one: a current client's won engagement has a `Description` that starts `In progress`.

| Account Id | Account | Industry | Employees | Kind | Main contact |
| --- | --- | --- | --- | --- | --- |
| 001A05 | Sundial Leisure Centres | Recreation | 64 | Current | Iris Ueda, General Manager |
| 001A29 | Lapwing Theatres | Entertainment | 85 | Current | Adaeze Byrne, Operations Director |
| 001A46 | Sweetbriar Solar | Energy | 85 | Past | Stella Larsen, Operations Director |
| 001A54 | Turnstone Hotels | Hospitality | 64 | Past | Farah Palmer, Chief Executive |
| 001A116 | Razorbill Climbing Centres | Recreation | 38 | Prospect | Emil Kemp, Managing Director |
| 001A117 | Obsidian Print Works | Media | 104 | Prospect | Hector Cole, Founder |

The Accounts are in 18 industries, most often Manufacturing (16), and have 12 to 608 employees. Each name is unique, and none is a story client. `Website` is `https://` plus the email domain, such as `https://lapwingtheatres.example`.

Every Account has 1 to 3 Contacts: 41 have one, 100 two and 9 three. The main contact runs the business (Managing Director, Owner, Chief Executive, Operations Director, General Manager or Founder). A second, such as a Finance Director or HR Manager, is at every Account of 60 people or more and at some smaller ones, and a third, such as a Procurement Manager, at 200 or more. Emails are `first.last@` the company's domain, and phones are `555-01xx` with an extension of their own.

**Links:** an Account's `Id` is what its Contacts and Opportunities (`AccountId`) and the PostgreSQL tables (`client_id`, `client_ids`) point at. A Contact's `Email` is how a calendar attendee would reach the contact, and an open Opportunity's `NextStep` names the main contact.

### Opportunity

One engagement with a client, from the first pitch to won or lost.

**Fields:** `Id`, `Name`, **`AccountId` → Account**, `StageName`, `Type` (new or returning client), `LeadSource`, `Amount`, `CloseDate`, `NextStep` (open only), **`Description` → lead partner, by name**

| Stage | How many | `CloseDate` | `Description` |
| --- | --- | --- | --- |
| Closed Won | 302: 257 finished, 45 in progress | 2022-01-10 to 2026-11-20 | `Completed in <month>.` or `In progress, due to finish in <month>.`, then `Lead partner: <name>.` |
| Closed Lost | 99 | 2022-01-11 to 2026-08-20 | Why, such as `Lost on price.`, then the lead partner |
| Prospecting 8, Qualification 6, Needs Analysis 7, Proposal/Price Quote 10, Negotiation/Review 9 | 40 open | 2026-12-10 to 2027-03-31 | `Lead partner: <name>.` |

Each Account has 1 to 6 Opportunities, named `<Account>: <service>`, such as `Lapwing Theatres: supply chain review`. Each service belongs to one practice, such as a supply chain review to Operations, and the lead partner is from that practice; the practice itself isn't a field. An open Opportunity's `NextStep` fits its stage, such as `Book a discovery call with Adaeze Byrne` or `Send the proposal by December 9, 2026`.

`Type` is `Existing Customer - Upgrade` when the client had already won an engagement with HHM (251), and `New Customer` otherwise (190). 154 came by partner referral, 144 from the web and 143 by phone. `Amount` runs from 9,500.00 to 129,000.00, growing with the client's size. HHM bills in US dollars only, so every `Amount` is in USD: the org is single-currency, so the records carry no currency field, and the RML mapping adds `USD`.

**Links:** each Opportunity belongs to one Account. A won Opportunity's `Id` is what its payments' `opportunity_id` points at. `Description` names the lead partner, a consultant's `name`: the only person tied to an engagement rather than to a client.

## PostgreSQL: client payments and consultants

The ids in both tables are placeholders until the Salesforce import gives the real ones: load Salesforce with `salesforce/load_salesforce.py --data full-scale/salesforce --link-sql <file>` and run the SQL it writes. Until then they don't meet the Salesforce records.

### `transactions`

**Fields:**

| Column | Type | What it holds |
| --- | --- | --- |
| `id` | `SERIAL`, primary key | A growing row key |
| `transaction_id` | `TEXT`, unique | `T-0001` to `T-0923`, and the story dataset's `T-303` to `T-504`; rows in date order |
| **`client_id`** | `TEXT`, required | **→ Salesforce Account `Id`**: the client that paid |
| **`opportunity_id`** | `TEXT`, optional | **→ Salesforce Opportunity `Id`**: the won engagement paid for; empty for a discovery workshop |
| `amount` | `NUMERIC(12,2)` | |
| `currency` | `CHAR(3)` | `USD`, on every row |
| `date` | `DATE` | 2021-12-27 to 2026-11-27 |
| `method` | `TEXT` | `bank transfer` (747), or `card` (191) for clients under 40 people, and for the story's under 30 |
| `updated_at` | `TIMESTAMPTZ(3)` | Moved by a trigger on update |

923 payments from the 115 clients that have won an engagement: 882 toward the 302 won engagements, and 41 discovery workshops of 1,500.00 to 3,000.00, billed on their own two weeks before the client's first win. Each won engagement is paid in three parts (30%, 40%, 30%) or, from 50,000.00, four quarters, from a week after the win to the last day of the work. Only payments up to November 27, 2026 are in, so each current client's engagement is part paid. The story dataset's 15 payments are here too, with its client and engagement placeholders moved to the ones its Salesforce records have here (001A151 onwards, 006A442 onwards): Brightline Couriers' 7,500.00 on October 27, 2026, for example, is `001A151` and `006A442`. November 2026 has 50 payments, 542,850.00 in all: the full-scale 46 (512,350.00) and the story's 4 (30,500.00).

| transaction_id | client_id | opportunity_id | For (Salesforce) | amount | date | method |
| --- | --- | --- | --- | --- | --- | --- |
| T-0919 | 001A10 | 006A400 | Lodestar Hardware: growth plan | 3,750.00 | 2026-11-24 | bank transfer |
| T-0920 | 001A19 | 006A366 | Millrace Clothing Co.: rota review | 15,000.00 | 2026-11-25 | bank transfer |
| T-0921 | 001A21 | 006A377 | Quill Removals: procurement review | 7,000.00 | 2026-11-26 | bank transfer |
| T-0922 | 001A41 | 006A371 | Pennyroyal Marine: quality programme | 12,600.00 | 2026-11-26 | bank transfer |
| T-0923 | 001A30 | 006A401 | Cinnabar Builders: procurement review | 12,450.00 | 2026-11-27 | bank transfer |

**Links:** each payment has one client, `client_id`, and at most one engagement, `opportunity_id`, which is always a Closed Won Opportunity of that same client. Every won engagement has 1 to 4 payments, and they never add up to more than its `Amount`.

### `consultants`

**Fields:**

| Column | Type | What it holds |
| --- | --- | --- |
| `id` | `SERIAL`, primary key | A growing row key |
| **`employee_id`** | `TEXT`, unique | **→ SAP `personIdExternal`** |
| `name` | `TEXT` | First and last name, as in SAP |
| **`email`** | `TEXT`, unique | **→ SAP `email`, calendar attendee** |
| `practice_area` | `TEXT` | `Operations`, `Strategy` or `People and organisation`: 136 each |
| **`client_ids`** | `TEXT[]` | **→ Salesforce Account `Id`s**, published as a JSON list |
| `updated_at` | `TIMESTAMPTZ(3)` | Moved by a trigger on update |

408 rows, one for every consultant from Business Analyst to Partner. `client_ids` holds the Accounts whose opportunities the consultant has worked on, won, lost or open, in the order they started:

- A lead partner and a manager (Principal or Engagement Manager) from the practice pitch every opportunity.
- A won engagement adds a consultant, a second from 30,000.00 and a third from 80,000.00, and a business analyst from 25,000.00.
- Nobody works on an opportunity from before their SAP start date.

So a consultant has 1 to 20 clients (3 at the median), and an Account has 2 to 22 consultants (10 at the median). Every Account has some, prospects included.

| employee_id | name | email | practice_area | client_ids |
| --- | --- | --- | --- | --- |
| 1002 | Daniel Okafor | `daniel.okafor@hhmconsulting.example` | Operations | 001A67, 001A18, 001A39, 001A151, 001A152, 001A156 |
| 1083 | Yusuf Leclerc | `yusuf.leclerc@hhmconsulting.example` | Operations | 18 Accounts: 001A39, 001A110, 001A68 and 15 more |
| 1505 | Alba Nyberg | `alba.nyberg@hhmconsulting.example` | Operations | 001A47, 001A29 |

The story's consultants have their full-scale clients and the story's: Daniel Okafor's are Sainfoin Kitchens (past), Jasper Hardware and Rudder Builders, and the story's Brightline Couriers, Mosswood Hotels and Tallow Print Co.

**Links:** each row is one SAP employee, by `email` and `employee_id`. `client_ids` links a consultant to Accounts, not to Opportunities: which of a client's engagements someone worked on isn't recorded, apart from the lead partner, whom the Opportunity's `Description` names.

## SAP SuccessFactors: staff

520 people, with ids `1001` to `1520`. The story's five keep `1001` to `1005`, and the rest follow in the order they joined, from January 2012 to October 2026.

**Fields:** `personIdExternal`, `firstName`, `lastName`, **`email` → PostgreSQL consultant, calendar attendee**, `startDate`

`people.csv` holds these fields and a `jobTitle`, for reference only: the loader copies job fields from a template employee, so SAP doesn't hold the title. `odata/` holds the same people as three OData entities, joined on `personIdExternal`: `PerPerson`; `PerPersonal`, with `firstName`, `lastName` and `startDate`; and `PerEmail`, with the business `emailAddress`.

| Level | Operations | Strategy | People and organisation | Joined |
| --- | --- | --- | --- | --- |
| Partner | 8 | 8 | 8 | 2012 to 2021 |
| Principal | 10 | 10 | 10 | 2013 to 2022 |
| Engagement Manager | 25 | 25 | 25 | 2015 to 2024 |
| Senior Consultant | 35 | 35 | 35 | 2016 to 2025 |
| Consultant | 38 | 38 | 38 | 2019 to 2026 |
| Business Analyst | 20 | 20 | 20 | 2023 to 2026 |

The Consultants include the story's three, one in each practice. The other 112 people aren't consultants: Helena Voss (Managing Partner), Anita Shah (HR Manager), and 110 in HR, finance, marketing, business development, IT, research, the office and legal, and executive assistants.

| personIdExternal | Name | Email | Start date | Job title (reference only) |
| --- | --- | --- | --- | --- |
| 1001 | Helena Voss | `helena.voss@hhmconsulting.example` | 2015-03-02 | Managing Partner |
| 1002 | Daniel Okafor | `daniel.okafor@hhmconsulting.example` | 2019-06-03 | Operations Consultant |
| 1005 | Anita Shah | `anita.shah@hhmconsulting.example` | 2018-10-01 | HR Manager |
| 1070 | Ines Ferreira | `ines.ferreira@hhmconsulting.example` | 2016-05-02 | Billing Specialist |
| 1083 | Yusuf Leclerc | `yusuf.leclerc@hhmconsulting.example` | 2016-09-05 | Partner, Operations |
| 1505 | Alba Nyberg | `alba.nyberg@hhmconsulting.example` | 2026-03-23 | Business Analyst, Operations |

**Links:** an employee's `email` and `personIdExternal` are a consultant's `email` and `employee_id` in PostgreSQL, for the 408 consultants; the other 112 are in SAP SuccessFactors only. A partner's name is also how an Opportunity's `Description` names its lead partner, and `startDate` bounds which opportunities a consultant can have worked on.

## Google Drive: client documents, meeting notes and policies

113 PDFs for the **HHM Consulting** folder, laid out as the story's are: 100 of the full-scale dataset's and the story dataset's 13. Each runs to several pages, and every figure in it comes from the records: a document's fee and team are its Opportunity's, its invoices are the PostgreSQL payments and the ones still to come, and its meeting dates are the calendar's. An engagement's findings are the same in its interim findings, its close-out report and the notes of its meetings.

For now, to keep the Drive small, it holds the documents and meeting notes of 25 clients, chosen so that every kind of document is there (`drive_clients()` in `tools/documents_full_scale.py`), and all 7 policies:

| Clients | How many | Which |
| --- | --- | --- |
| Current clients whose interim findings are written, and Lapwing Theatres | 15 | Bowline Textiles, Burdock Garden Centres, Foxtail Metalworks, Jasper Hardware, Millrace Clothing Co., Quill Removals, Mainsail Inns, Moorhen Solar, Petrel Bakeries, Lapwing Theatres, Capstan Grocers, Pennyroyal Marine, Vetch Builders, Alder Publishing, Lantern Home Stores |
| Past clients with the most recent close-out reports | 5 | Gannet Inns, Feverfew Cinemas, Weathervane Clothing Co., Whimbrel Couriers, Yellowhammer Publishing |
| Prospects whose proposals come soonest | 5 | Wintergreen Events, Comfrey Foods, Tansy Schools Trust, Thrift Facilities, Garganey Print Works |

| Folder | Documents | How many | Pages | What they hold |
| --- | --- | --- | --- | --- |
| `Client Documents/<client>/` | Statement of work | 20 | 4 or 5 | One for each of these clients' engagements in progress or finished since August 1, 2026: the background, objectives, scope and phases, deliverables, meetings and dates, team, fee and invoices, signed on the day it was won |
| | Proposal | 5 | 3 | One for each of these prospects' opportunities at Proposal/Price Quote or Negotiation/Review: the approach, team, fee, risks, and HHM's similar work with the client's name withheld |
| | Interim findings | 19 | 3 | One for each of those engagements whose interim findings review came before November 27: two findings sized, a third under review, and the invoices paid by then |
| | Close-out report | 5 | 5 or 6 | One for each of those engagements finished between August 1 and November 27, 2026, as its final report: the background, the result against the target, the deliverables and meetings, the team, each finding with its evidence and owner, a 180-day roadmap, quarterly benefit checkpoints, the invoices, all paid, and the data used |
| `Meeting Notes/<client>/` | Meeting notes | 44 | 1 or 2 | One for each of these clients' meetings held from November 2 to November 26: attendees, discussed, decided, actions |
| `Policies/` | Policies | 7 | 4 to 6 | Fees and payments, Engagement delivery, Leave, Expenses and travel, Client data and information security, Conflicts of interest, Hybrid working |
| | Policy summaries | 2 | 1 | Fees and payments (summary) and Leave (summary): the story dataset's one-page policies, which agree with the full ones |
| `Client Documents/`, `Meeting Notes/<client>/` | The story dataset's documents | 11 | 1 | Its 4 client documents and 7 meeting notes, for Brightline Couriers, Corbel Furniture, Juniper Bakery, Mosswood Hotels, Pellow Outdoor Gear and Tallow Print Co., so the answers in [../AGENTS.md](../AGENTS.md) that read Drive still find them |

**No contradictions across the documents.** The engine checks what its sources say against each other, and a bare "final presentation", "Phase 3" or "target" that has a different date or figure in each engagement's documents reads as one thing that contradicts itself. So every dated or numbered thing names its engagement or client: meetings by their calendar names, such as `Final presentation: Alder Publishing online sales plan`, and phases, findings, deliverables, invoices, targets and checkpoints with the engagement or client they belong to. The policies set HHM's standard terms, such as the invoice parts, the team by fee and the meeting pattern, which a statement of work can vary, as the story's do: Brightline Couriers pays in four equal parts, and each story engagement is run by one consultant. The full-scale meetings are also booked around the story's appointments for the five people both datasets share.

A file's Drive name has a colon, such as `Statement of work: Lapwing Theatres supply chain review` or a meeting's own name, so the file is saved with ` -` in its place and `names.json` lists its Drive name. `google-drive/load_drive.py --data full-scale/google-drive` uploads them.

The policies set out the rules the other records follow, so a question about a rule can be checked against the data: the Fees and payments policy's invoice parts and card threshold are the PostgreSQL payments', and the Engagement delivery policy's teams and meetings are Salesforce's and the calendar's.

**Links:** a client document or a meeting's notes names its client and engagement in its title and in its folder, so it meets the Account `Name` and the Opportunity `Name`; a meeting's notes are named as its event's `SUMMARY`. The documents also name people, such as the team and the client's contacts, who meet the SAP employees and Salesforce Contacts by name. The policies belong to no client.

## Google Calendar: appointments

Calendar **HHM Appointments**, 264 events, all online, in UTC. 247 are the full-scale dataset's, from Monday, November 2 to Friday, December 18, 2026: 224 with clients and 23 internal, and the Engagement delivery policy sets when each falls and who attends. The other 17 are the story dataset's, from October 19 to December 4, 2026, as `google-calendar/hhm-appointments.ics` holds them, with their own UIDs (`hhm-NN`); 15 are with clients. The full-scale meetings are booked around them, so nobody from HHM is booked into two at once.

**Fields:** `SUMMARY`, `DTSTART`, `DTEND`, `DESCRIPTION` (who leads it, the client's contacts, the purpose and the meeting link), **`ATTENDEE` → SAP employee, Salesforce Contact, by email**, **`ATTACH` → Salesforce Account, by name**

| Event | How many | When | Who |
| --- | --- | --- | --- |
| Kick-off | 27 | A week after the win, the day the first invoice goes out | The whole team and the client's contacts |
| Workshop | 38 | A quarter of the way through | The manager, consultants and analyst, and the client's contacts |
| Steering call 1, 2, ... | 81 | Every two weeks from the kick-off, skipped within three days of another meeting | The manager, the lead consultant and the client's main contact |
| Interim findings review | 37 | At the midpoint | The whole team and the client's contacts |
| Final presentation | 1 | On the last day | The whole team and the client's contacts |
| Intro call | 14 | In November, for an opportunity at Prospecting or Qualification | The manager and the client's main contact |
| Scoping workshop, Proposal presentation, Scope and fee call | 26 | On the date the Opportunity's `NextStep` names, from December 1 to 18 | The lead partner, the manager and the client's main contact |
| Pipeline review | 21 | Every Friday, one for each practice | The practice's partners |
| Partners' meeting | 2 | The first Monday of the month | The Managing Partner, the 24 partners and the Finance Director |

A meeting that falls on a weekend moves to the Monday, so the four final presentations of engagements that end on December 19 or 20 are after the calendar's last day. `google-calendar/load_calendar.py --data full-scale/google-calendar` imports the events.

**Links:** every event has at least one employee among its attendees, and a client event also has the client's contacts and one attachment titled with the client's Account `Name`. 107 client meetings ended before November 27; the 44 of them with the Drive's 25 clients have their notes in Drive. Emails and people's names are unique across staff and contacts, and Account names are unique too, so each link finds one record.

## How they connect

### The relationships

Account, Contact and Opportunity are in Salesforce; `transactions` and `consultants` in PostgreSQL; Employee in SAP SuccessFactors; Event in Google Calendar; and Document in Google Drive. Dashed lines match by name rather than by an id or email.

```mermaid
erDiagram
    Account ||--|{ Contact : "AccountId"
    Account ||--|{ Opportunity : "AccountId"
    Account ||--o{ transactions : "client_id"
    Opportunity |o--o{ transactions : "opportunity_id"
    consultants }|--|{ Account : "client_ids"
    consultants ||--o{ Opportunity : "lead partner in Description"
    Employee ||--o| consultants : "email, employee_id"
    Event }o--|{ Employee : "attendee email"
    Event }o--o{ Contact : "attendee email"
    Event }o..o| Account : "attachment title"
    Document }o..o| Account : "client name in title"
    Document }o..o| Opportunity : "engagement name in title"
    Document |o..o| Event : "meeting notes title"
```

### The keys

| From | Join on | To | How many | Matched by |
| --- | --- | --- | --- | --- |
| Salesforce Contact | `AccountId` = `Account.Id` | Salesforce Account | 1 to 3 Contacts for each Account | Id |
| Salesforce Opportunity | `AccountId` = `Account.Id` | Salesforce Account | 1 to 6 Opportunities for each Account | Id |
| PostgreSQL `transactions` | `client_id` = `Account.Id` | Salesforce Account | Each payment has one client; the 35 prospects have none | Id |
| PostgreSQL `transactions` | `opportunity_id` = `Opportunity.Id` | Salesforce Opportunity | One won engagement, or none for the 41 workshops; 1 to 4 payments for each won engagement | Id |
| PostgreSQL `consultants` | `client_ids` contains `Account.Id` | Salesforce Account | 1 to 20 clients for each consultant; 2 to 22 consultants for each Account | Id, in a list |
| SAP employee | `email` = `email`, and `personIdExternal` = `employee_id` | PostgreSQL `consultants` | 408 of the 520 employees are consultants | Email and id |
| Salesforce Opportunity | `Lead partner: <name>` in `Description` = `name` | PostgreSQL `consultants` | One for every Opportunity; each of the 24 partners leads 17 to 20 | Name |
| Calendar event | attendee email = `Contact.Email`, SAP `email` | Salesforce Contact, SAP employee | 2 to 26 attendees for each of the 264 events | Email |
| Calendar event | attachment title = `Account.Name` | Salesforce Account | One for each of the 224 client events | Name |
| Drive document | client and engagement name in the title and folder = `Account.Name`, `Opportunity.Name`; meeting notes title = event `SUMMARY` | Salesforce Account and Opportunity, calendar event | 93 client documents and notes, for 25 Accounts, and the story's 11, for 6 story clients; the 9 policies have no client | Name |

Ids and emails match exactly. The lead partner, calendar attachment and Drive links match by name, which works here because no two people, and no two Accounts or Opportunities, share one.

### In the graph

The RML mappings in [../rml/](../rml/) read these files as they read the story's, so records that share a key get one address and become one node:

| Address | Given by | One node for |
| --- | --- | --- |
| `account/{Id}` | Salesforce `Account.Id`, `Contact.AccountId` and `Opportunity.AccountId`; PostgreSQL `transactions.client_id` and `consultants.client_ids` | A client |
| `engagement/{Id}` | Salesforce `Opportunity.Id`; PostgreSQL `transactions.opportunity_id` | An engagement |
| `person/{email}` | Salesforce `Contact.Email`; SAP `email`; PostgreSQL `consultants.email`; calendar `attendees.email` | A person: a client contact, or an employee with their consultant row and meetings |
| `company/{title}` | Calendar `attachments.title` | A client: a named organisation from two sources is one node, so it's the Salesforce Account of that name |

Drive has no mapping: its documents are searched as text, and the clients, engagements and people they name meet these nodes by name.

The links the mappings draw between these nodes, such as `paid_by`, `handles`, `works_at`, `with_client` and `attended_by`, are listed in the story's [In the graph](../DATA-STRUCTURES.md#in-the-graph). The lead partner has no mapping of its own: it is text in the Opportunity's description.

## One client across the systems: Lapwing Theatres

Lapwing Theatres, `001A29`, is a current client: Entertainment, 85 employees.

| System | Records | Linked by |
| --- | --- | --- |
| Salesforce Contact | Adaeze Byrne, Operations Director, the main contact; Ravi Fonseca, Finance Director | `AccountId` = `001A29` |
| Salesforce Opportunity | `006A256` expansion plan: Closed Lost on April 1, 2025, 51,000.00, lead partner Kamal Mendes | `AccountId` = `001A29` |
| | `006A370` supply chain review: Closed Won on October 19, 2026, 37,000.00, in progress until January 2027, lead partner Yusuf Leclerc | `AccountId` = `001A29` |
| | `006A439` pricing review: Prospecting, closing March 19, 2027, 14,500.00, next step "Book a discovery call with Adaeze Byrne", lead partner Yara Monroe | `AccountId` = `001A29` |
| PostgreSQL `transactions` | `T-0857`: a 1,500.00 discovery workshop on October 5, 2026, two weeks before the win | `client_id` = `001A29`, no `opportunity_id` |
| | `T-0872`: 11,100.00 on October 26, 2026, the first 30% of the supply chain review | `client_id` = `001A29`, `opportunity_id` = `006A370` |
| PostgreSQL `consultants` | 9, each with `001A29` in `client_ids` | `client_ids` |
| SAP SuccessFactors | The same 9, with their start dates | `email`, `employee_id` |
| Google Calendar | Workshop, November 9; intro call for the pricing review, November 19; Steering call 1, November 23; interim findings review, November 30, 10:30; Steering call 2, December 7 | Attendee emails; attachment titled `Lapwing Theatres` |
| Google Drive | `Client Documents/Lapwing Theatres/`: the supply chain review's statement of work. `Meeting Notes/Lapwing Theatres/`: the notes of the workshop, the intro call and Steering call 1 | `Lapwing Theatres` and the engagement in the titles and folders |

The nine consultants are the teams of the three opportunities:

- **Supply chain review** (Operations, 37,000.00): Yusuf Leclerc (Partner), Vikram Bianchi (Principal), Aiden Obi and Anton Zeller (Consultants, two from 30,000.00) and Alba Nyberg (Business Analyst, from 25,000.00). Alba Nyberg joined on March 23, 2026, before the win.
- **Expansion plan and pricing review** (Strategy, pitches only): the partners Kamal Mendes and Yara Monroe, and the Principals Pablo Nyberg and Alba Schmidt. `client_ids` links people to the client, not the engagement, but the calendar shows which Principal has the pricing review: Alba Schmidt leads its intro call.

The supply chain review's other two parts, 25,900.00 in all, fall due after November 27, so they aren't in `transactions` yet; the statement of work lists them with their dates: 14,800.00 at the midpoint, Sunday, November 29, the day before the interim findings review, since invoices don't move for weekends and meetings do; and 11,100.00 on the last day, Saturday, January 9, 2027, with the final presentation on Monday, January 11. Its kick-off, on October 26, was before the calendar's first day, so it has no event or notes.

The questions in [README.md](README.md) check these links at scale, such as who works with Sundial Leisure Centres and when each of them joined.
