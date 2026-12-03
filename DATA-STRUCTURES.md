# HHM Consulting: data structures

| Integration | Data |
| --- | --- |
| Salesforce | Accounts (clients), Contacts, Opportunities (engagements): 50 records |
| PostgreSQL | `transactions` (15 payments), `consultants` (3): 18 records |
| Google Drive | `Client Documents/`, `Meeting Notes/<client>/`, `Policies/` |
| Google Calendar | Appointments |
| SAP SuccessFactors | Employee details |

Questions are asked on Friday, November 27, 2026. The appointments are on Tuesday, December 1, 2026. Salesforce Ids are shortened for reading.

## Salesforce

Salesforce holds 50 records: 18 Accounts, 14 Contacts and 18 Opportunities. The tables below show the six current clients and their engagements, which the agents' answers use. The rest are 3 past clients and 9 prospects, each with an open deal, so the open pipeline is the 14 deals of the current story and the only closed engagements are the four wins below. All are listed in [SALESFORCE-RECORDS.md](SALESFORCE-RECORDS.md).

**Account** `Id`, `Name`, `Industry`, `Type`, `Website`, `NumberOfEmployees` · **Contact** `FirstName`, `LastName`, `Title`, `Email`, `Phone`, `AccountId`

| Account Id | Account (client) | Industry | Employees | Contact | Phone |
| --- | --- | --- | --- | --- | --- |
| 001A01 | Brightline Couriers | Transportation | 240 | Arjun Mehta, Operations Director | 555-0101 |
| 001A02 | Mosswood Hotels | Hospitality | 410 | Lena Brooks, Chief Operating Officer | 555-0102 |
| 001A03 | Juniper Bakery | Food & Beverage | 18 | Ivy Chen, Owner | 555-0103 |
| 001A04 | Corbel Furniture | Manufacturing | 160 | Felix Brandt, Chief Executive | 555-0104 |
| 001A05 | Pellow Outdoor Gear | Retail | 95 | Rosa Delgado, HR Director | 555-0105 |
| 001A06 | Tallow Print Co. | Media | 60 | Marta Quist, Managing Director | 555-0106 |

All six have `Type` `Customer - Direct`, and `Website` `https://` plus their email domain, such as `https://brightlinecouriers.example`.

**Opportunity** (engagement) `Name`, `AccountId`, `StageName`, `Type` (new or returning client), `LeadSource`, `Amount`, `CloseDate`, `NextStep`, `Description`

| Engagement | Stage | Type | Lead source | Amount | Next step |
| --- | --- | --- | --- | --- | --- |
| Brightline Couriers: delivery cost review | Closed Won (Oct 12) | New Customer | Partner Referral | 30,000.00 | Present the phase 1 report on December 4 |
| Corbel Furniture: growth strategy | Closed Won (Nov 6) | Existing Customer - Upgrade | Phone Inquiry | 24,000.00 | Draft the shortlist of new markets |
| Mosswood Hotels: staffing model review | Closed Won (Nov 10) | Existing Customer - Upgrade | Phone Inquiry | 18,000.00 | Start with the first of the four hotels |
| Tallow Print Co.: print floor efficiency | Closed Won (Nov 19) | Existing Customer - Upgrade | Phone Inquiry | 15,000.00 | Visit the print floor |
| Juniper Bakery: second shop plan | Proposal/Price Quote | New Customer | Web | 9,000.00 | Present the proposal on December 3 |
| Pellow Outdoor Gear: team structure review | Negotiation/Review | New Customer | Partner Referral | 12,000.00 | Sign the contract on November 30 |

`Type` is `Existing Customer - Upgrade` when the client had already hired HHM, and `New Customer` otherwise. Across the 18 engagements: 6 came from the web, 8 by phone and 4 by partner referral; 6 were for returning clients.

## PostgreSQL: client payments and consultants

### `transactions`

Client payments: `transaction_id`, `client_id` (Salesforce Account Id), `opportunity_id` (Salesforce Opportunity Id: the engagement the payment is for), `amount`, `date`, `method`.

15 payments from February 2025 to November 2026, from 11 clients: 4 toward the won engagements above, and 11 discovery workshops billed on their own. Only payments whose client and engagement are still in Salesforce are kept, so each payment's client and engagement are Salesforce records. The latest five are below; all 15 are in [POSTGRESQL-RECORDS.md](POSTGRESQL-RECORDS.md).

