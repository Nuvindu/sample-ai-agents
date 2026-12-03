"""Generate the full-scale HHM Consulting dataset: over 500 records in each of SAP SuccessFactors, Salesforce
and PostgreSQL, linked across the three. It writes files to full-scale/ and loads nothing.

    python3 tools/generate_full_scale.py

It is HHM Consulting at full size, 520 staff, kept apart from the story dataset that the agents' answers
in AGENTS.md rely on. Its records have the same fields as the story dataset's, so the same RML mappings
and source settings read them. Load one or the other, not both: both use the placeholder ids 001A01 and
006A01 onwards, and the story's five people are staff here too, with other clients.

A seeded random generator makes the choices, so the same records come out every time, and every link
is checked before anything is written.
"""

import os
import random
from collections import defaultdict
from datetime import date, timedelta

import data
import generate

ROOT = os.path.join(generate.ROOT, "full-scale")
ASKED = data.ASKED
rng = random.Random(20261127)

# ---- People ---------------------------------------------------------------------------------------------

# Staff and client contacts both draw from every pairing of these, so no two people share a name.
FIRST = ["Aaron", "Adaeze", "Aiden", "Aisha", "Alba", "Alexei", "Amelia", "Anika", "Anton", "Ayla",
         "Benedict", "Bianca", "Bruno", "Caleb", "Carmen", "Cecily", "Clara", "Cormac", "Dalia", "Damian",
         "Delphine", "Dominic", "Edith", "Elias", "Elif", "Emil", "Esme", "Ewan", "Farah", "Felipe", "Freya",
         "Gabriel", "Georgia", "Gideon", "Hana", "Hector", "Helga", "Hugo", "Idris", "Ines", "Ingo", "Iris",
         "Ivan", "Jade", "Javier", "Joanna", "Jude", "Juno", "Kamal", "Karin", "Kenji", "Kiran", "Laszlo",
         "Laura", "Leon", "Lior", "Lorenzo", "Lucia", "Magnus", "Malik", "Margot", "Matilda", "Milan", "Mira",
         "Nadim", "Naomi", "Nico", "Nina", "Noor", "Orla", "Otto", "Owen", "Pablo", "Pania", "Pedro",
         "Philippa", "Rafael", "Ravi", "Rebecca", "Rohan", "Rosalind", "Ruth", "Samir", "Selin", "Simone",
         "Soren", "Stella", "Tamsin", "Tariq", "Teresa", "Tobias", "Uma", "Valentina", "Vikram", "Wanda",
         "Xavier", "Yara", "Yusuf", "Zainab", "Zara"]
LAST = ["Achterberg", "Adeyemi", "Albrecht", "Alvarez", "Andersson", "Arslan", "Bakker", "Baptiste", "Barros",
        "Bauer", "Bellamy", "Bianchi", "Blackwood", "Byrne", "Carvalho", "Chandra", "Choudhury", "Cole", "Costa",
        "Cruz", "Dahl", "Delaney", "Desai", "Doherty", "Duarte", "Eklund", "Engel", "Esposito", "Falk",
        "Ferreira", "Fitzgerald", "Fonseca", "Forde", "Gill", "Grover", "Haas", "Hale", "Halvorsen", "Hartley",
        "Hayes", "Herrera", "Hoffmann", "Hughes", "Ibrahim", "Iyer", "Jansen", "Kaplan", "Karlsson", "Kemp",
        "Khan", "Kovac", "Laine", "Larsen", "Leclerc", "Lopes", "Lund", "MacLeod", "Mahler", "Mancini",
        "Marsden", "Mendes", "Mercer", "Molina", "Monroe", "Mwangi", "Nair", "Navarro", "Nieminen", "Nolan",
        "Nyberg", "Obi", "Okonkwo", "Olsen", "Ortega", "Palmer", "Park", "Pereira", "Pham", "Quigley",
        "Rasmussen", "Reid", "Ribeiro", "Roth", "Salo", "Santos", "Schmidt", "Sharma", "Strand", "Suzuki",
        "Takahashi", "Tran", "Ueda", "Vance", "Vogel", "Walsh", "Weber", "Whitaker", "Yamamoto", "Zeller",
        "Ziegler"]
# Pairings that name a well-known character.
BLOCKED = {"Laura Palmer"}

PRACTICES = [("Operations", "Operations"), ("Strategy", "Strategy"),
             ("People and organisation", "People and Organisation")]
