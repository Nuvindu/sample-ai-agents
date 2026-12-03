"""Every record of the HHM Consulting dataset, written out by hand.

Questions are asked on Friday, November 27, 2026, and the appointments are on Tuesday, December 1.
Client ids such as 001A01 stand in for Salesforce Account Ids until postgresql/link_salesforce_ids.py
swaps in the real ones.
"""

import re
from datetime import date, datetime, timedelta, timezone

FIRM = "HHM Consulting"
DOMAIN = "hhmconsulting.example"
ASKED = date(2026, 11, 27)
TUESDAY = date(2026, 12, 1)


def at(hour, minute=0, day=TUESDAY):
    return datetime(day.year, day.month, day.day, hour, minute, tzinfo=timezone.utc)


CUSTOMER, PROSPECT = "Customer - Direct", "Prospect"

# Salesforce Account and its main Contact:
# (client code, account, industry, type, first, last, title, email domain)
# 001A01 to 001A06 are the current clients the agents' answers are about. 001A07 to 001A16 are past
# clients, and 001A17 to 001A25 are prospects; the consultants table lists current clients only.
CLIENTS = [
    ("001A01", "Brightline Couriers", "Transportation", CUSTOMER, "Arjun", "Mehta", "Operations Director", "brightlinecouriers.example"),
    ("001A02", "Mosswood Hotels", "Hospitality", CUSTOMER, "Lena", "Brooks", "Chief Operating Officer", "mosswoodhotels.example"),
    ("001A03", "Juniper Bakery", "Food & Beverage", CUSTOMER, "Ivy", "Chen", "Owner", "juniperbakery.example"),
    ("001A04", "Corbel Furniture", "Manufacturing", CUSTOMER, "Felix", "Brandt", "Chief Executive", "corbelfurniture.example"),
    ("001A05", "Pellow Outdoor Gear", "Retail", CUSTOMER, "Rosa", "Delgado", "HR Director", "pellowoutdoor.example"),
    ("001A06", "Tallow Print Co.", "Media", CUSTOMER, "Marta", "Quist", "Managing Director", "tallowprint.example"),
    ("001A07", "Harlow Garden Centres", "Retail", CUSTOMER, "Colin", "Marsh", "Managing Director", "harlowgardens.example"),
    ("001A08", "Quayside Brewing Co.", "Food & Beverage", CUSTOMER, "Amara", "Diallo", "Owner", "quaysidebrewing.example"),
    ("001A09", "Finch & Rowe Builders", "Construction", CUSTOMER, "Gareth", "Finch", "Director", "finchrowe.example"),
    ("001A10", "Saltmarsh Ferries", "Transportation", CUSTOMER, "Ingrid", "Holm", "Operations Director", "saltmarshferries.example"),
    ("001A11", "Oakhurst Schools Trust", "Education", CUSTOMER, "Paul", "Ndlovu", "Chief Operating Officer", "oakhurstschools.example"),
    ("001A12", "Bramble Kitchenware", "Manufacturing", CUSTOMER, "Sofia", "Russo", "Chief Executive", "bramblekitchenware.example"),
    ("001A13", "Lumen Print Studio", "Media", CUSTOMER, "Kai", "Morgan", "Founder", "lumenprint.example"),
    ("001A14", "Spoke & Pedal Cycles", "Retail", CUSTOMER, "Leo", "Hartmann", "Owner", "spokeandpedal.example"),
    ("001A15", "Greywater Logistics", "Transportation", CUSTOMER, "Dev", "Patel", "Operations Director", "greywaterlogistics.example"),
    ("001A16", "Marigold Events", "Hospitality", CUSTOMER, "Isla", "Fraser", "Founder", "marigoldevents.example"),
    ("001A17", "Ardent Logistics", "Transportation", PROSPECT, "Grace", "Liu", "Head of Operations", "ardentlogistics.example"),
    ("001A18", "Cobalt Fitness Clubs", "Recreation", PROSPECT, "Jordan", "Blake", "Chief Executive", "cobaltfitness.example"),
    ("001A19", "Willowbank Farms", "Agriculture", PROSPECT, "Hugh", "Barnes", "Farm Manager", "willowbankfarms.example"),
    ("001A20", "Northlight Signs", "Manufacturing", PROSPECT, "Elena", "Petrova", "Owner", "northlightsigns.example"),
    ("001A21", "Hearth & Home Furnishings", "Retail", PROSPECT, "Rachel", "Kim", "Retail Director", "hearthandhome.example"),
    ("001A22", "Tidewell Water Sports", "Recreation", PROSPECT, "Finn", "O'Leary", "Owner", "tidewell.example"),
    ("001A23", "Peregrine Coffee Roasters", "Food & Beverage", PROSPECT, "Maya", "Torres", "Co-founder", "peregrinecoffee.example"),
    ("001A24", "Rookwood Joinery", "Construction", PROSPECT, "Alan", "Whitby", "Director", "rookwoodjoinery.example"),
    ("001A25", "Clearwash Laundry Services", "Other", PROSPECT, "Neha", "Rao", "General Manager", "clearwash.example"),
]
CLIENT = {c[0]: c[1] for c in CLIENTS}
DOMAINS = {c[0]: c[7] for c in CLIENTS}

