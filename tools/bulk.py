"""The 400 background Salesforce records that take the dataset from 100 to 500: 75 more companies, 145
contacts and 180 engagements.

They are past clients and prospects, and every engagement is closed (won or lost) between 2022 and
October 2026, so none of the agents' answers changes: nothing is won in November 2026, nothing joins the
open pipeline, and no date falls in the next 10 days. They are worked out from the lists below by
position, with no randomness, so the same records come out every time.
"""

from datetime import date, timedelta

# (name, industry, type, employees). The first 50 are past clients, the last 25 prospects. Industries are
# Salesforce's standard values.
COMPANIES = [
    ("Kettlebrook Dairy", "Food & Beverage", 85), ("Sablewood Joinery", "Construction", 40),
    ("Halberd Freight", "Transportation", 310), ("Wrenmoor Garden Supplies", "Retail", 64),
    ("Cinderfield Ceramics", "Manufacturing", 120), ("Pippin & Vale Grocers", "Retail", 210),
    ("Thistledown Textiles", "Apparel", 95), ("Lanternfish Seafoods", "Food & Beverage", 140),
    ("Copperkettle Cafés", "Food & Beverage", 48), ("Ridgeback Haulage", "Transportation", 175),
    ("Orchard Lane Cider", "Food & Beverage", 30), ("Falconer Print Works", "Media", 55),
    ("Bellwether Events", "Hospitality", 36), ("Quietwater Inns", "Hospitality", 260),
    ("Ironvale Fabrication", "Manufacturing", 150), ("Meadowlark Nurseries", "Agriculture", 70),
    ("Tallis Bicycle Works", "Manufacturing", 45), ("Greenfinch Grocers", "Retail", 130),
    ("Brackenridge Builders", "Construction", 90), ("Harbinger Marine", "Shipping", 200),
    ("Silverlark Studios", "Entertainment", 25), ("Fellwalker Outfitters", "Apparel", 58),
    ("Bramblegate Farms", "Agriculture", 60), ("Kiln & Copper Pottery", "Manufacturing", 22),
    ("Cobblestone Bakeries", "Food & Beverage", 110), ("Waymark Coaches", "Transportation", 140),
    ("Hollin Brewing", "Food & Beverage", 42), ("Starling Sound", "Entertainment", 18),
    ("Driftwood Holidays", "Hospitality", 75), ("Larchfield Timber", "Manufacturing", 160),
    ("Quarrystone Paving", "Construction", 85), ("Vantage Signworks", "Manufacturing", 34),
    ("Rushbank Rowing Club", "Recreation", 20), ("Summit Climbing Centres", "Recreation", 65),
    ("Gilded Spoon Catering", "Hospitality", 50), ("Mosaic Tileworks", "Manufacturing", 38),
    ("Elmhollow Learning Trust", "Education", 280), ("Hearthstone Stoves", "Manufacturing", 72),
    ("Paddock & Plough Feeds", "Agriculture", 55), ("Seaglass Ferries", "Transportation", 190),
    ("Wildflower Florists", "Retail", 16), ("Tinker's Lane Toys", "Retail", 28),
    ("Goldcrest Cleaning Co.", "Other", 140), ("Ashmere Packaging", "Manufacturing", 115),
    ("Skylark Leisure Centres", "Recreation", 180), ("Foxglove Fabrics", "Apparel", 40),
    ("Clearbrook Water Co.", "Utilities", 230), ("Windspire Energy", "Energy", 95),
    ("Granite & Oak Kitchens", "Manufacturing", 60), ("Blue Heron Theatres", "Entertainment", 80),
    # Prospects
    ("Pinecone Camping Co.", "Recreation", 24), ("Saltcote Smokehouse", "Food & Beverage", 26),
    ("Hedgerow Hampers", "Retail", 19), ("Ravenstone Logistics", "Transportation", 230),
    ("Lindenleaf Tea Rooms", "Hospitality", 22), ("Coppice Furniture", "Manufacturing", 48),
    ("Marlstone Builders", "Construction", 70), ("Seabird Sailing School", "Education", 14),
    ("Thimble & Thread Alterations", "Apparel", 12), ("Highfold Dairies", "Agriculture", 95),
    ("Brightwater Laundries", "Other", 60), ("Oakleaf Removals", "Transportation", 45),
    ("Merlin Print Studio", "Media", 15), ("Gatehouse Gyms", "Recreation", 110),
    ("Cloverfield Creamery", "Food & Beverage", 38), ("Stonechat Interiors", "Retail", 27),
    ("Tidemark Engineering", "Engineering", 135), ("Cresting Wave Surf Shop", "Retail", 11),
    ("Fieldmouse Nurseries", "Education", 40), ("Primrose Wedding Venues", "Hospitality", 33),
    ("Anvil & Forge Metalworks", "Manufacturing", 52), ("Wayfarer Hostels", "Hospitality", 68),
    ("Honeycomb Bakehouse", "Food & Beverage", 21), ("Greystone Quarries", "Construction", 125),
    ("Lighthouse Radio", "Communications", 30),
]
PAST_CLIENTS = 50

FIRST = ["Abigail", "Ahmed", "Alice", "Andre", "Beatrice", "Bilal", "Camille", "Carlos", "Chloe", "Connor",
         "Daria", "Diego", "Eleanor", "Emeka", "Esther", "Fatima", "Florian", "Gemma", "Hamza", "Harriet",
         "Imogen", "Isaac", "Jasmine", "Jonas", "Keira", "Kofi", "Leila", "Lucas", "Mabel", "Marco",
         "Nadia", "Niall", "Olivia", "Oscar", "Petra", "Quentin", "Rhea", "Rory", "Saanvi", "Theo"]
