# HHM Consulting: PostgreSQL records

All 18 rows. `tools/generate.py` writes this file, so regenerate it rather than edit it. Client and engagement are the Salesforce Account and Opportunity the ids point at.

## `transactions` (15)

Only the payments whose client and engagement are still in Salesforce. A won engagement is paid in parts after the win, starting with a deposit. A row with no engagement is a discovery workshop billed on its own.

| transaction_id | Client | Engagement | amount | date | method |
| --- | --- | --- | --- | --- | --- |
| T-303 | Harlow Garden Centres | (workshop) | 2,000.00 | 2025-02-24 | bank transfer |
| T-312 | Corbel Furniture | (workshop) | 2,000.00 | 2025-05-26 | bank transfer |
| T-339 | Saltmarsh Ferries | (workshop) | 2,500.00 | 2025-08-28 | bank transfer |
| T-364 | Rookwood Joinery | (workshop) | 1,500.00 | 2025-11-10 | bank transfer |
| T-369 | Mosswood Hotels | (workshop) | 1,800.00 | 2025-11-17 | bank transfer |
| T-402 | Tallow Print Co. | (workshop) | 1,800.00 | 2026-02-09 | bank transfer |
| T-442 | Hearth & Home Furnishings | (workshop) | 2,000.00 | 2026-04-20 | bank transfer |
| T-445 | Marigold Events | (workshop) | 1,500.00 | 2026-05-04 | card |
| T-456 | Saltmarsh Ferries | (workshop) | 2,500.00 | 2026-06-08 | bank transfer |
| T-493 | Cobalt Fitness Clubs | (workshop) | 2,500.00 | 2026-10-05 | bank transfer |
| T-498 | Brightline Couriers | Brightline Couriers: delivery cost review | 7,500.00 | 2026-10-27 | bank transfer |
| T-501 | Pellow Outdoor Gear | (workshop) | 2,000.00 | 2026-11-02 | bank transfer |
| T-502 | Corbel Furniture | Corbel Furniture: growth strategy | 12,000.00 | 2026-11-09 | bank transfer |
| T-503 | Mosswood Hotels | Mosswood Hotels: staffing model review | 9,000.00 | 2026-11-12 | card |
| T-504 | Tallow Print Co. | Tallow Print Co.: print floor efficiency | 7,500.00 | 2026-11-24 | bank transfer |

## `consultants` (3)

| employee_id | name | email | practice_area | Clients |
| --- | --- | --- | --- | --- |
| 1002 | Daniel Okafor | daniel.okafor@hhmconsulting.example | Operations | Brightline Couriers, Mosswood Hotels, Tallow Print Co. |
| 1003 | Sara Lindgren | sara.lindgren@hhmconsulting.example | Strategy | Juniper Bakery, Corbel Furniture |
| 1004 | Mateo Silva | mateo.silva@hhmconsulting.example | People and organisation | Pellow Outdoor Gear |