# More Salesforce Contacts at larger clients: (client code, first, last, title)
MORE_CONTACTS = [
    ("001A01", "Nadia", "Okoye", "Finance Manager"),
    ("001A02", "Tom", "Reyes", "HR Manager"),
    ("001A04", "Priya", "Kaur", "Finance Director"),
    ("001A05", "Ben", "Walsh", "Chief Executive"),
    ("001A06", "Ollie", "Grant", "Print Floor Manager"),
    ("001A07", "Ruth", "Ames", "Finance Director"),
    ("001A08", "Sam", "Carver", "Head Brewer"),
    ("001A10", "Joan", "Pike", "HR Manager"),
    ("001A15", "Hana", "Ito", "Finance Manager"),
    ("001A17", "Victor", "Lee", "Chief Executive"),
]

# Salesforce Opportunity, one engagement each: (client code, name, stage, amount, close date, description)
ENGAGEMENTS = [
    ("001A01", "Brightline Couriers: delivery cost review", "Closed Won", 30000, date(2026, 10, 12),
     "In progress. Phase 1 report due on December 4."),
    ("001A04", "Corbel Furniture: growth strategy", "Closed Won", 24000, date(2026, 11, 6),
     "Three-year plan for new markets."),
    ("001A02", "Mosswood Hotels: staffing model review", "Closed Won", 18000, date(2026, 11, 10),
     "Rotas and staffing levels across four hotels."),
    ("001A06", "Tallow Print Co.: print floor efficiency", "Closed Won", 15000, date(2026, 11, 19),
     "Layout and workflow on the print floor."),
    ("001A03", "Juniper Bakery: second shop plan", "Proposal/Price Quote", 9000, date(2026, 12, 3),
     "Proposal presented on December 3."),
    ("001A05", "Pellow Outdoor Gear: team structure review", "Negotiation/Review", 12000, date(2026, 11, 30),
     "Contract signing on November 30."),
] + [
    # Earlier and lost engagements, and the open pipeline. None was won in November 2026, and no open one
    # closes before December 8, so the agents' answers about this month and the next 10 days stay the same.
    (code, name, stage, amount, close, f"{desc} Consultant: {who}.")
    for code, name, stage, amount, close, who, desc in [
        ("001A07", "Harlow Garden Centres: stock and ordering review", "Closed Won", 16000, date(2025, 3, 14), "Daniel Okafor", "Completed in June 2025. Stock holding cut by 12%."),
        ("001A07", "Harlow Garden Centres: opening hours review", "Closed Won", 8000, date(2026, 2, 9), "Daniel Okafor", "Completed in April 2026."),
        ("001A08", "Quayside Brewing Co.: growth plan", "Closed Won", 14000, date(2025, 5, 20), "Sara Lindgren", "Completed in August 2025."),
        ("001A09", "Finch & Rowe Builders: site team structure", "Closed Won", 11000, date(2025, 7, 1), "Mateo Silva", "Completed in September 2025."),
        ("001A10", "Saltmarsh Ferries: crew rota review", "Closed Won", 19000, date(2025, 9, 15), "Daniel Okafor", "Completed in December 2025."),
        ("001A10", "Saltmarsh Ferries: new routes strategy", "Closed Won", 22000, date(2026, 6, 22), "Sara Lindgren", "Completed in September 2026."),
        ("001A11", "Oakhurst Schools Trust: central office structure", "Closed Won", 13500, date(2025, 10, 6), "Mateo Silva", "Completed in January 2026."),
        ("001A12", "Bramble Kitchenware: factory flow review", "Closed Won", 17500, date(2025, 11, 17), "Daniel Okafor", "Completed in February 2026."),
        ("001A12", "Bramble Kitchenware: export markets plan", "Closed Won", 21000, date(2026, 8, 3), "Sara Lindgren", "Completed in October 2026."),
        ("001A13", "Lumen Print Studio: pricing review", "Closed Won", 6500, date(2026, 1, 19), "Sara Lindgren", "Completed in March 2026."),
        ("001A14", "Spoke & Pedal Cycles: second store plan", "Closed Won", 7500, date(2026, 3, 2), "Sara Lindgren", "Completed in May 2026."),
        ("001A15", "Greywater Logistics: warehouse layout", "Closed Won", 18500, date(2026, 4, 13), "Daniel Okafor", "Completed in July 2026."),
        ("001A15", "Greywater Logistics: management team review", "Closed Won", 12500, date(2026, 9, 7), "Mateo Silva", "Completed in November 2026."),
        ("001A16", "Marigold Events: event staffing model", "Closed Won", 9500, date(2026, 5, 18), "Mateo Silva", "Completed in August 2026."),
        ("001A02", "Mosswood Hotels: guest check-in process", "Closed Won", 10000, date(2025, 12, 1), "Daniel Okafor", "Completed in March 2026."),
        ("001A04", "Corbel Furniture: cost review", "Closed Won", 15500, date(2025, 6, 9), "Daniel Okafor", "Completed in September 2025."),
        ("001A06", "Tallow Print Co.: team structure", "Closed Won", 9000, date(2026, 2, 23), "Mateo Silva", "Completed in May 2026."),
        ("001A08", "Quayside Brewing Co.: bottling line review", "Closed Lost", 12000, date(2026, 7, 10), "Daniel Okafor", "Lost on price."),
        ("001A13", "Lumen Print Studio: team structure", "Closed Lost", 8000, date(2026, 9, 28), "Mateo Silva", "The client chose to do it in-house."),
        ("001A18", "Cobalt Fitness Clubs: membership growth plan", "Closed Lost", 16000, date(2026, 10, 19), "Sara Lindgren", "Lost to another firm."),
        ("001A21", "Hearth & Home Furnishings: store staffing review", "Closed Lost", 11500, date(2026, 5, 4), "Mateo Silva", "Put on hold by the client."),
        ("001A24", "Rookwood Joinery: workshop layout", "Closed Lost", 7000, date(2025, 11, 24), "Daniel Okafor", "Lost on timing."),
        ("001A17", "Ardent Logistics: warehouse cost review", "Qualification", 20000, date(2027, 1, 29), "Daniel Okafor", "New enquiry from Grace Liu. Intro call booked."),
        ("001A18", "Cobalt Fitness Clubs: club operations review", "Prospecting", 14000, date(2027, 2, 26), "Daniel Okafor", "A follow-up after the lost growth plan."),
        ("001A19", "Willowbank Farms: farm shop strategy", "Needs Analysis", 8500, date(2027, 1, 15), "Sara Lindgren", "Wants to sell direct to local customers."),
        ("001A20", "Northlight Signs: production scheduling", "Qualification", 9000, date(2027, 1, 22), "Daniel Okafor", "Orders are often late."),
        ("001A21", "Hearth & Home Furnishings: store staffing review, second round", "Proposal/Price Quote", 11500, date(2026, 12, 18), "Mateo Silva", "The client is back after the summer hold."),
        ("001A22", "Tidewell Water Sports: seasonal staffing plan", "Prospecting", 6000, date(2027, 3, 12), "Mateo Silva", "Staffing for the summer season."),
        ("001A23", "Peregrine Coffee Roasters: wholesale growth plan", "Needs Analysis", 10000, date(2027, 1, 8), "Sara Lindgren", "Wants to supply more cafés."),
        ("001A24", "Rookwood Joinery: workshop layout, second round", "Proposal/Price Quote", 7500, date(2026, 12, 16), "Daniel Okafor", "A smaller scope than last year's proposal."),
        ("001A25", "Clearwash Laundry Services: route and shift review", "Qualification", 12000, date(2027, 2, 5), "Daniel Okafor", "Collection routes and shift patterns."),
        ("001A10", "Saltmarsh Ferries: crew structure review", "Negotiation/Review", 15000, date(2026, 12, 21), "Mateo Silva", "Follows the crew rota review."),
        ("001A07", "Harlow Garden Centres: online shop plan", "Proposal/Price Quote", 13000, date(2027, 1, 11), "Sara Lindgren", "Selling plants and tools online."),
        ("001A16", "Marigold Events: booking process review", "Prospecting", 7000, date(2027, 2, 19), "Daniel Okafor", "Enquiries take too long to answer."),
    ]
]