# (level, people in each practice, joined from, joined until)
LEVELS = [
    ("Partner", 8, date(2012, 1, 9), date(2021, 12, 6)),
    ("Principal", 10, date(2013, 1, 7), date(2022, 12, 5)),
    ("Engagement Manager", 25, date(2015, 1, 5), date(2024, 12, 2)),
    ("Senior Consultant", 35, date(2016, 1, 4), date(2025, 6, 2)),
    ("Consultant", 38, date(2019, 1, 7), date(2026, 6, 1)),
    ("Business Analyst", 20, date(2023, 1, 9), date(2026, 9, 28)),
]
# The story's three consultants, one in each practice.
STORY_PRACTICE = {"1002": "Operations", "1003": "Strategy", "1004": "People and organisation"}
# Everyone else, beside Helena Voss and Anita Shah, by job title: in SAP SuccessFactors only.
SUPPORT = [
    ("Head of People", 1), ("HR Business Partner", 4), ("Recruiter", 4), ("HR Coordinator", 3),
    ("Learning and Development Lead", 1),
    ("Finance Director", 1), ("Financial Controller", 1), ("Management Accountant", 4), ("Billing Specialist", 5),
    ("Accounts Assistant", 5),
    ("Marketing Director", 1), ("Marketing Manager", 2), ("Content Writer", 3), ("Events Coordinator", 2),
    ("Graphic Designer", 2),
    ("Head of Business Development", 1), ("Business Development Manager", 6), ("Proposal Writer", 5),
    ("IT Manager", 1), ("Systems Administrator", 4), ("IT Support Analyst", 8), ("Data Analyst", 2),
    ("Head of Research", 1), ("Research Analyst", 9), ("Knowledge Manager", 2), ("Information Specialist", 2),
    ("Office Manager", 2), ("Facilities Coordinator", 4), ("Receptionist", 3), ("Travel Coordinator", 3),
    ("General Counsel", 1), ("Legal Counsel", 2), ("Risk and Compliance Manager", 2),
    ("Executive Assistant", 13),
]
SUPPORT_FROM, SUPPORT_TO = date(2013, 1, 7), date(2026, 10, 26)

# ---- Clients --------------------------------------------------------------------------------------------

# One word for each company, so none shares a name with another.
BRANDS = [
    "Kestrel", "Fieldfare", "Cormorant", "Wagtail", "Plover", "Curlew", "Sandpiper", "Bittern", "Nightjar",
    "Redstart", "Linnet", "Siskin", "Dunlin", "Moorhen", "Kittiwake", "Shearwater", "Turnstone", "Avocet",
    "Godwit", "Lapwing", "Yellowhammer", "Bunting", "Dipper", "Firecrest", "Waxwing", "Treecreeper", "Nuthatch",
    "Whimbrel", "Redpoll", "Chiffchaff", "Whitethroat", "Garganey", "Pintail", "Brambling", "Corncrake",
    "Ouzel", "Petrel", "Gannet", "Fulmar", "Guillemot", "Razorbill",
    "Bluebell", "Cloudberry", "Elderberry", "Sorrel", "Yarrow", "Teasel", "Burdock", "Vetch", "Meadowsweet",
    "Campion", "Cowslip", "Tansy", "Chervil", "Rowan", "Hazelnut", "Alder", "Quince", "Damson", "Medlar",
    "Hornbeam", "Bilberry", "Woodruff", "Speedwell", "Harebell", "Celandine", "Feverfew", "Samphire", "Burnet",
    "Mallow", "Bryony", "Clary", "Lovage", "Marjoram", "Hyssop", "Starwort", "Moonwort", "Dogrose", "Sweetgale",
    "Rosebay", "Kingcup", "Goldenrod", "Valerian", "Wintergreen", "Honesty", "Comfrey",
    "Slate", "Garnet", "Jasper", "Agate", "Pewter", "Basalt", "Quartz", "Onyx", "Mica", "Obsidian", "Feldspar",
    "Tourmaline", "Beryl", "Malachite", "Peridot", "Cinnabar",
    "Lantern", "Sextant", "Bellows", "Lodestar", "Tinderbox", "Tinsmith", "Plumbline", "Spindle", "Bobbin",
    "Lattice", "Keel", "Tiller", "Rudder", "Quill", "Inkwell", "Weathervane", "Millrace", "Cartwheel",
    "Linchpin", "Trellis", "Dovecote", "Hayloft", "Kingpost", "Lamplight", "Ropewalk", "Saltbox", "Sundial",
    "Waterwheel", "Wheelwright", "Whetstone",
    "Emberly", "Fennick", "Ashlar", "Gimlet", "Halyard", "Lanyard", "Mainsail", "Bowline", "Capstan", "Foxtail",
    "Thrift", "Sweetbriar", "Eyebright", "Silverweed", "Pennyroyal", "Sainfoin", "Cranesbill", "Rockrose",
]
# (Salesforce industry, what a company in it is called, how many of the 150 are in it)
INDUSTRIES = [
    ("Transportation", ["Logistics", "Freight", "Couriers", "Haulage", "Coaches", "Removals"], 14),
    ("Hospitality", ["Hotels", "Inns", "Events", "Hostels", "Venues", "Catering"], 14),
    ("Food & Beverage", ["Bakeries", "Brewing Co.", "Coffee Roasters", "Dairy", "Foods", "Creamery"], 14),
    ("Manufacturing", ["Furniture", "Fabrication", "Packaging", "Ceramics", "Metalworks", "Kitchens"], 16),
    ("Retail", ["Grocers", "Outfitters", "Garden Centres", "Home Stores", "Bookshops", "Hardware"], 14),
    ("Construction", ["Builders", "Joinery", "Paving", "Roofing"], 10),
    ("Media", ["Print Works", "Studios", "Publishing"], 8),
    ("Education", ["Learning Trust", "Academy", "Schools Trust"], 7),
    ("Recreation", ["Fitness Clubs", "Climbing Centres", "Leisure Centres"], 8),
    ("Agriculture", ["Farms", "Plant Nurseries", "Feeds", "Orchards"], 8),
    ("Apparel", ["Textiles", "Clothing Co.", "Knitwear"], 7),
    ("Entertainment", ["Theatres", "Cinemas", "Sound"], 6),
    ("Energy", ["Energy", "Solar"], 4),
    ("Engineering", ["Engineering"], 5),
    ("Shipping", ["Marine", "Shipping"], 4),
    ("Utilities", ["Water Co."], 2),
    ("Not For Profit", ["Housing Trust", "Foundation"], 4),
    ("Other", ["Cleaning Co.", "Laundry Services", "Facilities"], 5),
]
CURRENT, PAST, PROSPECTS = 45, 70, 35
LEAD_TITLES = ["Managing Director", "Owner", "Chief Executive", "Operations Director", "General Manager", "Founder"]
SECOND_TITLES = ["Finance Manager", "HR Manager", "Operations Manager", "Head of Sales", "Finance Director"]
THIRD_TITLES = ["Head of Marketing", "Procurement Manager", "IT Manager"]