| transaction_id | client_id | opportunity_id | For (Salesforce) | amount | date | method |
| --- | --- | --- | --- | --- | --- | --- |
| T-498 | 001A01 | 006A01 | Brightline Couriers: delivery cost review | 7,500.00 | 2026-10-27 | bank transfer |
| T-501 | 001A05 | | Pellow Outdoor Gear: discovery workshop, billed separately | 2,000.00 | 2026-11-02 | bank transfer |
| T-502 | 001A04 | 006A02 | Corbel Furniture: growth strategy | 12,000.00 | 2026-11-09 | bank transfer |
| T-503 | 001A02 | 006A03 | Mosswood Hotels: staffing model review | 9,000.00 | 2026-11-12 | card |
| T-504 | 001A06 | 006A04 | Tallow Print Co.: print floor efficiency | 7,500.00 | 2026-11-24 | bank transfer |

Ids are in date order, with gaps where payments for records no longer in Salesforce were dropped. T-498 is from October, so it doesn't count toward November, and no payment after T-504 is due yet. The ids shown are placeholders until the id link swaps in the org's.

### `consultants`

Which clients each consultant looks after: `employee_id` (SAP), `name`, `email` (as in SAP), `practice_area`, `client_ids` (a list of Salesforce Account Ids).

| employee_id | name | email | practice_area | client_ids |
| --- | --- | --- | --- | --- |
| 1002 | Daniel Okafor | daniel.okafor@hhmconsulting.example | Operations | 001A01, 001A02, 001A06 |
| 1003 | Sara Lindgren | sara.lindgren@hhmconsulting.example | Strategy | 001A03, 001A04 |
| 1004 | Mateo Silva | mateo.silva@hhmconsulting.example | People and organisation | 001A05 |

## Google Drive

Each client meeting held so far has its notes in `Meeting Notes/<client>/`, named in Drive exactly as the meeting is on the calendar.

| Folder | Document | What it says |
| --- | --- | --- |
| `Client Documents/` | Brightline Couriers: statement of work | Delivery cost review. Target: cut delivery costs by 10%. Phase 1 report due on December 4, 2026. Fee 30,000.00, paid in four parts. |
| | Brightline Couriers: interim findings | Savings found so far: route planning 4%, fuel cards 3%. |
| | Pellow Outdoor Gear: statement of work | Team structure review for signing on November 30, 2026, with Mateo Silva and Rosa Delgado. Fee 12,000.00 in two parts after signing; a 2,000.00 discovery workshop in November is billed separately. |
| `Meeting Notes/Brightline Couriers/` | Kick-off: Brightline Couriers delivery cost review | October 19. The 10% target, the data needed (routes, fuel cards), the report due on December 4, and the first 7,500.00 invoiced. |
|  | Interim findings review: Brightline Couriers delivery cost review | November 20. 7% found (route planning 4%, fuel cards 3%); maintenance and subcontracted deliveries next; Nadia Okoye to confirm the fuel card data. |
| `Meeting Notes/Corbel Furniture/` | Video workshop: Corbel Furniture growth strategy | November 26. A long list of new markets; next, a shortlist for Felix Brandt and Priya Kaur. |
| `Meeting Notes/Juniper Bakery/` | Discovery call: Juniper Bakery second shop plan | November 16. Why a second shop; a 9,000.00 proposal to be presented on December 3. |
| `Meeting Notes/Mosswood Hotels/` | Kick-off: Mosswood Hotels staffing model review | November 25. Start with the first of the four hotels; Tom Reyes joins for the rota rules. |
| `Meeting Notes/Pellow Outdoor Gear/` | Discovery workshop: Pellow Outdoor Gear | October 28. Unclear reporting lines; a 12,000.00 review proposed, signing on November 30; the 2,000.00 workshop billed on its own. |
| `Meeting Notes/Tallow Print Co./` | Kick-off: Tallow Print Co. print floor efficiency | November 24. Where jobs wait; a visit to the print floor first; the first 7,500.00 sent. |
| | Juniper Bakery: proposal | A plan for a second shop: market check, site shortlist and opening budget. Fee 9,000.00. To be presented on December 3, 2026. |
| `Policies/` | Fees and payments | Invoices are due in 30 days. Clients pay by bank transfer or card. |
| | Leave | The managing partner approves leave. |

## Google Calendar