# PostgreSQL transactions, client payments: (transaction id, client code, amount, date, method)
TRANSACTIONS = [
    ("T-498", "001A01", 7500, date(2026, 10, 27), "bank transfer"),
    ("T-501", "001A05", 2000, date(2026, 11, 2), "bank transfer"),
    ("T-502", "001A04", 12000, date(2026, 11, 9), "bank transfer"),
    ("T-503", "001A02", 9000, date(2026, 11, 12), "card"),
    ("T-504", "001A06", 7500, date(2026, 11, 24), "bank transfer"),
]

# PostgreSQL consultants: (employee id, name, practice area, client codes)
CONSULTANTS = [
    ("1002", "Daniel Okafor", "Operations", ["001A01", "001A02", "001A06"]),
    ("1003", "Sara Lindgren", "Strategy", ["001A03", "001A04"]),
    ("1004", "Mateo Silva", "People and organisation", ["001A05"]),
]

# SAP SuccessFactors: (personIdExternal, first, last, job title for reference, start date)
PEOPLE = [
    ("1001", "Helena", "Voss", "Managing Partner", date(2015, 3, 2)),
    ("1002", "Daniel", "Okafor", "Operations Consultant", date(2019, 6, 3)),
    ("1003", "Sara", "Lindgren", "Strategy Consultant", date(2020, 1, 13)),
    ("1004", "Mateo", "Silva", "People and Organisation Consultant", date(2021, 11, 8)),
    ("1005", "Anita", "Shah", "HR Manager", date(2018, 10, 1)),
]


def email(first, last, domain=DOMAIN):
    return f"{first.lower()}.{''.join(ch for ch in last.lower() if ch.isalpha())}@{domain}"


def _meet(slug):
    return f"https://meet.example/hhm-{slug}"


