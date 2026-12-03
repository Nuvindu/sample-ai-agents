# HHM Consulting: Salesforce records

All 50 records. `tools/generate.py` writes this file, so regenerate it rather than edit it. The current clients are the first six Accounts; the rest are past clients and prospects with an open opportunity.

## Account (18)

| Name | Industry | Type | NumberOfEmployees | Website |
| --- | --- | --- | --- | --- |
| Brightline Couriers | Transportation | Customer - Direct | 240 | https://brightlinecouriers.example |
| Mosswood Hotels | Hospitality | Customer - Direct | 410 | https://mosswoodhotels.example |
| Juniper Bakery | Food & Beverage | Customer - Direct | 18 | https://juniperbakery.example |
| Corbel Furniture | Manufacturing | Customer - Direct | 160 | https://corbelfurniture.example |
| Pellow Outdoor Gear | Retail | Customer - Direct | 95 | https://pellowoutdoor.example |
| Tallow Print Co. | Media | Customer - Direct | 60 | https://tallowprint.example |
| Harlow Garden Centres | Retail | Customer - Direct | 130 | https://harlowgardens.example |
| Saltmarsh Ferries | Transportation | Customer - Direct | 210 | https://saltmarshferries.example |
| Marigold Events | Hospitality | Customer - Direct | 28 | https://marigoldevents.example |
| Ardent Logistics | Transportation | Prospect | 190 | https://ardentlogistics.example |
| Cobalt Fitness Clubs | Recreation | Prospect | 150 | https://cobaltfitness.example |
| Willowbank Farms | Agriculture | Prospect | 40 | https://willowbankfarms.example |
| Northlight Signs | Manufacturing | Prospect | 45 | https://northlightsigns.example |
| Hearth & Home Furnishings | Retail | Prospect | 220 | https://hearthandhome.example |
| Tidewell Water Sports | Recreation | Prospect | 15 | https://tidewell.example |
| Peregrine Coffee Roasters | Food & Beverage | Prospect | 30 | https://peregrinecoffee.example |
| Rookwood Joinery | Construction | Prospect | 26 | https://rookwoodjoinery.example |
| Clearwash Laundry Services | Other | Prospect | 85 | https://clearwash.example |

## Contact (14)

| Name | Account | Title | Email | Phone |
| --- | --- | --- | --- | --- |
| Arjun Mehta | Brightline Couriers | Operations Director | arjun.mehta@brightlinecouriers.example | 555-0101 |
| Lena Brooks | Mosswood Hotels | Chief Operating Officer | lena.brooks@mosswoodhotels.example | 555-0102 |
| Ivy Chen | Juniper Bakery | Owner | ivy.chen@juniperbakery.example | 555-0103 |
| Felix Brandt | Corbel Furniture | Chief Executive | felix.brandt@corbelfurniture.example | 555-0104 |
| Rosa Delgado | Pellow Outdoor Gear | HR Director | rosa.delgado@pellowoutdoor.example | 555-0105 |
| Marta Quist | Tallow Print Co. | Managing Director | marta.quist@tallowprint.example | 555-0106 |
| Ingrid Holm | Saltmarsh Ferries | Operations Director | ingrid.holm@saltmarshferries.example | 555-0110 |
| Grace Liu | Ardent Logistics | Head of Operations | grace.liu@ardentlogistics.example | 555-0117 |
| Nadia Okoye | Brightline Couriers | Finance Manager | nadia.okoye@brightlinecouriers.example | 555-0126 |
| Tom Reyes | Mosswood Hotels | HR Manager | tom.reyes@mosswoodhotels.example | 555-0127 |
| Priya Kaur | Corbel Furniture | Finance Director | priya.kaur@corbelfurniture.example | 555-0128 |
| Ben Walsh | Pellow Outdoor Gear | Chief Executive | ben.walsh@pellowoutdoor.example | 555-0129 |
| Ollie Grant | Tallow Print Co. | Print Floor Manager | ollie.grant@tallowprint.example | 555-0130 |
| Victor Lee | Ardent Logistics | Chief Executive | victor.lee@ardentlogistics.example | 555-0135 |

## Opportunity (18)

