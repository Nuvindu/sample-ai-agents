# HHM Consulting: agents

| Agent | Works for | Reads |
| --- | --- | --- |
| Client Delivery agent | Daniel Okafor, Operations Consultant | Salesforce, Google Drive, Google Calendar |
| HR agent | Anita Shah, HR Manager | SAP SuccessFactors, Salesforce, PostgreSQL |
| Practice Management agent | Helena Voss, Managing Partner | All five |

One agent per function, each reading what its work needs. Client Delivery prepares consultants for client work, so it reads the CRM, client documents and meetings. HR looks after people, so it reads the staff directory, and the CRM and consultants table for workload and performance. Practice Management runs the firm, so it reads all five.

| Integration | Client Delivery | HR | Practice Management |
| --- | --- | --- | --- |
| Salesforce | ✓ | ✓ | ✓ |
| PostgreSQL | | ✓ | ✓ |
| Google Drive | ✓ | | ✓ |
| Google Calendar | ✓ | | ✓ |
| SAP SuccessFactors | | ✓ | ✓ |

The records are as of Friday, November 27, 2026. The engine isn't told today's date, and the records don't follow it anyway, so each question names its dates rather than saying "next Tuesday" or "this month".

## Client Delivery agent

| Question | Integrations | Answer |
| --- | --- | --- |
| What client meetings does Daniel Okafor have on Tuesday, December 1, 2026? | Google Calendar | Three on Tuesday, December 1: 09:30 steering call with Brightline Couriers, 11:00 intro call with Grace Liu of Ardent Logistics (a new enquiry), and 14:00 call with Brightline Couriers' finance team about fuel card data. |
| What should I know before the 09:30 steering call with Brightline Couriers on Tuesday, December 1, 2026? | Salesforce, Google Drive | The phase 1 report is due on December 4. The statement of work sets a target of cutting delivery costs by 10%, and the interim findings show 7% so far (route planning 4%, fuel cards 3%), so 3% is still to find. |

## HR agent

| Question | Integrations | Answer |
| --- | --- | --- |
| Ahead of the monthly performance review, which consultant had the strongest month in November 2026? | SAP SuccessFactors, Salesforce, PostgreSQL | Daniel Okafor (employee 1002): 2 engagements won (Mosswood Hotels and Tallow Print Co.) and 16,500.00 received from Daniel's clients. Sara Lindgren won 1 and received 12,000.00; Mateo Silva won none and received 2,000.00. Brightline Couriers' 7,500.00 was paid in October, so it isn't counted. |
| Daniel Okafor has asked for two weeks' leave from January 18, 2027. Which clients would need cover? | SAP SuccessFactors, PostgreSQL, Salesforce | Daniel's three current clients: Brightline Couriers, Mosswood Hotels and Tallow Print Co. Two of Daniel's open opportunities also close during the leave: Northlight Signs on January 22 and Ardent Logistics on January 29. Mateo Silva has the lightest load, with one current client. |
| Is the workload spread fairly across the consultants, or is anyone overloaded? | SAP SuccessFactors, PostgreSQL, Salesforce | Daniel Okafor carries the most: 3 current clients and 6 open opportunities worth 69,500.00. Sara Lindgren has 2 clients and 4 open opportunities (40,500.00); Mateo Silva has 1 client and 4 open opportunities (44,500.00). Mateo has the most room, so new work from Daniel's pipeline may need sharing. |

## Practice Management agent

| Question | Integrations | Answer |
| --- | --- | --- |
| I need a consultant on a client call on Tuesday, December 1, 2026, at 11:15. Who's free? | Google Calendar, PostgreSQL, SAP SuccessFactors | Mateo Silva, free until 14:00 (`mateo.silva@hhmconsulting.example`). Daniel Okafor is on an intro call until 11:30, and Sara Lindgren is in a client workshop until 12:00. |
| How much did clients pay us in November 2026? | PostgreSQL, Salesforce | 30,500.00 from four payments: Pellow Outdoor Gear 2,000.00 (November 2), Corbel Furniture 12,000.00 (November 9), Mosswood Hotels 9,000.00 (November 12, by card) and Tallow Print Co. 7,500.00 (November 24). |
| What client milestones do we have between November 28 and December 7, 2026? | Salesforce, Google Drive, PostgreSQL | November 30: Pellow Outdoor Gear's contract signing (Mateo Silva). December 3: the Juniper Bakery proposal (Sara Lindgren). December 4: the Brightline Couriers phase 1 report (Daniel Okafor). |
| A new prospect wants an operations intro call on the afternoon of Tuesday, December 1, 2026. Who can take it, and when? | PostgreSQL, Google Calendar | Daniel Okafor, the operations consultant, is free 12:00–14:00 and from 14:30. The only afternoon appointment is the 14:00 call with Brightline Couriers' finance team. |