# Google Calendar, calendar "HHM Appointments": (uid, summary, start, end, description)
APPOINTMENTS = [
    ("hhm-appt-01", "Video call: Brightline Couriers steering call", at(9, 30), at(10),
     f"Consultant: Daniel Okafor. With Arjun Mehta, Operations Director, Brightline Couriers. "
     f"Progress on the delivery cost review before the phase 1 report. Join: {_meet('brightline-steering')}"),
    ("hhm-appt-02", "Video workshop: Juniper Bakery second shop plan", at(10, 30), at(12),
     f"Consultant: Sara Lindgren. With Ivy Chen, Owner, Juniper Bakery. "
     f"Walk through the proposal before it is presented on December 3. Join: {_meet('juniper-workshop')}"),
    ("hhm-appt-03", "Online intro call: Grace Liu, Ardent Logistics", at(11), at(11, 30),
     f"Consultant: Daniel Okafor. New enquiry: Ardent Logistics wants help with warehouse costs. "
     f"Join: {_meet('ardent-intro')}"),
    ("hhm-appt-04", "Call with Brightline Couriers' finance team about fuel card data", at(14), at(14, 30),
     f"Consultant: Daniel Okafor. Confirm the fuel card data behind the 3% saving. Join: {_meet('brightline-finance')}"),
    ("hhm-appt-05", "Video call: Pellow Outdoor Gear team structure", at(14), at(15),
     f"Consultant: Mateo Silva. With Rosa Delgado, HR Director, Pellow Outdoor Gear. "
     f"First call after the contract signing on November 30. Join: {_meet('pellow-structure')}"),
    # The days around next Tuesday: this week's kick-offs and workshop, and the coming milestones.
    ("hhm-appt-06", "Kick-off: Tallow Print Co. print floor efficiency", at(10, day=date(2026, 11, 24)),
     at(11, day=date(2026, 11, 24)),
     f"Consultant: Daniel Okafor. With Marta Quist, Managing Director, Tallow Print Co. "
     f"Agree the plan and the site visits. Join: {_meet('tallow-kickoff')}"),
    ("hhm-appt-07", "Kick-off: Mosswood Hotels staffing model review", at(13, day=date(2026, 11, 25)),
     at(14, day=date(2026, 11, 25)),
     f"Consultant: Daniel Okafor. With Lena Brooks, Chief Operating Officer, Mosswood Hotels. "
     f"Agree which of the four hotels to start with. Join: {_meet('mosswood-kickoff')}"),
    ("hhm-appt-08", "Video workshop: Corbel Furniture growth strategy", at(10, day=date(2026, 11, 26)),
     at(12, day=date(2026, 11, 26)),
     f"Consultant: Sara Lindgren. With Felix Brandt, Chief Executive, Corbel Furniture. "
     f"Shortlist the new markets for the three-year plan. Join: {_meet('corbel-workshop')}"),
    ("hhm-appt-09", "Contract signing: Pellow Outdoor Gear team structure review", at(11, day=date(2026, 11, 30)),
     at(11, 30, day=date(2026, 11, 30)),
     f"Consultant: Mateo Silva. With Rosa Delgado, HR Director, Pellow Outdoor Gear. Join: {_meet('pellow-signing')}"),
    ("hhm-appt-10", "Proposal presentation: Juniper Bakery second shop plan", at(10, day=date(2026, 12, 3)),
     at(11, day=date(2026, 12, 3)),
     f"Consultant: Sara Lindgren. With Ivy Chen, Owner, Juniper Bakery. Join: {_meet('juniper-proposal')}"),
    ("hhm-appt-11", "Phase 1 report: Brightline Couriers delivery cost review", at(14, day=date(2026, 12, 4)),
     at(15, day=date(2026, 12, 4)),
     f"Consultant: Daniel Okafor. With Arjun Mehta, Operations Director, Brightline Couriers. "
     f"Present the savings found in phase 1. Join: {_meet('brightline-report')}"),
    # Internal meetings, with no client: the managing partner's weekly review, and HR planning cover for
    # Daniel Okafor's leave. Neither is on next Tuesday.
    ("hhm-appt-12", "Weekly pipeline review", at(9, day=date(2026, 11, 27)), at(9, 45, day=date(2026, 11, 27)),
     f"Internal. Chair: Helena Voss, Managing Partner. With Daniel Okafor, Sara Lindgren and Mateo Silva. "
     f"Open deals and next week's client dates. Join: {_meet('pipeline-review')}"),
    ("hhm-appt-13", "Leave planning: Daniel Okafor", at(15, day=date(2026, 12, 2)), at(15, 30, day=date(2026, 12, 2)),
     f"Internal. Anita Shah, HR Manager, with Daniel Okafor and Helena Voss. Plan cover for Daniel's leave "
     f"from January 18 to 29. Join: {_meet('leave-planning')}"),
]


def _staff(name):
    first, last = name.split(" ", 1)
    return name, email(first, last)


def _contact(code, name):
    first, last = name.split(" ", 1)
    return name, email(first, last, DOMAINS[code])


# Who attends each appointment, by uid: the consultant and the client's contact, with their emails.
# The emails are what link an event to the SAP employee and the Salesforce Contact in the graph.
ATTENDEES = {
    "hhm-appt-01": [_staff("Daniel Okafor"), _contact("001A01", "Arjun Mehta")],
    "hhm-appt-02": [_staff("Sara Lindgren"), _contact("001A03", "Ivy Chen")],
    "hhm-appt-03": [_staff("Daniel Okafor"), _contact("001A17", "Grace Liu")],
    "hhm-appt-04": [_staff("Daniel Okafor"), _contact("001A01", "Nadia Okoye")],
    "hhm-appt-05": [_staff("Mateo Silva"), _contact("001A05", "Rosa Delgado")],
    "hhm-appt-06": [_staff("Daniel Okafor"), _contact("001A06", "Marta Quist")],
    "hhm-appt-07": [_staff("Daniel Okafor"), _contact("001A02", "Lena Brooks")],
    "hhm-appt-08": [_staff("Sara Lindgren"), _contact("001A04", "Felix Brandt")],
    "hhm-appt-09": [_staff("Mateo Silva"), _contact("001A05", "Rosa Delgado")],
    "hhm-appt-10": [_staff("Sara Lindgren"), _contact("001A03", "Ivy Chen")],
    "hhm-appt-11": [_staff("Daniel Okafor"), _contact("001A01", "Arjun Mehta")],
    "hhm-appt-12": [_staff("Helena Voss"), _staff("Daniel Okafor"), _staff("Sara Lindgren"), _staff("Mateo Silva")],
    "hhm-appt-13": [_staff("Anita Shah"), _staff("Daniel Okafor"), _staff("Helena Voss")],
}


# The client each client appointment is with, by uid; internal meetings have none. Each event carries a link to the client, titled with the
# company's name, so the calendar mapping links every meeting with that client to one company node.
APPOINTMENT_CLIENTS = {
    "hhm-appt-01": "001A01", "hhm-appt-02": "001A03", "hhm-appt-03": "001A17", "hhm-appt-04": "001A01",
    "hhm-appt-05": "001A05", "hhm-appt-06": "001A06", "hhm-appt-07": "001A02", "hhm-appt-08": "001A04",
    "hhm-appt-09": "001A05", "hhm-appt-10": "001A03", "hhm-appt-11": "001A01",
}