| Name | StageName | Type | LeadSource | Amount | CloseDate | NextStep | Description |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Brightline Couriers: delivery cost review | Closed Won | New Customer | Partner Referral | 30,000.00 | 2026-10-12 | Present the phase 1 report on December 4 | In progress. Phase 1 report due on December 4. |
| Corbel Furniture: growth strategy | Closed Won | Existing Customer - Upgrade | Phone Inquiry | 24,000.00 | 2026-11-06 | Draft the shortlist of new markets | Three-year plan for new markets. |
| Mosswood Hotels: staffing model review | Closed Won | Existing Customer - Upgrade | Phone Inquiry | 18,000.00 | 2026-11-10 | Start with the first of the four hotels | Rotas and staffing levels across four hotels. |
| Tallow Print Co.: print floor efficiency | Closed Won | Existing Customer - Upgrade | Phone Inquiry | 15,000.00 | 2026-11-19 | Visit the print floor | Layout and workflow on the print floor. |
| Juniper Bakery: second shop plan | Proposal/Price Quote | New Customer | Web | 9,000.00 | 2026-12-03 | Present the proposal on December 3 | Proposal presented on December 3. |
| Pellow Outdoor Gear: team structure review | Negotiation/Review | New Customer | Partner Referral | 12,000.00 | 2026-11-30 | Sign the contract on November 30 | Contract signing on November 30. |
| Ardent Logistics: warehouse cost review | Qualification | New Customer | Web | 20,000.00 | 2027-01-29 | Send a proposal after the intro call | New enquiry from Grace Liu. Intro call booked. Consultant: Daniel Okafor. |
| Cobalt Fitness Clubs: club operations review | Prospecting | New Customer | Phone Inquiry | 14,000.00 | 2027-02-26 | Agree the scope with Jordan Blake | A follow-up after the lost growth plan. Consultant: Daniel Okafor. |
| Willowbank Farms: farm shop strategy | Needs Analysis | New Customer | Web | 8,500.00 | 2027-01-15 | Share two case studies with Hugh Barnes | Wants to sell direct to local customers. Consultant: Sara Lindgren. |
| Northlight Signs: production scheduling | Qualification | New Customer | Partner Referral | 9,000.00 | 2027-01-22 | Map the current order flow | Orders are often late. Consultant: Daniel Okafor. |
| Hearth & Home Furnishings: store staffing review, second round | Proposal/Price Quote | New Customer | Phone Inquiry | 11,500.00 | 2026-12-18 | Send the revised proposal | The client is back after the summer hold. Consultant: Mateo Silva. |
| Tidewell Water Sports: seasonal staffing plan | Prospecting | New Customer | Web | 6,000.00 | 2027-03-12 | Call Finn O'Leary about the summer season | Staffing for the summer season. Consultant: Mateo Silva. |
| Peregrine Coffee Roasters: wholesale growth plan | Needs Analysis | New Customer | Partner Referral | 10,000.00 | 2027-01-08 | Agree which cafés to target | Wants to supply more cafés. Consultant: Sara Lindgren. |
| Rookwood Joinery: workshop layout, second round | Proposal/Price Quote | New Customer | Phone Inquiry | 7,500.00 | 2026-12-16 | Confirm the smaller scope | A smaller scope than last year's proposal. Consultant: Daniel Okafor. |
| Clearwash Laundry Services: route and shift review | Qualification | New Customer | Web | 12,000.00 | 2027-02-05 | Get the collection route data | Collection routes and shift patterns. Consultant: Daniel Okafor. |
| Saltmarsh Ferries: crew structure review | Negotiation/Review | Existing Customer - Upgrade | Phone Inquiry | 15,000.00 | 2026-12-21 | Agree the price with Ingrid Holm | Follows the crew rota review. Consultant: Mateo Silva. |
| Harlow Garden Centres: online shop plan | Proposal/Price Quote | Existing Customer - Upgrade | Phone Inquiry | 13,000.00 | 2027-01-11 | Present the proposal to Colin Marsh | Selling plants and tools online. Consultant: Sara Lindgren. |
| Marigold Events: booking process review | Prospecting | Existing Customer - Upgrade | Web | 7,000.00 | 2027-02-19 | Book a discovery call | Enquiries take too long to answer. Consultant: Daniel Okafor. |