Calendar **HHM Appointments**, 17 events from October 19 to December 4, two of them internal: `SUMMARY`, `DTSTART`, `DTEND`, `DESCRIPTION` (names the consultant and carries the meeting link), `ATTENDEE` (the consultant's and the client contact's emails), and `ATTACH` (a link to the client's Salesforce record, titled with the company's name)

| When (UTC) | Event | Run by |
| --- | --- | --- |
| Mon, Oct 19, 10:00–11:00 | Kick-off: Brightline Couriers delivery cost review, with Arjun Mehta | Daniel Okafor |
| Wed, Oct 28, 09:00–12:00 | Discovery workshop: Pellow Outdoor Gear, with Rosa Delgado | Mateo Silva |
| Mon, Nov 16, 14:00–14:45 | Discovery call: Juniper Bakery second shop plan, with Ivy Chen | Sara Lindgren |
| Fri, Nov 20, 13:00–14:00 | Interim findings review: Brightline Couriers delivery cost review, with Arjun Mehta and Nadia Okoye | Daniel Okafor |
| Tue, Nov 24, 10:00–11:00 | Kick-off: Tallow Print Co. print floor efficiency, with Marta Quist | Daniel Okafor |
| Wed, Nov 25, 13:00–14:00 | Kick-off: Mosswood Hotels staffing model review, with Lena Brooks | Daniel Okafor |
| Thu, Nov 26, 10:00–12:00 | Video workshop: Corbel Furniture growth strategy, with Felix Brandt | Sara Lindgren |
| Fri, Nov 27, 09:00–09:45 | Weekly pipeline review (internal), with Daniel Okafor, Sara Lindgren and Mateo Silva | Helena Voss |
| Mon, Nov 30, 11:00–11:30 | Contract signing: Pellow Outdoor Gear team structure review, with Rosa Delgado | Mateo Silva |
| Tue, Dec 1, 09:30–10:00 | Video call: Brightline Couriers steering call, with Arjun Mehta | Daniel Okafor |
| Tue, Dec 1, 10:30–12:00 | Video workshop: Juniper Bakery second shop plan, with Ivy Chen | Sara Lindgren |
| Tue, Dec 1, 11:00–11:30 | Online intro call: Grace Liu, Ardent Logistics (new enquiry) | Daniel Okafor |
| Tue, Dec 1, 14:00–14:30 | Call with Brightline Couriers' finance team about fuel card data | Daniel Okafor |
| Tue, Dec 1, 14:00–15:00 | Video call: Pellow Outdoor Gear team structure, with Rosa Delgado | Mateo Silva |
| Wed, Dec 2, 15:00–15:30 | Leave planning: Daniel Okafor (internal), with Daniel Okafor and Helena Voss | Anita Shah |
| Thu, Dec 3, 10:00–11:00 | Proposal presentation: Juniper Bakery second shop plan, with Ivy Chen | Sara Lindgren |
| Fri, Dec 4, 14:00–15:00 | Phase 1 report: Brightline Couriers delivery cost review, with Arjun Mehta | Daniel Okafor |

## SAP SuccessFactors

Every employee attends at least one calendar meeting, by email, and the three consultants are also in the PostgreSQL `consultants` table, by name.

Employee details: `personIdExternal`, `firstName`, `lastName`, `email` (`first.last@hhmconsulting.example`), `startDate`

| personIdExternal | Name | Start date |
| --- | --- | --- |
| 1001 | Helena Voss (Managing Partner) | 2015-03-02 |
| 1002 | Daniel Okafor | 2019-06-03 |
| 1003 | Sara Lindgren | 2020-01-13 |
| 1004 | Mateo Silva | 2021-11-08 |
| 1005 | Anita Shah (HR Manager) | 2018-10-01 |

## How they connect

The RML mappings in [rml/](rml/) build the graph with these links: the Salesforce and PostgreSQL mappings give an Account the same address; Salesforce, SAP, PostgreSQL and the calendar give a person the same address, their email; and a payment points at its Salesforce engagement.

```text
SAP employee ──employee_id──▶ consultants ──client_ids──▶ Salesforce Account ──AccountId──▶ Contact, Opportunity
                                                               ▲
                                          transactions ──client_id
Calendar event ──attendee email──▶ Salesforce Contact, SAP employee, consultants row
transactions ──opportunity_id──▶ Salesforce Opportunity
Calendar event ──attachment title (company name)──▶ Salesforce Account
Drive document ──client name──▶ Salesforce Account
```