# ---- Columns added on 2026-11-27 ----------------------------------------------------------------------

# Salesforce Account.NumberOfEmployees, by client code. Account.Website is https://<email domain>.
EMPLOYEES = {
    "001A01": 240, "001A02": 410, "001A03": 18, "001A04": 160, "001A05": 95, "001A06": 60, "001A07": 130,
    "001A08": 35, "001A09": 75, "001A10": 210, "001A11": 320, "001A12": 140, "001A13": 12, "001A14": 22,
    "001A15": 280, "001A16": 28, "001A17": 190, "001A18": 150, "001A19": 40, "001A20": 45, "001A21": 220,
    "001A22": 15, "001A23": 30, "001A24": 26, "001A25": 85,
}

# Salesforce Opportunity.LeadSource and NextStep, by engagement name. Only work still running or open has
# a next step; the only dated ones are the three milestones the agents already know, so the answer about
# the next 10 days stays the same. Opportunity.Type is worked out: "Existing Customer - Upgrade" when the
# client had already hired HHM, "New Customer" otherwise.
ENGAGEMENT_DETAILS = {
    "Brightline Couriers: delivery cost review": ("Partner Referral", "Present the phase 1 report on December 4"),
    "Corbel Furniture: growth strategy": ("Phone Inquiry", "Draft the shortlist of new markets"),
    "Mosswood Hotels: staffing model review": ("Phone Inquiry", "Start with the first of the four hotels"),
    "Tallow Print Co.: print floor efficiency": ("Phone Inquiry", "Visit the print floor"),
    "Juniper Bakery: second shop plan": ("Web", "Present the proposal on December 3"),
    "Pellow Outdoor Gear: team structure review": ("Partner Referral", "Sign the contract on November 30"),
    "Harlow Garden Centres: stock and ordering review": ("Web", None),
    "Harlow Garden Centres: opening hours review": ("Phone Inquiry", None),
    "Quayside Brewing Co.: growth plan": ("Partner Referral", None),
    "Finch & Rowe Builders: site team structure": ("Web", None),
    "Saltmarsh Ferries: crew rota review": ("Partner Referral", None),
    "Saltmarsh Ferries: new routes strategy": ("Phone Inquiry", None),
    "Oakhurst Schools Trust: central office structure": ("Web", None),
    "Bramble Kitchenware: factory flow review": ("Partner Referral", None),
    "Bramble Kitchenware: export markets plan": ("Phone Inquiry", None),
    "Lumen Print Studio: pricing review": ("Web", None),
    "Spoke & Pedal Cycles: second store plan": ("Web", None),
    "Greywater Logistics: warehouse layout": ("Partner Referral", None),
    "Greywater Logistics: management team review": ("Phone Inquiry", None),
    "Marigold Events: event staffing model": ("Web", None),
    "Mosswood Hotels: guest check-in process": ("Web", None),
    "Corbel Furniture: cost review": ("Partner Referral", None),
    "Tallow Print Co.: team structure": ("Web", None),
    "Quayside Brewing Co.: bottling line review": ("Phone Inquiry", None),
    "Lumen Print Studio: team structure": ("Phone Inquiry", None),
    "Cobalt Fitness Clubs: membership growth plan": ("Web", None),
    "Hearth & Home Furnishings: store staffing review": ("Partner Referral", None),
    "Rookwood Joinery: workshop layout": ("Web", None),
    "Ardent Logistics: warehouse cost review": ("Web", "Send a proposal after the intro call"),
    "Cobalt Fitness Clubs: club operations review": ("Phone Inquiry", "Agree the scope with Jordan Blake"),
    "Willowbank Farms: farm shop strategy": ("Web", "Share two case studies with Hugh Barnes"),
    "Northlight Signs: production scheduling": ("Partner Referral", "Map the current order flow"),
    "Hearth & Home Furnishings: store staffing review, second round": ("Phone Inquiry", "Send the revised proposal"),
    "Tidewell Water Sports: seasonal staffing plan": ("Web", "Call Finn O'Leary about the summer season"),
    "Peregrine Coffee Roasters: wholesale growth plan": ("Partner Referral", "Agree which cafés to target"),
    "Rookwood Joinery: workshop layout, second round": ("Phone Inquiry", "Confirm the smaller scope"),
    "Clearwash Laundry Services: route and shift review": ("Web", "Get the collection route data"),
    "Saltmarsh Ferries: crew structure review": ("Phone Inquiry", "Agree the price with Ingrid Holm"),
    "Harlow Garden Centres: online shop plan": ("Phone Inquiry", "Present the proposal to Colin Marsh"),
    "Marigold Events: booking process review": ("Web", "Book a discovery call"),
}


def opportunity_type(code, close):
    """Existing Customer - Upgrade when the client had won work with HHM before this close date."""
    earlier = any(c == code and s == "Closed Won" and when < close for c, _, s, _, when, _ in ALL_ENGAGEMENTS)
    return "Existing Customer - Upgrade" if earlier else "New Customer"


# PostgreSQL transactions.opportunity_id: the engagement each payment is for. Pellow Outdoor Gear's payment
# is for a discovery workshop billed outside any engagement, so it has none.
PAYMENT_ENGAGEMENTS = {
    "T-498": "Brightline Couriers: delivery cost review",
    "T-502": "Corbel Furniture: growth strategy",
    "T-503": "Mosswood Hotels: staffing model review",
    "T-504": "Tallow Print Co.: print floor efficiency",
}