LAST = ["Abbott", "Achebe", "Bergstrom", "Bishop", "Caldwell", "Castillo", "Dalton", "Dubois", "Ellison",
        "Eze", "Farrow", "Fischer", "Gallagher", "Garcia", "Hadley", "Hakimi", "Ingram", "Iversen", "Jensen",
        "Joshi", "Keane", "Kowalski", "Lambert", "Lindqvist", "Madsen", "Moreno", "Nakamura", "Novak",
        "Oduya", "Osei", "Pearce", "Petrov", "Quinn", "Rahman", "Rivera", "Sato", "Sinclair", "Sorensen",
        "Tanaka", "Thorne", "Underwood", "Vasquez", "Varga", "Wainwright", "Whitlock", "Wolfe", "Yilmaz",
        "Young", "Zamora", "Zielinski", "Ashby", "Brennan", "Crowley", "Devlin", "Everett", "Fairbank",
        "Goodwin", "Holloway", "Kerr", "Lowell"]
LEAD_TITLES = ["Managing Director", "Owner", "Chief Executive", "Operations Director", "General Manager"]
SECOND_TITLES = ["Finance Manager", "HR Manager", "Operations Manager", "Head of Sales", "Finance Director"]

# The services each practice area sells, and who leads it.
PRACTICES = [
    ("Daniel Okafor", ["cost review", "process review", "warehouse layout", "scheduling review", "workflow redesign",
                       "procurement review"]),
    ("Sara Lindgren", ["growth plan", "pricing review", "new markets plan", "expansion plan", "online sales plan",
                       "brand repositioning"]),
    ("Mateo Silva", ["team structure review", "staffing model", "leadership review", "rota review",
                     "onboarding redesign", "roles and grades review"]),
]
LOST = ["Lost on price.", "Lost to another firm.", "The client chose to do it in-house.", "Put on hold by the client.",
        "Lost on timing."]
SOURCES = ["Web", "Phone Inquiry", "Partner Referral"]
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
          "November", "December"]
FIRST_CLOSE, LAST_CLOSE = date(2022, 1, 10), date(2026, 10, 23)


def _domain(name):
    return "".join(ch for ch in name.lower() if ch.isalpha()) + ".example"


def build(first_code):
    """The companies (CLIENTS rows), their second contacts (MORE_CONTACTS rows), their engagements
    (ENGAGEMENTS rows), the lead source of each engagement, and each company's head count, for client
    codes from first_code onwards."""
    clients, more, engagements, sources, employees = [], [], [], {}, {}
    people = 0
    for i, (name, industry, size) in enumerate(COMPANIES):
        code = "001A%02d" % (first_code + i)
        kind = "Customer - Direct" if i < PAST_CLIENTS else "Prospect"
        first, last = FIRST[people % len(FIRST)], LAST[(people * 7 + people // len(FIRST)) % len(LAST)]
        clients.append((code, name, industry, kind, first, last, LEAD_TITLES[i % len(LEAD_TITLES)], _domain(name)))
        people += 1
        if i < 70:
            first, last = FIRST[people % len(FIRST)], LAST[(people * 7 + people // len(FIRST)) % len(LAST)]
            more.append((code, first, last, SECOND_TITLES[i % len(SECOND_TITLES)]))
            people += 1
        employees[code] = size
    # Engagements: three for each of the first 30 companies, two for the rest. A company's engagements are
    # spaced across the years, each company a little later than the one before, so the work spreads evenly.
    plan = []
    for i in range(len(COMPANIES)):
        count = 3 if i < 30 else 2
        # Past clients and prospects each spread over the whole range, so wins and losses both do.
        place = (i + 0.5) / PAST_CLIENTS if i < PAST_CLIENTS else (i - PAST_CLIENTS + 0.5) / (len(COMPANIES) - PAST_CLIENTS)
        plan += [((k + place) / count, i, k) for k in range(count)]
    span = (LAST_CLOSE - FIRST_CLOSE).days
    for j, (when, i, k) in enumerate(sorted(plan)):
        name, _, size = COMPANIES[i]
        code = clients[i][0]
        close = FIRST_CLOSE + timedelta(days=round(span * when))
        consultant, services = PRACTICES[(i + k) % 3]
        service = services[(i * 2 + k) % len(services)]
        amount = 6000 + (size * 40 + j * 1700) % 22000 // 500 * 500
        if _won(i, k):
            done = close + timedelta(days=75 + (j % 3) * 30)
            status = (f"Completed in {MONTHS[done.month - 1]} {done.year}." if done <= date(2026, 10, 31)
                      else "In progress.")
            stage = "Closed Won"
        else:
            status, stage = LOST[j % len(LOST)], "Closed Lost"
        title = f"{name}: {service}"
        engagements.append((code, title, stage, amount, close, f"{status} Consultant: {consultant}."))
        sources[title] = SOURCES[j % len(SOURCES)]
    engagements.sort(key=lambda e: (e[4], e[1]))
    return clients, more, engagements, sources, employees


def _won(i, k):
    """Prospects never won. A past client won its first engagement, and a later one unless i + k is a
    multiple of 3."""
    return i < PAST_CLIENTS and (k == 0 or (i + k) % 3 != 0)