# ---- Engagements ----------------------------------------------------------------------------------------

SERVICES = {
    "Operations": ["cost review", "process review", "warehouse layout", "scheduling review", "workflow redesign",
                   "procurement review", "supply chain review", "quality programme"],
    "Strategy": ["growth plan", "pricing review", "new markets plan", "expansion plan", "online sales plan",
                 "brand repositioning", "acquisition review", "three-year plan"],
    "People and organisation": ["team structure review", "staffing model", "leadership programme", "rota review",
                                "onboarding redesign", "roles and grades review", "pay and benefits review",
                                "culture survey"],
}
OPEN_STAGES = ["Prospecting", "Qualification", "Needs Analysis", "Proposal/Price Quote", "Negotiation/Review"]
NEXT_STEPS = {
    "Prospecting": "Book a discovery call with {contact}",
    "Qualification": "Confirm the budget and timing with {contact}",
    "Needs Analysis": "Run the scoping workshop on {day}",
    "Proposal/Price Quote": "Send the proposal by {day}",
    "Negotiation/Review": "Agree the final scope and fee by {day}",
}
LOST = ["Lost on price.", "Lost to another firm.", "The client chose to do it in-house.", "Put on hold by the client.",
        "Lost on timing."]
SOURCES = ["Web", "Phone Inquiry", "Partner Referral"]
FIRST_CLOSE, LAST_CLOSE = date(2022, 1, 10), date(2026, 11, 20)
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
          "November", "December"]


def _day(lo, hi):
    return lo + timedelta(days=rng.randint(0, (hi - lo).days))


def _monday(lo, hi):
    d = _day(lo, hi)
    return d - timedelta(days=d.weekday())


def _weekday(lo, hi):
    d = _day(lo, hi)
    return d + timedelta(days=7 - d.weekday() if d.weekday() > 4 else 0)


def _long(d):
    return f"{MONTHS[d.month - 1]} {d.day}, {d.year}"


def _money(v):
    return f"{v:,.2f}"


def _names():
    pairs = [(f, l) for f in FIRST for l in LAST]
    rng.shuffle(pairs)
    taken = {(first, last) for _, first, last, _, _ in data.PEOPLE}
    for first, last in pairs:
        if (first, last) not in taken and f"{first} {last}" not in BLOCKED:
            taken.add((first, last))
            yield first, last


def build_staff(names):
    """SAP people as dicts; consultants carry their practice and level."""
    people = [dict(pid=pid, first=first, last=last, title=title, start=start, practice=STORY_PRACTICE.get(pid),
                   level="Consultant" if pid in STORY_PRACTICE else None)
              for pid, first, last, title, start in data.PEOPLE]
    others = []
    for practice, practice_title in PRACTICES:
        for level, count, earliest, latest in LEVELS:
            count -= sum(1 for p in people if p["practice"] == practice and p["level"] == level)
            for _ in range(count):
                first, last = next(names)
                others.append(dict(first=first, last=last, title=f"{level}, {practice_title}",
                                   start=_monday(earliest, latest), practice=practice, level=level))
    for title, count in SUPPORT:
        for _ in range(count):
            first, last = next(names)
            others.append(dict(first=first, last=last, title=title, start=_monday(SUPPORT_FROM, SUPPORT_TO),
                               practice=None, level=None))
    # Ids follow the joining date, after the story's 1001 to 1005.
    others.sort(key=lambda p: (p["start"], p["last"], p["first"]))
    for n, p in enumerate(others, 1006):
        p["pid"] = str(n)
    people += others
    for p in people:
        p["name"] = f"{p['first']} {p['last']}"
        p["email"] = data.email(p["first"], p["last"])
    return people