def opportunity_code(name):
    """The placeholder for an Opportunity's Salesforce Id, 006A01 onwards, until the id link swaps it."""
    return "006A%02d" % ([e[1] for e in ALL_ENGAGEMENTS].index(name) + 1)


# ---- Payment history ---------------------------------------------------------------------------------

# Discovery workshops, billed outside any engagement before a proposal, like Pellow Outdoor Gear's:
# (client code, date paid, amount). Small businesses pay by card.
WORKSHOPS = [
    ("001A07", date(2025, 2, 24), 2000), ("001A08", date(2025, 5, 5), 1500), ("001A04", date(2025, 5, 26), 2000),
    ("001A09", date(2025, 6, 16), 1800), ("001A10", date(2025, 8, 28), 2500), ("001A11", date(2025, 9, 22), 2000),
    ("001A12", date(2025, 11, 3), 2200), ("001A24", date(2025, 11, 10), 1500), ("001A02", date(2025, 11, 17), 1800),
    ("001A13", date(2026, 1, 8), 1500), ("001A06", date(2026, 2, 9), 1800), ("001A14", date(2026, 2, 16), 1500),
    ("001A15", date(2026, 3, 30), 2500), ("001A21", date(2026, 4, 20), 2000), ("001A16", date(2026, 5, 4), 1500),
    ("001A10", date(2026, 6, 8), 2500), ("001A12", date(2026, 7, 20), 2200),
    ("001A15", date(2026, 8, 24), 2000), ("001A18", date(2026, 10, 5), 2500),
]
CARD_CLIENTS = {"001A08", "001A13", "001A14", "001A16"}
PAID_UP_TO = date(2026, 10, 20)   # later instalments are not paid yet, so November 2026 holds only the story's
_MONTH_NAMES = ["January", "February", "March", "April", "May", "June", "July", "August", "September",
                "October", "November", "December"]


def _payment_history(extra=()):
    """Every earlier won engagement's payments: a 20% deposit a week after the win, monthly instalments on the
    15th while it runs, and the final 20% on the 10th of the month after it was completed; and the
    workshops. Numbered in date order up to T-497, so they come before the story's T-498."""
    rows = [(d, code, None, amount, "card" if code in CARD_CLIENTS else "bank transfer")
            for code, d, amount in WORKSHOPS] + list(extra)
    story = {e[1] for e in ENGAGEMENTS[:6]}
    for code, name, stage, amount, close, desc in ENGAGEMENTS:
        if stage != "Closed Won" or name in story:
            continue
        done = re.search(r"Completed in (\w+) (\d{4})", desc)
        end = (int(done.group(2)), _MONTH_NAMES.index(done.group(1)) + 1)
        months, (y, m) = [], (close.year, close.month)
        while (y, m) != end:
            y, m = (y + 1, 1) if m == 12 else (y, m + 1)
            months.append((y, m))
        deposit = final = round(amount * 0.2, 2)
        each = round((amount - deposit - final) / len(months), 2)
        parts = [(close + timedelta(days=7), deposit)] + [(date(y, m, 15), each) for y, m in months]
        parts[-1] = (parts[-1][0], round(amount - deposit - final - each * (len(months) - 1), 2))
        parts.append((date(end[0] + (end[1] == 12), end[1] % 12 + 1, 10), final))
        method = "card" if code in CARD_CLIENTS else "bank transfer"
        rows += [(d, code, name, a, method) for d, a in parts if d <= PAID_UP_TO]
        if parts[-1][0] > PAID_UP_TO:
            PART_PAID.add(name)
    rows.sort(key=lambda r: (r[0], r[1]))
    first = 498 - len(rows)
    return [(f"T-{first + i:03d}", code, name, amount, d, method) for i, (d, code, name, amount, method) in enumerate(rows)]


PART_PAID = set()   # engagements with an instalment still to come


PAYMENT_HISTORY = _payment_history()
STORY_PAYMENTS = TRANSACTIONS
TRANSACTIONS = [(t, c, a, d, m) for t, c, _, a, d, m in PAYMENT_HISTORY] + STORY_PAYMENTS
PAYMENT_ENGAGEMENTS.update({t: name for t, _, name, *_ in PAYMENT_HISTORY if name})


# ---- Earlier client meetings, and the notes taken at them ----------------------------------------------

# Client meetings before this week, so every current client has had a meeting with notes. None is in
# the next 10 days or on next Tuesday.
APPOINTMENTS += [
    ("hhm-appt-14", "Kick-off: Brightline Couriers delivery cost review", at(10, day=date(2026, 10, 19)),
     at(11, day=date(2026, 10, 19)),
     f"Consultant: Daniel Okafor. With Arjun Mehta, Operations Director, Brightline Couriers. "
     f"Agree the plan and the data for the review. Join: {_meet('brightline-kickoff')}"),
    ("hhm-appt-15", "Discovery workshop: Pellow Outdoor Gear", at(9, day=date(2026, 10, 28)), at(12, day=date(2026, 10, 28)),
     f"Consultant: Mateo Silva. With Rosa Delgado, HR Director, Pellow Outdoor Gear. "
     f"How the head office and stores are organised today. Join: {_meet('pellow-discovery')}"),
    ("hhm-appt-16", "Discovery call: Juniper Bakery second shop plan", at(14, day=date(2026, 11, 16)),
     at(14, 45, day=date(2026, 11, 16)),
     f"Consultant: Sara Lindgren. With Ivy Chen, Owner, Juniper Bakery. "
     f"What a second shop needs to achieve. Join: {_meet('juniper-discovery')}"),
    ("hhm-appt-17", "Interim findings review: Brightline Couriers delivery cost review", at(13, day=date(2026, 11, 20)),
     at(14, day=date(2026, 11, 20)),
     f"Consultant: Daniel Okafor. With Arjun Mehta, Operations Director, and Nadia Okoye, Finance Manager, "
     f"Brightline Couriers. The savings found so far. Join: {_meet('brightline-interim')}"),
]
ATTENDEES.update({
    "hhm-appt-14": [_staff("Daniel Okafor"), _contact("001A01", "Arjun Mehta")],
    "hhm-appt-15": [_staff("Mateo Silva"), _contact("001A05", "Rosa Delgado")],
    "hhm-appt-16": [_staff("Sara Lindgren"), _contact("001A03", "Ivy Chen")],
    "hhm-appt-17": [_staff("Daniel Okafor"), _contact("001A01", "Arjun Mehta"), _contact("001A01", "Nadia Okoye")],
})
APPOINTMENT_CLIENTS.update({"hhm-appt-14": "001A01", "hhm-appt-15": "001A05", "hhm-appt-16": "001A03",
                            "hhm-appt-17": "001A01"})

# The notes of every client meeting that has already happened, by uid: what was discussed, what was
# decided, and who does what next. They agree with the statements of work, the payments and Salesforce's
# next steps, and name no date in the next 10 days beyond the three known milestones.
MEETING_NOTES = {
    "hhm-appt-14": {
        "discussed": ["The goal from the statement of work: cut delivery costs by 10% within twelve months.",
                      "Where the money goes today: routes, fuel, vehicle maintenance and subcontracted deliveries.",
                      "The data HHM needs: route records from operations and fuel card statements from finance."],
        "decided": ["Start with route planning and fuel cards, the two biggest costs.",
                    "The phase 1 report is due on December 4, 2026.",
                    "The first of the four payments, 7,500.00, is invoiced now."],
        "actions": [("Arjun Mehta", "Share six months of route records."),
                    ("Arjun Mehta", "Ask Nadia Okoye, Finance Manager, for the fuel card statements."),
                    ("Daniel Okafor", "Analyse the routes and report back at the interim review.")],
    },
    "hhm-appt-15": {
        "discussed": ["How the head office and the four stores are organised today.",
                      "Store leads report to both the head of retail and the area managers, so decisions stall.",
                      "Roles at head office have grown without being written down."],
        "decided": ["HHM proposes a team structure review: 12,000.00, invoiced in two parts after signing.",
                    "This workshop, 2,000.00, is billed on its own.",
                    "The contract is to be signed on November 30, 2026."],
        "actions": [("Mateo Silva", "Send the statement of work for signing."),
                    ("Rosa Delgado", "List the managers and store leads to interview in December."),
                    ("Rosa Delgado", "Pay the workshop invoice.")],
    },
    "hhm-appt-16": {
        "discussed": ["Why a second shop: the first one sells out most mornings.",
                      "Three areas Ivy Chen is considering, and the rent each could carry.",
                      "How much of the opening cost the bakery can fund itself."],
        "decided": ["HHM writes a proposal: a market check, a site shortlist and an opening budget, for 9,000.00.",
                    "The proposal is presented on December 3, 2026."],
        "actions": [("Sara Lindgren", "Write the proposal."),
                    ("Ivy Chen", "Send last year's sales by month.")],
    },
    "hhm-appt-17": {
        "discussed": ["Route planning: 4% saving, agreed with the operations team.",
                      "Fuel cards: 3% saving, agreed in principle; the finance team is confirming the data.",
                      "Savings found so far: 7%, against the 10% target."],
        "decided": ["Review vehicle maintenance and subcontracted deliveries next, to find the other 3%.",
                    "The phase 1 report stays due on December 4, 2026."],
        "actions": [("Nadia Okoye", "Confirm the fuel card data on a call with Daniel Okafor."),
                    ("Daniel Okafor", "Review vehicle maintenance and subcontracted delivery costs."),
                    ("Daniel Okafor", "Bring the progress to the next steering call.")],
    },
    "hhm-appt-06": {
        "discussed": ["The goal: a print floor layout and workflow that cut waiting time between jobs.",
                      "Where jobs wait today: between prepress and the presses, and at finishing.",
                      "The first payment, 7,500.00, was sent today."],
        "decided": ["Start with a visit to the print floor to watch a full day's jobs.",
                    "Marta Quist names one press operator to walk the floor with HHM."],
        "actions": [("Daniel Okafor", "Book the visit to the print floor."),
                    ("Marta Quist", "Share last month's job log.")],
    },
    "hhm-appt-07": {
        "discussed": ["Rotas and staffing levels across the four hotels.",
                      "Where staffing runs short: weekend breakfasts and late check-in.",
                      "The first payment, 9,000.00, was received on November 12."],
        "decided": ["Start with the first of the four hotels and use it as the model for the others.",
                    "Tom Reyes, HR Manager, joins the review for the rota rules."],
        "actions": [("Lena Brooks", "Send the first hotel's rotas for the last three months."),
                    ("Daniel Okafor", "Compare the rotas with occupancy and report on the first hotel.")],
    },
    "hhm-appt-08": {
        "discussed": ["Where Corbel Furniture could grow in the next three years.",
                      "A long list of new markets: contract furniture for hotels and offices, online sales direct "
                      "to customers, and a trade range for interior designers.",
                      "Half of the 24,000.00 fee was paid on November 9."],
        "decided": ["Draft a shortlist of new markets, with the size and cost of entering each.",
                    "Felix Brandt and Priya Kaur, Finance Director, review the shortlist together."],
        "actions": [("Sara Lindgren", "Draft the shortlist of new markets."),
                    ("Felix Brandt", "Share the sales figures by product range.")],
    },
}