def build_clients(names):
    """Salesforce Accounts and their Contacts, as dicts: current clients, then past clients, then prospects."""
    brands = BRANDS[:]
    rng.shuffle(brands)
    industries = [industry for industry, _, n in INDUSTRIES for _ in range(n)]
    rng.shuffle(industries)
    words = {industry: w for industry, w, _ in INDUSTRIES}
    accounts, contacts = [], []
    for i, (brand, industry) in enumerate(zip(brands, industries)):
        name = f"{brand} {rng.choice(words[industry])}"
        kind = "current" if i < CURRENT else "past" if i < CURRENT + PAST else "prospect"
        size = max(12, min(900, round(rng.lognormvariate(4.3, 0.75))))
        a = dict(code="001A%02d" % (i + 1), name=name, industry=industry, kind=kind, size=size,
                 type="Prospect" if kind == "prospect" else "Customer - Direct",
                 domain="".join(ch for ch in name.lower() if ch.isalpha()) + ".example")
        accounts.append(a)
        titles = [rng.choice(LEAD_TITLES)]
        if size >= 60 or rng.random() < 0.4:
            titles.append(rng.choice(SECOND_TITLES))
        if size >= 200:
            titles.append(rng.choice(THIRD_TITLES))
        for k, title in enumerate(titles):
            first, last = next(names)
            contacts.append(dict(code=a["code"], first=first, last=last, title=title, main=k == 0,
                                 email=data.email(first, last, a["domain"])))
    return accounts, contacts


def _amount(size):
    return min(250000, round(rng.randint(8000, 40000) * (1 + size / 200) / 500) * 500)