# ---- The 400 background records that make Salesforce 500 -----------------------------------------------

import bulk as _bulk  # noqa: E402

BULK_CLIENTS, BULK_MORE_CONTACTS, BULK_ENGAGEMENTS, _bulk_sources, _bulk_employees = _bulk.build(len(CLIENTS) + 1)
CLIENT.update({c[0]: c[1] for c in BULK_CLIENTS})
DOMAINS.update({c[0]: c[7] for c in BULK_CLIENTS})
EMPLOYEES.update(_bulk_employees)
ENGAGEMENT_DETAILS.update({name: (source, None) for name, source in _bulk_sources.items()})
ALL_CLIENTS = CLIENTS + BULK_CLIENTS
ALL_MORE_CONTACTS = MORE_CONTACTS + BULK_MORE_CONTACTS
ALL_ENGAGEMENTS = ENGAGEMENTS + BULK_ENGAGEMENTS


# ---- Payments for the background engagements ----------------------------------------------------------

def _bulk_payments():
    """The background companies' payments: a discovery workshop two weeks before each company's first
    engagement, and every won engagement paid in parts: a 30% deposit a week after the win, 40% halfway
    through and the final 30% on the 10th of the month after completion; or, from 24,500.00, four quarters
    (deposit, a third and two thirds of the way through, final). Companies under 30 people pay by card."""
    rows, first_close = [], {}
    for code, name, stage, amount, close, desc in BULK_ENGAGEMENTS:
        first_close[code] = min(first_close.get(code, close), close)
    for code, close in first_close.items():
        size = EMPLOYEES[code]
        rows.append((close - timedelta(days=14), code, None, 1500 if size < 50 else 2000 if size < 150 else 2500,
                     "card" if size < 30 else "bank transfer"))
    for code, name, stage, amount, close, desc in BULK_ENGAGEMENTS:
        if stage != "Closed Won":
            continue
        done = re.search(r"Completed in (\w+) (\d{4})", desc)
        end = date(int(done.group(2)), _MONTH_NAMES.index(done.group(1)) + 1, 1) if done else close + timedelta(days=120)
        span = end - close
        if amount >= 24500:
            share = round(amount / 4, 2)
            parts = [(close + timedelta(days=7), share), (close + span / 3, share), (close + span * 2 / 3, share)]
        else:
            parts = [(close + timedelta(days=7), round(amount * 0.3, 2)), (close + span / 2, round(amount * 0.4, 2))]
        final = date(end.year + (end.month == 12), end.month % 12 + 1, 10)
        parts.append((final, round(amount - sum(a for _, a in parts), 2)))
        method = "card" if EMPLOYEES[code] < 30 else "bank transfer"
        rows += [(d, code, name, a, method) for d, a in parts if d <= PAID_UP_TO]
        if final > PAID_UP_TO:
            PART_PAID.add(name)
    return rows


PART_PAID.clear()
PAYMENT_HISTORY = _payment_history(_bulk_payments())
TRANSACTIONS = [(t, c, a, d, m) for t, c, _, a, d, m in PAYMENT_HISTORY] + STORY_PAYMENTS
PAYMENT_ENGAGEMENTS = {t: name for t, name in PAYMENT_ENGAGEMENTS.items() if t in {s[0] for s in STORY_PAYMENTS}}
PAYMENT_ENGAGEMENTS.update({t: name for t, _, name, *_ in PAYMENT_HISTORY if name})


# ---- Trimmed to 50 Salesforce records on 2026-11-30 ----------------------------------------------------

# Salesforce keeps only what the agents' answers need: the current clients and every client with an open
# opportunity, the four story engagements won and every open one, and the contacts the calendar meets plus
# a few more at those clients. The full lists above stay, so the kept records keep the phone numbers, types
# and placeholder ids they were loaded with.
KEEP_CLIENTS = {code for _, _, _, codes in CONSULTANTS for code in codes} | {
    code for code, _, stage, *_ in ALL_ENGAGEMENTS if not stage.startswith("Closed")}
KEEP_ENGAGEMENTS = {e[1] for e in ENGAGEMENTS[:6]} | {e[1] for e in ALL_ENGAGEMENTS if not e[2].startswith("Closed")}
KEEP_CONTACTS = {mail for people in ATTENDEES.values() for _, mail in people if not mail.endswith("@" + DOMAIN)} | {
    email(*name.split(" "), DOMAINS[code]) for code, name in [
        ("001A06", "Ollie Grant"), ("001A02", "Tom Reyes"), ("001A04", "Priya Kaur"), ("001A05", "Ben Walsh"),
        ("001A17", "Victor Lee"), ("001A10", "Ingrid Holm")]}
SF_CLIENTS = [c for c in ALL_CLIENTS if c[0] in KEEP_CLIENTS]
SF_ENGAGEMENTS = [e for e in ALL_ENGAGEMENTS if e[1] in KEEP_ENGAGEMENTS]

# PostgreSQL keeps the payments whose client and engagement are still in Salesforce: the story's payments
# and the current and open-deal clients' discovery workshops. They keep their transaction ids.
SQL_TRANSACTIONS = [t for t in TRANSACTIONS if t[1] in KEEP_CLIENTS
                    and (t[0] not in PAYMENT_ENGAGEMENTS or PAYMENT_ENGAGEMENTS[t[0]] in KEEP_ENGAGEMENTS)]