def _duration(amount):
    """Days from the win to the last day of the work."""
    return min(270, 45 + amount // 1000)


def plan_opportunities(accounts):
    """Each Account's opportunities, without their teams yet."""
    opps = []
    for a in accounts:
        services = rng.sample([(p, s) for p, ss in SERVICES.items() for s in ss], 7)

        def opp(stage, close):
            practice, service = services.pop()
            opps.append(dict(code=a["code"], name=f"{a['name']}: {service}", practice=practice, stage=stage,
                             close=close, amount=_amount(a["size"]), source=rng.choice(SOURCES)))
            return opps[-1]

        if a["kind"] == "past":
            stages = ["Closed Won"] * rng.choice([1, 2, 2, 3, 3, 4]) + ["Closed Lost"] * rng.choice([0, 1, 1])
            for stage in stages:
                o = opp(stage, _weekday(FIRST_CLOSE, date(2026, 8, 31)))
                # A past client's work is finished by the day the questions are asked.
                latest = ASKED - timedelta(days=_duration(o["amount"]) + 7)
                if stage == "Closed Won" and o["close"] > latest:
                    o["close"] = _weekday(FIRST_CLOSE, latest)
        elif a["kind"] == "current":
            stages = ["Closed Won"] * rng.choice([0, 1, 2, 2, 3]) + ["Closed Lost"] * rng.choice([0, 1])
            for stage in stages:
                opp(stage, _weekday(FIRST_CLOSE, date(2026, 3, 31)))
            # The engagement in progress: won this year, and not finished by the day the questions are asked.
            o = opp("Closed Won", ASKED)
            earliest = max(date(2026, 3, 2), ASKED - timedelta(days=_duration(o["amount"]) - 14))
            o["close"] = _weekday(min(earliest, LAST_CLOSE), LAST_CLOSE)
            if rng.random() < 0.4:
                opp(rng.choice(OPEN_STAGES), _weekday(date(2026, 12, 7), date(2027, 3, 31)))
        else:
            for _ in range(rng.choice([0, 1, 1])):
                opp("Closed Lost", _weekday(FIRST_CLOSE, date(2026, 10, 30)))
            if not any(o["code"] == a["code"] for o in opps) or rng.random() < 0.65:
                opp(rng.choice(OPEN_STAGES), _weekday(date(2026, 12, 7), date(2027, 3, 31)))
    opps.sort(key=lambda o: (o["close"], o["name"]))
    for n, o in enumerate(opps, 1):
        o["ref"], o["id"] = f"Opp{n}", "006A%02d" % n
    return opps


def staff_teams(opps, staff):
    """Put a team on every opportunity, in date order, taking the least busy people who had joined by then:
    a lead partner and a manager pitch every opportunity, and a won engagement adds a consultant, one
    more from 30,000.00 and another from 80,000.00, and a business analyst from 25,000.00."""
    load = defaultdict(int)
    by_level = defaultdict(list)
    for p in staff:
        if p["practice"]:
            by_level[p["practice"], p["level"]].append(p)

    def pick(practice, levels, when):
        pool = [p for level in levels for p in by_level[practice, level] if p["start"] <= when]
        if not pool:
            return None
        chosen = min(pool, key=lambda p: (load[p["pid"]], p["pid"]))
        load[chosen["pid"]] += 1
        return chosen

    for o in sorted(opps, key=lambda o: (min(o["close"], ASKED), o["name"])):
        when, practice = min(o["close"], ASKED), o["practice"]
        team = [pick(practice, ["Partner"], when), pick(practice, ["Principal", "Engagement Manager"], when)]
        if o["stage"] == "Closed Won":
            for _ in range(1 + (o["amount"] >= 30000) + (o["amount"] >= 80000)):
                team.append(pick(practice, ["Senior Consultant", "Consultant"], when))
            if o["amount"] >= 25000:
                team.append(pick(practice, ["Business Analyst"], when))
        o["team"] = [p for p in team if p]
        o["partner"] = team[0]


def describe(opps, accounts, contacts):
    """Fill in each opportunity's Salesforce Type, NextStep and Description."""
    main = {c["code"]: c for c in contacts if c["main"]}
    for o in opps:
        earlier = any(x["code"] == o["code"] and x["stage"] == "Closed Won" and x["close"] < o["close"] for x in opps)
        o["type"] = "Existing Customer - Upgrade" if earlier else "New Customer"
        lead = f"Lead partner: {o['partner']['name']}."
        o["next_step"] = None
        if o["stage"] == "Closed Won":
            o["finish"] = o["close"] + timedelta(days=_duration(o["amount"]))
            month = f"{MONTHS[o['finish'].month - 1]} {o['finish'].year}"
            o["description"] = (f"Completed in {month}. {lead}" if o["finish"] <= ASKED
                                else f"In progress, due to finish in {month}. {lead}")
        elif o["stage"] == "Closed Lost":
            o["description"] = f"{rng.choice(LOST)} {lead}"
        else:
            c = main[o["code"]]
            o["next_step"] = NEXT_STEPS[o["stage"]].format(contact=f"{c['first']} {c['last']}",
                                                           day=_long(_weekday(date(2026, 12, 1), date(2026, 12, 18))))
            o["description"] = lead


def build_payments(opps, accounts):
    """PostgreSQL transactions up to the day the questions are asked: each won engagement in three parts
    (30%, 40%, 30%) or, from 50,000.00, four quarters, from a week after the win to the last day of the
    work; and a discovery workshop, billed on its own, before some clients' first engagement."""
    size = {a["code"]: a["size"] for a in accounts}
    rows, first_win = [], {}
    for o in opps:
        if o["stage"] != "Closed Won":
            continue
        first_win.setdefault(o["code"], o)
        d = _duration(o["amount"])
        shares, days = ((0.3, 0.4, 0.3), (7, d // 2, d)) if o["amount"] < 50000 else ((0.25,) * 4, (7, d // 3, 2 * d // 3, d))
        paid = 0
        for k, (share, offset) in enumerate(zip(shares, days)):
            part = o["amount"] - paid if k == len(shares) - 1 else round(o["amount"] * share)
            paid += part
            when = o["close"] + timedelta(days=offset)
            if when <= ASKED:
                rows.append(dict(code=o["code"], opp=o, amount=part, date=when))
    for code, o in first_win.items():
        if rng.random() < 0.35:
            rows.append(dict(code=code, opp=None, amount=rng.choice([1500, 2000, 2500, 3000]),
                             date=o["close"] - timedelta(days=14)))
    rows.sort(key=lambda r: (r["date"], r["code"], r["amount"]))
    for n, r in enumerate(rows, 1):
        r["id"] = "T-%04d" % n
        r["method"] = "card" if size[r["code"]] < 40 else "bank transfer"
    return rows


def client_ids(staff, opps):
    """Each consultant's Accounts, in the order they first worked on one of its opportunities."""
    ids = {p["pid"]: [] for p in staff if p["practice"]}
    for o in sorted(opps, key=lambda o: (min(o["close"], ASKED), o["name"])):
        for p in o["team"]:
            if o["code"] not in ids[p["pid"]]:
                ids[p["pid"]].append(o["code"])
    return ids


def check(staff, accounts, contacts, opps, payments, clients):
    """Every link resolves, every record is unique, and each source holds over 500 records."""
    codes = {a["code"] for a in accounts}
    by_id = {o["id"]: o for o in opps}
    people = {p["pid"]: p for p in staff}
    assert len(staff) == 520 and len(people) == 520
    assert len({p["email"] for p in staff} | {c["email"] for c in contacts}) == len(staff) + len(contacts)
    assert len({p["name"] for p in staff} | {f"{c['first']} {c['last']}" for c in contacts}) == len(staff) + len(contacts)
    assert len({a["name"] for a in accounts}) == len(accounts) and not {a["name"] for a in accounts} & set(data.CLIENT.values())
    assert len({o["name"] for o in opps}) == len(opps)
    assert all(c["code"] in codes for c in contacts) and all(o["code"] in codes for o in opps)
    assert all(any(c["code"] == a["code"] for c in contacts) for a in accounts)
    assert all(any(o["code"] == a["code"] for o in opps) for a in accounts)
    for a in accounts:
        won = [o for o in opps if o["code"] == a["code"] and o["stage"] == "Closed Won"]
        assert (a["kind"] == "prospect") == (not won), a["name"]
        assert (a["kind"] == "current") == any(o["finish"] > ASKED for o in won), a["name"]
    for r in payments:
        assert r["code"] in codes and r["date"] <= ASKED
        if r["opp"]:
            assert by_id[r["opp"]["id"]] is r["opp"] and r["opp"]["code"] == r["code"] and r["opp"]["stage"] == "Closed Won"
    for o in opps:
        assert sum(r["amount"] for r in payments if r["opp"] is o) <= o["amount"]
        assert all(p["start"] <= min(o["close"], ASKED) for p in o["team"]), o["name"]
        assert o["partner"] and o["partner"]["level"] == "Partner" and o["partner"]["practice"] == o["practice"]
    assert all(people[pid]["practice"] for pid in clients)
    assert all(clients.values()), [people[pid]["name"] for pid, ids in clients.items() if not ids]
    assert all(code in codes for ids in clients.values() for code in ids)
    counts = {"SAP SuccessFactors": len(staff), "Salesforce": len(accounts) + len(contacts) + len(opps),
              "PostgreSQL": len(payments) + len(clients)}
    assert all(n > 500 for n in counts.values()), counts
    return counts


# ---- Writers --------------------------------------------------------------------------------------------

def out(*parts):
    path = os.path.join(ROOT, *parts)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    return path


def write_salesforce(accounts, contacts, opps):
    account_recs = [{"attributes": {"type": "Account", "referenceId": "Acc" + a["code"]}, "Name": a["name"],
                     "Industry": a["industry"], "Type": a["type"], "Website": f"https://{a['domain']}",
                     "NumberOfEmployees": a["size"]} for a in accounts]
    # The 555-01xx range has only 100 numbers, so each contact has a number in it with an extension of its own.
    contact_recs = [{"attributes": {"type": "Contact", "referenceId": "Con" + c["code"] if c["main"] else f"Con{c['code']}_{n}"},
                     "AccountId": "@Acc" + c["code"], "FirstName": c["first"], "LastName": c["last"],
                     "Title": c["title"], "Email": c["email"], "Phone": "555-01%02d ext. %d" % (n % 100, 100 + n)}
                    for n, c in enumerate(contacts)]
    opp_recs = [{"attributes": {"type": "Opportunity", "referenceId": o["ref"]}, "AccountId": "@Acc" + o["code"],
                 "Name": o["name"], "StageName": o["stage"], "Type": o["type"], "LeadSource": o["source"],
                 "Amount": o["amount"], "CloseDate": o["close"].isoformat(),
                 **({"NextStep": o["next_step"]} if o["next_step"] else {}), "Description": o["description"]}
                for o in opps]
    objects = (("Account", account_recs), ("Contact", contact_recs), ("Opportunity", opp_recs))
    for name, recs in objects:
        generate.write_json(out("salesforce", f"{name}.json"), {"records": recs})
    generate.write_json(out("salesforce", "plan.json"), [
        {"sobject": s, "saveRefs": True, "resolveRefs": s != "Account", "files": [f"{s}.json"]} for s, _ in objects])
    names = {"@Acc" + a["code"]: a["name"] for a in accounts}
    for file, recs in (("accounts.csv", account_recs), ("contacts.csv", contact_recs), ("opportunities.csv", opp_recs)):
        keys = []
        for r in recs:
            keys += [k for k in r if k != "attributes" and k not in keys]
        rows = [[names[r[k]] if k == "AccountId" else r.get(k, "") for k in keys] for r in recs]
        generate.write_csv(out("salesforce", "csv", file), ["Account Name" if k == "AccountId" else k for k in keys], rows)


def write_postgresql(staff, accounts, opps, payments, clients):
    schema = generate.SCHEMA
    for old, new in (
            ("-- HHM Consulting: client payments and consultants.\n",
             "-- HHM Consulting: client payments and consultants, the full-scale dataset.\n"),
            ("-- Generated by tools/generate.py.", "-- Generated by tools/generate_full_scale.py."),
            ("-f postgresql/hhm_consulting.sql", "-f full-scale/postgresql/hhm_consulting.sql"),
            ("(001A01 to 001A06, 006A01 onwards)", f"(001A01 to {accounts[-1]['code']}, 006A01 to {opps[-1]['id']})")):
        assert schema.count(old) == 1, old
        schema = schema.replace(old, new)
    tables = [
        ("transactions", [dict(transaction_id=r["id"], client_id=r["code"], opportunity_id=r["opp"]["id"] if r["opp"] else None,
                               amount=r["amount"], date=r["date"], method=r["method"]) for r in payments]),
        ("consultants", [dict(employee_id=p["pid"], name=p["name"], email=p["email"], practice_area=p["practice"],
                              client_ids=clients[p["pid"]]) for p in staff if p["practice"]]),
    ]
    body = schema + "".join(f"-- {t}: {len(r)} rows\n" + generate._insert(t, r) + "\n" for t, r in tables) + "COMMIT;\n"
    with open(out("postgresql", "hhm_consulting.sql"), "w") as fh:
        fh.write(body)


def write_successfactors(staff):
    rows, perperson, perpersonal, peremail = [], [], [], []
    for p in staff:
        pid, start = p["pid"], p["start"]
        rows.append([pid, p["first"], p["last"], p["email"], start.isoformat(), p["title"]])
        perperson.append({"__metadata": {"uri": f"PerPerson('{pid}')", "type": "SFOData.PerPerson"},
                          "personIdExternal": pid})
        perpersonal.append({"__metadata": {"uri": f"PerPersonal(personIdExternal='{pid}',startDate=datetime'{start.isoformat()}T00:00:00')",
                                           "type": "SFOData.PerPersonal"},
                            "personIdExternal": pid, "startDate": generate._odate(start), "firstName": p["first"],
                            "lastName": p["last"]})
        peremail.append({"__metadata": {"uri": f"PerEmail(emailType='${{BUSINESS_EMAIL_TYPE}}',personIdExternal='{pid}')",
                                        "type": "SFOData.PerEmail"},
                         "personIdExternal": pid, "emailType": "${BUSINESS_EMAIL_TYPE}", "emailAddress": p["email"],
                         "isPrimary": True})
    generate.write_csv(out("successfactors", "people.csv"),
                       ["personIdExternal", "firstName", "lastName", "email", "startDate", "jobTitle (reference only)"], rows)
    generate.write_json(out("successfactors", "odata", "1-PerPerson.json"), perperson)
    generate.write_json(out("successfactors", "odata", "2-PerPersonal.json"), perpersonal)
    generate.write_json(out("successfactors", "odata", "3-PerEmail.json"), peremail)


def questions(staff, accounts, opps, payments, clients):
    """Questions whose answers follow links across the sources, worked out from the records."""
    people = {p["pid"]: p for p in staff}
    account = {a["code"]: a for a in accounts}
    team = defaultdict(list)
    for pid, ids in clients.items():
        for code in ids:
            team[code].append(people[pid])
    rows = []

    # Salesforce Account -> PostgreSQL consultants -> SAP start dates.
    a = next(a for a in accounts if a["kind"] == "current" and 4 <= len(team[a["code"]]) <= 5)
    members = sorted(team[a["code"]], key=lambda p: p["start"])
    rows.append((f"Who works with {a['name']}, and when did each of them join HHM?",
                 "Salesforce, PostgreSQL, SAP SuccessFactors",
                 f"{len(members)} people: " + "; ".join(f"{p['name']}, {_long(p['start'])}" for p in members) + "."))

    # PostgreSQL transactions -> Salesforce Opportunities.
    def paid(code):
        return [r for r in payments if r["code"] == code]
    a = next(a for a in accounts if a["kind"] == "past" and any(not r["opp"] for r in paid(a["code"]))
             and len({r["opp"]["id"] for r in paid(a["code"]) if r["opp"]}) == 2)
    parts = defaultdict(int)
    for r in paid(a["code"]):
        parts[r["opp"]["name"].split(": ", 1)[1] if r["opp"] else "discovery workshop"] += r["amount"]
    rows.append((f"How much has {a['name']} paid HHM, and for what?", "PostgreSQL, Salesforce",
                 f"{_money(sum(parts.values()))} in all: " + "; ".join(f"{k} {_money(v)}" for k, v in parts.items()) + "."))

    # SAP start dates -> PostgreSQL consultants -> Salesforce Accounts.
    joiners = sorted((people[pid] for pid in clients), key=lambda p: p["start"], reverse=True)[:4]
    since = joiners[-1]["start"]
    joiners = [p for p in people.values() if p["practice"] and p["start"] >= since]
    rows.append((f"Which consultants joined HHM on or after {_long(since)}, and which clients are they working with?",
                 "SAP SuccessFactors, PostgreSQL, Salesforce",
                 "; ".join(f"{p['name']} ({_long(p['start'])}): " + ", ".join(account[c]["name"] for c in clients[p["pid"]])
                           for p in sorted(joiners, key=lambda p: p["start"])) + "."))

    # PostgreSQL consultants -> PostgreSQL transactions -> Salesforce Accounts.
    # The partner with the fewest such clients, from two, keeps the answer short.
    november = [r for r in payments if r["date"] >= date(2026, 11, 1)]
    paid_by = {}
    for pid in sorted(pid for pid in clients if people[pid]["level"] == "Partner"):
        paid_by[pid] = defaultdict(int)
        for r in november:
            if r["code"] in clients[pid]:
                paid_by[pid][r["code"]] += r["amount"]
    pid = min((pid for pid in paid_by if len(paid_by[pid]) >= 2), key=lambda pid: (len(paid_by[pid]), pid))
    got = paid_by[pid]
    rows.append((f"Which of {people[pid]['name']}'s clients paid HHM in November 2026, and how much?",
                 "PostgreSQL, Salesforce",
                 f"{_money(sum(got.values()))} from {len(got)} clients: "
                 + "; ".join(f"{account[c]['name']} {_money(v)}" for c, v in got.items()) + "."))
    return rows


def write_readme(counts, staff, accounts, contacts, opps, payments, clients):
    consultants = sum(1 for p in staff if p["practice"])
    won = sum(1 for o in opps if o["stage"] == "Closed Won")
    open_ = sum(1 for o in opps if not o["stage"].startswith("Closed"))
    lines = [
        "# HHM Consulting: the full-scale dataset", "",
        f"HHM Consulting at full size: {len(staff)} staff, {consultants} of them consultants in three practices, working "
        f"for {CURRENT} current clients, {PAST} past clients and {PROSPECTS} prospects. The records are as of "
        f"{_long(ASKED)}. They are written to files only, and nothing is loaded yet.", "",
        "They have the same fields as the story dataset, so the RML mappings in [../rml/](../rml/) and the source "
        "settings in [../LOAD.md](../LOAD.md) read them. Load them instead of the story dataset, not beside it: both "
        "use the placeholder ids 001A01 and 006A01 onwards, and the story's five people are staff here too, with "
        "other clients. The agents' answers in [../AGENTS.md](../AGENTS.md) hold only for the story dataset.", "",
        "| Source | Records | Files |", "| --- | --- | --- |",
        f"| SAP SuccessFactors | {counts['SAP SuccessFactors']:,} people | `successfactors/people.csv`, `successfactors/odata/` |",
        f"| Salesforce | {counts['Salesforce']:,}: {len(accounts)} Accounts, {len(contacts)} Contacts and {len(opps)} "
        f"Opportunities ({won} won, {open_} open) | `salesforce/*.json`, `salesforce/csv/` |",
        f"| PostgreSQL | {counts['PostgreSQL']:,}: {len(payments)} `transactions` and {consultants} `consultants` | "
        "`postgresql/hhm_consulting.sql` |", "",
        "## How the records link", "",
        "- **SAP SuccessFactors to PostgreSQL:** each `consultants` row has the `employee_id` and `email` of a person "
        f"in SAP SuccessFactors. The other {len(staff) - consultants} staff, such as HR, finance and IT, are in SAP "
        "SuccessFactors only.",
        "- **PostgreSQL to Salesforce:** `consultants.client_ids` holds the Accounts whose opportunities each "
        "consultant has worked on, `transactions.client_id` the Account that paid, and `transactions.opportunity_id` "
        "the won Opportunity the payment is for, empty for a discovery workshop billed on its own.",
        "- **Within Salesforce:** every Contact and Opportunity points at its Account.",
        "- **Teams:** a lead partner and a manager from the practice pitch every opportunity, and a won engagement adds "
        "a consultant, one more from 30,000.00 and another from 80,000.00, and a business analyst from 25,000.00. Nobody works on an opportunity from before they "
        "joined, by their SAP SuccessFactors start date. Each Opportunity's Description names its lead partner.",
        "- **Payments:** each won engagement is paid in three parts (30%, 40%, 30%) or, from 50,000.00, four "
        "quarters, from a week after the win to the last day of the work. Only payments up to "
        f"{_long(ASKED)} are in, so the current clients' engagements are part paid. Clients under 40 people pay by "
        "card.", "",
        "Like the story dataset, PostgreSQL holds placeholder ids until the Salesforce import gives the real ones; the "
        "id link SQL from `salesforce/load_salesforce.py --link-sql` swaps them in, once the loader is pointed at "
        "this folder's files.", "",
        "## Questions that check the links", "",
        "| Question | Sources | Answer |", "| --- | --- | --- |",
    ] + [f"| {q} | {s} | {a} |" for q, s, a in questions(staff, accounts, opps, payments, clients)] + [
        "", "`tools/generate_full_scale.py` writes every file here, so regenerate them rather than edit them.",
    ]
    with open(out("README.md"), "w") as fh:
        fh.write("\n".join(lines) + "\n")


def main():
    names = _names()
    staff = build_staff(names)
    accounts, contacts = build_clients(names)
    opps = plan_opportunities(accounts)
    staff_teams(opps, staff)
    describe(opps, accounts, contacts)
    payments = build_payments(opps, accounts)
    clients = client_ids(staff, opps)
    counts = check(staff, accounts, contacts, opps, payments, clients)
    write_salesforce(accounts, contacts, opps)
    write_postgresql(staff, accounts, opps, payments, clients)
    write_successfactors(staff)
    write_readme(counts, staff, accounts, contacts, opps, payments, clients)
    for source, n in counts.items():
        print(f"{source}: {n} records")
    print(f"Wrote {os.path.relpath(ROOT, os.getcwd())}/.")


if __name__ == "__main__":
    main()
