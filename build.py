#!/usr/bin/env python3
"""Build academies.json for the Academies app.

The whole dataset lives in this file: every category, every area, every
institution. Adding a category is a data change - append a dict to CATEGORIES
and re-run `python3 build.py`. Nothing in the app's code knows the names of
the categories.

Nearest metro: stations.json is the running DMRC network (name, lat, lon),
taken from the OpenStreetMap Delhi Metro network, with the stations DMRC lists
as closed (Burari, Jharoda Majra) removed. Distances are great-circle from the
institution's coordinate, and are labelled as such in the app.

Where an entry has no street address in the source research, it carries the
area only and no metro station at all, rather than a guessed one.
"""
import datetime
import hashlib
import json
import math
import os
import re
import urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
STATIONS = json.load(open(os.path.join(HERE, "stations.json")))

# DMRC lists these two as "Station Closed" (checked 9 Dec 2026), so they are
# never offered as a nearest station even though the structures exist.
CLOSED = {"Burari", "Jharoda Majra"}

# Reference point per area, used when an entry's own street address was never
# published. These are OpenStreetMap place points for the colony or market.
AREAS = {
    "lajpat-nagar": ("Lajpat Nagar", 28.5678, 77.2405),
    "kamla-nagar": ("Kamla Nagar", 28.6807, 77.2040),
    "karol-bagh": ("Karol Bagh", 28.6530, 77.1890),
    "kohat-enclave": ("Kohat Enclave", 28.6960, 77.1420),
    "preet-vihar": ("Preet Vihar", 28.6390, 77.2920),
    "rajouri-garden": ("Rajouri Garden", 28.6451, 77.1239),
    "janakpuri": ("Janakpuri", 28.6219, 77.0875),
    "saket": ("Saket", 28.5220, 77.2050),
    "rohini": ("Rohini", 28.7162, 77.1171),
    "satya-niketan": ("South Campus", 28.5875, 77.1690),
    "dwarka": ("Dwarka", 28.6007, 77.0429),
    "dwarka-sector-7": ("Dwarka Sector 7", 28.5851, 77.0713),
    "dwarka-sector-3": ("Dwarka Sector 3", 28.6077, 77.0403),
    "dwarka-sector-4": ("Dwarka Sector 4", 28.5923, 77.0452),
    "dwarka-sector-9": ("Dwarka Sector 9", 28.5743, 77.0653),
    # OSM has no place point for Sector 19; this is Sector 18's, one sector over. The row is
    # area-pinned with no plot number, so the point only decides which station is nearest.
    "dwarka-sector-19": ("Dwarka Sector 19", 28.5660, 77.0560),
    "dwarka-sector-8": ("Dwarka Sector 8", 28.5717, 77.0732),
    "dwarka-sector-18": ("Dwarka Sector 18", 28.5660, 77.0560),
    "dwarka-sector-23": ("Dwarka Sector 23", 28.5450, 77.0350),
    "dwarka-sector-12": ("Dwarka Sector 12", 28.5920, 77.0400),
    "dwarka-sector-6": ("Dwarka Sector 6", 28.5925, 77.0468),
    "dwarka-sector-1": ("Dwarka Sector 1", 28.5900, 77.0470),
    "vikaspuri": ("Vikaspuri", 28.6386, 77.0731),
    "najafgarh": ("Najafgarh", 28.6123, 76.9824),
    "aya-nagar": ("Aya Nagar", 28.4765, 77.1323),
    "gtb-nagar": ("GTB Nagar", 28.6981, 77.2064),
    "patel-nagar": ("Patel Nagar", 28.6519, 77.1692),
    "malviya-nagar": ("Malviya Nagar", 28.5339, 77.2124),
    "vasant-kunj": ("Vasant Kunj", 28.5292, 77.1541),
    "greater-kailash": ("Greater Kailash", 28.5559, 77.2438),
    "south-extension": ("South Extension", 28.5681, 77.2222),
    "shivalik": ("Shivalik", 28.5354, 77.2081),
    "punjabi-bagh": ("Punjabi Bagh", 28.6689, 77.1325),
    "model-town": ("Model Town", 28.7073, 77.1885),
    "vishal-enclave": ("Vishal Enclave", 28.6489, 77.1189),
    "pandav-nagar": ("Pandav Nagar", 28.6196, 77.2830),
    "shahdara": ("Shahdara", 28.6773, 77.2903),
    "nangloi": ("Nangloi", 28.6787, 77.0672),
    "laxmi-nagar": ("Laxmi Nagar", 28.6360, 77.2751),
    "prashant-vihar": ("Prashant Vihar", 28.7106, 77.1367),
    "dheerpur": ("Dheerpur", 28.7177, 77.2124),
    "connaught-place": ("Connaught Place", 28.6318, 77.2194),
    "mangolpuri": ("Mangolpuri", 28.6837, 77.0915),
    "siri-fort": ("Siri Fort", 28.5521, 77.2247),
    "jahangirpuri": ("Jahangirpuri", 28.7255, 77.1610),
    "mori-gate": ("Mori Gate", 28.6642, 77.2237),
    "hastsal": ("Hastsal", 28.6360, 77.0488),
    "mayur-vihar": ("Mayur Vihar", 28.6099, 77.2926),
    "aerocity": ("Aerocity", 28.5480, 77.1212),
    "nehru-place": ("Nehru Place", 28.5500, 77.2530),
    "barakhamba-road": ("Barakhamba Road", 28.6300, 77.2243),
    "shakti-nagar": ("Shakti Nagar", 28.6806, 77.1952),
    "nirman-vihar": ("Nirman Vihar", 28.6366, 77.2868),
    "pusa": ("Pusa", 28.6364, 77.1596),
    "chanakyapuri": ("Chanakyapuri", 28.5985, 77.1790),
    "sham-nath-marg": ("Sham Nath Marg", 28.6880, 77.2190),
    "mohan-cooperative": ("Mohan Cooperative", 28.5185, 77.2895),
    "meenakshi-garden": ("Meenakshi Garden", 28.6392, 77.1048),
    "kapashera": ("Kapashera", 28.5273, 77.0823),
    "vishnu-garden": ("Vishnu Garden", 28.6524, 77.1001),
    "okhla-phase-2": ("Okhla Phase 2", 28.5366, 77.2756),
    "ramesh-nagar": ("Ramesh Nagar", 28.6502, 77.1343),
    "kalkaji": ("Kalkaji", 28.5469, 77.2588),
    "badarpur": ("Badarpur", 28.4942, 77.3069),
    "narela": ("Narela", 28.8426, 77.0918),
    "bawana": ("Bawana", 28.7997, 77.0329),
    "burari": ("Burari", 28.7539, 77.1948),
    "moti-bagh": ("Moti Bagh", 28.5819, 77.1728),
    "kingsway-camp": ("Kingsway Camp", 28.6988, 77.2047),
    "guru-nanak-pura": ("Guru Nanak Pura", 28.6340, 77.2760),
    "new-krishna-park": ("New Krishna Park", 28.6304, 77.0756),
    "pusa-road": ("Pusa Road", 28.6428, 77.1791),
    "najafgarh-road": ("Najafgarh Road", 28.6374, 77.0982),
    "palam-village": ("Palam Village", 28.5919, 77.0828),
    "sadh-nagar": ("Sadh Nagar", 28.5880, 77.0920),
    "mahavir-enclave": ("Mahavir Enclave", 28.6000, 77.0790),
    "chanderlok": ("Chanderlok", 28.6745, 77.2835),
    "tejab-mill": ("Tejab Mill Chowk", 28.6728, 77.2880),
    "south-east-delhi": ("South East Delhi", 28.5600, 77.2700),
    "central-delhi": ("Central Delhi", 28.6448, 77.2167),
    "rohini-sector-10": ("Rohini Sector 10", 28.7200, 77.1130),
    "rohini-sector-5": ("Rohini Sector 5", 28.7186, 77.1090),
    "rohini-sector-7": ("Rohini Sector 7", 28.7076, 77.1172),
    "rohini-sector-8c": ("Rohini Sector 8C", 28.7076, 77.1260),
    "rohini-sector-15": ("Rohini Sector 15", 28.7368, 77.1292),
    "rohini-sector-22": ("Rohini Sector 22", 28.7177, 77.0642),
    "mayur-vihar-it": ("Mayur Vihar", 28.6099, 77.2926),
    "defence-colony": ("Defence Colony", 28.5720, 77.2280),
    "hauz-khas": ("Hauz Khas", 28.5490, 77.2000),
    "paschim-vihar": ("Paschim Vihar", 28.6670, 77.1050),
    "west-delhi": ("West Delhi", 28.6600, 77.1000),
    "greater-noida": ("Greater Noida", 28.4720, 77.5040),
    "noida-sector-62": ("Noida Sector 62", 28.6280, 77.3650),
    "chhatarpur": ("Chhatarpur", 28.5020, 77.1770),
    "tagore-garden": ("Tagore Garden", 28.6410, 77.1140),
    "noida-sector-16a": ("Noida Sector 16A", 28.5720, 77.3560),
    "surajmal-vihar": ("Surajmal Vihar", 28.6570, 77.3020),
    "tilak-nagar": ("Tilak Nagar", 28.6380, 77.0960),
    "mehrauli": ("Mehrauli", 28.5210, 77.1790),
    "ito": ("ITO", 28.6285, 77.2410),
    "north-campus": ("North Campus", 28.6890, 77.2120),
    "gautam-nagar": ("Gautam Nagar", 28.5580, 77.2070),
    "netaji-subhash-place": ("Netaji Subhash Place", 28.6940, 77.1520),
    "mandi-house": ("Mandi House", 28.6258, 77.2345),
    "safdarjung-enclave": ("Safdarjung Enclave", 28.5600, 77.1900),
    "jamia-nagar": ("Jamia Nagar", 28.5620, 77.2800),
    "kashmere-gate": ("Kashmere Gate", 28.6675, 77.2280),
    "pitampura": ("Pitampura", 28.6940, 77.1310),
    "daya-basti": ("Daya Basti", 28.6680, 77.1830),
    "jhandewalan": ("Jhandewalan", 28.6446, 77.1998),
    "west-patel-nagar": ("West Patel Nagar", 28.6512, 77.1690),
    "delhi-city": ("Delhi", 28.6448, 77.2167),
    # 1 Jan, the Sales trade. OSM place points for the colonies the new rows sit in.
    "shakarpur": ("Shakarpur", 28.6281, 77.2794),
    "motia-khan": ("Motia Khan", 28.6498, 77.2078),
    "mayur-vihar-phase-3": ("Mayur Vihar Phase 3", 28.6019, 77.3260),
    "darya-ganj": ("Daryaganj", 28.6461, 77.2430),
    "uttam-nagar": ("Uttam Nagar", 28.6215, 77.0611),
    "yamuna-vihar": ("Yamuna Vihar", 28.7004, 77.2728),
    # NCR points, used only for the employer floors that are genuinely part of the commute.
    "gurugram": ("Gurugram (NCR)", 28.4646, 77.0299),
    "gurugram-sector-54": ("Gurugram Sector 54 (NCR)", 28.4421, 77.1113),
    "raja-garden": ("Raja Garden", 28.6640, 77.1250),
}


def hav(a, b, c, d):
    R = 6371.0
    p1, p2 = math.radians(a), math.radians(c)
    dp = math.radians(c - a)
    dl = math.radians(d - b)
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * R * math.asin(math.sqrt(h))


def nearest(lat, lon):
    best = None
    for s in STATIONS:
        if s["name"] in CLOSED:
            continue
        d = hav(lat, lon, s["lat"], s["lon"])
        if best is None or d < best[1]:
            best = (s["name"], d)
    return best[0], round(best[1], 1)


# 1 Jan, main's rule: a distance is only honest when the point it was measured from is the row's own
# address. Until now a row without its own station took the nearest station to its AREA centroid and
# printed that centroid's distance beside it, so two different addresses in one sector both read
# "Palam ~1.2 km". The address itself says more than the area does, so this reads the finest locality
# the address names - a sector when it names one, else the area - and picks the station from there.
# The distance goes only where something was actually measured to the row; a station whose distance
# was invented reads as a claim about walking time that nobody made.
_SECTOR = re.compile(r'sector[\s-]*([0-9]{1,2}[a-z]?)\b', re.I)
_SECTOR_OWNERS = ('rohini', 'dwarka')

def addr_slug(r):
    """The finest area in AREAS that the row's own address names, or None."""
    addr = " ".join(x for x in (r.get("addrs") or [r.get("addr") or ""]) if x)
    if not addr:
        return None
    low = addr.lower()
    # The sector first: "Sector 7, Dwarka" names Dwarka Sector 7, and a plain "Dwarka" match on the
    # same address would throw that away and read the district centroid instead.
    m = _SECTOR.search(low)
    if m:
        num = m.group(1)
        for own in _SECTOR_OWNERS:
            if own in low:
                slug = "%s-sector-%s" % (own, num)
                if slug in AREAS:
                    return slug
    area = r.get("area") or ""
    for lab, slug in _LOC_LABELS:
        if lab and re.search(r'\b' + re.escape(lab) + r'\b', low):
            # An address naming the district the row already sits inside must not pull the row back
            # out of its sector: the row's own area is the finer statement of the two.
            if area.startswith(slug + "-"):
                return area
            return slug
    return None


_LOC_LABELS = sorted(((v[0].lower(), k) for k, v in AREAS.items()), key=lambda t: -len(t[0]))


def maps_url(name, addr, area):
    q = ", ".join(x for x in [name, addr, area, "Delhi"] if x)
    return "https://www.google.com/maps/search/?api=1&query=" + urllib.parse.quote(q)


def e(name, area, addr="", seats="", note="", station=None, km=None, basis=None,
      lat=None, lon=None, nometro=False, worth="", worth_kind="", kind="", ncr=False,
      subs=()):
    return dict(name=name, area=area, addr=addr, seats=seats, note=note,
                station=station, km=km, basis=basis, lat=lat, lon=lon,
                nometro=nometro, worth=worth, worth_kind=worth_kind, kind=kind, ncr=ncr,
                subs=list(subs))


MAKEUP = [
    e("Riya Vashist Makeup Academy & Studio", "dwarka-sector-19", "Dwarka Sector 19, New Delhi",
      note="Makeup and studio work. The academy's own contact page gives Sector 19 and no plot number, so the row is pinned to the area; the Rajouri Garden address is an office, not a teaching address."),
    # --- Lajpat Nagar: eight in one market ---
    e("Lakme Academy powered by Aptech", "lajpat-nagar",
      "A-47, 2nd floor, A Block, Veer Savarkar Marg, above Kotak Mahindra Bank",
      note="Certificate to 1-year, plus an International Pathway Program. B&WSSC job-role courses; CIDESCO-approved at select centres."),
    e("Orane International", "lajpat-nagar",
      "A-22, 1st and 2nd floor, Lajpat Nagar II",
      note="3-week makeup certificate up to a 2-year Masters in Cosmetology. B&WSSC-aligned, CIDESCO-endorsed, NSDC partner."),
    e("VLCC School of Beauty", "lajpat-nagar",
      "Plot 2, Block B, Veer Savarkar Marg, near Axis Bank, Lajpat Nagar II",
      note="Makeup artistry including media and special-effect makeup, hairdressing, aesthetics. Lists IAO, NSDC, B&WSSC and CIDESCO as certification partners."),
    e("UK International London Beauty School", "lajpat-nagar", "",
      note="Makeup, beauty, hairdressing, plus a 3-year B.Voc in Beauty and Wellness. The B.Voc names no awarding university, which it has to, so treat that degree as unverified."),
    e("Sai Academy Makeup & Hair Studio", "lajpat-nagar", "",
      note="Professional and self makeup, hair styling, effect makeup, nail art. Its 'ISO government-approved, recognised in 43 countries' line is marketing, not a qualification."),
    e("Preste Beauty Aesthetics & Institute", "lajpat-nagar", "Lajpat Nagar-1",
      note="Basic to advanced makeup, 10-day intensives. Says it is affiliated to the International Business School of Washington."),
    e("Shweta Gaur Makeup Artist / Bollywood Makeup School", "lajpat-nagar",
      "A-44, Veer Savarkar Marg, Lajpat Nagar II",
      note="Bridal, runway, permanent makeup, hair, nails. Also Preet Vihar and Noida. Says limited seats only, publishes no number."),
    e("Taran Virdi", "lajpat-nagar", "",
      seats="6-8 per batch",
      note="Studio classes in basic-to-advanced makeup and hair, bridal, glam, business. From Rs 12,000. The only private one in Lajpat Nagar that gives a real batch number."),

    # --- Lakme Academy, the other ten Delhi centres ---
    e("Lakme Academy powered by Aptech", "kamla-nagar", "UA-38, Bungalow Road, above KFC"),
    e("Lakme Academy powered by Aptech", "karol-bagh", "174-175, Rajendra Bhawan, Pusa Road"),
    e("Lakme Academy powered by Aptech", "kohat-enclave", "368, Kohat Enclave"),
    e("Lakme Academy powered by Aptech", "preet-vihar", "4, Park End, Vikas Marg"),
    e("Lakme Academy powered by Aptech", "rajouri-garden", "J-1/162D, Najafgarh Road"),
    e("Lakme Academy powered by Aptech", "new-krishna-park", "C2, New Krishna Park, next to Janakpuri West metro"),
    e("Lakme Academy powered by Aptech", "saket", ""),
    e("Lakme Academy powered by Aptech", "rohini-sector-10", "Sector 10, Rohini"),
    e("Lakme Academy powered by Aptech", "satya-niketan", "Satya Niketan, South Campus"),
    e("Lakme Academy powered by Aptech", "dwarka-sector-12", "Sector 12B, Dwarka"),

    # --- Orane International, the other thirteen Delhi addresses ---
    e("Orane International", "kamla-nagar", ""),
    e("Orane International", "kingsway-camp", "Kingsway Camp, GTB Nagar"),
    e("Orane International", "patel-nagar", "West Patel Road, Patel Nagar"),
    e("Orane International", "kohat-enclave", "Kohat Enclave, Pitampura"),
    e("Orane International", "preet-vihar", "C-51, Preet Vihar"),
    e("Orane International", "rajouri-garden", "F-137, Rajouri Garden"),
    e("Orane International", "rajouri-garden", "A-11, Rajouri Garden"),
    e("Orane International", "malviya-nagar", "12/168, Block E, Malviya Nagar"),
    e("Orane International", "vasant-kunj", "Masoodpur, Vasant Kunj"),
    e("Orane International", "dwarka-sector-12", "Sector 12B, Dwarka"),
    e("Orane International", "vikaspuri", ""),
    e("Orane International", "najafgarh", ""),
    e("Orane International", "aya-nagar", ""),

    # --- VLCC, the other five ---
    e("VLCC School of Beauty", "preet-vihar", "3rd floor, Vikas Marg, Preet Vihar"),
    e("VLCC School of Beauty", "malviya-nagar", "E2/7, Malviya Nagar"),
    e("VLCC School of Beauty", "kohat-enclave", "Pitampura"),
    e("VLCC School of Beauty", "dwarka", "C1/713E, Palam Extension, Sector 7, Shiksha Bharti School Road, above Yes Bank"),
    e("VLCC School of Beauty", "kamla-nagar", "Kamla Nagar"),

    # --- the rest of the chains ---
    e("Jawed Habib Academy", "prashant-vihar", "Fun City Mall, Prashant Vihar / Rohini",
      note="Hair-led chain that also runs makeup, nail and beauty classes."),
    e("Jawed Habib Academy", "laxmi-nagar", "65-A, near Nirman Vihar metro"),
    e("Toni&Guy Academy", "greater-kailash", "M-11, 3rd floor, M Block Market, Greater Kailash-2",
      note="Hair only, no makeup track."),

    # --- the government route ---
    e("Delhi Govt ITI, Mangolpuri", "mangolpuri", "", seats="48",
      note="Cosmetology trade, 1 year, NSQF Level 3.5, NCVT-affiliated, 10th pass, girls only. Published intake for 2025-26."),
    e("Delhi Govt ITI, Siri Fort", "siri-fort", "", seats="48",
      note="Cosmetology trade, 1 year, NCVT-affiliated, 10th pass, girls only."),
    e("Delhi Govt ITI, Jahangirpuri", "jahangirpuri", "", seats="48",
      note="Cosmetology trade, 1 year, NCVT-affiliated, 10th pass, girls only."),
    e("Delhi Govt ITI, Mori Gate", "mori-gate", "", seats="72",
      note="Cosmetology trade, 1 year, NCVT-affiliated, 10th pass, girls only."),
    e("Delhi Govt ITI, Hastsal", "hastsal", "", seats="48",
      note="Cosmetology trade, 1 year, NCVT-affiliated, 10th pass, girls only."),
    e("Delhi Govt ITI, Mayur Vihar", "mayur-vihar", "", seats="48",
      note="Cosmetology trade, 1 year, NCVT-affiliated, 10th pass, girls only."),
    e("DSEU, Sir CV Raman campus", "dheerpur", "Dheerpur campus", seats="60",
      note="UG Diploma in Beauty and Wellness, 2 years, Delhi government state university. Seat count and the roughly Rs 4 lakh fee come from an aggregator, so treat them as reported, not official."),
    e("New Delhi YMCA IFTD", "connaught-place", "",
      note="3-month Art of Make Up certificate and 6-month Make Up Artistry certificate, 10th pass, roughly Rs 17,000 to 29,000."),

    # --- independents ---
    e("Blossom Kochhar College of Creative Arts & Design", "greater-kailash",
      "R-67, Hansraj Gupta Road, Greater Kailash-1",
      note="Trains for CIDESCO, IMA London, VTCT and ITEC. The strongest recognition claim of any independent on the list."),
    e("The Red Fox Makeup Academy", "rajouri-garden", "",
      note="Pro makeup mastery, advanced hairstyling, nail art, self makeup. 'London-accredited' is unverified."),
    e("iForever International Academy", "preet-vihar", "G85, Preet Vihar, near Preet Vihar metro",
      seats="8 per batch",
      note="50-plus courses across makeup, hair, beauty therapy, lashes, nails. Training on paying clients from week two."),
    e("Parul Garg Makeup Academy", "moti-bagh", "", nometro=True,
      note="20-class professional makeup and hair, Rs 50,000 with kit. Listings put the Delhi studio at Moti Bagh or Anand Niketan, but the academy's own contact page gives only its Gurgaon address, so the Delhi address is unpinned."),
    e("London Beauty Academy", "south-extension", "F-38, 2nd floor, South Extension Part-1",
      note="On B&WSSC's empanelled list for South Delhi, valid to Feb 2027. Endorsement claims from BPRO and HABIA."),
    e("US International Beauty School", "rajouri-garden", "",
      note="On B&WSSC's empanelled list, active to June 2028."),
    e("SkillUp Pace", "rajouri-garden", "", note="Two centres: Rajouri Garden and Vikaspuri. On B&WSSC's empanelled list."),
    e("SkillUp Pace", "vikaspuri", "", note="Second centre."),
    e("Keywest Academy", "central-delhi", "Building 63, 1st floor", nometro=True,
      note="Makeup levels 1-2, hair, nails; courses from 2 days to 1 year, weekend batches. The street address was cut off on the page the research read."),
    e("Pachouli School of Aesthetics, Nutrition and Wellness", "shivalik",
      "A-13, Geetanjali Marg, Shivalik",
      note="Beauty, aesthetics, nutrition, advanced makeup artistry. Publishes syllabus, credits, class structure and fees per programme."),
    e("Pachouli School of Aesthetics", "punjabi-bagh", "", note="Branch centre."),
    e("Pachouli School of Aesthetics", "model-town", "", note="Branch centre."),
    e("Pachouli School of Aesthetics", "karol-bagh", "", note="Branch centre."),
    e("LA International Makeup Academy", "vishal-enclave", "2nd floor, A6, Vishal Enclave",
      note="Makeup, hair, nails, skincare."),
    e("PD Beauty Academy", "rohini", "", note="1-month and 3-month makeup courses plus beauty courses, run inside a working salon."),
    e("MBJ Makeup Studio and Salon", "janakpuri", ""),
    e("International Beauty Academy", "pandav-nagar", "B-8, Pandav Nagar",
      note="Thin web presence. Included for area coverage, not recommended."),
    e("Swiss School of Beauty", "rohini", "", note="Small chain with a Rohini and a Dwarka branch. Markets 'recognised courses' without saying recognised by whom."),
    e("Swiss School of Beauty", "dwarka", "", note="Second branch."),
    e("M CLAP Hair, Beauty & Makeup Academy", "tejab-mill", "Tejab Mill chowk, near Shahdara metro",
      note="Hair, beauty, makeup."),
    e("Nanak Training Institute", "chanderlok", "566, Nanak Bhawan, Chanderlok, Shahdara",
      note="A general vocational institute, not a beauty specialist: beauty culture and wellness plus a makeup artist programme alongside computer and tailoring courses."),
    e("Shivani Makeovers", "dwarka", "", note="Professional makeup, hair styling, self-makeup, bridal."),
    e("Ragini Makeovers (RK)", "nangloi", "", note="Makeup, hairstyling, nail art; short-term and diploma formats, bridal and editorial."),
    e("K2N Beauty Lounge & Academy", "rohini", "", note="A salon that also teaches. Thin web presence."),
]


CABIN = [
    e("Royal Institute of Advanced Studies", "dwarka-sector-4",
      "S-5-6, Manish Twin Plaza, 2nd Floor, Sector 4, Dwarka, New Delhi 110075",
      note="Cabin crew training at the same campus as its hotel management courses."),
    # --- Frankfinn, four Delhi centres from its own location guide ---
    e("Frankfinn Institute of Air Hostess Training", "vishal-enclave", "A-16, Vishal Enclave, Rajouri Garden",
      note="Aviation and hospitality services, cabin crew, ground services. 11 months typical, 2 hours a day. Trading since 1993."),
    e("Frankfinn Institute of Air Hostess Training", "nirman-vihar", "E-354, near Nirman Vihar metro gate 2",
      note="Older listings showing a Laxmi Nagar centre are stale; this is the current one."),
    e("Frankfinn Institute of Air Hostess Training", "shakti-nagar", "28/6, Nangia Park Chowk, Shakti Nagar"),
    e("Frankfinn Institute of Air Hostess Training", "south-extension", "M-3, 2nd floor, South Extension Part 2, above Kotak",
      note="Registered office is at Janakpuri."),

    # --- Aptech Aviation ---
    e("Aptech Aviation Academy", "janakpuri", "B1/637, near Janakpuri East metro, pillar 563",
      note="Certified Professional in Cabin Crew Services, plus a separate ground staff certification."),
    e("Aptech Aviation Academy", "rajouri-garden", "A-1, Ring Road, Rajouri Garden"),
    e("Aptech Aviation Academy", "preet-vihar", "81, Defence Enclave, Vikas Marg"),

    # --- the one that also recruits ---
    e("TNC Aviation", "aerocity", "Worldmark 1, Aerocity",
      note="Also recruits cabin crew for airlines, so it sits closer to hiring than the rest of this list. Worth calling first for that reason."),
    e("TNC Aviation", "nehru-place", "Nehru Place office", note="Second office."),

    # --- Lajpat Nagar and South Ex ---
    e("Tritya Air Hostess Academy (TAHA)", "south-extension", "G-5, South Extension Part 1, opposite South Ex metro gate 2",
      note="Cabin crew, air hostess, ground staff, airport and aviation management, travel and tourism. This is the address the academy publishes on both its home page and its contact page, opposite South Ex metro gate 2. A Lajpat Nagar address carried in directory listings was checked against those pages and dropped: the academy never mentions it."),
    e("Skylark Institute of Travel", "lajpat-nagar", "C-1/108, Lajpat Nagar 1",
      note="Air hostess and cabin crew, airfares and ticketing, travel and tourism, hospitality. 4-month aviation and tourism course, 5 days a week, 12th pass."),
    e("Alroz Aviation", "lajpat-nagar", "B-113, Lajpat Nagar 1, 1st floor",
      note="Unusually straight on its own site: says batch dates and a placement report are not published, and that employment depends on the employer's selection."),
    e("Delhi Air Hostess Academy", "lajpat-nagar", "O-13, 3rd floor, Lajpat Nagar II",
      note="Air hostess 11 months, cabin crew 18 months, ground staff 5 months."),
    e("Delhi Air Hostess Academy", "dwarka-sector-7", "E-1081, Ramphal Chowk, Sector 7, Dwarka"),
    e("Camrin Airhostess", "south-extension", "G-10, South Extension Part 1",
      note="Certificate 11 months, advanced certificate 6 months, ground services 6 months."),
    e("Air Grace Aviation Academy", "barakhamba-road", "514 and 208, New Delhi House, Barakhamba Road",
      note="Mostly ticketing and travel: Amadeus and Galileo, IATA fares and BSP, visa, travel and tourism, plus air hostess training."),

    # --- Dwarka and west Delhi ---
    e("Vision Institute of Aviation", "dwarka-sector-7", "F-647, Palam Extension, Sector 7",
      seats="30 per track per year",
      note="Cabin crew 1 year over 2 semesters, plus DGCA CAR-66 AME, which is genuinely regulated. The only published intake number on this list."),
    e("Ambiance Fly Institute", "dwarka-sector-7", "2nd floor, Plot 160, Palam Extension, Sector 7"),
    e("Airborne Aviation Academy", "dwarka-sector-7", "E-549, 2nd floor, Ramphal Chowk, Sector 7",
      note="Cabin crew 12 weeks, Rs 54,000 published, Class 12 any stream. Its own material states there is no DGCA exam for cabin crew, which is the most honest page in this sector."),
    e("CITA Aviation Academy", "dwarka-sector-23", "Mahadev Tower, A-1/17/1, Sector 23B, opposite Yashobhoomi"),
    e("Future Aviation Institute", "dwarka-sector-18", "Sector 18, Dwarka",
      note="Carries DGCA recognised, govt approved, IATA affiliated, ISO 9001:2015 and Skill India Partner badges. None of them could be verified."),
    e("Alaska Aviation Academy", "palam-village", "WZ-303, Palam Village"),
    e("Alaska Aviation Academy", "palam-village", "WZ-871A, Bata Chowk, Palam Village"),
    e("Alaska Aviation Academy", "dwarka-sector-7", "B-173, Palam Extension, Ramphal Chowk, Sector 7"),
    e("YKG Aviation Academy", "dwarka-sector-1", "RZ-9, 2nd floor, Palam Vihar, Sector 6, Dwarka",
      note="IATA-aligned courses; claims to be an IATA Authorised Training Centre, which is checkable on IATA's own centre list and was not checked."),
    e("International Cabin Crew Academy (ITNL)", "dwarka-sector-8", "Plot 3 and 4, Bagdola Village Extension, Sector 8",
      note="Publishes upcoming batch start dates."),
    e("Airolus Academy", "dwarka-sector-8", "Bagdola, Sector 8, Dwarka",
      note="Has pages for Laxmi Nagar, Karol Bagh and Uttam Nagar East, but the address on every one is Dwarka. Those are search pages, not branches."),
    e("Fly AIA", "sadh-nagar", "WZ-194, Sadh Nagar, Palam Colony"),
    e("Fly AIA", "dwarka-sector-1", "Shop 2, Sector 1, Dwarka"),
    e("Skylynn Aviation", "mahavir-enclave", "E-9, Mahavir Enclave Part 1",
      note="Says a 1:8 mentor ratio and limited seats per batch, but publishes no number."),
    e("Flywings (fwstc)", "dwarka", "Dwarka campus", note="Second campus in Gurgaon."),

    # --- north, east, Janakpuri ---
    e("Flying Queen Air Hostess Academy", "kohat-enclave", "Pitampura",
      note="Its site is keyword-stuffed with Rohini, Shalimar Bagh, Karol Bagh and Laxmi Nagar; those are search bait, not branches."),
    e("IGIA India", "janakpuri", "A-1/175, Janakpuri West, Najafgarh Road, opposite metro pillar 612",
      station="Janakpuri West", basis="address",
      note="Cabin crew, airport ground management, air ticketing and pilot ground classes. Publishes its next cabin crew batch start date."),
    e("CEA Aviation", "laxmi-nagar", "H-58, upper ground floor, Main Vikas Marg, near metro pillar 37"),

    # --- the two handled with care ---
    e("Airborne Airhostess Academy", "central-delhi", "", nometro=True,
      note="A different brand from Airborne Aviation. Its 250 figure is classroom capacity, not intake. Listed so it is not confused with the Dwarka one, not as a place to send anyone."),
]

HOTEL = [
    # --- government-run ---
    e("IHM Pusa", "pusa", "Library Avenue, Pusa",
      seats="120 food production, 120 bakery, 60 F&B service",
      note="Ministry of Tourism's flagship, NCHMCT-affiliated, certificate issued by NCHMCT. 18-month diplomas plus craft certificates. Its brochure is the only placement document on this whole list that can be checked: it names the hotels that took its students for industrial training, with student counts."),
    e("Delhi Institute of Hotel Management & Catering Technology (DIHM&CT)", "lajpat-nagar",
      "Lajpat Nagar IV, near LSR",
      seats="48 food production, 48 bakery, 24 front office, 24 F&B service",
      note="Delhi government's own institute, the old Food Craft Institute. 18-month trade diplomas affiliated to Delhi's Board of Technical Education; one year in the institute plus six months industrial training. Also runs the JNU B.Sc from 2023-24."),
    e("IHM Ashok", "chanakyapuri", "Inside Hotel Samrat, Chanakyapuri",
      note="The only PSU institute, under ITDC and the Ministry of Tourism. B.Sc through NCHMCT-JEE; one-year diplomas in food production and in bakery under NIOS. Training kitchen, model restaurant and front-office lab on site, inside a working hotel."),

    # --- run by a hotel group or an industry body ---
    e("The Oberoi Centre of Learning and Development (OCLD)", "sham-nath-marg", "7, Sham Nath Marg",
      note="The Oberoi Group's own school. Three-year STEP for Class XII passers aged 18-20, with an IGNOU Bachelor's in Tourism Studies, the group paying IGNOU fees, accommodation, meals, uniform and a monthly allowance. Selection by assessment, applications February to April."),
    e("CII Institute of Hospitality", "chanakyapuri", "Delhi delivery at ITC Maurya, Chanakyapuri",
      note="CII with EHL Lausanne: 18-month Swiss VET professional diploma taught inside ITC, IHCL and Hyatt hotels. Main campus is Gurugram, so confirm the current Delhi batch before treating it as a Delhi seat."),

    # --- independents ---
    e("IIHM Delhi", "mohan-cooperative", "B-2/70, Mohan Cooperative Industrial Estate, Mathura Road",
      note="Private, since 1994, own entrance test (eCHAT). Degree, diploma and certificate routes from six months up."),
    e("Indian Hotel Academy (IHA)", "meenakshi-garden", "112A, Meenakshi Garden, Najafgarh Road, Subhash Nagar",
      note="Three-year degree, one-year diploma, six-month and three-month courses. NSDC training partner and THSC-affiliated, so its certificate carries a sector skill council name."),
    e("Indian Hotel Academy (IHA)", "vasant-kunj", "Vasant Vihar campus", note="Second campus."),
    e("The Hotel School (THS)", "kapashera", "989, near Oberoi Farm, Kapashera",
      note="Fifteen years in, next to the Aerocity hotel cluster. Diploma, degree and certificate levels."),
    e("Institute of Bakery & Culinary Arts (IBCA)", "new-krishna-park", "C-6/7, New Krishna Park, Vikaspuri",
      note="The bakery specialist: 4, 9, 12 and 18-month bakery and pastry diplomas plus culinary. Approved CTH (UK) teaching centre, City & Guilds certification claimed."),
    e("Institute of Bakery & Culinary Arts (IBCA)", "vikaspuri", "DDA Flats, Vikaspuri", note="Second branch."),
    e("Kalakriti Academy", "vishnu-garden", "M-5 and 6, Shayam Nagar, Vishnu Garden, near Subhash Nagar metro",
      note="One-year diploma covering food production, F&B service, front office and housekeeping, five months of it industrial training."),
    e("Delhi Institute of Hotel Management & Tourism (DIHMT)", "guru-nanak-pura",
      "A-1/89, Raja Tower, Guru Nanak Pura, Laxmi Nagar",
      note="Diploma in hotel management and catering technology, two-year advanced diploma after Class 10, separate diplomas in food production and F&B service."),
    e("TSL Institute", "dwarka-sector-3", "K-1 Rajapuri Crossing, Sector 3, Dwarka, New Delhi 110059",
      note="Hotel management diplomas and certificates run from this campus."),
    e("Royal Institute of Advanced Studies", "dwarka-sector-4",
      "S-5-6, Manish Twin Plaza, 2nd Floor, Sector 4, Dwarka, New Delhi 110075",
      note="Cabin crew and hotel management from one campus; the same address also teaches media and travel and tourism, which are cross-linked rather than counted again."),
    e("LBIIHM (Lakshya Bhartee Institute of International Hotel Management)", "rohini", "Rohini",
      note="Degree and diploma in hotel management; culinary competition results on its record."),
    e("British IHM", "nirman-vihar", "Nirman Vihar centre",
      note="Diploma, degree and a six-month certificate in hotel operations. Advertises a 100% placement guarantee, unverified."),
    e("British IHM", "patel-nagar", "Patel Nagar centre"),
    e("British IHM", "rohini", "C-9/8, Bhagwan Mahavir Marg, Pocket 9, Sector 8C, Rohini, Delhi 110085",
      station="Rohini East", km=0.4, basis="walk"),
    e("ABHI Institute of Hotel Management", "dwarka-sector-7", "E-1065, Palam Extension, Sector 7, Dwarka",
      note="Since 2008. Degree and diploma with international internships. Advertises 100% placement, unverified."),
    e("Edu Brain Academy", "okhla-phase-2", "A-13, FIEE Complex, Okhla Phase 2",
      note="Mainly a design and media college that also runs a one-year diploma in bakery and patisserie and an international diploma in hospitality management."),
    e("Edu Brain Academy", "ramesh-nagar", "C-134, Ramesh Nagar, Rajouri Garden", note="Second campus."),
    e("IPSM Institute of Hotel Management", "central-delhi", "", nometro=True,
      note="Six-month and one-year certificates in front office, food production, bakery and cookery, F&B service and housekeeping. The Delhi address was never pinned, so no metro is given."),
    e("Hope Institute of Hospitality Management", "central-delhi", "", nometro=True,
      note="One-year hotel management, one-year food production, 1.5-year diploma, B.Voc. Advertises a 100% job guarantee, unverified. The Delhi address was never pinned."),
    e("DHMI (run by DPMI Vocational Institute)", "central-delhi", "", nometro=True,
      note="Franchise chain with branches outside Delhi too. The Delhi branch address was not on the page the research read."),
    e("JIMS (Jagan Institute)", "rohini", "Rohini",
      note="A management college that also runs BHM, a one-year diploma and a six-month certificate; lists IHG Academy as its education partner."),
    e("Banarsidas Chandiwala Institute of Hotel Management", "kalkaji", "Kalkaji",
      note="A GGSIPU degree college, AICTE-approved and NAAC A+, that also runs short-term certificate courses. Included because it teaches the short courses; the degree side is a separate question."),
]


# Areas used only by nursing, where the area name matters for the tabs but the
# metro comes from the walking route in the source research, not from a
# coordinate of ours.
AREA_NAMES = {
    "ansari-nagar": "Ansari Nagar", "baba-kharak-singh-marg": "Baba Kharak Singh Marg",
    "delhi-cantt": "Delhi Cantt", "lok-nayak": "Lok Nayak", "dilshad-garden": "Dilshad Garden",
    "hari-nagar": "Hari Nagar", "swami-dayanand": "Swami Dayanand Hospital",
    "bara-hindu-rao": "Bara Hindu Rao", "malka-ganj": "Malka Ganj", "darya-ganj": "Darya Ganj",
    "okhla": "Okhla", "tis-hazari": "Tis Hazari", "tughlakabad": "Tughlakabad",
    "jamia-hamdard": "Jamia Hamdard", "rajinder-nagar": "Rajinder Nagar",
    "sarita-vihar": "Sarita Vihar", "paschim-vihar": "Paschim Vihar", "rajpur-road": "Rajpur Road",
    "vasundhara-enclave": "Vasundhara Enclave", "jaunti": "Jaunti", "jwalapuri": "Jwalapuri",
    "shyam-vihar": "Shyam Vihar", "ranhola": "Ranhola", "rithala": "Rithala",
    "roshanpura": "Roshanpura", "budhpur": "Budhpur", "kanjhawala": "Kanjhawala",
    "mahipalpur": "Mahipalpur", "asola": "Asola", "new-ashok-nagar": "New Ashok Nagar",
    "chhatarpur": "Chhatarpur", "mundka": "Mundka", "gopal-nagar": "Gopal Nagar",
    "jharoda-kalan": "Jharoda Kalan", "najafgarh": "Najafgarh", "narela": "Narela",
    "bawana": "Bawana", "burari": "Burari", "nangloi": "Nangloi",
}


def n(name, seats, area, station, km, note=""):
    return e(name, area, "", seats=seats, note=note, station=station, km=km, basis="walk")


NURSING = [
    n("AIIMS College of Nursing", "152", "ansari-nagar", "AIIMS", None,
      "101 B.Sc plus 51 Post Basic seats, from its 2026 prospectus. The Delhi Nursing Council list has no AIIMS row, so this figure comes from the prospectus and the Indian Nursing Council listing. Walking route not pinned: Maps resolved the origin to the adjacent VMMC/Safdarjung pin."),
    n("Rajkumari Amrit Kaur College of Nursing", "104", "lajpat-nagar", "Moolchand", 0.1),
    n("Lady Hardinge Medical College", "50", "connaught-place", "Rajiv Chowk", 0.9),
    n("VMMC and Safdarjung Hospital", "50", "ansari-nagar", "AIIMS", 0.7),
    n("Dr RML Hospital", "50", "baba-kharak-singh-marg", "Shivaji Stadium", 1.0),
    n("Army Hospital Research and Referral", "40", "delhi-cantt", "Dhaula Kuan", 1.3),
    n("Ahilya Bai College of Nursing", "40", "lok-nayak", "Delhi Gate", 1.3),
    n("Florence Nightingale College of Nursing, GTB Hospital", "77", "dilshad-garden", "Jhilmil", 1.5),
    n("Panna Dai College of Nursing, DDU Hospital", "40", "hari-nagar", "Subhash Nagar", 1.9),
    n("Rajmata Vijayaraje Scindia College of Nursing", "20", "swami-dayanand", "Mansarovar Park", 1.0),
    n("Institute of Liver and Biliary Sciences", "30", "vasant-kunj", "Chhatarpur", 1.4),
    n("IHBAS College of Nursing", "28", "dilshad-garden", "Mansarovar Park", 1.0),
    n("Lady Reading Health School", "40", "bara-hindu-rao", "Tis Hazari", 2.3),
    n("Rural Health Training Centre, Najafgarh", "40", "najafgarh", "Najafgarh", 0.3),
    n("Hindu Rao College of Nursing", "20", "malka-ganj", "Tis Hazari", 1.5),
    n("Kasturba College of Nursing", "20", "darya-ganj", "Jama Masjid", 0.5),
    n("Holy Family College of Nursing", "165", "okhla", "Sukhdev Vihar", 0.7),
    n("St Stephen's College of Nursing", "135", "tis-hazari", "Tis Hazari", 0.5),
    n("Lakshmi Bai Batra College of Nursing", "60", "tughlakabad", "Greater Kailash", 5.2),
    n("Rufaida College of Nursing", "185", "jamia-hamdard", "Greater Kailash", 4.5),
    n("Sir Ganga Ram College of Nursing", "40", "rajinder-nagar", "Karol Bagh", 0.8),
    n("Smt J R T Moolchand College of Nursing", "30", "lajpat-nagar", "Lajpat Nagar", 0.5),
    n("Indraprastha Apollo College of Nursing", "50", "sarita-vihar", "Jasola-Apollo", 0.2),
    n("Ginni Devi Action College of Nursing", "30", "paschim-vihar", "Paschim Vihar East", 0.7),
    n("Sant Parmanand College of Nursing", "50", "burari", "Majlis Park", 6.8),
    n("Tirath Ram Shah College of Nursing", "30", "rajpur-road", "Tis Hazari", 0.7),
    n("Max College of Nursing", "10", "saket", "Malviya Nagar", 0.5),
    n("Dharamshila Narayana College of Nursing", "10", "vasundhara-enclave", "Trilokpuri-Sanjay Lake", 1.7),
    n("Rajiv Gandhi Cancer Institute College of Nursing", "20", "rohini-sector-5", "Dr Baba Saheb Ambedkar Hospital", 0.5),
    n("Shakuntla College of Nursing", "150", "jaunti", "Tikri Kalan", 7.4),
    n("Sushila College of Nursing", "170", "narela", "Samaypur Badli", 15.7),
    n("Maharaja Agarsain College of Nursing", "100", "narela", "Samaypur Badli", 13.4),
    n("AIM's College of Nursing", "100", "jwalapuri", "Nangloi", 1.6),
    n("Delhi College of Nursing", "90", "shyam-vihar", "Najafgarh", 2.7),
    n("Impact Paramedical and Health Institute", "140", "nangloi", "Nangloi", 2.4),
    n("Saviour College of Nursing", "150", "ranhola", "Rajdhani Park", 4.3),
    n("Salokaya College of Nursing", "100", "rithala", "Rithala", 0.4),
    n("Mata Risalo Devi College of Nursing", "90", "narela", "Samaypur Badli", 17.1),
    n("Shreem College of Nursing", "60", "roshanpura", "Dhansa Bus Stand", 1.8),
    n("Sarah College of Nursing", "90", "budhpur", "Haiderpur Badli Mor", 7.5),
    n("Brahm Shakti College of Nursing", "50", "kanjhawala", "Rithala", 3.5),
    n("Institute of Public Health and Hygiene", "100", "mahipalpur", "Delhi Aerocity", 1.1),
    n("Institute of Paramedical Sciences and Research", "80", "asola", "Chhatarpur", 6.5),
    n("DPMI Vocational Institute", "80", "new-ashok-nagar", "New Ashok Nagar", 0.4),
    n("Institute of Para Medical Technology", "75", "chhatarpur", "Chhatarpur", 1.2),
    n("M R Bharti College of Nursing", "80", "mundka", "Mundka", 0.5),
    n("Akanksha College of Nursing", "55", "gopal-nagar", "Dhansa Bus Stand", 0.8),
    n("Baba Haridass College of Nursing", "80", "jharoda-kalan", "Dhansa Bus Stand", 5.0),
]

# ---------------------------------------------------------------- categories 5-8
# Same entry shape, plus worth / worth_kind. worth_kind is "checkable" when the
# awarding body's own register confirms it, "claim" when the institute says so
# and no register was checked, and "own" when it issues its own certificate.

TRAVEL = [
    e("TMI Academy", "defence-colony", "E-4, Defence Colony, Ring Road",
      note="IATA programmes on IATA's own register, centre code TMI: Foundation in Travel & Tourism with Amadeus, the same with Travelport+, Cargo Introductory Diploma, Ground Operations Management with AHM, Passenger Ground Services, Airline Cabin Crew Training. Own programmes include a 1-year Professional Diploma in Aviation, Travel and Hospitality Management, a 4-month Diploma in Travel and Tourism Management covering MICE with Galileo and Amadeus, a 6-month Diploma in Travel Management and Airport Handling, and a 3-month Weddings, Event and MICE Management course.",
      worth="IATA Authorised Training Centre, code TMI, on IATA's register", worth_kind="checkable"),
    e("Bird Education Society for Travel & Tourism", "connaught-place", "L-40, Connaught Circus, Connaught Place",
      note="IATA courses on IATA's register, centre code QEV: Foundation in Travel & Tourism with Amadeus, GDS Fares and Ticketing, Cargo Introductory Diploma, Passenger Ground Services. Its own portfolio covers aviation, travel, tourism and hospitality diplomas. It also calls itself India's first and only IATA Regional Training Partner, which is the institute's claim and not something IATA's training-centre page states.",
      worth="IATA Authorised Training Centre, code QEV, on IATA's register", worth_kind="checkable"),
    e("The Tourism School", "connaught-place", "801, Rohit House, 3 Tolstoy Marg, near Barakhamba Road metro gate 4",
      note="Prints its 2026 fees: GDS Practical Amadeus for IATA air ticketing, 1 month, Rs 16,000 plus 18% GST (Rs 18,880); Tourism, Air Ticketing and Air Hostess Foundational Diploma, 6 months, Rs 30,000; GDS practical Amadeus, 2 months, Rs 60,000; GDS, 4 months, Rs 1,60,000.",
      worth="Not on IATA's authorised training centre register. Its 'IATA recognition' wording is the school's own and could not be verified.", worth_kind="own"),
    e("Skylark Institute of Travel", "lajpat-nagar", "C-1/108, Lajpat Nagar 1",
      note="Air Ticketing and Tourism Management, 4 months, five days a week, 12th pass minimum, plus air hostess and cabin crew and corporate training. Claims 95% placement, which is marketing.",
      worth="No awarding-body registration found; certificates are the institute's own.", worth_kind="own"),
    e("Air Grace Aviation Academy", "barakhamba-road", "514, 5th floor and 208, 2nd floor, New Delhi House, Barakhamba Road, near metro gate 6",
      note="Diploma and advanced diploma in Air Ticketing, Travel and Tourism Management: airport handling, IATA world geography, BSP remittance, visa filing, MICE management, tour guide management, plus Amadeus, Galileo and Sabre GDS modules. It also guides toward IATA agency accreditation, which is travel-agency accreditation and not a training qualification.",
      worth="Nothing beyond its own certificate.", worth_kind="own"),
    e("Frankfinn Institute of Air Hostess Training", "south-extension", "M-3, 2nd floor, South Extension Part 2, above Kotak",
      note="Hospitality, Travel and Customer Service, 11 months, 3 to 5 days a week, 2 hours a day, plus air hostess and ground staff programmes. Mostly a cabin crew institute with travel as one strand, so it is listed once and cross-linked.",
      worth="Own certificate.", worth_kind="own"),
]

BAKERY = [
    e("Institute of Bakery & Culinary Arts (IBCA)", "new-krishna-park",
      "C-6 and 7, Ground Floor, New Krishna Park, Vikaspuri, near Janakpuri West metro",
      note="Bakery and pastry campus. Advanced Diploma in Bakery and Pastry Arts Level 3, 9 months; Diploma Level 2, 6 months (City and Guilds 8064-02); Bakery and Pastry Arts, 4 months (THSC Commis Chef Level 1); Advanced Diploma in Culinary Arts Level 3, 9 months; Diploma in Culinary Arts Level 2, 6 months (City and Guilds 8064-01); Veg Culinary Certificate, 4 months; baking hobby course, 10 sessions. January 2027 batch open.",
      worth="States accreditation by City and Guilds London, CTH and THSC.", worth_kind="claim"),
    e("Institute of Bakery & Culinary Arts (IBCA)", "vikaspuri",
      "WZ 14A, 3rd floor, Mandap Banquet Building, DG-II Road, DDA Flats, Vikaspuri",
      note="Culinary campus, the second of its two.", worth="As above.", worth_kind="claim"),
    e("IICA - International Institute of Culinary Arts", "hauz-khas", "Daryacha, 39 Hauz Khas Village Road, Hauz Khas Village",
      note="Founded 2005. Diploma in Culinary Arts Level 2, 1 year; Diploma in Bakery and Patisserie Level 2, 6 months; Pastry and Hospitality Management Programme Level 3/5, 12 months; Culinary and Hospitality Management Programme Level 3/5, 2 years; Dual Diploma in Culinary Arts and Hotel Management; Advanced Diploma in Culinary Arts; Diploma in Bakery (Eggless); hobby chef programmes.",
      worth="States accreditation by City and Guilds, plus ProChef certification from the Culinary Institute of America.", worth_kind="claim"),
    e("Cook & Bake Academy", "paschim-vihar", "27, Shiv Market, A-4 Block, Paschim Vihar, near Paschim Vihar West metro",
      note="Diploma in Bakery and Patisserie against City and Guilds Level 2, qualification 8064-02: 6 months intensive practicals, 4 months of five-star hotel industrial training, 2 months assessment and placement support. Culinary diplomas on the same pattern.",
      worth="States City and Guilds Level 2 (8064-02) and Worldchefs-aligned certification.", worth_kind="claim"),
    e("Delhi Bakery School", "kohat-enclave", "370, Kohat Enclave, Pitampura, opposite metro pillar 342",
      note="Prints its dates: Professional Advanced Diploma, 5 months, 3 Dec 2026 to 30 Apr 2027; Professional Diploma, 4 months, 3 Dec 2026 to 31 Mar 2027; one-month course, 2 to 31 Dec 2026; six-week programme, 3 Dec 2026 to 15 Jan 2027; Fondant Master, 8 to 18 Dec 2026. Eggless baking is the house specialism.",
      worth="States a FICSI training partnership, which is checkable; its 'internationally accredited' line names no body.", worth_kind="claim"),
    e("TGCA - Tedco Global Chefs Academy", "connaught-place", "M-72, Connaught Circus, Block M, Connaught Place",
      note="Diploma in Culinary Arts; Diploma in Bakery and Pastry Arts; Certificate in Bakery and Pastry Arts; Certificate in Culinary Arts; 8-weekend bakery and pastry programme; hobby chef programmes. Diplomas run 6 months to a year.",
      worth="States City and Guilds IVQ, delivered in India with Manipal Global Education.", worth_kind="claim"),
]

EVENTS = [
    e("NIEM - The Institute of Event Management", "south-extension",
      "H-68, 3rd floor, near Bengali Sweets, South Extension Part 1",
      note="Diploma in Events, 11 months, Rs 1,15,050 including GST; PG Diploma in Events, 11 months, Rs 1,30,390; Associate Diploma. Classes on alternate days, practicals three times a week, workshops in flower, light and sound, balloon decor, SFX, wedding planning and vendor management. Running since 2000 from Pune and Mumbai; the Delhi centre opened in 2016.",
      worth="States NSDC approval and partnerships with IFEA, FICCI, CII and EEMA. No awarding-body register checked.", worth_kind="claim"),
    e("TIEM - Tritya Institute of Event Management", "south-extension",
      "G-5, 2nd floor, South Extension Part 1 Main Market, opposite South Ex metro gate 2",
      note="BBA and MBA in Event Management, Diploma and PG Diploma in Event Management, wedding planning courses. Admission through its own TIEMCET entrance test. Established 2010 under Tritya Educational Trust. An aggregator quotes the diploma at about Rs 1.6 lakh; TIEM's own site prints no fee, so that figure is unverified.",
      worth="Institutional certificates; no awarding-body registration found.", worth_kind="own"),
    e("AEP - Academy of Event Planning", "patel-nagar", "18/30, 3rd floor, East Patel Nagar, Patel Nagar metro 500 m",
      note="Certificate in Event Management, 6 months; Diploma, 12 months; PG Diploma, 12 months; BBA, 3 years; MBA, 2 years; Certificate in Wedding Planning, 6 months, 120 hours of theory plus 100-150 hours of workshops, venue and live-event work. Established 2016.",
      worth="States affiliation with MESC, the Media and Entertainment Skills Council under Skill India. An aggregator says the degree programmes run through Singhania University, which the university's own site does not confirm.", worth_kind="claim"),
    e("IEM - Institute of Event Management, Delhi centre", "greater-kailash",
      "2nd floor, Spacetime Management Design House Complex, Greater Kailash II, Chittaranjan Park",
      note="Diploma in Event Management; Diploma in Hospitality and Event Management; PG Diploma in Event Management; Certificate Programme in Event Management; Diploma in International Event Management, 6 months academic plus 4 months industrial exposure and a global study trip; BBA with Event Management. Fees are not printed for the Delhi centre.",
      worth="Institutional certificates; no awarding-body registration found.", worth_kind="own"),
    e("ACTERM - India Exposition Mart", "greater-noida",
      "India Expo Centre and Mart, Plot 23-25 and 27-29, Knowledge Park II, Greater Noida; Delhi office at 210 Atlantic Plaza, Mayur Vihar Phase I",
      note="NCR, not Delhi: the teaching happens at the venue. Diploma in Trade Fair, Event and Convention Management, and a Professional Certificate Programme in the same, 11 months, 3 to 5 days a week, 2 hours a day. Venue-side curriculum: venue management, logistics and freight, site management, fabrication and stand design, audio-visual, finance and budgeting. The only genuinely MICE-specific programme in the region.",
      worth="Run by the exhibition venue operator itself; the certificate is IEML's own.", worth_kind="own", nometro=True, ncr=True),
    e("ITFA - Indian Trade Fair Academy", "noida-sector-62",
      "611-612, 6th floor, Tower B, Noida One IT Park, Sushil Marg, Sector 62, Noida",
      note="NCR, not Delhi. Certificate in Trade Fair Management, 6 months, any graduate; Diploma, 12 months, BA/B.Sc/BBA; Advanced Diploma, 12 months plus a year of industry experience; Diploma in 3D Design. Advertises a 100% job guarantee, which is marketing.",
      worth="A registered non-profit education and trade-promotion body; certificates are its own.", worth_kind="own", nometro=True, ncr=True),
]

SPA = [
    e("Aarya Beauty & Wellness Academy", "chhatarpur", "D-35, Building No. 711, 100ft Road, near Jal Board, Chhatarpur",
      note="Certificate in Spa Therapy (Basic), 2 weeks, 30 hours; (Advanced), 6 weeks, 80 hours; Diploma in Spa Therapy, 12 weeks, 300 hours. Swedish, deep tissue, Balinese, sports, hot stone and shiatsu massage, foot reflexology, body polish and scrubs, aromatherapy, Ayurvedic massage, facials.",
      worth="Claims government affiliation supported by Skill India, NSDC and CPISD. It is not on the Beauty and Wellness Sector Skill Council's empanelled list, so the claim is unverified and the certificate is its own.", worth_kind="claim"),
    e("Blossom Kochhar College of Creative Arts & Design", "greater-kailash",
      "R-67, Hansraj Gupta Road, Greater Kailash Part 1",
      note="CIDESCO Level 2 Aesthetic, Level 3 Skin Care, Level 4 Manual, Level 5 Body Therapy; BKCCAD Body Therapy Course, 25 working days, aimed at body therapist, spa service expert and massage therapist.",
      worth="On CIDESCO's own school register as school IN464, certified by CIDESCO Zurich. The only Delhi school confirmed on an international awarding body's register for body and spa therapy.", worth_kind="checkable"),
    e("VLCC School of Beauty", "lajpat-nagar", "Plot No 2, Block B, Veer Savarkar Marg, near Axis Bank, Lajpat Nagar II",
      note="Spa therapy at beginner, intermediate and advanced levels: Certificate in Oriental Spa Therapies; the Western stream covers Swedish, aromatherapy, body polish and wraps, Lomi Lomi; the Oriental stream covers reflexology, Thai and Balinese; the advanced level adds spa facials, spa manicure and pedicure, spa cuisine.",
      worth="VLCC School's own certificate. The chain claims 25-plus years and 1.5 lakh students trained.", worth_kind="own"),
    e("VLCC School of Beauty", "dwarka", "C1/713E, Palam Extension, Sector 7, Shiksha Bharti School Road, above Yes Bank",
      note="Same spa therapy ladder as the Lajpat Nagar centre.", worth="Own certificate.", worth_kind="own"),
    e("Sushanto Institute of Beauty & Wellness", "west-delhi", "",
      note="200-hour therapist training, 100 hours theory and 100 hours practical, leading to SIBW certification, plus shorter at-your-pace spa and beauty courses. The site gives the area only: the institute records that its Aerocity spa closed in 2017 and the physical institute moved to West Delhi, so there is no address to pin.",
      worth="Faculty hold CIBTAC, HABIA and CIDESCO certifications, but the institute itself is on neither register, so the certificate is SIBW's own.", worth_kind="own", nometro=True),
    e("Sandhya Ramanadhar Foundation", "bawana", "B-48, Sector 5, Bawana Industrial Area",
      note="BSS Diploma in Spa Management, 6 months, Rs 12,500; BSS Diploma in Panchakarma and Massage Therapy, 1 year, Rs 35,000, covering anatomy and physiology, Ayurvedic history, Keraliya panchakarma and Ayurveda panchakarma and massage, with five practical papers.",
      worth="Certificates are issued under Bharat Sevak Samaj, a government-promoted society rather than a regulator, so it is a low-weight certificate.", worth_kind="own"),
    e("London Beauty Academy", "south-extension", "F-38, 2nd floor, South Extension Part 1",
      note="Makeup, hair, skin, nails, nutrition, salon management, hair and lash extensions; content revised to March 2025.",
      worth="On the Beauty and Wellness Sector Skill Council's empanelled list for South Delhi, valid to Feb 2027. Endorsement by QUALIFI, HABIA and BPRO is the academy's claim and was not confirmed on those bodies' lists.", worth_kind="checkable"),
    e("London Beauty Academy", "paschim-vihar", "A-6/4, First Floor, Paschim Vihar",
      note="Second Delhi branch. There is also a Noida branch in Sector 32.", worth="As above.", worth_kind="checkable"),
]

# An institute that belongs to a second category. The record is shared: one
# institute carrying a list of categories, never a duplicate row.
EXTRA = [
    ("cabin-crew", e("Frankfinn Institute of Air Hostess Training", "janakpuri",
                     "721, Suneja Tower-2, Janakpuri",
                     note="The fifth Delhi centre on Frankfinn's own location guide.")),
    ("travel-and-tourism", e("Frankfinn Institute of Air Hostess Training", "janakpuri",
                             "721, Suneja Tower-2, Janakpuri",
                             note="Travel and tourism is one strand of the 11-month Hospitality, Travel and Customer Service programme.")),
    ("travel-and-tourism", e("Frankfinn Institute of Air Hostess Training", "nirman-vihar", "E-354, near metro gate 2")),
    ("travel-and-tourism", e("Frankfinn Institute of Air Hostess Training", "rajouri-garden", "A-16, 2nd floor, Vishal Enclave")),
    ("travel-and-tourism", e("Frankfinn Institute of Air Hostess Training", "shakti-nagar", "28/6, Nangia Park Chowk")),
    ("spa-and-wellness", e("Orane International", "rajouri-garden", "A-11, Third Floor, Rajouri Garden",
                           note="Runs spa therapy modules at this centre, alongside the makeup and beauty courses.")),
    ("spa-and-wellness", e("Orane International", "vikaspuri", "C-6, First Floor, Vikaspuri",
                           note="Runs spa therapy modules at this centre, alongside the makeup and beauty courses.")),
    ("spa-and-wellness", e("Pachouli School of Aesthetics, Nutrition and Wellness", "shivalik",
                           "A-13, Geetanjali Marg, Shivalik",
                           note="Spa and aesthetics training inside the group's own working clinics, so the teaching address and the clinic address are the same. Four sites: Shivalik, 30 NWA Club Road West Punjabi Bagh, B-7 Model Town Phase 2, and 39 Samyak Tower Pusa Road Karol Bagh. Course lengths and fees are left blank because it publishes neither.")),
    ("spa-and-wellness", e("Pachouli School of Aesthetics, Nutrition and Wellness", "punjabi-bagh", "30, NWA Club Road West, Punjabi Bagh")),
    ("spa-and-wellness", e("Pachouli School of Aesthetics, Nutrition and Wellness", "model-town", "B-7, Model Town Phase 2")),
    # 1 Jan: this row's area was corrected to Pitampura on 31 Dec evidence, and the school's own site
    # lists Pitampura as one of its four NCR campuses - so the address had to be the Pitampura one, not
    # the Karol Bagh branch's. The address is the group's own locations page (pachouli.in/locations),
    # which lists the same Shivalik, Karol Bagh, Punjabi Bagh and Model Town addresses this file carries,
    # and gives Pitampura as "1st Floor, B-163, Block B, Lok Vihar, Pitampura, Delhi- 110034". The Karol
    # Bagh branch keeps its own row and its own address.
    ("spa-and-wellness", e("Pachouli School of Aesthetics, Nutrition and Wellness", "karol-bagh", "1st Floor, B-163, Block B, Lok Vihar, Pitampura, Delhi 110034")),
]


ACTING = [
    e("National School of Drama (NSD)", "mandi-house", "Bahawalpur House, 1 Bhagwandas Road, New Delhi 110001",
      note="The country's main theatre school: a full-time Diploma in Dramatic Arts covering acting, theatre techniques and design, theatre history, literature and aesthetics, with specialisation in acting or in techniques and design from the second year, and public performances as part of the training. The certificate is NSD's own diploma; NSD is an autonomous body under the Ministry of Culture. The school shares this address with its own Theatre-in-Education company, which runs theatre for children and schools, so it is a programme inside NSD rather than a separate entry here.",
      station="Mandi House", km=None, basis="area"),
    e("Shri Ram Centre for Performing Arts (SRCPA)", "mandi-house", "4, Safdar Hashmi Marg, Mandi House, New Delhi 110001",
      note="A one-year acting programme plus shorter acting workshops and a children's wing: acting theory from Greek theatre to the Natyashastra, Stanislavski, Meisner and Chekhov, classical and folk movement, voice, stagecraft, mime and yoga for performers. Certificate is the Centre's own.",
      station="Mandi House", km=None, basis="area"),
    e("Barry John Acting Studio - Delhi", "lajpat-nagar", "32 Ring Road, First Floor, Lajpat Nagar IV, New Delhi 110024",
      note="The Delhi studio of Barry John's school: a Diploma in Film Acting built on scripted and filmed scene work, student-directed projects, audition training, portfolio building and the business of acting, with screenwriting, storyboarding and directing folded in. Certificate is the studio's own.",
      station="Lajpat Nagar", km=None, basis="area"),
    e("Actor Prepares - Delhi", "safdarjung-enclave", "Saraswati Music College building, A-1/226, Block A1, Nauroji Nagar, Safdarjung Enclave, New Delhi",
      note="Anupam Kher's acting school, running its screen-acting training in Delhi from a host college's building: Foundation in Screen Acting, built on practical exercises and scene work for camera, ending in a recorded live performance before an audience. Certificate is Actor Prepares' own.",
      station="Bhikaji Cama Place", km=None, basis="area"),
    e("Triveni Kala Sangam - Theatre Department", "mandi-house", "205, Tansen Marg, Mandi House, New Delhi 110001",
      note="Certificate theatre course in Triveni's theatre department, taught by the director Arvind Gaur: basics of acting, voice and speech, body language, storytelling, street-play craft, theatrical games, Indian and world drama, scene work and classroom performance, ending in a production. Certificate is Triveni's own.",
      station="Mandi House", km=None, basis="area"),
    e("RKFMA - R K Films and Media Academy", "karol-bagh", "8A/8, W.E.A., Karol Bagh, behind MTNL Telephone Exchange on Pusa Road, New Delhi 110005",
      note="Acting for film and television inside a media academy that also teaches direction, editing and cinematography: camera-facing work, scene study, voice and diction, and audition preparation. Certificate is the academy's own.",
      station="Karol Bagh", km=None, basis="area"),
    e("IICS - Indian Institute of Creative Skills", "lajpat-nagar", "3rd Floor, Plot No. 13A, Ring Road, Lajpat Nagar 4, New Delhi 110024",
      note="Acting certificate programme covering fundamentals for theatre, film, television and OTT, with camera exercises and performance work inside a creative-skills institute that also teaches media crafts. Certificate is IICS's own.",
      station="Lajpat Nagar", km=None, basis="area"),
    e("Phoenix Theatre-in-Education Company", "rohini", "G-18/36, 3rd Floor, Sector 15, Rohini, Delhi 110089",
      note="Film, television and camera acting in regular, weekend and Sunday batches, plus a separate children's course for ages 8 to 16 built on theatre games and camera work. Certificate is the company's own.",
      station="Rohini West", km=None, basis="area"),
    e("Jamia Millia Islamia - A.J.K. Mass Communication Research Centre", "jamia-nagar", "Jamia Millia Islamia, Jamia Nagar, New Delhi 110025",
      note="A PG Diploma in Acting (self-financed) inside the university's mass-communication centre: performance for camera, scene work and production practice alongside the centre's film and journalism teaching. The award is Jamia Millia Islamia's, a central university.",
      station="Jamia Millia Islamia", km=None, basis="area"),
    e("Dr B.R. Ambedkar University Delhi - MA Performance Studies", "kashmere-gate", "Kashmere Gate Campus, Lothian Road, Kashmere Gate, Delhi 110006",
      seats="18",
      note="A master's in performance studies for graduates: performance theory and history with practical work, for people who want to think about performance as well as do it. The award is Ambedkar University Delhi's, a state university.",
      station="Kashmere Gate", km=None, basis="area"),
    e("Padarpan Films and Theatre Institute", "jhandewalan", "1011, Faiz Road, near Karol Bagh Metro Station, Jhandewalan, New Delhi",
      note="Acting and modelling certificate from a film and theatre institute: scene work, camera acting, improvisation and audition practice, taught part time. Certificate is the institute's own.",
      station="Jhandewalan", km=None, basis="area"),
    e("Balajee Academy of Talents", "west-patel-nagar", "Cottage No. 5, Basement, West Patel Nagar, opposite J-Block Mother Dairy, New Delhi 110008",
      note="Acting and camera work taught alongside modelling: improvisation, script work, monologues and on-camera exercises, with a certificate in acting and fashion modelling at the end. Certificate is the academy's own.",
      station="Shadipur", km=None, basis="area"),
    e("Pancham Acting Academy", "dwarka-sector-7", "A-109, Palam Extension, Sector 7, Dwarka, near Bharti Nursing Home, ICICI Bank lane, New Delhi 110077",
      note="Acting workshops built on character building, script analysis and performance before camera or audience, run in small monthly batches, with school-student programmes alongside. Certificate is the academy's own.",
      station="Dwarka Sector 9", km=None, basis="area"),
    e("ICE Institute - Institute of Creative Excellence, Delhi", "janakpuri", "A-163, 1st Floor, opposite Metro Pillar 621, Janakpuri, New Delhi 110058",
      note="The Delhi campus of the acting and media school set up by Ekta Kapoor's production house: acting for camera, scene work and audition craft inside an institute that also teaches direction, cinematography and modelling. Certificate is ICE's own.",
      station="Janakpuri West", km=None, basis="area"),
]

TATTOO = [
    e("Tattoosphere Tattoo & Piercing Academy", "surajmal-vihar", "101, Plot No. 1, LSC Market, Surajmal Vihar, New Delhi 110092",
      note="Taught by Gaurav Aggarwal, the studio's founder, who runs the training himself rather than handing it to assistants. The course starts on paper - drawing, composition and design reading - then moves to machine handling, needle configuration, lining, shading and colour work, with practice on synthetic skin before any client work. It is the only studio in this list that teaches piercing as part of the programme: ear, nose, navel, eyebrow and surface piercings, with sterilisation and aftercare. Batches are small; the studio does not publish how many seats. Certificate is Tattoosphere's own and carries no outside standing.",
      station="Nirman Vihar", km=None, basis="area"),
    e("Inkinn Tattoo Studio & Academy", "south-extension", "1497, 2nd Floor, Bhisham Pitamah Marg, Wazir Nagar, South Extension Part 1, New Delhi 110049",
      note="One of Delhi's oldest tattoo studios, running since 2011, with a separate academy arm taking admissions. The studio does not name the artist who teaches, and the academy site publishes no faculty list, so the row cannot name a lead - what is provable is the studio's age and its custom-work reputation, not a teacher. Teaching runs drawing and design first, then machine work, ink and needle handling, hygiene, aftercare and client consultation, with the studio's own formats for beginners and for working artists. Certificate is Inkinn's own and carries no outside standing.",
      station="South Extension", km=None, basis="area"),
    e("Manjeet Tattooz Academy", "tilak-nagar", "E-11, 1st Floor, Main Jail Road, Tilak Nagar, New Delhi 110018",
      note="Manjeet Singh teaches here, and he is the reason to come: tattooing since 2005 after years painting film banners and murals, best known for portrait and realism work, winner of Best Portrait Tattoo at India's 2nd International Tattoo Convention, and holder with Rishi of a Guinness record for the most flags tattooed (199) between 2009 and 2010. Training covers drawing and design, machine and needle work, shading, colour and portrait technique, with the studio's working artists alongside him. Certificate is the studio's own and carries no outside standing.",
      station="Tilak Nagar", km=None, basis="area"),
    e("Devil'z Tattooz Academy", "greater-kailash", "M-37, 2nd Floor, above CCD, Greater Kailash Part 1, New Delhi 110048",
      note="Lokesh Verma teaches here - one of the first people to tattoo in India, working since 2002, internationally experienced and award-winning, with a reputation built on large-scale and colour work. The course is aimed at people who already draw and want to move to professional standard: advanced styles, machine control, colour packing, and working to size on larger pieces. A second studio runs at Vegas Mall, Dwarka. Certificate is the studio's own and carries no outside standing.",
      station="Greater Kailash", km=None, basis="area"),
    e("Hawk Tattoo School", "hauz-khas", "Building Number 12, First Floor, Hauz Khas Village, New Delhi 110016",
      note="A tattoo school rather than a studio that also teaches, and the only entry here that is set up as a school first. It does not name its lead artist on its site, advertising only 'the best artist in India', so no teacher can be named for this row - that is the honest position. Teaching is broad: realism, colour, portrait work and other styles, plus the parts studios usually skip - sterilisation and infectious disease control, health and safety, workstation setup and teardown, and the business side of running a chair. It states it offers internships to its students. Certificate is the school's own and carries no outside standing.",
      station="Hauz Khas", km=None, basis="area"),
    e("Sea of Ink Tattoos Academy", "punjabi-bagh", "23, N W Avenue Road, Club Road, Punjabi Bagh, New Delhi 110026",
      note="Led by Damanpreet Singh, the studio's founder, with a team whose specialisms are stated plainly - Anshu on fine line and piercing, Aman on black and grey realism, Tushar on freehand - so a student can see whose work they are learning from. Training runs alongside the studio's own client work, covering design, machine handling, line and shade, colour and aftercare, with the studio describing it as certified training. Certificate is the studio's own and carries no outside standing.",
      station="Punjabi Bagh", km=None, basis="area"),
    e("Pure Ink Tattoo Studio & Training", "vishnu-garden", "WZ-283/30, Maddi Wali Gali, Vishnu Garden, New Delhi 110018",
      note="Training is led by Aniket, the studio's senior artist, and the studio puts his name to the course rather than selling it anonymously. Teaching starts at design concepts and drawing, then moves to machine setup, line work, shading and application on skin, with students working under supervision in the studio. Certificate is the studio's own and carries no outside standing.",
      station="Subhash Nagar", km=None, basis="area"),
    e("The Ink Boy Tattoo & Piercing Studio", "lajpat-nagar", "C-34, 1st Floor, above The Chick Choice, Main Market, Amar Colony, Lajpat Nagar 4, New Delhi 110024",
      note="Founded by Ankit Gupta, tattooing since 2010 and known for fine detail, charm-sized pieces and portraits, mixing traditional and modern styles, with a team of artists around him. Runs as a studio and an academy, so teaching happens inside a working shop rather than in a classroom, and it has advertised for interns - the studio's own advert, not a published apprenticeship scheme. Certificate is the studio's own and carries no outside standing.",
      station="Lajpat Nagar", km=None, basis="area"),
    e("Permanent Foundation - Madhulika Upadhyay", "lajpat-nagar", "C-12, Lajpat Nagar Market 2, South Delhi, New Delhi 110024",
      note="Taught by Madhulika Upadhyay, who works in permanent makeup rather than body tattooing - eyebrows, lips, eyeliner and scalp work - using the same machines, needles and skin layers as a tattoo artist. This row is here because the craft overlaps and students do train in it in Delhi, not because it produces tattoo artists: anyone wanting to tattoo arms and backs should read the eight rows above it. Certificate is her own and carries no outside standing.",
      station="Lajpat Nagar", km=None, basis="area"),
]

MEDIA = [
    e("Trinity Institute of Professional Studies", "dwarka-sector-9",
      "Institutional Area, Sector 9, Dwarka, New Delhi 110077",
      note="GGSIPU college; journalism and mass communication is its media course."),
    e("Delhi Film Academy", "mehrauli", "1092/1, Third Floor, near Agrawal Sweets, Mehrauli, New Delhi 110030",
      subs=["filmmaking", "photography"],
      note="Filmmaking and photography taught together: direction, cinematography, editing and post-production, with an AI-assisted production module added to the diploma. Certificate is the academy's own.",
      station="Qutab Minar", km=None, basis="area"),
    e("Jamia Millia Islamia - A.J.K. Mass Communication Research Centre", "jamia-nagar", "Jamia Millia Islamia, Jamia Nagar, New Delhi 110025",
      subs=["filmmaking"],
      note="The university's film and television centre: production, direction, cinematography, editing and sound inside its mass-communication programmes, with a separate acting diploma. The award is Jamia Millia Islamia's, a central university.",
      station="Jamia Millia Islamia", km=None, basis="area"),
    e("RKFMA - R K Films and Media Academy", "karol-bagh", "8A/8, W.E.A., Karol Bagh, behind MTNL Telephone Exchange on Pusa Road, New Delhi 110005",
      subs=["filmmaking", "script", "dubbing", "anchoring"],
      note="The widest craft menu in this trade under one roof: direction, cinematography, editing, script and screenplay writing, voice culture for dubbing and voice-over, RJ and anchoring, and acting. Certificate is the academy's own.",
      station="Karol Bagh", km=None, basis="area"),
    e("IICS - Indian Institute of Creative Skills", "lajpat-nagar", "3rd Floor, Plot No. 13A, Ring Road, Lajpat Nagar 4, New Delhi 110024",
      subs=["filmmaking"],
      note="Creative-skills institute teaching the production crafts - filmmaking, editing and camera work - alongside acting and media modules. Certificate is IICS's own.",
      station="Lajpat Nagar", km=None, basis="area"),
    e("ICE Institute - Institute of Creative Excellence, Delhi", "janakpuri", "A-163, 1st Floor, opposite Metro Pillar 621, Janakpuri, New Delhi 110058",
      subs=["filmmaking"],
      note="The Delhi campus of the media school set up by Ekta Kapoor's production house: direction, cinematography, editing and acting, taught with production practice. Certificate is ICE's own.",
      station="Janakpuri West", km=None, basis="area"),
    e("Apeejay Institute of Mass Communication (AIMC)", "dwarka-sector-8", "Institutional Area, Sector 8, Dwarka, near Dwarka Sector 9 Metro Station, New Delhi 110077",
      subs=["filmmaking", "anchoring"],
      note="Television and radio journalism and production: reporting, camera, editing and studio production in a mass-communication institute with its own production studio and sound studio. Certificate is Apeejay's own.",
      station="Dwarka Sector 9", km=None, basis="area"),
    e("Gandharva Mahavidyalaya, New Delhi", "ito", "212, Deen Dayal Upadhyaya Marg, New Delhi 110002",
      subs=["music", "dance"],
      note="Hindustani music - vocal and instrumental, with sitar, flute, tabla and harmonium - and Indian classical dance, taught theory and practical. The school is affiliated to the Akhil Bharatiya Gandharva Mahavidyalaya Mandal, Mumbai, and its examinations and certificates come from that Mandal rather than from the Delhi school.",
      station="ITO", km=None, basis="area"),
    e("Faculty of Music, University of Delhi", "north-campus", "Faculty of Music, University of Delhi, Delhi 110007",
      subs=["music"],
      note="The university's music faculty: Hindustani vocal and instrumental and Karnatak vocal, taught from the gurukul tradition into degree programmes. The award is the University of Delhi's.",
      station="Vishwa Vidyalaya", km=None, basis="area"),
    e("Shriram Bharatiya Kala Kendra - Kendra Training Institute", "mandi-house", "1, Copernicus Marg, New Delhi 110001",
      subs=["music", "dance"],
      note="The Kendra's training institute runs graded courses in Indian classical music and dance from foundation level to certificate, taught by its own faculty alongside its production work. Certificate is the Kendra's own.",
      station="Mandi House", km=None, basis="area"),
    e("Triveni Kala Sangam - Music Department", "mandi-house", "205, Tansen Marg, Mandi House, New Delhi 110001",
      subs=["music", "dance"],
      note="Certificate courses in Hindustani music in Triveni's music department, in weekday and weekend batches for working people, alongside its theatre and dance departments. Certificate is Triveni's own.",
      station="Mandi House", km=None, basis="area"),
    e("Tarang Global Music Academy", "dwarka-sector-12", "Plot No. 45, Sector 12-A, Dwarka, Delhi 110078",
      subs=["music"],
      note="A recording studio that runs a music academy: vocals, instruments and music production taught with access to live recording facilities. Certificate is the academy's own.",
      station="Dwarka Sector 12", km=None, basis="area"),
    e("Kathak Kendra", "chanakyapuri", "2, San Martin Marg, Chanakyapuri, New Delhi 110021",
      subs=["dance"],
      note="Kathak from elementary to advanced and diploma levels, with graded eligibility by age and prior training, run by the Sangeet Natak Akademi's Kathak institution. Certificate is Kathak Kendra's own.",
      station="Lok Kalyan Marg", km=None, basis="area"),
    e("Delhi Dance Academy", "kalkaji", "Basement, K-101 AB, Block K, Kalkaji, New Delhi 110019",
      subs=["dance"],
      note="Salsa, Bollywood, hip-hop, contemporary and aerobics in a timetable of over a hundred classes a week; a second studio runs at Amar Colony, Lajpat Nagar IV. Certificate is the academy's own.",
      station="Kalkaji Mandir", km=None, basis="area"),
    e("Shiamak Davar Institute for the Performing Arts (SDIPA) - Delhi", "pitampura", "2nd Floor, Samsaara Fitness Figure, 3, Vaishali, Pitampura, Delhi 110034",
      subs=["dance"],
      note="Bollywood, jazz and contemporary dance in the SDIPA style, with performance batches and stage showcases. Certificate is the institute's own.",
      station="Netaji Subhash Place", km=None, basis="area"),
    e("DCOP - Delhi College of Photography", "kingsway-camp", "1st Floor, 57-58 Outram Lines, Kingsway Camp, New Delhi 110009",
      subs=["photography"],
      note="Photography, filmmaking and post-production across a four-semester professional programme plus weekend and specialist short courses. Certificate is the college's own.",
      station="GTB Nagar", km=None, basis="area"),
    e("Pixel Photography Institute", "paschim-vihar", "Building No 84, 2nd Floor, Avtar Enclave, Paschim Vihar, New Delhi 110063",
      subs=["photography"],
      note="Photography and videography taught together: camera craft, lighting, editing and content production for freelance and commercial work. Certificate is the institute's own.",
      station="Paschim Vihar East", km=None, basis="area"),
    e("Delhi School of Photography - Patparganj", "ip-extension", "Mayo International School, I.P. Extension, Patparganj, New Delhi 110092",
      subs=["photography"],
      note="Photography from foundation to advanced, taught at a school venue in IP Extension, with filmmaking and editing courses above the foundation level. Certificate is the school's own.",
      station="IP Extension", km=None, basis="area"),
    e("Delhi School of Photography - Vasant Kunj", "vasant-kunj", "Aadyant School, 10-11 Nelson Mandela Marg, near Vasant Kunj Gurudwara, New Delhi 110070",
      subs=["photography"],
      note="The school's second Delhi venue, running the same foundation and advanced photography courses. Certificate is the school's own.",
      station="Vasant Vihar", km=None, basis="area"),
    e("NRAI School of Mass Communication", "gautam-nagar", "M-161/1A, Gautam Nagar, beside Axis Bank, near Green Park Metro Station Gate 2, New Delhi 110049",
      subs=["anchoring"],
      note="TV anchoring, radio jockeying and podcasting taught inside a mass-communication school with a production studio, editing lab and sound studio: voice, script, camera presence and live presentation. Certificate is the school's own.",
      station="Green Park", km=None, basis="area"),
    e("Kalari Kendram Delhi", "netaji-subhash-place", "B-3, Plot H-6, Aggarwal Tower, Netaji Subhash Place, Pitampura, Delhi 110034",
      subs=["stunt"],
      note="Action choreography for cinema and television, taught through Kalaripayattu: body control, falls, weapon work and fight staging for camera. Certificate is the school's own.",
      station="Netaji Subhash Place", km=None, basis="area"),
]

MODELLING = [
    e("FIMA - Frankfinn Institute of Modelling and Acting (Tagore Garden)", "tagore-garden", "DE-84, 2nd & 3rd Floor, opposite Metro Pillar 422, Tagore Garden, New Delhi 110064",
      note="Modelling course of 8 weeks and 80 hours, fee Rs 70,000 plus tax, age below 30: posing across high fashion, catalogue and editorial, stage presence, pageant preparation for Ms/Mr India, backstage work, self-promotion and a mock shoot whose pictures the student keeps. Faculty includes Swareena Singh, a Femina Miss India 1999 finalist. Certificate is FIMA's own.",
      station="Tagore Garden", km=None, basis="area"),
    e("FIMA - Frankfinn Institute of Modelling and Acting (Janakpuri)", "janakpuri", "201, Suneja Tower II, District Centre, Janakpuri, New Delhi 110058",
      note="The same 8-week, 80-hour modelling course at FIMA's second Delhi centre; Rs 70,000 plus tax, age below 30. Certificate is FIMA's own.",
      station="Janakpuri West", km=None, basis="area"),
    e("Studio 19 Modeling Academy", "lajpat-nagar", "B-113, Lajpat Nagar 1, 1st Floor, New Delhi 110024",
      note="Professional Modeling Course, 45 days, from Rs 35,000, and a 3-month Fashion, Modeling & Event Management course from Rs 55,000: ramp walk, posing, grooming, body language, portfolio, plus real show and pageant practice. The modelling arm of the Alroz training group. Certificate is its own.",
      station="Lajpat Nagar", km=None, basis="area"),
    e("Gleamdiva Academy", "dwarka-sector-7", "E-1082, 2nd Floor, Ramphal Chowk Road, Road No. 224, Block F, Sector 7 Dwarka, Delhi 110075",
      note="Pageant-led coaching: Modelling Rs 55,460 (marked down from Rs 95,000), Pageant Training Rs 55,460 (from Rs 95,000), Personality Development Rs 35,400 (from Rs 45,000). Run by Preeti Vashisht Joshi, aimed at Miss India and Mrs India aspirants. Course length is not published. Certificate is its own.",
      station="Dwarka Sector 9", km=None, basis="area"),
    e("HKMT Models - Hemant Kaila Model Trainer", "malviya-nagar", "C-15, Basement, Malviya Nagar Main Market, near Haldiram, New Delhi 110017",
      note="Modelling training, grooming, portfolio shoots and fashion-show choreography for adults and children, running since 2014; ramp walk, posing and body language coaching. It is a trainer-led agency that runs classes, so the classes are the entry. Fee and course length are not published. Certificate is its own.",
      station="Malviya Nagar", km=None, basis="area"),
    e("New Talent Models Grooming School", "rajouri-garden", "G-28/1A, Basement, near Sai Baba Mandir, Main Market, Rajouri Garden, Delhi 110027",
      note="Grooming and modelling training in a single module: personality work, catwalk, posing and camera sessions, run by a small team that also casts. Fee and length are not published. Certificate is its own.",
      station="Rajouri Garden", km=None, basis="area"),
    e("RKAAD - R.K. Academy of Art and Design", "punjabi-bagh", "21 NWA, Third Floor, Club Road, Punjabi Bagh West, New Delhi 110026",
      note="Modelling courses of 3 months and 6 months: personal grooming, hair care and styling, speech enhancement, practical make-up, deportment, posture and body language, beauty sessions, ramp walk and mock question rounds. A fashion-design college that also runs modelling. Fee is not published. Certificate is its own.",
      station="Punjabi Bagh West", km=None, basis="area"),
    e("JDVC - Janki Devi Vocational Centre", "karol-bagh", "Janki Devi Memorial College, Sir Ganga Ram Hospital Marg, near Karol Bagh Metro Station, New Delhi 110060",
      note="Two-month modelling course: high fashion modelling, poise and posture, personality development, health and fitness, runway technique and basic make-up, taught by working industry names. Part of Janki Devi Memorial College's vocational centre, so the certificate carries a Delhi University college's name rather than an awarding body.",
      station="Karol Bagh", km=None, basis="area"),
    e("Balajee Academy of Talents", "west-patel-nagar", "Cottage No. 5, Basement, West Patel Nagar, opposite J-Block Mother Dairy, New Delhi 110008",
      note="3-month Certificate in Acting and Fashion Modelling, alternate days, 2 hours a session, with acting and camera work alongside runway and print modelling. Fee is not published. Certificate is the academy's own.",
      station="Shadipur", km=None, basis="area"),
    e("Padarpan Films and Theatre Institute", "jhandewalan", "1011, Faiz Road, near Karol Bagh Metro Station, Jhandewalan, New Delhi",
      note="3-month Certificate in Fashion and Modeling, part-time classroom, from a film and theatre institute that added modelling. Fee is quoted on application. Certificate is the institute's own.",
      station="Jhandewalan", km=None, basis="area"),
    e("WIGP - model training", "karol-bagh", "3345-46, Pyarelal Road, near R C Jewellers and Karol Bagh Police Station, Block 44Q, Christian Colony, Karol Bagh, New Delhi 110005",
      note="Model training split into runway and print: strategic ramp walk, visual poise, stills posing and facial-expression work, plus grooming. Runs from Karol Bagh with NCR centres in Noida and Gurugram. Fee and course length are not published. Certificate is its own.",
      station="Karol Bagh", km=None, basis="area"),
    e("Roxy Models", "daya-basti", "C-3/4, opposite Shastri Nagar metro station, Subhadra Colony, Daya Basti, New Delhi 110035",
      note="A model agency that runs a modelling course from its own address rather than a separate school; the training is the entry, its casting work is not. Fee and course length are not published. Certificate is its own.",
      station="Shastri Nagar", km=None, basis="area"),
    e("G&G Modeling Academy (GNG Models)", "delhi-city", "",
      note="The academy side of GNG Models, run by the photographer Praveen Bhat and the editor Reema Bhat: a modelling and grooming course, with the agency's own shoots and bookings as the draw. No street address is published on either site, so this row has no map link. Fee and length are not published.",
      station=None, km=None, basis="area", nometro=True),
    e("Sky Academy - modelling certificate", "pitampura", "",
      note="Six-month modelling certificate training listed at Pitampura, with personality-development classes for business students alongside it. Only a directory listing carries it, and no street address is published, so this row has no map link.",
      station="North Pitampura - Prashant Vihar", km=None, basis="area"),
]


# ---------------------------------------------------------------- sales
# 1 Jan, asked for by the owner as its own trade. Two kinds of row live here and the tag on
# each one says which: an academy that teaches sales for a fee, and a route where an employer
# or a bank trains you and then employs you. Every fact below was read off the institute's or
# the employer's own site on 1 Jan 2027; where an address is not published the row carries
# none rather than a guessed one.
PAID_ACADEMY = "Paid academy"
FREE_HIRE = "Free, hires and trains"
FREE_COMMISSION = "Free, commission only"
FREE_COURSE = "Free course"
PAID_HIRE = "Paid hire-train"
OWN_ONLY = "Nothing beyond its own certificate."

SALES = [
    # --- the Vikas Marg belt: Laxmi Nagar, Shakarpur ---
    e("TMS Campus", "laxmi-nagar",
      "D-223/1, 3rd Floor, Street No. 8, Vikas Marg, near Laxmi Nagar metro gate 5, Delhi 110092",
      note="Medical representative training across human anatomy and physiology, pharmacology, the diseases of the body's systems, personality development and English communication. Mock interviews run as part of it, and the certificate is the academy's own.",
      station="Laxmi Nagar", km=None, basis="area", kind=PAID_ACADEMY,
      worth=OWN_ONLY, worth_kind="own"),
    e("IIMR - Indian Institute of Medical Representative", "shakarpur",
      "A-157, Main Vikas Marg, Shakarpur, Delhi 110092",
      note="Medical representative and pharma management certificates from a Shakarpur campus, covering pharma management, industrial pharmacy, and QC and QA production. The certificate is the institute's own.",
      station="Laxmi Nagar", km=None, basis="area", kind=PAID_ACADEMY,
      worth=OWN_ONLY, worth_kind="own"),
    e("IPB - Institute of Professional Banking, Delhi", "shakarpur",
      "A-138/3, 2nd Floor, Main Vikas Marg, Shakarpur, New Delhi 110092",
      note="Retail banking sales taught online from the Delhi centre, covering branch banking products, customer acquisition and the sales process, with placement assistance. Eligibility is a graduate aged 21 to 27 with a CIBIL score above 700. The certificate is IPB's own.",
      station="Laxmi Nagar", km=None, basis="area", kind=PAID_ACADEMY,
      worth=OWN_ONLY, worth_kind="own"),
    # --- Motia Khan, behind Rani Jhansi Road ---
    e("SIMM - Saran Institute of Medical Representative and Management", "motia-khan",
      "3rd floor, 59 Rani Jhansi Road, above Canara Bank, Motia Khan, Sadar Bazaar, New Delhi 110055",
      note="Medical representative training covering pharma product knowledge, molecules and therapy areas, doctor communication and detailing, and sales targets. Interview practice and placement support are part of it, and the certificate is the institute's own.",
      station="Jhandewalan", km=None, basis="area", kind=PAID_ACADEMY,
      worth=OWN_ONLY, worth_kind="own"),
    # --- Mayur Vihar ---
    e("MRTI - Medical Representative Training Institute", "mayur-vihar-phase-3",
      "308, Plot No. 1 & 2, Sector G, Mayur Vihar Phase 3, Delhi 110096",
      note="Medical representative course run in modules, from pharma product and doctor-detailing work through interview practice to selection and placement support. The certificate is the institute's own.",
      station="Trilokpuri Sanjay Lake", km=None, basis="area", kind=PAID_ACADEMY,
      worth=OWN_ONLY, worth_kind="own"),
    # --- Dwarka ---
    e("Mindware Skill Development Centre", "dwarka-sector-12",
      "Dwarka Sector 12, New Delhi",
      note="Retail and sales skills taught in a Dwarka classroom or online, covering billing and POS, stock and display, sales executive and telesales. Its Medical Representative course is published on the same retail and billing syllabus as the rest, with the job title changed and no pharma modules, so this row is the retail sales course and not a pharma one.",
      station="Dwarka Sector 12", km=None, basis="area", kind=PAID_ACADEMY,
      worth=OWN_ONLY, worth_kind="own"),
    # --- Qutab Institutional Area, distance learning ---
    e("IGMPI - Institute of Good Manufacturing Practices India", "qutab-institutional-area",
      "C-6, Qutab Institutional Area, near Old JNU Campus, New Delhi 110016",
      note="Distance-learning certificate in medical sales representative work, covering pharma products, anatomy and therapy areas, and selling to doctors. It is run by a pharma-training institute and the certificate is IGMPI's own.",
      station="IIT Delhi", km=None, basis="area", kind=PAID_ACADEMY,
      worth=OWN_ONLY, worth_kind="own"),
    # --- Daryaganj ---
    e("Oorja Group of Institute", "darya-ganj",
      "3830/11, Lal Kothi, Main Pataudi House Road, near BM Chowk, Daryaganj, New Delhi 110006",
      note="Banking and BPO sales training that places candidates into bank sales desks, including credit-card sales roles in Delhi and the NCR. Training and placement are the same business here, and the certificate is the institute's own.",
      station="Delhi Gate", km=None, basis="area", kind=PAID_ACADEMY,
      worth=OWN_ONLY, worth_kind="own"),
    # --- free routes: an employer or a bank trains you and then employs you ---
    e("Axis Sales Academy", "delhi-city", "",
      note="Axis Bank's own hire-train-deploy programme, which trains graduates for sales roles and then employs them in the bank. Applications are online and the bank states it charges nothing to apply. No campus address is published, so this row carries no map link.",
      station="", km=None, basis="area", nometro=True, kind=FREE_HIRE),
    e("LIC agent training", "delhi-city", "",
      note="Not a course but the route into selling for LIC. Apply at your nearest branch office, train at the Divisional or Agency Training Centre, then sit IRDAI's pre-recruitment examination. Agents are appointed on commission and not a salary, and no single training address exists, so this row carries no map link.",
      station="", km=None, basis="area", nometro=True, kind=FREE_COMMISSION),
    e("Genpact", "connaught-place",
      "12A, Ground Floor, Prakash Deep Building 7, Tolstoy Marg, New Delhi 110001",
      note="Hires graduates into finance-and-accounting and customer operations and trains them in-house rather than selling a course. The Delhi office is this address and its NCR floors are in Noida Sector 135. Its own careers page states it never requires applicants to pay to join its hiring process.",
      station="Barakhambha Road", km=None, basis="area", kind=FREE_HIRE),
    # --- Connaught Place and Barakhamba Road ---
    e("NTL Academy", "barakhamba-road",
      "701, New Delhi House, Barakhamba Road, New Delhi 110001",
      note="Banking and finance diploma taught in a classroom and online, covering banking operations, financial products and customer relationship management, with placement into banking roles. It is a finance course rather than a sales course, and the certificate is the academy's own.",
      station="Barakhambha Road", km=None, basis="area", kind=PAID_ACADEMY,
      worth=OWN_ONLY, worth_kind="own"),
    # --- the bank's own hire-train programme, run for it by NIIT ---
    e("NIIT IFBI - HDFC Bank ACE Banker programme", "delhi-city", "",
      note="NIIT IFBI runs HDFC Bank's ACE Banker programme, which trains graduates for retail branch banking, customer service and sales, and advertises an assured job as an assistant manager in the bank on completion. It is a paid programme run by NIIT rather than by the bank, and no Delhi campus address is published, so this row carries no map link.",
      station="", km=None, basis="area", nometro=True, kind=PAID_HIRE),
    # --- the two Attitude Academy branches, a computer institute that also runs BPO training ---
    e("Attitude Academy", "uttam-nagar",
      "WZ-15B, near Electronic Mart pillar 655, Main Najafgarh Road, Uttam Nagar, Delhi 110059",
      note="BPO and call-centre training covering CRM, telephonic etiquette, English speaking and voice-process practice, with placement assistance. It is a computer-training institute that runs the BPO course alongside its other trades, its second branch is in Yamuna Vihar, and the certificate is its own.",
      station="Uttam Nagar West", km=None, basis="area", kind=PAID_ACADEMY,
      worth=OWN_ONLY, worth_kind="own"),
    e("Attitude Academy", "yamuna-vihar",
      "B-2/19A, behind the B-block bus stand, Yamuna Vihar, Delhi 110053",
      note="BPO and call-centre training covering CRM, telephonic etiquette, English speaking and voice-process practice, with placement assistance. It is the eastern branch of a computer-training institute that runs the BPO course alongside its other trades, and the certificate is its own.",
      station="Yamuna Vihar", km=None, basis="area", kind=PAID_ACADEMY,
      worth=OWN_ONLY, worth_kind="own"),
    # --- the second insurance route, and a foundation floor in east Delhi ---
    e("SBI Life - Life Mitra advisor route", "delhi-city", "",
      note="The SBI Life route into selling its policies: apply online, send the documents, train with the insurer, then sit the examination and join as a Life Mitra. It is open to anyone 18 or over with a 10th pass, earnings are commission and performance incentives rather than a salary, and no training address is published, so this row carries no map link.",
      station="", km=None, basis="area", nometro=True, kind=FREE_COMMISSION),
    e("Tech Mahindra Foundation - ITEI Dilshad Garden", "dilshad-garden",
      "Nigam Pratibha Vidyalaya, Janta Flats, GTB Enclave, Delhi 110093",
      note="Free employability training run by a corporate foundation inside a Delhi government school, with customer relationship and sales and BFSI among its courses. It is a foundation centre and not a commercial academy, and its certificate is the foundation's own.",
      station="Dilshad Garden", km=None, basis="area", kind=FREE_COURSE),
]

CATEGORIES = [
    dict(slug="makeup-and-beauty", line="Makeup, hair, skin and nails", name="Makeup", entries=MAKEUP,
         blurb="Academies and institutes for makeup, hair, skin and nails, from the Lajpat Nagar market out to the far colonies.",
         note="Only four publish any seat or intake number, and two of those four are government: the Delhi government ITIs, 456 Cosmetology seats across nine institutes, and DSEU's 60-seat diploma. Where nothing is published the entry says so rather than carrying a guess."),
    dict(slug="cabin-crew", line="Cabin crew and air hostess", name="Flight", entries=CABIN,
         blurb="Cabin crew and air hostess training, not pilot schools.",
         note="Two chains run multi-centre here. There is no DGCA licence, exam or approval for cabin crew: airlines select crew themselves and train them after hiring, so an academy certificate is preparation for a selection day, not a qualification airlines require. Three on this list carry a 'DGCA recognised' badge and none of them can be. Only one publishes an intake number (Vision, 30 per track per year)."),
    dict(slug="hotel-training", line="Food production, service, housekeeping", name="Hotel", entries=HOTEL,
         blurb="Craft and diploma training in food production, F&B service, housekeeping and front office.",
         note="Two publish an intake number: IHM Pusa and DIHM&CT. NCHMCT's own affiliated lists confirm only three Delhi institutes, Pusa, DIHM&CT and IHM Ashok; everything else in the independent list issues its own certificate."),
    dict(slug="nursing", line="Council-recognised colleges, with seats", name="Nursing", entries=NURSING,
         blurb="Every institution the Delhi Nursing Council recognises, with its sanctioned seats.",
         note="3,456 seats a year. Seats come from the Delhi Nursing Council's recognised-institutes list dated 8 September 2026, except AIIMS, which the list omits: its 152 seats come from its 2026 prospectus and the Indian Nursing Council listing. Metro distances here are Google Maps walking routes, so they are walking km, unlike the other categories."),
    dict(slug="travel-and-tourism", line="IATA ticketing, GDS, airport handling", name="Travel", entries=TRAVEL,
         blurb="IATA ticketing, GDS, airport handling and travel management.",
         note="Two are on IATA's own authorised training centre register, TMI with code TMI and Bird Education Society with code QEV; the rest issue their own certificates. Delhi has no public-sector travel institute: IITTM at Noida is the region's government option and it is degree level, so it is not listed here."),
    dict(slug="bakery-and-culinary", line="Bakery, pastry and culinary arts", name="Bakery", entries=BAKERY,
         blurb="Bakery, pastry and culinary arts, from hobby courses to Level 3 diplomas.",
         note="All private, all in the west, south or centre. There is no government bakery diploma in Delhi: DSEU's diplomas are engineering-only and the ITI system runs no bakery trade. Seats are not published anywhere; what is printed instead is named in the entry, such as Delhi Bakery School's dated batch windows and Cook & Bake's 1:10 chef-to-student ratio."),
    dict(slug="events-and-mice", line="Events, weddings and MICE", name="Events", entries=EVENTS,
         blurb="Event management, wedding planning, and trade fair and convention management.",
         note="Clustered in South Extension, Greater Kailash II and Patel Nagar. Delhi itself has no MICE school: both trade-fair programmes are in Noida and Greater Noida. Wedding planning is a certificate inside these institutes rather than a school of its own. Seats are not published anywhere."),
    dict(slug="modelling", line="Modelling and pageant training", name="Modelling", entries=MODELLING,
         blurb="Academies that teach modelling, grooming and pageant work in Delhi.",
         note="14 entries, and the honest caveat is that no awarding body covers modelling in Delhi: every certificate here is the institute's own, and no academy publishes a seat or intake figure. Agencies that only sell portfolio shoots or charge for representation are left out; where the school is the training arm of an agency, the entry says so."),
    dict(slug="spa-and-wellness", line="Spa therapy, massage, body therapy", name="Spa", entries=SPA,
         blurb="Spa therapy, massage and body therapy, from short certificates to CIDESCO levels.",
         note="Blossom Kochhar is the only one confirmed on an international awarding body's register, CIDESCO school IN464. The rest issue their own certificates, and Sandhya Ramanadhar's is a Bharat Sevak Samaj diploma, which is a government-promoted society rather than a regulator and a low-weight certificate. Seats are not published anywhere."),
]
# ---- merged from the address pass and the Delhi Nursing Council seat set ----
FILLS = {
    # 1 Jan, the Sales trade: phone numbers as each institute publishes them on its own site.
    'tms-campus--laxmi-nagar': {'addr': '', 'phone': '9034034290', 'note': ''},
    'iimr-indian-institute-of-medical-representative--shakarpur': {'addr': '', 'phone': '8076905152', 'note': ''},
    'ipb-institute-of-professional-banking-delhi--shakarpur': {'addr': '', 'phone': '7272000034', 'note': ''},
    'simm-saran-institute-of-medical-representative-and-managemen--motia-khan': {'addr': '', 'phone': '011-42720200', 'note': ''},
    'mrti-medical-representative-training-institute--mayur-vihar-phase-3': {'addr': '', 'phone': '9868448877', 'note': ''},
    'mindware-skill-development-centre--dwarka-sector-12': {'addr': '', 'phone': '9717122688', 'note': ''},
    'igmpi-institute-of-good-manufacturing-practices-india--qutab-institutional-area': {'addr': '', 'phone': '011-26512850', 'note': ''},
    'oorja-group-of-institute--darya-ganj': {'addr': '', 'phone': '8447701053', 'note': ''},
    'ntl-academy--barakhamba-road': {'addr': '', 'phone': '8287535674', 'note': ''},
    'attitude-academy--uttam-nagar': {'addr': '', 'phone': '011-43522158', 'note': ''},
    'attitude-academy--yamuna-vihar': {'addr': '', 'phone': '011-43522158', 'note': ''},
    'riya-vashist-makeup-academy-studio--dwarka-sector-19': {'addr': 'Dwarka Sector 19, New Delhi', 'phone': '9953783110', 'note': ''},
    'tsl-institute--dwarka-sector-3': {'addr': 'K-1 Rajapuri Crossing, Sector 3, Dwarka, New Delhi 110059', 'phone': '011-45575171', 'note': 'Hotel management diplomas and certificates run from this campus.'},
    'royal-institute-of-advanced-studies--dwarka-sector-4': {'addr': 'S-5-6, Manish Twin Plaza, 2nd Floor, Sector 4, Dwarka, New Delhi 110075', 'phone': '9910209909', 'note': ''},
    'trinity-institute-of-professional-studies--dwarka-sector-9': {'addr': 'Institutional Area, Sector 9, Dwarka, New Delhi 110077', 'phone': '', 'note': 'GGSIPU college; journalism and mass communication is its media course.'},
    'british-ihm--patel-nagar': {'addr': '', 'phone': '', 'note': "Photos left out on purpose: the operator publishes one set of images across its centres, and the two frames that came back for this address are the same files as the Rohini listing's, a hotel bar and a kitchen, with no sign, board or landmark in either that ties it to this building, so neither is used here."},
    'british-ihm--rohini': {'addr': '', 'phone': '', 'note': "Photos left out on purpose: the two frames that came back for this address are the same files as the Patel Nagar listing's, a hotel bar and a kitchen, with no sign, board or landmark in either that ties it to this building, so neither is used here."},
    'ihm-ashok--chanakyapuri': {'addr': '', 'phone': '', 'note': "Photos left out on purpose: the gallery that came back for this address is Hotel Samrat's lobby, banquet hall and gardens, with no classroom, training restaurant or lab and no institute signage, so none of it is used here."},
    'future-aviation-institute--dwarka-sector-18': {'addr': '', 'phone': '', 'note': "The Maps page at this address belongs to Bright Future Aviation Institute Pvt. Ltd., a different school registered in 2024, and all twelve pictures on it are Bright Future's, so the row has no photos."},
    'ahilya-bai-college-of-nursing--lok-nayak': {'addr': 'Lok Nayak Hospital, New Delhi 110002', 'phone': '', 'note': ''},
    'aiims-college-of-nursing--ansari-nagar': {'addr': 'AIIMS, Sri Aurobindo Marg, Ansari Nagar, New Delhi 110029', 'phone': '', 'note': "AIIMS's own contact page; the college sits on the campus"},
    'aim-s-college-of-nursing--jwalapuri': {'addr': 'A-589-90, Jwalapuri, 4 Number, New Delhi 110087', 'phone': '', 'note': ''},
    'airborne-airhostess-academy--central-delhi': {'addr': 'Building No-25, Second Floor, Raja Garden, opposite Metro Pillar 377, Delhi 110015 (own contact page, listed as its Delhi head office).', 'phone': '', 'note': ''},
    'akanksha-college-of-nursing--gopal-nagar': {'addr': 'RZ-C-117, Gopal Nagar, Najafgarh, New Delhi 110043', 'phone': '', 'note': ''},
    'army-hospital-research-and-referral--delhi-cantt': {'addr': 'Army Hospital (R&R), near Subroto Park, Delhi Cantt, New Delhi', 'phone': '', 'note': 'Nursing Council prints it as R&R, Dhula Kuan, near Subroto Park'},
    'baba-haridass-college-of-nursing--jharoda-kalan': {'addr': 'Jharoda Kalan, Najafgarh, New Delhi 110072', 'phone': '', 'note': ''},
    'brahm-shakti-college-of-nursing--kanjhawala': {'addr': 'U-1/78, Budhi Vihar, Main Kanjhawala Road, Delhi 110086', 'phone': '', 'note': ''},
    'delhi-college-of-nursing--shyam-vihar': {'addr': 'Shyam Vihar Phase-I, New Delhi 110043', 'phone': '', 'note': ''},
    # 1 Jan, main's catch: a government ITI with a NO ADDRESS tag reads as sloppy. Four of the six
    # addresses come from the institute's own site; Mori Gate and Hastsal have no site of their own,
    # so theirs come from the Directorate's list of government institutes, which gives the street.
    'delhi-govt-iti-hastsal--hastsal': {'addr': 'Old Employment Exchange Building, Hastsal, New Delhi 110059', 'phone': '011-28121086', 'note': ''},
    'delhi-govt-iti-jahangirpuri--jahangirpuri': {'addr': 'Main Jahangirpuri Road, Block A, Jahangirpuri, Delhi 110033', 'phone': '011-27637928', 'note': ''},
    'delhi-govt-iti-mangolpuri--mangolpuri': {'addr': 'S-Block, Mangolpuri Industrial Area, Phase 1, near the Tata Power-DDL office, Delhi 110083', 'phone': '011-27918121', 'note': ''},
    'delhi-govt-iti-mayur-vihar--mayur-vihar': {'addr': '', 'phone': '011-22753998', 'note': 'DTE lists it as "ITI Khichripur, Mayur Vihar, Delhi" with phones 011-22753998 and 011-22750621. No street number.'},
    # keyed on the pre-rename id: NAME_FIX renames this row to 'Khichripur (Mayur Vihar)' after FILLS runs
    'delhi-govt-iti-mayur-vihar--mayur-vihar': {'addr': 'Dr. H.J. Bhabha ITI, Khichripur, Mayur Vihar Phase 1, Delhi 110091', 'phone': '011-22753998', 'note': ''},
    'delhi-govt-iti-mori-gate--mori-gate': {'addr': 'Savitri Bai Phule ITI for Women, Gokhale Road, Mori Gate, Delhi 110006', 'phone': '011-23967449', 'note': ''},
    'delhi-govt-iti-siri-fort--siri-fort': {'addr': 'Jija Bai ITI for Women, August Kranti Marg, Siri Fort, near Siri Fort Auditorium, New Delhi 110049', 'phone': '011-26491842', 'note': ''},
    'dharamshila-narayana-college-of-nursing--vasundhara-enclave': {'addr': 'Vasundhara Enclave, New Delhi 110096', 'phone': '', 'note': ''},
    'dhmi-run-by-dpmi-vocational-institute--central-delhi': {'addr': '', 'phone': '', 'note': 'No address. Its site carries no Delhi branch address at all, and the Delhi branch is a franchise of a chain that also runs outside Delhi. Phone or an enquiry form is all there is.'},
    'dpmi-vocational-institute--new-ashok-nagar': {'addr': 'B-28 & B-5, New Ashok Nagar, Delhi 110096', 'phone': '', 'note': ''},
    'dr-rml-hospital--baba-kharak-singh-marg': {'addr': 'Dr RML Hospital, Baba Kharak Singh Marg, near Gurudwara Bangla Sahib, Connaught Place, New Delhi 110001', 'phone': '', 'note': "hospital's own site"},
    'florence-nightingale-college-of-nursing-gtb-hospital--dilshad-garden': {'addr': 'G.T.B. Hospital, Dilshad Garden, Delhi 110095', 'phone': '', 'note': ''},
    'g-g-modeling-academy--delhi-city': {'addr': '', 'phone': '', 'note': 'No address. Both the agency site and the academy page give "Delhi" only, no area even. This row cannot carry a map link or a metro without a phone call.'},
    'ginni-devi-action-college-of-nursing--paschim-vihar': {'addr': 'FC-34-A-4, Paschim Vihar, New Delhi 110063', 'phone': '', 'note': ''},
    'hindu-rao-college-of-nursing--malka-ganj': {'addr': 'Hindu Rao Hospital, Bara Hindu Rao, Delhi 110007', 'phone': '', 'note': ''},
    'holy-family-college-of-nursing--okhla': {'addr': 'Okhla Road, New Delhi 110025', 'phone': '', 'note': ''},
    'hope-institute-of-hospitality-management--central-delhi': {'addr': '15A, Main Vikas Marg, Metro Pillar 54-55, Laxmi Nagar, Delhi 110092, near Nirman Vihar metro station (own site). Area should change to Laxmi Nagar.', 'phone': '', 'note': ''},
    'ihbas-college-of-nursing--dilshad-garden': {'addr': 'IHBAS, Tahirpur Road, Dilshad Garden, Delhi 110095', 'phone': '', 'note': ''},
    'impact-paramedical-and-health-institute--nangloi': {'addr': 'G-99/1, Laxmi Park Road, Saini Mohalla, Block G, Vandana Vihar, Nangloi, New Delhi 110041', 'phone': '', 'note': ''},
    'indraprastha-apollo-college-of-nursing--sarita-vihar': {'addr': "Indraprastha Apollo Hospitals, Mathura Road, Sarita Vihar, Jasola Vihar, New Delhi 110076 (hospital's own site). The Nursing Council prints Sarita Vihar 110044 for the Apollo school - same campus, one of the two pins is wrong; the hospital's own 110076 is the safer one.", 'phone': '', 'note': ''},
    'institute-of-liver-and-biliary-sciences--vasant-kunj': {'addr': 'D-1, Acharya Shree Tulsi Marg, Vasant Kunj, New Delhi', 'phone': '', 'note': 'Nursing Council prints no pin code'},
    'institute-of-para-medical-technology--chhatarpur': {'addr': 'D-5, Chhatarpur Pahari, 60 Feet Road, opposite BSES office, New Delhi 110074', 'phone': '', 'note': ''},
    'institute-of-paramedical-sciences-and-research--asola': {'addr': '192, Asola Fatehpur Beri, New Delhi 110074', 'phone': '', 'note': ''},
    'institute-of-public-health-and-hygiene--mahipalpur': {'addr': 'RZ-A-165, Mahipalpur Extension, Delhi 110037', 'phone': '', 'note': ''},
    'ipsm-institute-of-hotel-management--central-delhi': {'addr': 'D-507 & 508, Ramphal Chowk, Sector 7, Block D, Palam Extension, Dwarka, Delhi 110075 (own site). Area should change to Dwarka.', 'phone': '', 'note': ''},
    'k2n-beauty-lounge-academy--rohini': {'addr': '1st Floor, Pocket 2, 180, Sector 22, Rohini, Delhi 110086', 'phone': '', 'note': 'Its own site prints two addresses: this Pocket 2 one, shown as the teaching address, and C-99/5, near Radha Krishna Mandir, Rajiv Nagar Extension, Sector 37/22, Rohini, Delhi 110086. Both are printed because the site does not say which is the classroom.'},
    'kasturba-college-of-nursing--darya-ganj': {'addr': 'Kasturba Hospital, Darya Ganj, Delhi 110002', 'phone': '', 'note': ''},
    'lady-hardinge-medical-college--connaught-place': {'addr': 'Lady Hardinge Medical College, Connaught Place, New Delhi 110001', 'phone': '', 'note': ''},
    'lady-reading-health-school--bara-hindu-rao': {'addr': 'Bara Hindu Rao, Rani Jhansi Road, near Filmistan Cinema, Delhi 110006', 'phone': '', 'note': 'own site and the Nursing Council'},
    'lakme-academy-powered-by-aptech--saket': {'addr': '303, 2nd Floor, Saket Metro Station Gate No 2, Saiyad Ul Ajaib Village, Footover Bridge Sainik Farm, New Delhi 110030', 'phone': '', 'note': "Lakme Academy's own centre page"},
    'lakshmi-bai-batra-college-of-nursing--tughlakabad': {'addr': 'Batra Hospital & Research Centre, Tughlakabad Institutional Area, Vayusenabad, New Delhi 110062', 'phone': '', 'note': ''},
    'm-r-bharti-college-of-nursing--mundka': {'addr': '53/6, Firni Road, West Cabin Block, Mundka, New Delhi 110041', 'phone': '', 'note': ''},
    'maharaja-agarsain-college-of-nursing--narela': {'addr': 'Bawana Road, Narela, Delhi 110040', 'phone': '', 'note': ''},
    'mata-risalo-devi-college-of-nursing--narela': {'addr': 'Shiv Mandir Colony, Safiabad Road, Narela, Delhi 110040', 'phone': '', 'note': ''},
    'max-college-of-nursing--saket': {'addr': 'Max Super Speciality Hospital, 1 Press Enclave Road, Saket, New Delhi', 'phone': '', 'note': 'Nursing Council prints no pin code for this one'},
    'mbj-makeup-studio-and-salon--janakpuri': {'addr': '86A, Block C2B, Janakpuri, New Delhi 110058', 'phone': '', 'note': 'own site'},
    'new-delhi-ymca-iftd--connaught-place': {'addr': '1, Jai Singh Road, New Delhi 110001', 'phone': '', 'note': "New Delhi YMCA's own contact page"},
    'orane-international--aya-nagar': {'addr': 'Aya Nagar Bus Stand, near PNB Bank, near Arjangarh metro station, New Delhi 110047', 'phone': '', 'note': "Orane's Delhi-NCR locations page"},
    'orane-international--kamla-nagar': {'addr': '2nd & 3rd Floor, 14 UB, Bungalow Road, above Reebok showroom, Kamla Nagar, Delhi 110007', 'phone': '', 'note': 'own centre page'},
    'orane-international--najafgarh': {'addr': 'First Floor, 1643, opposite Najafgarh Thana Road, above IndusInd Bank, Todarmal Colony, Najafgarh, Delhi 110043', 'phone': '', 'note': "Orane's Delhi-NCR locations page"},
    'pachouli-school-of-aesthetics--karol-bagh': {'addr': '39, Samyak Tower, Pusa Road, Karol Bagh, New Delhi 110005', 'phone': '', 'note': "Pachouli's own contact page"},
    'pachouli-school-of-aesthetics--model-town': {'addr': 'B-7, First Floor, Model Town Phase 2, New Delhi 110009', 'phone': '', 'note': 'own contact page'},
    'pachouli-school-of-aesthetics--punjabi-bagh': {'addr': '30 NWA, Club Road, West Punjabi Bagh, New Delhi 110026', 'phone': '', 'note': 'own contact page'},
    'panna-dai-college-of-nursing-ddu-hospital--hari-nagar': {'addr': 'DDU Hospital, Hari Nagar, New Delhi 110064', 'phone': '', 'note': ''},
    'parul-garg-makeup-academy--moti-bagh': {'addr': '', 'phone': '', 'note': 'No street address found. A directory lists "Moti Bagh, Delhi 110021"; her own site publishes no address. This is the one-room-studio case - area and phone only.'},
    'pd-beauty-academy--rohini': {'addr': '', 'phone': '8130616206', 'note': 'No street address. Its own site names two salons, Rohini Sector 7 and Sector 8, with phones 81306 16206 and 85878 71230 and no building address. Teaching happens inside the salons.'},
    'ragini-makeovers-rk--nangloi': {'addr': '', 'phone': '', 'note': 'No address found on its own site or in any register; the site publishes a phone and a Nangloi area only.'},
    'rajiv-gandhi-cancer-institute-college-of-nursing--rohini-sector-5': {'addr': 'D-18, Sector 5, Rohini, Delhi 110085', 'phone': '', 'note': "institute's own site; the Nursing Council prints Sir Chotu Ram Marg, Institutional Area, Sector 5 - same campus"},
    'rajkumari-amrit-kaur-college-of-nursing--lajpat-nagar': {'addr': "Lajpat Nagar IV, near Moolchand metro station, New Delhi 110024 (college's own site). The Nursing Council prints Lajpat Nagar III for the same college - both are Lajpat Nagar, different block numbers; the college's own page is the teaching address.", 'phone': '', 'note': ''},
    'rajmata-vijayaraje-scindia-college-of-nursing--swami-dayanand': {'addr': 'Swami Dayanand Hospital, Dilshad Garden, Delhi 110095', 'phone': '', 'note': ''},
    'rufaida-college-of-nursing--jamia-hamdard': {'addr': 'Faculty of Nursing, Jamia Hamdard, Hamdard Nagar, New Delhi 110062', 'phone': '', 'note': ''},
    'rural-health-training-centre-najafgarh--najafgarh': {'addr': 'Rural Health Training Centre, Najafgarh, New Delhi 110073', 'phone': '', 'note': ''},
    'sai-academy-makeup-hair-studio--lajpat-nagar': {'addr': 'J-2-B, below Hira Sweets, Central Market, Lajpat Nagar II, New Delhi 110024', 'phone': '9899441032', 'note': 'own site; phone 098994 41032'},
    'salokaya-college-of-nursing--rithala': {'addr': 'Plot No. 1147, near Rithala Metro Station, Delhi 110085', 'phone': '', 'note': ''},
    'sant-parmanand-college-of-nursing--burari': {'addr': 'Sant Nagar, Burari, Delhi 110084', 'phone': '', 'note': ''},
    'sarah-college-of-nursing--budhpur': {'addr': 'KH-241, 243 and 245, near Jain Mandir Smarak, GT Karnal Road, Budhpur, New Delhi 110036', 'phone': '', 'note': ''},
    'saviour-college-of-nursing--ranhola': {'addr': 'Near HP petrol pump, Akash Vihar, Ranhola, New Delhi 110041', 'phone': '', 'note': ''},
    'shakuntla-college-of-nursing--jaunti': {'addr': 'Jaunti, Garhi Road, Jaunti, New Delhi 110081', 'phone': '', 'note': ''},
    'shivani-makeovers--dwarka': {'addr': '', 'phone': '', 'note': 'No street address. Its own site publishes no address; a wedding directory lists it at Sector 7, Dwarka, with no building or plot. Phone published on its site.'},
    'shreem-college-of-nursing--roshanpura': {'addr': 'Village Roshanpura, Block D, Prem Nagar Old Khera Road, New Delhi 110043', 'phone': '', 'note': ''},
    'sir-ganga-ram-college-of-nursing--rajinder-nagar': {'addr': 'Old Rajinder Nagar, New Delhi 110060', 'phone': '', 'note': ''},
    'skillup-pace--rajouri-garden': {'addr': '', 'phone': '', 'note': "No address. B&WSSC's empanelled list is the only register entry and gives the area only (Rajouri Garden, West Delhi). No street address, no phone published."},
    'skillup-pace--vikaspuri': {'addr': '', 'phone': '', 'note': 'Same: Vikaspuri, West Delhi, area only.'},
    'smt-j-r-t-moolchand-college-of-nursing--lajpat-nagar': {'addr': 'MCKR Hospital, Lajpat Nagar III, New Delhi 110024', 'phone': '', 'note': "Nursing Council; Moolchand's own site confirms Lajpat Nagar III near Moolchand metro"},
    'st-stephen-s-college-of-nursing--tis-hazari': {'addr': "St Stephen's Hospital, near Tis Hazari, Delhi 110054", 'phone': '', 'note': ''},
    'sushanto-institute-of-beauty-wellness--west-delhi': {'addr': '', 'phone': '', 'note': 'No address. Its own page says the institute moved to West Delhi and gives no street; it also says the original Aerocity spa closed in 2017. Area-level only, as the app already shows.'},
    'sushila-college-of-nursing--narela': {'addr': 'Gali No. 9, Gautam Colony, opposite Shiv Mandir, Safiabad Road, Narela, Delhi 110040', 'phone': '', 'note': ''},
    'swiss-school-of-beauty--dwarka': {'addr': 'Plot No 15, 2nd Floor, Palam Extension, Sector 7, Dwarka, New Delhi', 'phone': '', 'note': 'own microsite; it prints no pin code'},
    'swiss-school-of-beauty--rohini': {'addr': '240, Second Floor, Sector 7, Rohini, Delhi 110085', 'phone': '', 'note': 'own microsite'},
    'taran-virdi--lajpat-nagar': {'addr': 'Lower Ground Floor, B-70, Block B, Lajpat Nagar II, New Delhi 110024', 'phone': '', 'note': 'Taran Virdi Makeup Studio & Academy LLP; address from its booking listing, not its own page'},
    'the-red-fox-makeup-academy--rajouri-garden': {'addr': 'F-5, Shivaji Enclave, Rajouri Garden, New Delhi 110027', 'phone': '', 'note': 'own site'},
    'tirath-ram-shah-college-of-nursing--rajpur-road': {'addr': '1, Isher Das Sahney Road, Rajpur Road, Delhi 110054', 'phone': '', 'note': ''},
    'uk-international-london-beauty-school--lajpat-nagar': {'addr': '2nd Floor, B-6, Block B, Lajpat Nagar II, New Delhi 110024', 'phone': '', 'note': 'own site'},
    'us-international-beauty-school--rajouri-garden': {'addr': '1st Floor, J1/162A, Rajouri Garden, New Delhi 110027', 'phone': '', 'note': 'own site'},
    'vmmc-and-safdarjung-hospital--ansari-nagar': {'addr': 'VMMC & Safdarjung Hospital, Ansari Nagar West, New Delhi 110029', 'phone': '', 'note': "hospital's own site"},
    'lakme-academy-powered-by-aptech--dwarka-sector-12': {'addr': '301-304 Pankaj Plaza, Plot-9, Sector 6 Main Market, Dwarka', 'phone': '8510827999', 'note': ''},
}
CROSS = {
    'royal-institute-of-advanced-studies--dwarka-sector-4': {
        'text': "The same campus also teaches media and travel and tourism courses, listed under",
        'label': "Media", 'href': "#/c/media"},
    # A pointer between trades where one campus teaches in two of them. No
    # second row, so the centre count stays honest; the line does the work.
    'kalakriti-academy--vishnu-garden': {
        'text': "This campus also runs fashion design and professional make-up courses, listed under",
        'label': "Makeup", 'href': "#/c/makeup-and-beauty"},
}

CROSS_CAT = {
    'makeup-and-beauty': {
        'text': "Kalakriti Vardan Academy in Vishnu Garden runs fashion design and professional make-up courses from the same campus; the academy itself is listed under",
        'label': "Hotel", 'href': "#/c/hotel-training/a/vishnu-garden"},
}

ADDNOTE = {
    'us-international-beauty-school--rajouri-garden': "Maps has no listing for this school at this address, so the button searches its name.",
    'smt-j-r-t-moolchand-college-of-nursing--lajpat-nagar': "Maps ranks two other places above this college at this address and carries it under a longer name, so the button searches its name.",
    # Maps has no place for the school at this address: the row says so plainly.
    'lakme-academy-powered-by-aptech--lajpat-nagar': "Maps has no listing for this school at this address, so the button searches its name.",
    'frankfinn-institute-of-air-hostess-training--south-extension': "Maps has no listing for this school at this address, so the button searches its name.",
    'international-cabin-crew-academy-itnl--dwarka-sector-8': "Maps has no listing for this school at this address, so the button searches its name.",
    'vlcc-school-of-beauty--malviya-nagar': "Maps has no listing for this school at this address, so the button searches its name.",
    'british-ihm--nirman-vihar': "Maps has no listing for this campus, so the button searches the school's name.",
    'future-aviation-institute--dwarka-sector-18': "Maps has no listing for this school at this address, so the button searches its name.",
    'delhi-school-of-photography-patparganj--ip-extension': "Classes run at Mayo International School, and the school's office is E-6 Kalkaji, not a teaching venue.",
    'apeejay-institute-of-mass-communication-aimc--dwarka-sector-8': "The first picture is the institute's own frontage. The others are Apeejay campus pictures, so they place the school without showing the AIMC name.",
    # A caution that has to sit on the row itself, above the photo reason.
    'british-ihm--rohini': "Maps has no listing for the school, so the button opens its address. The operator also runs a site at Hotel City Park, KP Block, Poorvi Pitampura 110034, where it says classes are held inside the hotel. It lists that address under this Rohini branch, so confirm which site you would attend before paying.",
}

# Notes that go on the row exactly as written: plain prose about pictures or a
# listing, with no fee or course length for the commercial strip to take out.
NOTE_RAW = {
    'future-aviation-institute--dwarka-sector-18': "Maps has no listing for this school at this address, so the button searches its name. The Maps page at this address belongs to Bright Future Aviation Institute Pvt. Ltd., a different school registered in 2024, and all twelve pictures on it are Bright Future's, so the row has no photos.",
    'lakme-academy-powered-by-aptech--karol-bagh': "The gallery is nail-art close-ups, model portraits and admission graphics, and one of the images is the Janakpuri branch's student-congratulation poster. There is no photograph of the Karol Bagh premises.",
    'lakme-academy-powered-by-aptech--saket': "The gallery is nail art, bridal portraits and face and body art. No room, no building, no branch signage.",
    'lakme-academy-powered-by-aptech--dwarka-sector-12': "The gallery is model portraits, nail art, an Instagram story graphic and a Lakme Academy Dwarka logo card. No photograph of the premises.",
    'lakme-academy-powered-by-aptech--new-krishna-park': "The gallery is make-up close-ups, bridal portraits, a student grid graphic and Janakpuri-branch internship posters. New Krishna Park and the Janakpuri West branch are the same premises, so the posters are this branch's own. There is no photograph of the premises.",
    'lakme-academy-powered-by-aptech--satya-niketan': "The gallery is bridal and body-art portraits, nail art, an admission graphic and a Lakme Academy South Campus logo card. No room or building.",
    'wigp-model-training--karol-bagh': "The gallery is pageant stages, a runway, a workshop audience and WIGP promo cards. No photograph of the premises.",
    'ihbas-college-of-nursing--dilshad-garden': "The Maps page returns two images and only one of them opens, a tree-lined road. Nothing of the college.",
    'sandhya-ramanadhar-foundation--bawana': "The gallery is an AGM in a hotel banquet hall, with chandeliers and a seated audience, plus group photos and a selfie. Nothing of the foundation's own premises.",
    'sushanto-institute-of-beauty-wellness--west-delhi': "No address. Its own page says the institute moved to West Delhi and gives no street. It also says the original Aerocity spa closed in 2017. Area-level only, as the app already shows. Three of the four images are placeholder letter tiles and the fourth is a portrait. No photograph of the institute.",
    'dharamshila-narayana-college-of-nursing--vasundhara-enclave': "The photograph is the Dharamshila Narayana Superspeciality Hospital, the hospital the college sits in, not a separate college building.",
    'panna-dai-college-of-nursing-ddu-hospital--hari-nagar': "The photograph is Deen Dayal Upadhyay Hospital, the hospital the college sits in.",
    'sir-ganga-ram-college-of-nursing--rajinder-nagar': "The photographs are Sir Ganga Ram Hospital, the hospital the college sits in, not the college building.",
    'shakuntla-college-of-nursing--jaunti': "Maps lists this institute twice under the same name and neither listing carries any photos.",
    'delhi-school-of-photography-patparganj--ip-extension': "Maps serves one listing for Delhi School of Photography, covering both areas, and its gallery is student work, graduation groups and admission graphics, with no photograph of the premises.",
    'delhi-school-of-photography-vasant-kunj--vasant-kunj': "Maps serves one listing for Delhi School of Photography, covering both areas, and its gallery is student work, graduation groups and admission graphics, with no photograph of the premises.",
    'shivani-makeovers--dwarka': "Two Maps listings are named Shivani Makeovers and neither states Dwarka. No photograph that can be tied to this branch.",
    'ginni-devi-action-college-of-nursing--paschim-vihar': "No Maps listing carries this name. The Paschim Vihar entries are Action Nursing Institute and Sri Balaji Action Medical Institute, a different name, so no photograph can be tied to this college.",
    'max-college-of-nursing--saket': "No Maps listing carries this name. The Saket entries are the Max hospitals and Max Institute of Allied and Paramedical Education, a different institution, so no photograph can be tied to this college.",
    'pachouli-school-of-aesthetics-nutrition-and-wellness--karol-bagh': "The only listing for the school is Pachouli School Of Aesthetics, Nutrition & Wellness at Lok Vihar, Pitampura, and its single photo is 500 by 500 pixels, below the size this app uses.",
    'pachouli-school-of-aesthetics-nutrition-and-wellness--model-town': "Maps holds the Pachouli Aesthetics & Wellness Clinic at B-7 Model Town Phase 2 for this address, a clinic rather than the school, and a treatment room is not a training floor.",
    'pachouli-school-of-aesthetics-nutrition-and-wellness--punjabi-bagh': "Maps holds the Pachouli Aesthetics and Wellness Clinic at 30 NWA, Club Road, West Punjabi Bagh for this address, a clinic rather than the school.",
    'shweta-gaur-makeup-artist-bollywood-makeup-school--lajpat-nagar': "The gallery is a makeup artist at work on clients, a table of products and a mannequin hair style. No photograph of the premises.",
    'orane-international--najafgarh': "The gallery is a dark salon interior and a group photograph. Nothing that reads as the academy at page size.",
    'camrin-airhostess--south-extension': "The gallery is students posing inside the cabin mock-up, a group at a classroom table and a group outdoors. The mock cabin is never shown without people filling it.",
    'frankfinn-institute-of-air-hostess-training--janakpuri': "The gallery is a single wall poster, an Emirates cabin-crew poster with cartoon figures. No photograph of the premises.",
    'tnc-aviation--nehru-place': "The gallery is a student standing against a wall of framed photographs, a group outdoors and the airport sculpture. No photograph of the premises.",
    'institute-of-bakery-culinary-arts-ibca--new-krishna-park': "The gallery is pastry and plated-dessert close-ups, a logo card and group photographs of students in uniform. No photograph of the premises.",
    'hawk-tattoo-school--hauz-khas': "The gallery is tattoo close-ups on arms, legs and backs, a tattooist at work, a printed design poster, the logo and two clients posing on a sofa. No photograph of the premises.",
    'tgca-tedco-global-chefs-academy--connaught-place': "The gallery is plated dishes, desserts and pastries in close-up, the academy logo, and two chefs posing in front of a branded wall. No photograph of the premises.",
    'kalakriti-academy--vishnu-garden': "The gallery is a certification-ceremony collage, admission and logo posters, a stage performance, mannequin and cake product shots and a display table of bridal items for sale. No photograph of the premises.",
    'balajee-academy-of-talents--west-patel-nagar': "The gallery is stage performances, award-ceremony backdrops, an outdoor shoot and the logo. No photograph of the premises.",
}

# 1 Jan, the own-site pass on Makeup and Modelling. Nine rows already carried a written reason
# for having no picture, from the Maps pass, and NOTE_RAW wins over PHOTO_NOTE. Where the new
# finding adds a fact the old sentence did not have, it is appended to it rather than replacing
# it; the ITI Khichripur row already said its gallery is event photographs only, so it is left.
# 1 Jan: four of the ITI rows carried a sentence saying DTE gives no street, which stopped being
# true the moment the address went in. The two that now carry a frame keep no note at all.
NOTE_ADDRESS_FIX = {
    'delhi-govt-iti-mangolpuri--mangolpuri': '',
    'delhi-govt-iti-siri-fort--siri-fort': '',
    'delhi-govt-iti-khichripur-mayur-vihar--mayur-vihar': "Its own site's photo gallery holds only convocation and group photographs, so there is no picture of the premises to show.",
    # 1 Jan: this row carries three frames from the Maps pass, so it no longer says it has none.
    'delhi-govt-iti-jahangirpuri--jahangirpuri': '',
}

# 1 Jan, the retry of the sites that would not serve a page earlier. These REPLACE what the row
# already said rather than adding to it: the earlier sentence was 'its own site would not load',
# and some of these hosts serve a page and withhold the photographs, which is a different fact.
# A rewrite lands only on a row with no picture, like every other own-site finding.
NOTE_REWRITE = {
    "shriram-bharatiya-kala-kendra-kendra-training-institute--mandi-house": "Its own site now loads and its photographs are 430 pixel cards.",
    "lady-hardinge-medical-college--connaught-place": "Its own site's pages carry notices and forms, no photograph of the college.",
    "army-hospital-research-and-referral--delhi-cantt": "Its own site carries no photograph of the college.",
    "brahm-shakti-college-of-nursing--kanjhawala": "Its own site loads but its photographs could not be retrieved.",
    "max-college-of-nursing--saket": "Its own site's images are placeholders.",
    "delhi-school-of-photography-patparganj--ip-extension": "Its own site publishes course and hero photographs, not its premises.",
    "delhi-school-of-photography-vasant-kunj--vasant-kunj": "Its own site publishes course and hero photographs, not its premises.",
    "faculty-of-music-university-of-delhi--north-campus": "Its own site publishes event and group photographs.",
    "international-cabin-crew-academy-itnl--dwarka-sector-8": "Its own site uses stock cabin-crew photography.",
    "future-aviation-institute--dwarka-sector-18": "Its own site carries no photograph of the premises.",
    "orane-international--najafgarh": "Its own site publishes course and model imagery, not the centre.",
    "orane-international--vikaspuri": "Its own site publishes course and model imagery, not the centre.",
}

NOTE_APPEND = {

    # 1 Jan, Media and Theatre, the last two trades of the own-site pass. Verbatim from the lane;
    # they land only on rows that carry no picture, which is the rule the build now enforces.
    "shriram-bharatiya-kala-kendra-kendra-training-institute--mandi-house": "Its own site would not load when checked.",
    "triveni-kala-sangam-music-department--mandi-house": "Its own site's photographs are all thumbnails under 300 pixels.",
    "kathak-kendra--chanakyapuri": "Its own site's photographs are all 330 pixel thumbnails.",
    "tarang-global-music-academy--dwarka-sector-12": "Its own site publishes a stock photograph of students in a music class.",
    "apeejay-institute-of-mass-communication-aimc--dwarka-sector-8": "Its own site would not load when checked.",
    "nrai-school-of-mass-communication--gautam-nagar": "Its own site publishes banners with a camera operator and a presenter.",
    "gandharva-mahavidyalaya-new-delhi--ito": "Its own site carries a single poster, not the building.",
    "delhi-school-of-photography-patparganj--ip-extension": "Its own site would not load when checked.",
    "jamia-millia-islamia-a-j-k-mass-communication-research-centr--jamia-nagar": "Its own site's photographs are all thumbnails under 300 pixels.",
    "delhi-dance-academy--kalkaji": "Its own site's class photographs carry a burnt-in academy watermark.",
    "rkfma-r-k-films-and-media-academy--karol-bagh": "Its own site's photographs are all under 700 pixels.",
    "iics-indian-institute-of-creative-skills--lajpat-nagar": "Its own site publishes admission banners and a masterclass poster.",
    "delhi-film-academy--mehrauli": "Its own site publishes photographs of students holding cameras.",
    "kalari-kendram-delhi--netaji-subhash-place": "Its own site's photographs are all under 700 pixels.",
    "faculty-of-music-university-of-delhi--north-campus": "Its own site would not load when checked.",
    "pixel-photography-institute--paschim-vihar": "Its own site carries no photograph of the premises.",
    "shiamak-davar-institute-for-the-performing-arts-sdipa-delhi--pitampura": "Its own site's photographs are all thumbnails under 300 pixels.",
    "delhi-school-of-photography-vasant-kunj--vasant-kunj": "Its own site would not load when checked.",
    "padarpan-films-and-theatre-institute--jhandewalan": "No website of its own could be found.",
    "balajee-academy-of-talents--west-patel-nagar": "Its own site publishes course photographs of students with a camera.",
    "national-school-of-drama-nsd--mandi-house": "Its own site would not load when checked.",
    "shri-ram-centre-for-performing-arts-srcpa--mandi-house": "Its own site publishes collage banners of its productions.",
    "triveni-kala-sangam-theatre-department--mandi-house": "Its own site's photographs are all thumbnails under 300 pixels.",
    "barry-john-acting-studio-delhi--lajpat-nagar": "Its own site publishes portraits of its alumni and a logo strip.",
    "pancham-acting-academy--dwarka-sector-7": "Its own site publishes class group photographs and stage shots.",
    "dr-b-r-ambedkar-university-delhi-ma-performance-studies--kashmere-gate": "Its own site's images are all 346 pixel mobile banners.",
    "phoenix-theatre-in-education-company--rohini": "Its own site publishes group photographs of its team.",
    "actor-prepares-delhi--safdarjung-enclave": "Its own site publishes admission banners with its founder.",
    # 1 Jan, Nursing. These seven rows had no picture and already carried the Maps pass's reason;
    # the own-site finding is added to it, because it is a different fact from the same pass.
    'maharaja-agarsain-college-of-nursing--narela': 'Photos left out on purpose, the college publishes no photo gallery of its own, on its site or on its listing, so the row carries none rather than a borrowed picture. Its own site publishes admission posters and hospital stock imagery.',
    'aiims-college-of-nursing--ansari-nagar': 'Photos left out on purpose, the listing that comes back for this name resolves to the AIIMS College of Nursing campus in Bhubaneswar, not the Delhi college, so none of those pictures are used here. Its own site has only a thin wide strip of the campus, not a usable photograph of the building.',
    'ihbas-college-of-nursing--dilshad-garden': 'The Maps page returns two images and only one of them opens, a tree-lined road. Nothing of the college. Its own site shows the campus only inside a designed banner.',
    'smt-j-r-t-moolchand-college-of-nursing--lajpat-nagar': "Maps ranks two other places above this college at this address and carries it under a longer name, so the button searches its name. Photos left out on purpose, no Maps listing resolves for this college, the only name match was Rajkumari Amrit Kaur College of Nursing's page, a different college, so none are used here. Its own site publishes stock patient-care photography.",
    'shakuntla-college-of-nursing--jaunti': 'Maps lists this institute twice under the same name and neither listing carries any photos. Its own site carries a single banner image, no photograph of the building.',
    'ginni-devi-action-college-of-nursing--paschim-vihar': "No Maps listing carries this name. The Paschim Vihar entries are Action Nursing Institute and Sri Balaji Action Medical Institute, a different name, so no photograph can be tied to this college. Its own site shows the hospital only on an 'opening soon' announcement card.",
    # The other 34 of the delivered sentences belong to rows that already carry frames from the
    # Maps pass. They still say what the institute's own site had, so they are appended as sent.
    'ahilya-bai-college-of-nursing--lok-nayak': 'Its own site would not load when checked.',
    'aim-s-college-of-nursing--jwalapuri': 'No website of its own could be found.',
    'akanksha-college-of-nursing--gopal-nagar': 'Its own site uses stock nursing photography.',
    'army-hospital-research-and-referral--delhi-cantt': 'Its own site would not load when checked.',
    'baba-haridass-college-of-nursing--jharoda-kalan': 'No website of its own could be found.',
    'brahm-shakti-college-of-nursing--kanjhawala': 'Its own site would not load when checked.',
    'delhi-college-of-nursing--shyam-vihar': 'Its own site\'s classroom photograph is only 600 pixels wide, too small to use.',
    'dharamshila-narayana-college-of-nursing--vasundhara-enclave': 'Its own site publishes treatment and staff photography, not the building.',
    'dpmi-vocational-institute--new-ashok-nagar': 'Its own site publishes stock hospitality photography.',
    'dr-rml-hospital--baba-kharak-singh-marg': 'Its own site publishes convocation and group photographs, not the building.',
    'florence-nightingale-college-of-nursing-gtb-hospital--dilshad-garden': 'Its own site would not load when checked.',
    'hindu-rao-college-of-nursing--malka-ganj': 'Its own site publishes hospital scenes framed as a logo collage.',
    'indraprastha-apollo-college-of-nursing--sarita-vihar': 'Its own site\'s photograph of the building is only 300 pixels wide, too small to use.',
    'institute-of-liver-and-biliary-sciences--vasant-kunj': 'Its own site shows the building only inside a designed banner.',
    'institute-of-para-medical-technology--chhatarpur': 'Its own site publishes event and group photographs.',
    'institute-of-paramedical-sciences-and-research--asola': 'No website of its own could be found.',
    'institute-of-public-health-and-hygiene--mahipalpur': 'Its own site publishes group photographs of students holding banners.',
    'lady-hardinge-medical-college--connaught-place': 'Its own site would not load when checked.',
    'lady-reading-health-school--bara-hindu-rao': 'Its own site carries portraits and notices, no photograph of the building.',
    'lakshmi-bai-batra-college-of-nursing--tughlakabad': 'Its own site shows the hospital only inside designed banners.',
    'm-r-bharti-college-of-nursing--mundka': 'Its own site\'s photograph of the building carries a slogan band across it.',
    'panna-dai-college-of-nursing-ddu-hospital--hari-nagar': 'Its own site shows the hospital only inside a designed collage.',
    'rajiv-gandhi-cancer-institute-college-of-nursing--rohini-sector-5': 'Its own site shows the hospital only inside designed cards.',
    'rajkumari-amrit-kaur-college-of-nursing--lajpat-nagar': 'Its own site publishes stock photography of students studying.',
    'rufaida-college-of-nursing--jamia-hamdard': 'Its own site shows the campus only as a collage headed \'The Vibrant Campus\'.',
    'rural-health-training-centre-najafgarh--najafgarh': 'Its own site carries portraits and a group photograph, no picture of the building.',
    'salokaya-college-of-nursing--rithala': 'Its own site uses stock nursing photography.',
    'sant-parmanand-college-of-nursing--burari': 'Its own site shows the nursing school only inside a designed banner.',
    'sarah-college-of-nursing--budhpur': 'Its own site\'s classroom photographs are only 400 pixels square, too small to use.',
    'saviour-college-of-nursing--ranhola': 'Its own site publishes portraits and a banner graphic.',
    'shreem-college-of-nursing--roshanpura': 'No website of its own could be found.',
    'sir-ganga-ram-college-of-nursing--rajinder-nagar': 'Its own site publishes award banners, not the building.',
    'st-stephen-s-college-of-nursing--tis-hazari': 'Its own site\'s photograph of the college sign is a 1865 by 389 strip, too thin to use.',
    'tirath-ram-shah-college-of-nursing--rajpur-road': 'Its own site would not load when checked.',
    'max-college-of-nursing--saket': 'No Maps listing carries this name. The Saket entries are the Max hospitals and Max Institute of Allied and Paramedical Education, a different institution, so no photograph can be tied to this college. Its own site would not load when checked.',
    'lakme-academy-powered-by-aptech--dwarka-sector-12': 'Its own centre page shows the same chain-wide gallery of models and events, not the centre.',
    'lakme-academy-powered-by-aptech--karol-bagh': 'Its own centre page shows the same chain-wide gallery of models and events, not the centre.',
    'lakme-academy-powered-by-aptech--new-krishna-park': 'Its own centre page shows the same chain-wide gallery of models and events, not the centre.',
    'lakme-academy-powered-by-aptech--saket': 'Its own centre page shows the same chain-wide gallery of models and events, not the centre.',
    'lakme-academy-powered-by-aptech--satya-niketan': 'Its own centre page shows the same chain-wide gallery of models and events, not the centre.',
    'orane-international--najafgarh': 'Its own site could not be read for a photograph of this centre.',
    'shweta-gaur-makeup-artist-bollywood-makeup-school--lajpat-nagar': 'Its own site publishes only admission adverts and portraits.',
    'wigp-model-training--karol-bagh': 'Its own site publishes only trainer portraits.',

    # 1 Jan, Flight. Nine rows, no frames, and not one flight school photographs its own building.
    'alaska-aviation-academy--dwarka-sector-7': 'Its own site carries no photograph of the premises.',
    'alaska-aviation-academy--palam-village': 'Its own site carries no photograph of the premises.',
    'aptech-aviation-academy--preet-vihar': 'Its own site would not load when checked.',
    'camrin-airhostess--south-extension': 'Its own site carries no photograph of the premises.',
    'cita-aviation-academy--dwarka-sector-23': 'Its own site\'s images are logo and visa-flag strips.',
    'fly-aia--dwarka-sector-1': 'Its own site publishes a group photograph of students in uniform and a location map.',
    'future-aviation-institute--dwarka-sector-18': 'Its own site would not load when checked.',
    'international-cabin-crew-academy-itnl--dwarka-sector-8': 'Its own site would not load when checked.',
    'tnc-aviation--aerocity': 'Its own site publishes team photographs and its logo.',

    # 1 Jan, Travel and Tattoo. Twelve rows sent a sentence; only the two with no picture keep it.
    'bird-education-society-for-travel-tourism--connaught-place': 'Its own site publishes course cards, not the premises.',
    'frankfinn-institute-of-air-hostess-training--rajouri-garden': 'Its own site publishes placement and course banners.',
    'hawk-tattoo-school--hauz-khas': 'Its own site\'s studio photographs show artists drawing at a desk, not the studio.',
    # 1 Jan: Inkinn's own site sent two 768 px frames, the studio room and the corridor, so the
    # sentence saying its photographs were too small to use is gone.
    'manjeet-tattooz-academy--tilak-nagar': 'Its own site publishes watermarked tattoo photographs.',
    'permanent-foundation-madhulika-upadhyay--lajpat-nagar': 'Its own site publishes studio portraits of models, not the studio.',
    'pure-ink-tattoo-studio-training--vishnu-garden': 'Its own site publishes tattoo and piercing close-ups, all 768 pixels wide.',
    'sea-of-ink-tattoos-academy--punjabi-bagh': 'Its own site publishes tattoo photographs, not the studio.',
    'tattoosphere-tattoo-piercing-academy--surajmal-vihar': 'Its own site\'s home banner is a close-up of a tattoo being done.',
    'the-ink-boy-tattoo-piercing-studio--lajpat-nagar': 'Its own site publishes tattoo designs and flash sheets.',
    'the-tourism-school--connaught-place': 'Its own site carries no photograph of the premises.',
    'tmi-academy--defence-colony': 'Its own site publishes aircraft and portrait stock imagery.',

    # 1 Jan, Hotel and Bakery. Eight rows with no frame; the ninth, Delhi Bakery School, sent two
    # pictures of its own teaching kitchen and carries those instead.
    'british-ihm--patel-nagar': 'Its own site publishes teacher portraits and food styling shots, not the building.',
    'british-ihm--rohini': 'Its own site publishes teacher portraits and food styling shots, not the building.',
    'cook-bake-academy--paschim-vihar': 'Its own site publishes kitchen action and group photographs of chefs.',
    'ihm-ashok--chanakyapuri': 'Its own site would not load when checked.',
    'iica-international-institute-of-culinary-arts--hauz-khas': 'Its own site\'s course images are all 480 pixels, too small to use.',
    'indian-hotel-academy-iha--vasant-kunj': 'Its own site publishes group photographs of students in uniform.',
    'institute-of-bakery-culinary-arts-ibca--vikaspuri': 'Its own site publishes course poster images of plated food.',
    'tgca-tedco-global-chefs-academy--connaught-place': 'Its own site\'s course images are all 400 pixels, too small to use.',
    # 1 Jan, Spa and wellness. Nine rows, no frames sent; the sentence says what the own site had.
    # Four of the nine already carry Maps frames, so the sentence sits under them as the own-site finding.
    'aarya-beauty-wellness-academy--chhatarpur': 'Its own site publishes teaching-session photographs, not the building.',
    'blossom-kochhar-college-of-creative-arts-design--greater-kailash': 'Its own site publishes masterclass and make-up look photography, not the college.',
    'london-beauty-academy--paschim-vihar': 'Its own site publishes model portraits, not the premises.',
    'orane-international--vikaspuri': 'Its own site publishes course graphics and make-up close-ups, not the centre.',
    'pachouli-school-of-aesthetics-nutrition-and-wellness--karol-bagh': 'Its own site advertises treatments with banner cards, not the institute\'s premises.',
    'pachouli-school-of-aesthetics-nutrition-and-wellness--model-town': 'Its own site advertises treatments with banner cards, not the institute\'s premises.',
    'pachouli-school-of-aesthetics-nutrition-and-wellness--punjabi-bagh': 'Its own site advertises treatments with banner cards, not the institute\'s premises.',
    'sandhya-ramanadhar-foundation--bawana': 'Its own site publishes group demonstration photographs, not the building.',
    'sushanto-institute-of-beauty-wellness--west-delhi': 'Its own site carries product and graphic imagery, not the institute.',
}
# 1 Jan, the owner's rule: a row either shows the place or says why it cannot. These own-site
# findings are therefore applied only to rows that carry no picture at all, at the point the
# row is written out; a row with frames keeps its frames and loses the sentence.

MAPS_FIX = {
    # 1 Jan: the Maps entry at 205 Barakhamba Road is a duplicate Google marks permanently
    # closed; the academy's own site gives 701, New Delhi House, which this row already carries.
    'ntl-academy--barakhamba-road': "https://www.google.com/maps/search/?api=1&query=NTL%20Academy%2C%20701%2C%20New%20Delhi%20House%2C%20Barakhamba%20Road%2C%20New%20Delhi%20110001",
    # No place page resolves under this name, so the button searches the name and nothing else.
    'royal-institute-of-advanced-studies--dwarka-sector-4': "https://www.google.com/maps/search/?api=1&query=Royal+Institute+of+Advanced+Studies",
    'us-international-beauty-school--rajouri-garden': "https://www.google.com/maps/search/?api=1&query=US+International+Beauty+School",
    'smt-j-r-t-moolchand-college-of-nursing--lajpat-nagar': "https://www.google.com/maps/search/?api=1&query=Smt+J+R+T+Moolchand+College+of+Nursing",
    # Maps carries no listing for the school at this address, so the button searches
    # the school's own name and nothing else; the row says so.
    'lakme-academy-powered-by-aptech--lajpat-nagar': "https://www.google.com/maps/search/?api=1&query=Lakme+Academy+powered+by+Aptech",
    'frankfinn-institute-of-air-hostess-training--south-extension': "https://www.google.com/maps/search/?api=1&query=Frankfinn+Institute+of+Air+Hostess+Training",
    'international-cabin-crew-academy-itnl--dwarka-sector-8': "https://www.google.com/maps/search/?api=1&query=International+Cabin+Crew+Academy+ITNL",
    'vlcc-school-of-beauty--malviya-nagar': "https://www.google.com/maps/search/?api=1&query=VLCC+School+of+Beauty",
    'british-ihm--nirman-vihar': "https://www.google.com/maps/search/?api=1&query=British+IHM",
    # No place pin exists for this school; Maps only carries the newer school at the
    # same address, so the button searches the name we mean and nothing else.
    'pachouli-school-of-aesthetics-nutrition-and-wellness--karol-bagh': "https://www.google.com/maps/search/?api=1&query=Pachouli%20School%20Of%20Aesthetics%2C%20Nutrition%20%26%20Wellness%20Lok%20Vihar%20Pitampura",
    'lakme-academy-powered-by-aptech--dwarka-sector-12': "https://www.google.com/maps/search/?api=1&query=Lakm%C3%A9%20Academy%20Dwarka%20Pankaj%20Plaza%20Sector%206",
    'future-aviation-institute--dwarka-sector-18': "https://www.google.com/maps/search/?api=1&query=Future+Aviation+Institute",
    # An exact place pin, where the search query would land somewhere else.
    'british-ihm--rohini': "https://www.google.com/maps/place/C-9%2F8,+Bhagwan+Mahavir+Marg,+Pocket+9,+Sector+8C,+Rohini,+Delhi,+110085/@28.704823,77.128458,17z/data=!3m1!4b1!4m6!3m5!1s0x390d03df0a170e21:0xb4187f89e2b3f7e5!8m2!3d28.704823!4d77.128458!16s%2Fg%2F11w8krwhfk",
}

PHOTO_NOTE = {
    # 1 Jan, the own-site pass on Makeup and Modelling: the lane's sentences for the thirty rows
    # whose own site had no usable frame of the premises. Verbatim, one per row.
    'delhi-govt-iti-hastsal--hastsal': 'No website of its own could be found for this ITI.',
    'delhi-govt-iti-khichripur-mayur-vihar--mayur-vihar': "Its own site's photo gallery holds only convocation and group photographs.",
    'delhi-govt-iti-mori-gate--mori-gate': 'No website of its own could be found for this ITI.',
    'international-beauty-academy--pandav-nagar': 'Its own site publishes only stock photography.',
    'jawed-habib-academy--prashant-vihar': 'Its own site publishes only franchise advertising and portraits of its founder.',
    'lakme-academy-powered-by-aptech--dwarka-sector-12': 'Its own centre page shows the same chain-wide gallery of models and events, not the centre.',
    'lakme-academy-powered-by-aptech--karol-bagh': 'Its own centre page shows the same chain-wide gallery of models and events, not the centre.',
    'lakme-academy-powered-by-aptech--lajpat-nagar': 'Its own centre page shows the same chain-wide gallery of models and events, not the centre.',
    'lakme-academy-powered-by-aptech--new-krishna-park': 'Its own centre page shows the same chain-wide gallery of models and events, not the centre.',
    'lakme-academy-powered-by-aptech--preet-vihar': 'Its own centre page shows the same chain-wide gallery of models and events, not the centre.',
    'lakme-academy-powered-by-aptech--saket': 'Its own centre page shows the same chain-wide gallery of models and events, not the centre.',
    'lakme-academy-powered-by-aptech--satya-niketan': 'Its own centre page shows the same chain-wide gallery of models and events, not the centre.',
    'new-delhi-ymca-iftd--connaught-place': 'Its own site has a photograph of the IFT building but only at 600 pixels wide, too small to use.',
    'orane-international--najafgarh': 'Its own site could not be read for a photograph of this centre.',
    'parul-garg-makeup-academy--moti-bagh': "Her own site's studio photographs are captioned for her Gurgaon and Delhi studios together, so none can be tied to this address.",
    'shweta-gaur-makeup-artist-bollywood-makeup-school--lajpat-nagar': 'Its own site publishes only admission adverts and portraits.',
    'skillup-pace--rajouri-garden': 'No website of its own could be found.',
    'skillup-pace--vikaspuri': 'No website of its own could be found.',
    'us-international-beauty-school--rajouri-garden': 'Its own site uses stock photography.',
    'vlcc-school-of-beauty--malviya-nagar': 'Its own centre page carries banners and course graphics, no photograph of the centre.',
    'fima-frankfinn-institute-of-modelling-and-acting-janakpuri--janakpuri': 'Its own site publishes runway and studio shots, not its premises.',
    'fima-frankfinn-institute-of-modelling-and-acting-tagore-gard--tagore-garden': 'Its own site publishes runway and studio shots, not its premises.',
    'g-g-modeling-academy-gng-models--delhi-city': 'Its own site publishes only a collage of its models.',
    'gleamdiva-academy--dwarka-sector-7': 'Its own site publishes only student and pageant photographs.',
    'jdvc-janki-devi-vocational-centre--karol-bagh': 'Its own site publishes only convocation and event photographs.',
    'new-talent-models-grooming-school--rajouri-garden': 'No website of its own could be found.',
    'roxy-models--daya-basti': 'Its own site publishes only portfolio albums of its models.',
    'sky-academy-modelling-certificate--pitampura': 'No website of its own could be found.',
    'studio-19-modeling-academy--lajpat-nagar': 'Its own site carries only a company logo.',
    'wigp-model-training--karol-bagh': 'Its own site publishes only trainer portraits.',
    # 1 Jan, the Sales trade: the photo lane's nine sentences, verbatim, for the rows it could
    # not frame. The Genpact row is here because its frame is held, not because none came back.
    'mrti-medical-representative-training-institute--mayur-vihar-phase-3': "The listing carries only two photographs, the institute's logo and a group photograph in a classroom, and its own website publishes stock photography rather than its premises; there is no picture of the building or a classroom to show.",
    'igmpi-institute-of-good-manufacturing-practices-india--qutab-institutional-area': "The gallery is conference and award photographs, the IGMPI logo, and a signboard among trees, and its own website reuses the same award and event photographs; no photograph of the premises.",
    'ipb-institute-of-professional-banking-delhi--shakarpur': "The Delhi Centre listing carries one photograph, a course poster, and its own website publishes trainer portraits and logos rather than its premises; no photograph of the premises.",
    'attitude-academy--uttam-nagar': "The gallery is people holding certificates, course posters, the logo, and one classroom frame stamped with a GPS Map Camera watermark, and the chain's website publishes a banner collage and placed-student photographs; no clean photograph of this branch.",
    'ntl-academy--barakhamba-road': "The Maps entry for this address carries no retrievable photographs and the academy's own site publishes none, so there is no picture of the premises to show.",
    'tms-campus--laxmi-nagar': "The listing shows a photo button but serves the gallery only in the full view of Google Maps, and its own website does not resolve, so no photograph of the premises could be retrieved.",
    'tech-mahindra-foundation-itei-dilshad-garden--dilshad-garden': "No Maps listing exists for the Dilshad Garden centre, and the foundation's website was unreachable when checked, so no photograph of the premises could be retrieved.",
    'simm-saran-institute-of-medical-representative-and-managemen--motia-khan': "No Google Maps listing exists under this institute's name at its Motia Khan address, and its own website does not resolve, so there are no photographs of it to show.",
    'mindware-skill-development-centre--dwarka-sector-12': "No Google Maps listing exists under this centre's name, and it has no website of its own; the only Mindware entries in Dwarka are an infotech company and a label printer. No photograph of the premises.",
    'genpact--connaught-place': "No Google Maps listing exists for this Tolstoy Marg office; the only Genpact entry carrying photographs is the Noida campus, so there is no picture of this address to show.",
    # 1 Jan, the Sales trade: six routes with no premises of their own. Each one says why in
    # place of a picture, so an empty row reads as a fact and not as an oversight.
    'axis-sales-academy--delhi-city': "Photos left out on purpose: this is a bank's hire-train programme with no campus of its own, so there is no building to photograph.",
    'lic-agent-training--delhi-city': "Photos left out on purpose: the training happens at whichever divisional office the candidate joins through, so there is no single venue to photograph.",
    'sbi-life-life-mitra-advisor-route--delhi-city': "Photos left out on purpose: the insurer publishes no training address for its advisor route, so there is no venue to photograph.",
    'niit-ifbi-hdfc-bank-ace-banker-programme--delhi-city': "Photos left out on purpose: NIIT runs this programme at designated campuses it does not name on the page, so there is no address to photograph.",
    'concentrix--gurugram': "Photos left out on purpose: Concentrix publishes no street address for its Gurugram site, so there is no venue to photograph.",
    'generation-india--gurugram-sector-54': "Photos left out on purpose: the programme publishes no street address for its Gurugram training centre, so there is no venue to photograph.",
    'institute-of-bakery-culinary-arts-ibca--vikaspuri': "Photos left out on purpose: the gallery that comes back for this address is the same twelve images that sit on the New Krishna Park row, the operator's other address, and none of them shows a sign or a landmark that ties it to Vikaspuri, so none are used here.",
    'maharaja-agarsain-college-of-nursing--narela': "Photos left out on purpose: the college publishes no photo gallery of its own, on its site or on its listing, so the row carries none rather than a borrowed picture.",
    'aiims-college-of-nursing--ansari-nagar': "Photos left out on purpose: the listing that comes back for this name resolves to the AIIMS College of Nursing campus in Bhubaneswar, not the Delhi college, so none of those pictures are used here.",
    'sant-parmanand-college-of-nursing--burari': "Photos left out on purpose: the three images that come back for this address are two admission creatives and a street view, none of them the building, so none are used here.",
    'florence-nightingale-college-of-nursing-gtb-hospital--dilshad-garden': "Photos left out on purpose: the listing has a map page and no gallery, so there is no picture of this address to use.",
}

# Reasons from the photo lane for rows that carry no picture. The note already on a
# row wins over anything here.
PHOTO_NOTE_LANE = {
    'baba-haridass-college-of-nursing--jharoda-kalan': "Photos left out on purpose: the gallery that comes back for this campus is lawns, geese and a gate, with no building or sign that ties it to the college, so none are used here.",
    'jdvc-janki-devi-vocational-centre--karol-bagh': "Photos left out on purpose: no gallery came back for this name, so there is no picture of it to use.",
    'g-g-modeling-academy-gng-models--delhi-city': "Photos left out on purpose: no gallery came back for this name, so there is no picture of it to use.",
    'gleamdiva-academy--dwarka-sector-7': "Photos left out on purpose: no gallery came back for this name, so there is no picture of it to use.",
    'fima-frankfinn-institute-of-modelling-and-acting-janakpuri--janakpuri': "Photos left out on purpose: no gallery came back for this name, so there is no picture of it to use.",
    'studio-19-modeling-academy--lajpat-nagar': "Photos left out on purpose: no gallery came back for this name, so there is no picture of it to use.",
    'hkmt-models-hemant-kaila-model-trainer--malviya-nagar': "Photos left out on purpose: no gallery came back for this name, so there is no picture of it to use.",
    'sky-academy-modelling-certificate--pitampura': "Photos left out on purpose: no gallery came back for this name, so there is no picture of it to use.",
    'rkaad-r-k-academy-of-art-and-design--punjabi-bagh': "Photos left out on purpose: no gallery came back for this name, so there is no picture of it to use.",
    'fima-frankfinn-institute-of-modelling-and-acting-tagore-gard--tagore-garden': "Photos left out on purpose: no gallery came back for this name, so there is no picture of it to use.",
    'roxy-models--daya-basti': "Photos left out on purpose: the gallery is the agency's portfolio shots and an advertisement, not the premises, so none are used here.",
    'devil-z-tattooz-academy--greater-kailash': "Photos left out on purpose: no gallery of the academy came back for this address, so there is no picture of it to use.",
    'permanent-foundation-madhulika-upadhyay--lajpat-nagar': "Photos left out on purpose: the two usable images are the artist's promotional portrait and a healed tattoo, with no view of the studio, so neither is used here.",
    'phoenix-theatre-in-education-company--rohini': "Photos left out on purpose: every image in the gallery carries the company's logo across it, so none are used here.",
    'shiamak-davar-institute-for-the-performing-arts-sdipa-delhi--pitampura': "Photos left out on purpose: the gallery on this listing is a personal motorcycle and family photographs, not the studio, so none are used here.",
    'delhi-film-academy--mehrauli': "Photos left out on purpose: the frames show the academy's crew at work on a rooftop and on a set elsewhere, and none shows the building or a sign at this address, so none are used here.",
    'camrin-airhostess--south-extension': "Photos left out on purpose: the Maps listing for this address has no gallery, so there is no picture of it to use.",
    'fly-aia--dwarka-sector-1': "Photos left out on purpose: the gallery is selfies and letter tiles, and the one room frame is 700px, under the 800px floor, so none are used here.",
    'cita-aviation-academy--dwarka-sector-23': "Photos left out on purpose: the Maps gallery is a portrait headshot and a Costa Coffee panorama, neither of them this academy, so none are used here.",
    'alaska-aviation-academy--palam-village': "Photos left out on purpose: the Maps gallery is two letter tiles, with no photograph of the venue, so none are used here.",
    'aptech-aviation-academy--preet-vihar': "Photos left out on purpose: the Maps listing has no gallery, so there is no picture of this address to use.",
    'indian-hotel-academy-iha--vasant-kunj': "Photos left out on purpose: the gallery is award ceremonies and event photographs, a car advertisement and the logo, with no frame of the venue, so none are used here.",
    'lakme-academy-powered-by-aptech--lajpat-nagar': "Photos left out on purpose: the gallery is Instagram reel frames and advertisement creatives with the academy's handle and captions burnt into every frame, including the two that show the salon studio, so no frame is clean.",
    'orane-international--vikaspuri': "Photos left out on purpose: the gallery is pageant and graduation event photographs plus nail art, with no frame of the venue, so none are used here.",
    'international-beauty-academy--pandav-nagar': "Photos left out on purpose: the only image is a bridal model portrait, not this academy, so none is used here.",
    'jawed-habib-academy--prashant-vihar': "Photos left out on purpose: the gallery shows other businesses, the Affinity Luxe Salon and The Nail Studio shopfronts, and make-up portraits, nothing carrying this academy's signage, so none are used here.",
    'blossom-kochhar-college-of-creative-arts-design--greater-kailash': "Photos left out on purpose: the two images are a lit-up tent walkway at night and a selfie in a car, neither of them the school, so none are used here.",
    'us-international-beauty-school--rajouri-garden': "Photos left out on purpose: no Maps listing resolves under this name, so there is no picture of this address to use.",
    'vlcc-school-of-beauty--malviya-nagar': "Photos left out on purpose: no Maps listing resolves under this name, so there is no picture of this address to use.",
    'new-delhi-ymca-iftd--connaught-place': "Photos left out on purpose: the Maps place page has no photo gallery, so there is no picture of this address to use.",
    'alaska-aviation-academy--dwarka-sector-7': "Photos left out on purpose: the gallery holds two placeholder tiles and no photographs, so none are used here.",
    'international-cabin-crew-academy-itnl--dwarka-sector-8': "Photos left out on purpose: the single image is a logo card for Ellan Cabin Crew Academy, a different school, so none is used here.",
    'tnc-aviation--aerocity': "Photos left out on purpose: the gallery is placeholder letter tiles, stock portraits and students photographed by another school's aircraft, with no frame of this venue, so none are used here.",
    'smt-j-r-t-moolchand-college-of-nursing--lajpat-nagar': "Photos left out on purpose: no Maps listing resolves for this college, and the only name match was Rajkumari Amrit Kaur College of Nursing's page, a different college, so none are used here.",
}
for _k, _v in PHOTO_NOTE_LANE.items():
    PHOTO_NOTE.setdefault(_k, _v)

# Rows that already carry an address or phone note: the photo reason is a second
# sentence in the same note, address first, because a row with no picture and no
# explanation reads as an oversight.
PHOTO_APPEND = {
    'lakme-academy-powered-by-aptech--preet-vihar': "Photos left out on purpose: the gallery that comes back for this branch is a project graphic, a student being styled on one side and a poster board on the other, with no frame of the branch itself, so none are used here.",
    'new-talent-models-grooming-school--rajouri-garden': 'Photos left out on purpose: the gallery that came back for this school is a student and a trainer holding a certificate against a backdrop, with none of the room, so none are used here.',
    'delhi-govt-iti-mangolpuri--mangolpuri': "Photos left out on purpose: the official gallery is event photographs only, with no frame of the venue, so none are used here.",
    'delhi-govt-iti-hastsal--hastsal': "Photos left out on purpose: its Maps button searches the institute by name and area rather than opening a listing, and no gallery of the premises came back, so none are used here.",
    'delhi-govt-iti-mori-gate--mori-gate': "Photos left out on purpose: its Maps button searches the institute by name and area rather than opening a listing, and no gallery of the premises came back, so none are used here.",
    'delhi-govt-iti-siri-fort--siri-fort': "Photos left out on purpose: no Maps listing resolves under this name, so there is no picture of this address to use.",
    # keyed on the pre-rename id: NAME_FIX recomputes the slug later in the build
    'delhi-govt-iti-mayur-vihar--mayur-vihar': "Photos left out on purpose: the official gallery is event photographs only, with no frame of the venue, so none are used here.",
    'skillup-pace--rajouri-garden': "Photos left out on purpose: the single image is a digital-marketing course poster for the Rohini branch, so none is used here.",
    'skillup-pace--vikaspuri': "Photos left out on purpose: the single image is a course-list signboard photographed on a shutter, so none is used here.",
    'parul-garg-makeup-academy--moti-bagh': "Photos left out on purpose: the gallery is bridal model portfolio shots and a logo card, with no studio or building, so none are used here.",
}


SEATS = {
    'ahilya-bai-college-of-nursing--lok-nayak': 'B.Sc (Hons) Nursing 40',
    'aim-s-college-of-nursing--jwalapuri': 'ANM 40; GNM 60',
    'akanksha-college-of-nursing--gopal-nagar': 'ANM 20; GNM 35',
    'army-hospital-research-and-referral--delhi-cantt': 'B.Sc (Hons) Nursing 30; Post Basic Diploma 10',
    'baba-haridass-college-of-nursing--jharoda-kalan': 'ANM 30; GNM 50',
    'brahm-shakti-college-of-nursing--kanjhawala': 'GNM 50',
    'delhi-college-of-nursing--shyam-vihar': 'ANM 40; GNM 50',
    'dharamshila-narayana-college-of-nursing--vasundhara-enclave': 'Post Basic Diploma 10',
    'dpmi-vocational-institute--new-ashok-nagar': 'ANM 40; GNM 40',
    'dr-rml-hospital--baba-kharak-singh-marg': 'B.Sc (Hons) Nursing 50',
    'florence-nightingale-college-of-nursing-gtb-hospital--dilshad-garden': 'B.Sc (Hons) Nursing 77',
    'ginni-devi-action-college-of-nursing--paschim-vihar': 'GNM 30',
    'hindu-rao-college-of-nursing--malka-ganj': 'B.Sc (Hons) Nursing 20',
    'holy-family-college-of-nursing--okhla': 'GNM 50; B.Sc (Hons) Nursing 50; Post Basic B.Sc 30; M.Sc Nursing 25; Nurse Practitioner Critical Care 10',
    'ihbas-college-of-nursing--dilshad-garden': 'M.Sc Nursing 8; Post Basic Diploma 20',
    'impact-paramedical-and-health-institute--nangloi': 'ANM 50; GNM 50; B.Sc (Hons) Nursing 40',
    'indraprastha-apollo-college-of-nursing--sarita-vihar': 'GNM 50 (the council lists it as Apollo School of Nursing, Sarita Vihar)',
    'institute-of-liver-and-biliary-sciences--vasant-kunj': 'M.Sc Nursing 30',
    'institute-of-para-medical-technology--chhatarpur': 'ANM 30; GNM 45',
    'institute-of-paramedical-sciences-and-research--asola': 'ANM 40; GNM 40',
    'institute-of-public-health-and-hygiene--mahipalpur': 'ANM 50; GNM 50',
    'kasturba-college-of-nursing--darya-ganj': 'B.Sc (Hons) Nursing 20',
    'lady-hardinge-medical-college--connaught-place': 'B.Sc (Hons) Nursing 50',
    'lady-reading-health-school--bara-hindu-rao': 'ANM 40',
    'lakshmi-bai-batra-college-of-nursing--tughlakabad': 'B.Sc (Hons) Nursing 60',
    'm-r-bharti-college-of-nursing--mundka': 'GNM 40; B.Sc (Hons) Nursing 40',
    'maharaja-agarsain-college-of-nursing--narela': 'GNM 50; B.Sc (Hons) Nursing 50',
    'mata-risalo-devi-college-of-nursing--narela': 'ANM 30; GNM 60',
    'max-college-of-nursing--saket': 'Nurse Practitioner Critical Care 10',
    'panna-dai-college-of-nursing-ddu-hospital--hari-nagar': 'B.Sc (Hons) Nursing 40',
    'rajiv-gandhi-cancer-institute-college-of-nursing--rohini-sector-5': 'Post Basic Diploma 20',
    'rajkumari-amrit-kaur-college-of-nursing--lajpat-nagar': 'B.Sc (Hons) Nursing 75; M.Sc Nursing 24; Nurse Practitioner Critical Care 5',
    'rajmata-vijayaraje-scindia-college-of-nursing--swami-dayanand': 'GNM 20',
    'rufaida-college-of-nursing--jamia-hamdard': 'GNM 70; B.Sc (Hons) Nursing 60; Post Basic B.Sc 30; M.Sc Nursing 25',
    'rural-health-training-centre-najafgarh--najafgarh': 'ANM 40',
    'salokaya-college-of-nursing--rithala': 'ANM 40; GNM 60',
    'sant-parmanand-college-of-nursing--burari': 'GNM 50',
    'sarah-college-of-nursing--budhpur': 'ANM 40; GNM 50',
    'saviour-college-of-nursing--ranhola': 'ANM 50; GNM 60; B.Sc (Hons) Nursing 40',
    'shakuntla-college-of-nursing--jaunti': 'ANM 50; GNM 50; B.Sc (Hons) Nursing 50',
    'shreem-college-of-nursing--roshanpura': 'GNM 60',
    'sir-ganga-ram-college-of-nursing--rajinder-nagar': 'GNM 40',
    'smt-j-r-t-moolchand-college-of-nursing--lajpat-nagar': 'GNM 30',
    'st-stephen-s-college-of-nursing--tis-hazari': 'GNM 50; B.Sc (Hons) Nursing 50; Post Basic B.Sc 20; M.Sc Nursing 15',
    'sushila-college-of-nursing--narela': 'ANM 30; GNM 60; B.Sc (Hons) Nursing 50; Post Basic B.Sc 30',
    'tirath-ram-shah-college-of-nursing--rajpur-road': 'GNM 30',
    'vmmc-and-safdarjung-hospital--ansari-nagar': 'B.Sc (Hons) Nursing 50',
}
AREA_FIX = {'airborne-airhostess-academy--central-delhi': 'raja-garden', 'hope-institute-of-hospitality-management--central-delhi': 'laxmi-nagar', 'ipsm-institute-of-hotel-management--central-delhi': 'dwarka-sector-7'}

# An area correction that must not move the row's id: AREA_FIX rebuilds the slug from name+area,
# which renames a live row, so this one sets the area and its label only.
AREA_LABEL_FIX = {
    'lakme-academy-powered-by-aptech--dwarka-sector-12': 'dwarka-sector-6',
    'pachouli-school-of-aesthetics-nutrition-and-wellness--karol-bagh': 'pitampura',
    # 1 Jan: six rows whose own address names a sector, moved out of plain Dwarka and plain Rohini.
    # They go here rather than in AREA_FIX because AREA_FIX also rebuilds the id from name+area,
    # which would rename all six - and the frames are filed against the ids they carry now.
    'swiss-school-of-beauty--dwarka': 'dwarka-sector-7',
    'vlcc-school-of-beauty--dwarka': 'dwarka-sector-7',
    'k2n-beauty-lounge-academy--rohini': 'rohini-sector-22',
    'swiss-school-of-beauty--rohini': 'rohini-sector-7',
    'british-ihm--rohini': 'rohini-sector-8c',
    'phoenix-theatre-in-education-company--rohini': 'rohini-sector-15',
}
NAME_FIX = {'delhi-govt-iti-mayur-vihar--mayur-vihar': 'Delhi Govt ITI, Khichripur (Mayur Vihar)'}
# Display name only: the id stays as it is, because photos.json and every
# correction table above are keyed on the id. A renamed slug would orphan the
# row's frames and put it back to empty without anyone noticing.
NAME_ONLY = {
    'sant-parmanand-college-of-nursing--burari': 'Sant Parmanand School of Nursing',
    'sarah-college-of-nursing--budhpur': 'Sarah School of Nursing',
}


WORTH_NOTE = ("Checkable means the awarding body's own register confirms it. Claim means the institute says so "
              "and no register was checked. Own means it issues its own certificate, which is not the same as a "
              "bad school: hotels and salons hire on the interview and the practical test.")

# ---- trades added from the hospitality research, merged 31 Dec ----
NEW_NCR = [{"category": "cruise", "name": "MSC Training Academy", "addr": "Greater Noida", "area": "Greater Noida", "note": "MSC Cruises' own pre-boarding training academy in Greater Noida, run with IMI, for hotel-department roles aboard. NCR, not Delhi. STCW certification is separate and the candidate's own."}, {"category": "cruise", "name": "Visan Hospitality", "addr": "Gurgaon", "area": "Gurgaon", "note": "Cruise-line course inside a hospitality college: F&B service, food production, front office, kitchen operations and interview preparation for ship jobs. NCR, not Delhi."}, {"category": "guides", "name": "IITTM - Indian Institute of Tourism and Travel Management", "addr": "Noida campus", "area": "Noida", "note": "Autonomous body under the Ministry of Tourism; runs guide training and the Regional Level Guide programme, and hosts the Ministry's Incredible India Tourist Facilitator/Guide (IITF/IITG) online certification. NCR, not Delhi."}, {"category": "modelling", "name": "AAFT - Asian Academy of Film and Television", "addr": "FC-14/15, Sector 16A, Noida Film City, Noida 201301", "area": "Noida", "note": "Certificate in Modelling, 3 months, 5 days a week, 80:20 practical to theory; runway, posing, camera confidence, grooming, portfolio, fitness and body language. NCR, not Delhi. Certificate is the school's own."}, {"category": "acting", "name": "AAFT - Asian Academy of Film and Television", "addr": "FC-14/15, Sector 16A, Noida Film City, Noida 201301", "area": "Noida", "note": "Film school with acting programmes for film and television; certificate is the school's own. NCR, not Delhi."}, {"category": "acting", "name": "The Indian School of Acting", "addr": "628, Upper Ground, Market Complex, Sector 5, Vaishali, Ghaziabad 201019", "area": "Ghaziabad", "note": "Camera acting and theatre training for films, TV and stage; certificate is the school's own. NCR, not Delhi."}, {"category": "media", "name": "The Danceworx", "addr": "C-2, Creche Plot, Sushant Lok Phase 1, near Vyapar Kendra, Gurgaon 122002", "area": "Gurgaon", "note": "Contemporary, ballet and jazz dance school that teaches in Delhi but publishes only its Gurgaon head office address, so it cannot be pinned to a Delhi venue. NCR address given."}, {"category": "media", "name": "Shifu Kanishka Combatives", "addr": "G-12, Sector 27, near Kailash Hospital, Noida 201301", "area": "Noida", "note": "Action choreography for films taught through Shaolin kung fu, Pekiti Tirsia Kali and combat systems. NCR, not Delhi."}, {"category": "media", "name": "AAFT - Asian Academy of Film and Television", "addr": "FC-14/15, Sector 16A, Noida Film City, Noida 201301", "area": "Noida", "note": "Film school covering direction, cinematography, editing, sound and acting; certificates are the school's own. NCR, not Delhi."}]

NEW_CATEGORIES = [
    dict(slug="bar", name="Bar", line="Bartending and bar service", blurb="The schools that teach bartending and bar service in Delhi.", note="Two academies in the whole city, both in Ghitorni. No seat or intake figure is published by either. Hotel-school bartending modules are not listed separately because they sit inside hotel courses, not as a bar school.", entries=[
        e("Sipp N Easy Bartending Academy", "ghitorni", "711, Ghitorni Village, near MCD School, New Delhi 110030", seats="", note="Professional bartending: 3 months, 5 days a week, 2 hours a day, Rs 60,000, with 60-plus cocktail and mocktail practicals behind the bar, covering bar operations, beverages, cocktail making and flair. Certificate is the academy's own.", station="Ghitorni", km=None, basis="area"),
        e("Barwizard Bar Academy", "ghitorni", "101/401, Market, Ghitorni, New Delhi", seats="", note="Bartender and bar-staff training since 1996, run alongside its beverage consultancy and event bar service; the academy is the teaching arm and the entry here, not the catering business. Certificate is its own.", station="Ghitorni", km=None, basis="area"),
    ]),
    dict(slug="coffee", name="Coffee", line="Barista and coffee training", blurb="Barista and coffee training, from a 15-day intensive to SCA certification.", note="Three routes: a 15-day academy intensive, the Specialty Coffee Academy's Delhi chapter running SCA modules, and a coffee-equipment company whose SCA training lists Delhi among its cities without publishing a Delhi address. No seat figures are published by any of them.", entries=[
        e("BTA - Barista Training Academy", "panchsheel-park", "Building No 4, Panchsheel Park North, New Delhi 110017", seats="", note="15-day flagship coffee programme at Rs 59,000, plus shorter modules; trainers are Barista Hustle-certified. Certificate is the academy's own.", station="Panchsheel Park", km=None, basis="area"),
        e("Specialty Coffee Academy of India (SCAI) - Delhi chapter", "saidulajaib", "Plot No 8, Khasra No 261, Ground Floor, Westend Marg, Saidulajaib Village, New Delhi 110030", seats="", note="Runs the SCA's own module courses in Delhi - Brewing Foundation listed at Rs 17,999, with Barista Skills and Sensory in the pathway - so the certificate is the Specialty Coffee Association's, with or without the SCA certificate option.", station="Saket", km=None, basis="area"),
        e("Kaapi Machines coffee training", "delhi-city", "", seats="", note="SCA Pathway certification in Barista Skills, Brewing, Sensory, Roasting and Green Coffee, plus Q Grader preparation; Delhi is one of four training cities but no Delhi training address is published, so this row carries no map link.", station="", km=None, basis="area", nometro=True),
    ]),
    dict(slug="cruise", name="Cruise", line="Cruise and marine hospitality", blurb="Cruise and marine hospitality training.", note="One Delhi school. MSC Cruises' own academy and a Gurgaon hospitality college's cruise course are in the NCR list. Nothing in Delhi publishes an intake number.", entries=[
        e("The Cruise School - Cruise Hospitality Training Academy", "kapashera", "989, near Oberoi Farm, Kapashera, New Delhi 110037", seats="", note="Cruise hospitality training on a facility built to mimic ship interiors, for hotel departments aboard: housekeeping, F&B service and guest relations. Runs as the cruise arm of The Hotel School and shares its Kapashera campus; certificate is its own.", station="IGI Airport", km=None, basis="area"),
    ]),
    dict(slug="guides", name="Guides", line="Tour-guide training", blurb="Tour-guide training, licensed and unlicensed.", note="Delhi has no Ministry of Tourism-approved guide school of its own: the Ministry's Incredible India Tourist Facilitator/Guide programme runs online through IITTM, which sits in Noida and is in the NCR list, and the Regional Level Guide licence is issued after the Ministry's own written and oral exams, not by a Delhi academy. The two entries here are a travel academy's tour-guide diploma and a small trainer with no published address.", entries=[
        e("Air Grace Aviation Academy", "connaught-place", "514, 5th Floor, New Delhi House, 208 Barakhamba Road, Connaught Place, New Delhi 110001", seats="", note="Diploma in Tour Guide Management among its travel diplomas, alongside ticketing and tourism modules. Certificate is its own; no Ministry of Tourism approval is claimed. The academy also appears in the Travel category.", station="Barakhambha Road", km=None, basis="area"),
        e("Travel Learning Hub", "delhi-city", "", seats="", note="Short travel-guide courses for Delhi, run as a small training outfit; publishes a phone and email but no street address.", station="", km=None, basis="area", nometro=True),
    ]),
    dict(slug="facility", name="Facility", line="Facility management and housekeeping", blurb="Facility management and professional housekeeping.", note="Two entries, and neither is a dedicated facility-management college: a distance-learning institute and a hotel school's housekeeping course. The corporate trainers that sell in-house FM programmes to companies are not academies and are left out. No seats published.", entries=[
        e("Newcent (IGMPI group)", "chhatarpur", "D-155, First Floor, Chhatarpur Extension, New Delhi 110074", seats="", note="Short and certification courses in facilities management plus a distance-learning route, covering operations, housekeeping, maintenance and vendor management. Shares a group and an address with IGMPI, which is listed under Food Safety; certificate is its own.", station="Chhatarpur", km=None, basis="area"),
        e("DPMI Vocational Institute", "new-ashok-nagar", "B-28 & B-5, New Ashok Nagar, Delhi 110096", seats="", note="Housekeeping course for hotels: cleaning science and surface care, room and public area management, laundry operations and equipment. Certificate is the institute's own.", station="New Ashok Nagar", km=None, basis="area"),
    ]),
    dict(slug="floristry", name="Floristry", line="Floristry and event decor", blurb="Floristry and event decor training.", note="One school in Delhi, run by a florist chain - the school is the entry, not the shops. Checked and left out: the Institute of Floral Design, which is accredited to IMTF Mexico and runs a Rs 49,500 advance certificate, but has branches only in Mumbai and Pune; and commercial training companies that fly a trainer in for a two-day public course in a hotel.", entries=[
        e("FNP Floral Design School", "manglapuri", "10, MG Road, Manglapuri, New Delhi", seats="", note="Floral design diploma covering design and the business side of the floral trade, taught beside Ferns N Petals' flagship store. Certificate is the school's own.", station="Chhatarpur", km=None, basis="area"),
    ]),
    dict(slug="photo-video", name="Photo & Video", line="Event photography and videography", blurb="Event photography and videography training.", note="Four Delhi rows from three schools - Delhi School of Photography runs from two Delhi venues. The big film schools are in Noida, so AAFT sits in the NCR list. Working studios that take assistants are not academies and are left out.", entries=[
        e("DCOP - Delhi College of Photography", "kingsway-camp", "1st Floor, 57-58 Outram Lines, Kingsway Camp, New Delhi 110009", seats="", note="12-month, four-semester Creator's Pro across photography, commercial image-making, filmmaking and post-production, plus weekend and specialist short courses. Certificate is the college's own.", station="GTB Nagar", km=None, basis="area"),
        e("Pixel Photography Institute", "paschim-vihar", "Building No 84, 2nd Floor, Avtar Enclave, Paschim Vihar, New Delhi 110063", seats="", note="Photography and videography taught together: camera craft, lighting, editing and content production for freelance and commercial work. Certificate is the institute's own.", station="Paschim Vihar East", km=None, basis="area"),
        e("Delhi School of Photography - Patparganj", "ip-extension", "Mayo International School, I.P. Extension, Patparganj, New Delhi 110092", seats="", note="Runs its Foundation course, 10 classes over five weekends, from a school venue in IP Extension, with advanced and specialist courses above it. Certificate is the school's own.", station="IP Extension", km=None, basis="area"),
        e("Delhi School of Photography - Vasant Kunj", "vasant-kunj", "Aadyant School, 10-11 Nelson Mandela Marg, near Vasant Kunj Gurudwara, New Delhi 110070", seats="", note="The second Delhi venue for the same school's Foundation and advanced photography courses. Certificate is the school's own. Its third venue, Museo Camera in Gurugram, is NCR and not listed.", station="Vasant Vihar", km=None, basis="area"),
    ]),
    dict(slug="food-safety", name="Food Safety", line="FSSAI FoSTaC and hygiene", blurb="Food safety and hygiene training, including FSSAI's FoSTaC.", note="Four entries, all on FSSAI's own FoSTaC empanelled-partner list for Delhi, which is the only register in this category; the FoSTaC certificate is FSSAI's, not the trainer's. FoSTaC modules run 8 to 12 hours over one or two days. No seats published; the partner list gives no intake figures.", entries=[
        e("IGMPI - Faculty of Food Safety and Quality", "qutab-institutional-area", "C-6, Qutab Institutional Area, near Old JNU Campus, New Delhi 110016", seats="", note="IGMPI's food-safety faculty, on FSSAI's FoSTaC empanelled-partner list for Delhi: FoSTaC training plus HACCP and FSMS courses. Certificate for FoSTaC is FSSAI's; the rest are IGMPI's.", station="IIT Delhi", km=None, basis="area"),
        e("CPHFS - Centre for Public Health and Food Safety", "jasola", "165, Ground Floor, Block A, Pocket 11, DDA Flats, Jasola, New Delhi 110025", seats="", note="Authorised FoSTaC training centre running the 16 competence-based FoSTaC programmes, 8 to 12 hours each over one or two days, in-house and open batches. The FoSTaC certificate is FSSAI's.", station="Jasola Vihar Shaheen Bagh", km=None, basis="area"),
        e("NISHE - National Institute of Safety Health and Environment", "sarai-jullena", "2/30B, Sarai Jullena, M M Ali Jauhar Marg, New Delhi 110025", seats="", note="FSSAI FoSTaC training partner running the FoSTaC modules with certified FSSAI trainers, alongside HSE and fire-safety courses. The FoSTaC certificate is FSSAI's; the rest are its own.", station="Jamia Millia Islamia", km=None, basis="area"),
        e("Edujoin Training Foundation", "janakpuri", "B3A/10A, Janakpuri, South West Delhi, New Delhi 110058", seats="", note="Skill-training foundation on FSSAI's FoSTaC partner list for Delhi, running FoSTaC food-safety supervisor training alongside other vocational programmes. The FoSTaC certificate is FSSAI's.", station="Janakpuri West", km=None, basis="area"),
    ]),
]

CATEGORIES.append(dict(slug="sales", name="Sales", entries=SALES,
    line="Pharma MR, bank sales and the free employer routes",
    blurb="Pharma medical-representative schools, banking and insurance routes, BPO and retail sales courses, and the employers who hire you and train you for nothing.",
    note="Every row is one of two things, and the tag on it says which: an academy that teaches sales, or a route where a bank or an employer trains you and then employs you. The paid schools are not one cluster. The pharma ones sit on the Vikas Marg belt in Laxmi Nagar and Shakarpur, where the pharma job market is, and the banking and BPO courses are scattered from Connaught Place and Barakhamba Road out to Daryaganj, Dwarka, Uttam Nagar and Yamuna Vihar. The free routes split the same way. Some are city-wide, like the Axis Sales Academy, the LIC and SBI Life agent routes and the NIIT bank programme, and the rest are employer and foundation floors in the NCR and east Delhi, because that is where the BPO and bank operations actually sit. No certificate in this trade is worth more than the institute's own name: there is no regulator, no awarding body and no register to check one against, and the one qualification that does count, the IRDAI examination for an insurance agent, is a government exam rather than an academy's award. A row that publishes no address carries no map link rather than a guessed one. Three of the nineteen rows carry a photograph of the premises; every other row says in its own words why it carries none, rather than showing a logo, a stock image or another business."))

# Acting is researched and ready but not live: the owner only asked whether
# acting academies exist in Delhi and has not said yes to the trade yet. Flip
# this to True and rebuild to put it in the app.
ACTING_ENABLED = True

# Wellness trades the owner asked to take out on 31 Dec; kept as data, excluded here.
DROPPED_TRADES = {"yoga-ayurveda", "nutrition", "fitness"}

# Rows taken out of the app, with the reason. The data is gone from the lists
# above; the id stays here so a row that later turns up with a real address can
# be put back instead of being researched again from nothing.
DROPPED_ROWS = {
    'glam-by-jyo-beauty-academy--south-east-delhi': (
        "Glam by Jyo Beauty & Academy, South East Delhi. One record names it anywhere, B&WSSC's "
        "empanelled register, which gives a district and no street, no phone and no contact. No Maps "
        "listing, no site, no Instagram, no Justdial, no Sulekha. A row with no address and no map link "
        "cannot be used by anyone looking for a class, so it was removed on 31 Dec 2026. It comes back "
        "if a real address ever appears."),
}

# A trade earns its place with at least this many Delhi centres. Below it the
# trade is held back but its data stays, so a trade that later grows past the
# floor comes back on its own and one that shrinks below it drops. Change the
# number here and nowhere else.
MIN_CENTRES = 5
CATEGORIES = CATEGORIES + [c for c in NEW_CATEGORIES if c["slug"] not in DROPPED_TRADES]

CATEGORIES.append(dict(slug="tattoo", line="Tattoo studios that teach", name="Tattoo", entries=TATTOO,
         blurb="Delhi studios that run a tattoo course, with the artist who teaches named where the studio names one.",
         note="Nine Delhi studios advertise a tattoo course and publish a street address. In this trade the artist is the product and the certificate is not: every certificate here is the studio's own, issued by the shop that teaches, and none carries outside standing - no awarding body, no government recognition, no register to check it against. Eight of the nine teach body tattooing; Permanent Foundation teaches permanent makeup, which uses the same machine-and-skin craft for a different product, and its row says so. Only one studio, Tattoosphere, teaches piercing as part of the course. No studio publishes an intake or seat number. One further studio, N.A Tattoo Studio, advertises a course with certification but publishes no street address, so it is not counted. The apprenticeship route is real in Delhi and is how most artists actually learn, but no studio publishes it: every studio found taking learners also sells a course, so the unadvertised route cannot be evidenced and no rows are claimed for it."))

CATEGORIES.append(    dict(slug="media", line="Film, music, dance, photography, radio and craft", name="Media", entries=MEDIA,
         blurb="One trade for the media crafts: filmmaking, music, dance, photography, anchoring and radio, dubbing, writing and action.",
         note="20 entries across eight crafts of very different depth. Filmmaking, music, dance and photography each have four to six institutes. Anchoring has two, and dubbing, script writing and stunt work have one each - all three resting on RKFMA for voice and script and Kalari Kendram for action, so a single closure would empty them. No fee or course length is carried; no institute in this trade publishes an intake number."))

if ACTING_ENABLED:
    CATEGORIES.append(dict(slug="acting", line="Acting for stage, film and camera", name="Theatre", entries=ACTING,
         blurb="The schools and university departments that teach acting in Delhi, from the National School of Drama down to the studio schools.",
         note="14 entries. The certificate question splits three ways: NSD's own diploma as an autonomous body under the Ministry of Culture, university awards from Jamia and Ambedkar University, and private certificates from the rest. Only Ambedkar University publishes an intake number. Theatre groups that perform and casting agencies are excluded, even where they run occasional workshops."))


STATION_LABEL = {
    "Barakhambha Road": "Barakhamba Road",
    "Mayur Vihar - I": "Mayur Vihar Phase 1",
    "Peera Garhi": "Peeragarhi",
    "Trilokpuri-Sanjay Lake": "Trilokpuri Sanjay Lake",
}


def slugify(s):
    out = "".join(c.lower() if c.isalnum() else "-" for c in s)
    while "--" in out:
        out = out.replace("--", "-")
    return out.strip("-")


# Photographs: up to three per institute, in order, files in photos/ at the repo
# root. PHOTOS and an optional photos.json carry the lane's mapping; anything the
# existing academies.json already holds is kept, so a rebuild can never wipe a
# photo batch that has already been published.
# The photo state of record: id -> frames under photos/. Filled from the lane's
# merges, so build.py reproduces every row's pictures without any side file.
# Frames that fail the tile-size test: at the size a tile shows on the page
# they read as a person, a body part or a craft item, not as a place. Dropped
# after the batch 26 review.
DROPPED_PHOTOS = {
    'abhi-institute-of-hotel-management--dwarka-sector-7': [2],
    'ahilya-bai-college-of-nursing--lok-nayak': [1],
    'air-grace-aviation-academy--barakhamba-road': [3],
    'airolus-academy--dwarka-sector-8': [3],
    'alroz-aviation--lajpat-nagar': [1],
    'ambiance-fly-institute--dwarka-sector-7': [2],
    'balajee-academy-of-talents--west-patel-nagar': [1, 2, 3],
    'banarsidas-chandiwala-institute-of-hotel-management--kalkaji': [3],
    'barry-john-acting-studio-delhi--lajpat-nagar': [2],
    'brahm-shakti-college-of-nursing--kanjhawala': [1],
    'camrin-airhostess--south-extension': [1],
    # 1 Jan: the drop on frame 1 is lifted; its own site sent a picture of the teaching kitchen.
    'delhi-bakery-school--kohat-enclave': [],
    # 1 Jan: brand imagery cannot be tied to the Dwarka branch, so the frame is dropped and the
    # sentence stays. Same reason the photo lane turned down Lakme and Parul Garg.
    'shivani-makeovers--dwarka': [1, 2, 3],
    'edu-brain-academy--okhla-phase-2': [3],
    'edu-brain-academy--ramesh-nagar': [3],
    'faculty-of-music-university-of-delhi--north-campus': [3],
    'flying-queen-air-hostess-academy--kohat-enclave': [2],
    'frankfinn-institute-of-air-hostess-training--janakpuri': [1],
    'frankfinn-institute-of-air-hostess-training--nirman-vihar': [2, 3],
    'frankfinn-institute-of-air-hostess-training--shakti-nagar': [3],
    'gandharva-mahavidyalaya-new-delhi--ito': [3],
    'ice-institute-institute-of-creative-excellence-delhi--janakpuri': [2],
    'iforever-international-academy--preet-vihar': [2],
    'igia-india--janakpuri': [1],
    'iics-indian-institute-of-creative-skills--lajpat-nagar': [3],
    'jamia-millia-islamia-a-j-k-mass-communication-research-centr--jamia-nagar': [3],
    'kalakriti-academy--vishnu-garden': [1],
    'lakme-academy-powered-by-aptech--preet-vihar': [1],
    'lakme-academy-powered-by-aptech--lajpat-nagar': [1],
    'lakme-academy-powered-by-aptech--kamla-nagar': [2, 3],
    'lbiihm-lakshya-bhartee-institute-of-international-hotel-mana--rohini': [2],
    'orane-international--lajpat-nagar': [1],
    'orane-international--najafgarh': [1],
    'orane-international--rajouri-garden': [1],
    'orane-international--vikaspuri': [1],
    'm-clap-hair-beauty-makeup-academy--tejab-mill': [2, 3],
    'aptech-aviation-academy--rajouri-garden': [2, 3],
    'fly-aia--sadh-nagar': [2, 3],
    'institute-of-bakery-culinary-arts-ibca--new-krishna-park': [1, 2, 3],
    'hawk-tattoo-school--hauz-khas': [1, 2],
    'k2n-beauty-lounge-academy--rohini': [3],
    'new-talent-models-grooming-school--rajouri-garden': [2],
    'pancham-acting-academy--dwarka-sector-7': [2],
    'pd-beauty-academy--rohini': [2],
    'pixel-photography-institute--paschim-vihar': [3],
    'rajkumari-amrit-kaur-college-of-nursing--lajpat-nagar': [2],
    'rajmata-vijayaraje-scindia-college-of-nursing--swami-dayanand': [3],
    'rkfma-r-k-films-and-media-academy--karol-bagh': [1],
    'shweta-gaur-makeup-artist-bollywood-makeup-school--lajpat-nagar': [1, 2, 3],
    'skylynn-aviation--mahavir-enclave': [1, 3],
    'tgca-tedco-global-chefs-academy--connaught-place': [1],
    'the-hotel-school-ths--kapashera': [2],
    'the-ink-boy-tattoo-piercing-studio--lajpat-nagar': [1],
    'actor-prepares-delhi--safdarjung-enclave': [3],
    'the-oberoi-centre-of-learning-and-development-ocld--sham-nath-marg': [2, 3],
    'the-red-fox-makeup-academy--rajouri-garden': [2, 3],
    'tirath-ram-shah-college-of-nursing--rajpur-road': [3],
    'tnc-aviation--nehru-place': [1],
    'tritya-air-hostess-academy-taha--south-extension': [1],
    'vlcc-school-of-beauty--dwarka': [1],
}


PHOTOS = {
    # 1 Jan, the own-site pass on Nursing. The four frames it sent replace the first picture on rows
    # that already carried frames, so they are dropped into photos/ under the same names and the rows
    # below already list them; only Rajmata needed its list written here. Holy Family already had
    # three frames and keeps them.
    'rajmata-vijayaraje-scindia-college-of-nursing--swami-dayanand': [
        'photos/rajmata-vijayaraje-scindia-college-of-nursing--swami-dayanand-1.jpg',
        'photos/rajmata-vijayaraje-scindia-college-of-nursing--swami-dayanand-2.jpg'],
    # 1 Jan, the own-site pass on Makeup and Modelling. Four frames, three rows: the two ITIs are
    # classrooms and workshops because that is where the course runs, and the Siri Fort frame ships at
    # the 800x600 the government site publishes rather than being upscaled.
    'delhi-govt-iti-mangolpuri--mangolpuri': ['photos/delhi-govt-iti-mangolpuri--mangolpuri-1.jpg', 'photos/delhi-govt-iti-mangolpuri--mangolpuri-2.jpg'],
    'delhi-govt-iti-siri-fort--siri-fort': ['photos/delhi-govt-iti-siri-fort--siri-fort-1.jpg'],
    'shivani-makeovers--dwarka': [],
    # 1 Jan, the Sales trade. Four frames came back from the photo lane; three go in. The fourth
    # was withdrawn after checking: it is Genpact's Noida campus, and the Tolstoy Marg office has
    # no Maps entry at all, so that row carries a sentence instead.
    'iimr-indian-institute-of-medical-representative--shakarpur': [
        'photos/iimr-indian-institute-of-medical-representative--shakarpur-1.jpg',
        'photos/iimr-indian-institute-of-medical-representative--shakarpur-2.jpg'],
    'oorja-group-of-institute--darya-ganj': [
        'photos/oorja-group-of-institute--darya-ganj-1.jpg'],
    'attitude-academy--yamuna-vihar': [
        'photos/attitude-academy--yamuna-vihar-1.jpg'],
    'trinity-institute-of-professional-studies--dwarka-sector-9': [
        'photos/trinity-institute-of-professional-studies--dwarka-sector-9-1.jpg',
        'photos/trinity-institute-of-professional-studies--dwarka-sector-9-2.jpg',
        'photos/trinity-institute-of-professional-studies--dwarka-sector-9-3.jpg',
    ],
    'tsl-institute--dwarka-sector-3': [
        'photos/tsl-institute--dwarka-sector-3-1.jpg',
        'photos/tsl-institute--dwarka-sector-3-2.jpg',
    ],
    'delhi-dance-academy--kalkaji': [
        'photos/delhi-dance-academy--kalkaji-1.jpg'
    ],
    'dharamshila-narayana-college-of-nursing--vasundhara-enclave': [
        'photos/dharamshila-narayana-college-of-nursing--vasundhara-enclave-1.jpg'
    ],
    'kathak-kendra--chanakyapuri': [
        'photos/kathak-kendra--chanakyapuri-1.jpg',
        'photos/kathak-kendra--chanakyapuri-2.jpg',
        'photos/kathak-kendra--chanakyapuri-3.jpg',
    ],
    'panna-dai-college-of-nursing-ddu-hospital--hari-nagar': [
        'photos/panna-dai-college-of-nursing-ddu-hospital--hari-nagar-1.jpg'
    ],
    'rkfma-r-k-films-and-media-academy--karol-bagh': [
        'photos/rkfma-r-k-films-and-media-academy--karol-bagh-1.jpg',
        'photos/rkfma-r-k-films-and-media-academy--karol-bagh-2.jpg',
        'photos/rkfma-r-k-films-and-media-academy--karol-bagh-3.jpg'
    ],
    'sir-ganga-ram-college-of-nursing--rajinder-nagar': [
        'photos/sir-ganga-ram-college-of-nursing--rajinder-nagar-1.jpg',
        'photos/sir-ganga-ram-college-of-nursing--rajinder-nagar-2.jpg',
        'photos/sir-ganga-ram-college-of-nursing--rajinder-nagar-3.jpg'
    ],
    'st-stephen-s-college-of-nursing--tis-hazari': [
        'photos/st-stephen-s-college-of-nursing--tis-hazari-1.jpg'
    ],
    'tarang-global-music-academy--dwarka-sector-12': [
        'photos/tarang-global-music-academy--dwarka-sector-12-1.jpg',
        'photos/tarang-global-music-academy--dwarka-sector-12-2.jpg',
    ],
    'apeejay-institute-of-mass-communication-aimc--dwarka-sector-8': [
        'photos/apeejay-institute-of-mass-communication-aimc--dwarka-sector-8-1.jpg',
        'photos/apeejay-institute-of-mass-communication-aimc--dwarka-sector-8-2.jpg',
        'photos/apeejay-institute-of-mass-communication-aimc--dwarka-sector-8-3.jpg',
    ],
    'nrai-school-of-mass-communication--gautam-nagar': [
        'photos/nrai-school-of-mass-communication--gautam-nagar-1.jpg',
    ],
    'gandharva-mahavidyalaya-new-delhi--ito': [
        'photos/gandharva-mahavidyalaya-new-delhi--ito-1.jpg',
        'photos/gandharva-mahavidyalaya-new-delhi--ito-2.jpg',
        'photos/gandharva-mahavidyalaya-new-delhi--ito-3.jpg',
    ],
    'orane-international--kamla-nagar': [
        'photos/orane-international--kamla-nagar-1.jpg',
        'photos/orane-international--kamla-nagar-2.jpg',
        'photos/orane-international--kamla-nagar-3.jpg',
    ],
    'the-tourism-school--connaught-place': [
        'photos/the-tourism-school--connaught-place-1.jpg',
        'photos/the-tourism-school--connaught-place-2.jpg',
        'photos/the-tourism-school--connaught-place-3.jpg'
    ],
    'tmi-academy--defence-colony': [
        'photos/tmi-academy--defence-colony-1.jpg'
    ],
    'vlcc-school-of-beauty--kamla-nagar': [
        'photos/vlcc-school-of-beauty--kamla-nagar-1.jpg',
        'photos/vlcc-school-of-beauty--kamla-nagar-2.jpg',
    ],
    'rajkumari-amrit-kaur-college-of-nursing--lajpat-nagar': [
        'photos/rajkumari-amrit-kaur-college-of-nursing--lajpat-nagar-1.jpg',
        'photos/rajkumari-amrit-kaur-college-of-nursing--lajpat-nagar-2.jpg',
        'photos/rajkumari-amrit-kaur-college-of-nursing--lajpat-nagar-3.jpg',
    ],
    'abhi-institute-of-hotel-management--dwarka-sector-7': [
        'photos/abhi-institute-of-hotel-management--dwarka-sector-7-1.jpg',
        'photos/abhi-institute-of-hotel-management--dwarka-sector-7-2.jpg',
        'photos/abhi-institute-of-hotel-management--dwarka-sector-7-3.jpg',
    ],
    'air-grace-aviation-academy--barakhamba-road': [
        'photos/air-grace-aviation-academy--barakhamba-road-1.jpg',
        'photos/air-grace-aviation-academy--barakhamba-road-2.jpg',
        'photos/air-grace-aviation-academy--barakhamba-road-3.jpg',
    ],
    'airborne-airhostess-academy--raja-garden': [
        'photos/airborne-airhostess-academy--raja-garden-1.jpg',
        'photos/airborne-airhostess-academy--raja-garden-2.jpg',
    ],
    'airborne-aviation-academy--dwarka-sector-7': [
        'photos/airborne-aviation-academy--dwarka-sector-7-1.jpg',
        'photos/airborne-aviation-academy--dwarka-sector-7-2.jpg',
        'photos/airborne-aviation-academy--dwarka-sector-7-3.jpg',
    ],
    'airolus-academy--dwarka-sector-8': [
        'photos/airolus-academy--dwarka-sector-8-1.jpg',
        'photos/airolus-academy--dwarka-sector-8-2.jpg',
        'photos/airolus-academy--dwarka-sector-8-3.jpg',
    ],
    'alroz-aviation--lajpat-nagar': [
        'photos/alroz-aviation--lajpat-nagar-1.jpg',
        'photos/alroz-aviation--lajpat-nagar-2.jpg',
    ],
    'ambiance-fly-institute--dwarka-sector-7': [
        'photos/ambiance-fly-institute--dwarka-sector-7-1.jpg',
        'photos/ambiance-fly-institute--dwarka-sector-7-2.jpg',
    ],
    'aptech-aviation-academy--janakpuri': [
        'photos/aptech-aviation-academy--janakpuri-1.jpg',
    ],
    'aptech-aviation-academy--rajouri-garden': [
        'photos/aptech-aviation-academy--rajouri-garden-1.jpg',
        'photos/aptech-aviation-academy--rajouri-garden-2.jpg',
        'photos/aptech-aviation-academy--rajouri-garden-3.jpg',
    ],
    'banarsidas-chandiwala-institute-of-hotel-management--kalkaji': [
        'photos/banarsidas-chandiwala-institute-of-hotel-management--kalkaji-1.jpg',
        'photos/banarsidas-chandiwala-institute-of-hotel-management--kalkaji-2.jpg',
        'photos/banarsidas-chandiwala-institute-of-hotel-management--kalkaji-3.jpg',
    ],
    'british-ihm--nirman-vihar': [
        'photos/british-ihm--nirman-vihar-1.jpg',
    ],
    'cea-aviation--laxmi-nagar': [
        'photos/cea-aviation--laxmi-nagar-1.jpg',
        'photos/cea-aviation--laxmi-nagar-2.jpg',
    ],
    'cii-institute-of-hospitality--chanakyapuri': [
        'photos/cii-institute-of-hospitality--chanakyapuri-1.jpg',
    ],
    'delhi-air-hostess-academy--dwarka-sector-7': [
        'photos/delhi-air-hostess-academy--dwarka-sector-7-1.jpg',
        'photos/delhi-air-hostess-academy--dwarka-sector-7-2.jpg',
        'photos/delhi-air-hostess-academy--dwarka-sector-7-3.jpg',
    ],
    'delhi-air-hostess-academy--lajpat-nagar': [
        'photos/delhi-air-hostess-academy--lajpat-nagar-1.jpg',
        'photos/delhi-air-hostess-academy--lajpat-nagar-2.jpg',
        'photos/delhi-air-hostess-academy--lajpat-nagar-3.jpg',
    ],
    'delhi-govt-iti-jahangirpuri--jahangirpuri': [
        'photos/delhi-govt-iti-jahangirpuri--jahangirpuri-1.jpg',
        'photos/delhi-govt-iti-jahangirpuri--jahangirpuri-2.jpg',
        'photos/delhi-govt-iti-jahangirpuri--jahangirpuri-3.jpg',
    ],
    'delhi-institute-of-hotel-management-catering-technology-dihm--lajpat-nagar': [
        'photos/delhi-institute-of-hotel-management-catering-technology-dihm--lajpat-nagar-1.jpg',
        'photos/delhi-institute-of-hotel-management-catering-technology-dihm--lajpat-nagar-2.jpg',
    ],
    'delhi-institute-of-hotel-management-tourism-dihmt--guru-nanak-pura': [
        'photos/delhi-institute-of-hotel-management-tourism-dihmt--guru-nanak-pura-1.jpg',
        'photos/delhi-institute-of-hotel-management-tourism-dihmt--guru-nanak-pura-2.jpg',
        'photos/delhi-institute-of-hotel-management-tourism-dihmt--guru-nanak-pura-3.jpg',
    ],
    'dhmi-run-by-dpmi-vocational-institute--central-delhi': [
        'photos/dhmi-run-by-dpmi-vocational-institute--central-delhi-1.jpg',
        'photos/dhmi-run-by-dpmi-vocational-institute--central-delhi-2.jpg',
        'photos/dhmi-run-by-dpmi-vocational-institute--central-delhi-3.jpg',
    ],
    'dr-rml-hospital--baba-kharak-singh-marg': [
        'photos/dr-rml-hospital--baba-kharak-singh-marg-1.jpg',
        'photos/dr-rml-hospital--baba-kharak-singh-marg-2.jpg',
        'photos/dr-rml-hospital--baba-kharak-singh-marg-3.jpg',
    ],
    'dseu-sir-cv-raman-campus--dheerpur': [
        'photos/dseu-sir-cv-raman-campus--dheerpur-1.jpg',
        'photos/dseu-sir-cv-raman-campus--dheerpur-2.jpg',
    ],
    'edu-brain-academy--okhla-phase-2': [
        'photos/edu-brain-academy--okhla-phase-2-1.jpg',
        'photos/edu-brain-academy--okhla-phase-2-2.jpg',
        'photos/edu-brain-academy--okhla-phase-2-3.jpg',
    ],
    'edu-brain-academy--ramesh-nagar': [
        'photos/edu-brain-academy--ramesh-nagar-1.jpg',
        'photos/edu-brain-academy--ramesh-nagar-2.jpg',
        'photos/edu-brain-academy--ramesh-nagar-3.jpg',
    ],
    'fly-aia--sadh-nagar': [
        'photos/fly-aia--sadh-nagar-1.jpg',
        'photos/fly-aia--sadh-nagar-2.jpg',
        'photos/fly-aia--sadh-nagar-3.jpg',
    ],
    'flying-queen-air-hostess-academy--kohat-enclave': [
        'photos/flying-queen-air-hostess-academy--kohat-enclave-1.jpg',
        'photos/flying-queen-air-hostess-academy--kohat-enclave-2.jpg',
    ],
    'flywings-fwstc--dwarka': [
        'photos/flywings-fwstc--dwarka-1.jpg',
        'photos/flywings-fwstc--dwarka-2.jpg',
    ],
    'frankfinn-institute-of-air-hostess-training--janakpuri': [
        'photos/frankfinn-institute-of-air-hostess-training--janakpuri-1.jpg',
    ],
    'frankfinn-institute-of-air-hostess-training--nirman-vihar': [
        'photos/frankfinn-institute-of-air-hostess-training--nirman-vihar-1.jpg',
        'photos/frankfinn-institute-of-air-hostess-training--nirman-vihar-2.jpg',
        'photos/frankfinn-institute-of-air-hostess-training--nirman-vihar-3.jpg',
    ],
    'frankfinn-institute-of-air-hostess-training--shakti-nagar': [
        'photos/frankfinn-institute-of-air-hostess-training--shakti-nagar-1.jpg',
        'photos/frankfinn-institute-of-air-hostess-training--shakti-nagar-2.jpg',
        'photos/frankfinn-institute-of-air-hostess-training--shakti-nagar-3.jpg',
    ],
    'frankfinn-institute-of-air-hostess-training--south-extension': [
        'photos/frankfinn-institute-of-air-hostess-training--south-extension-1.jpg',
        'photos/frankfinn-institute-of-air-hostess-training--south-extension-2.jpg',
    ],
    'frankfinn-institute-of-air-hostess-training--vishal-enclave': [
        'photos/frankfinn-institute-of-air-hostess-training--vishal-enclave-1.jpg',
        'photos/frankfinn-institute-of-air-hostess-training--vishal-enclave-2.jpg',
        'photos/frankfinn-institute-of-air-hostess-training--vishal-enclave-3.jpg',
    ],
    'hope-institute-of-hospitality-management--laxmi-nagar': [
        'photos/hope-institute-of-hospitality-management--laxmi-nagar-1.jpg',
        'photos/hope-institute-of-hospitality-management--laxmi-nagar-2.jpg',
        'photos/hope-institute-of-hospitality-management--laxmi-nagar-3.jpg',
    ],
    'iforever-international-academy--preet-vihar': [
        'photos/iforever-international-academy--preet-vihar-1.jpg',
        'photos/iforever-international-academy--preet-vihar-2.jpg',
    ],
    'igia-india--janakpuri': [
        'photos/igia-india--janakpuri-1.jpg',
        'photos/igia-india--janakpuri-2.jpg',
        'photos/igia-india--janakpuri-3.jpg',
    ],
    'ihm-pusa--pusa': [
        'photos/ihm-pusa--pusa-1.jpg',
        'photos/ihm-pusa--pusa-2.jpg',
        'photos/ihm-pusa--pusa-3.jpg',
    ],
    'iihm-delhi--mohan-cooperative': [
        'photos/iihm-delhi--mohan-cooperative-1.jpg',
        'photos/iihm-delhi--mohan-cooperative-2.jpg',
    ],
    'indian-hotel-academy-iha--meenakshi-garden': [
        'photos/indian-hotel-academy-iha--meenakshi-garden-2.jpg',
    ],
    'institute-of-bakery-culinary-arts-ibca--new-krishna-park': [
        'photos/institute-of-bakery-culinary-arts-ibca--new-krishna-park-1.jpg',
        'photos/institute-of-bakery-culinary-arts-ibca--new-krishna-park-2.jpg',
        'photos/institute-of-bakery-culinary-arts-ibca--new-krishna-park-3.jpg',
    ],
    'institute-of-para-medical-technology--chhatarpur': [
        'photos/institute-of-para-medical-technology--chhatarpur-1.jpg',
        'photos/institute-of-para-medical-technology--chhatarpur-2.jpg',
        'photos/institute-of-para-medical-technology--chhatarpur-3.jpg',
    ],
    'institute-of-paramedical-sciences-and-research--asola': [
        'photos/institute-of-paramedical-sciences-and-research--asola-1.jpg',
        'photos/institute-of-paramedical-sciences-and-research--asola-2.jpg',
        'photos/institute-of-paramedical-sciences-and-research--asola-3.jpg',
    ],
    'ipsm-institute-of-hotel-management--dwarka-sector-7': [
        'photos/ipsm-institute-of-hotel-management--dwarka-sector-7-1.jpg',
        'photos/ipsm-institute-of-hotel-management--dwarka-sector-7-2.jpg',
        'photos/ipsm-institute-of-hotel-management--dwarka-sector-7-3.jpg',
    ],
    'jawed-habib-academy--laxmi-nagar': [
        'photos/jawed-habib-academy--laxmi-nagar-1.jpg',
    ],
    'jims-jagan-institute--rohini': [
        'photos/jims-jagan-institute--rohini-1.jpg',
        'photos/jims-jagan-institute--rohini-2.jpg',
        'photos/jims-jagan-institute--rohini-3.jpg',
    ],
    'k2n-beauty-lounge-academy--rohini': [
        'photos/k2n-beauty-lounge-academy--rohini-1.jpg',
    ],
    'kalakriti-academy--vishnu-garden': [
        'photos/kalakriti-academy--vishnu-garden-1.jpg',
    ],
    'keywest-academy--central-delhi': [
        'photos/keywest-academy--central-delhi-1.jpg',
    ],
    'la-international-makeup-academy--vishal-enclave': [
        'photos/la-international-makeup-academy--vishal-enclave-1.jpg',
        'photos/la-international-makeup-academy--vishal-enclave-2.jpg',
        'photos/la-international-makeup-academy--vishal-enclave-3.jpg',
    ],
    'lady-reading-health-school--bara-hindu-rao': [
        'photos/lady-reading-health-school--bara-hindu-rao-1.jpg',
    ],
    'lakme-academy-powered-by-aptech--kohat-enclave': [
        'photos/lakme-academy-powered-by-aptech--kohat-enclave-1.jpg',
    ],
    'lakme-academy-powered-by-aptech--rajouri-garden': [
        'photos/lakme-academy-powered-by-aptech--rajouri-garden-1.jpg',
    ],
    'lakme-academy-powered-by-aptech--rohini-sector-10': [
        'photos/lakme-academy-powered-by-aptech--rohini-sector-10-1.jpg',
        'photos/lakme-academy-powered-by-aptech--rohini-sector-10-2.jpg',
        'photos/lakme-academy-powered-by-aptech--rohini-sector-10-3.jpg',
    ],
    'lbiihm-lakshya-bhartee-institute-of-international-hotel-mana--rohini': [
        'photos/lbiihm-lakshya-bhartee-institute-of-international-hotel-mana--rohini-1.jpg',
        'photos/lbiihm-lakshya-bhartee-institute-of-international-hotel-mana--rohini-2.jpg',
        'photos/lbiihm-lakshya-bhartee-institute-of-international-hotel-mana--rohini-3.jpg',
    ],
    'london-beauty-academy--south-extension': [
        'photos/london-beauty-academy--south-extension-1.jpg',
        'photos/london-beauty-academy--south-extension-2.jpg',
    ],
    'm-clap-hair-beauty-makeup-academy--tejab-mill': [
        'photos/m-clap-hair-beauty-makeup-academy--tejab-mill-1.jpg',
        'photos/m-clap-hair-beauty-makeup-academy--tejab-mill-2.jpg',
    ],
    'mata-risalo-devi-college-of-nursing--narela': [
        'photos/mata-risalo-devi-college-of-nursing--narela-1.jpg',
    ],
    'mbj-makeup-studio-and-salon--janakpuri': [
        'photos/mbj-makeup-studio-and-salon--janakpuri-1.jpg',
        'photos/mbj-makeup-studio-and-salon--janakpuri-2.jpg',
        'photos/mbj-makeup-studio-and-salon--janakpuri-3.jpg',
    ],
    'nanak-training-institute--chanderlok': [
        'photos/nanak-training-institute--chanderlok-1.jpg',
        'photos/nanak-training-institute--chanderlok-2.jpg',
    ],
    'orane-international--aya-nagar': [
        'photos/orane-international--aya-nagar-1.jpg',
        'photos/orane-international--aya-nagar-2.jpg',
    ],
    'orane-international--dwarka-sector-12': [
        'photos/orane-international--dwarka-sector-12-1.jpg',
        'photos/orane-international--dwarka-sector-12-2.jpg',
        'photos/orane-international--dwarka-sector-12-3.jpg',
    ],
    'orane-international--kingsway-camp': [
        'photos/orane-international--kingsway-camp-1.jpg',
        'photos/orane-international--kingsway-camp-2.jpg',
        'photos/orane-international--kingsway-camp-3.jpg',
    ],
    'orane-international--kohat-enclave': [
        'photos/orane-international--kohat-enclave-1.jpg',
    ],
    'orane-international--lajpat-nagar': [
        'photos/orane-international--lajpat-nagar-1.jpg',
        'photos/orane-international--lajpat-nagar-2.jpg',
        'photos/orane-international--lajpat-nagar-3.jpg',
    ],
    'orane-international--malviya-nagar': [
        'photos/orane-international--malviya-nagar-1.jpg',
        'photos/orane-international--malviya-nagar-2.jpg',
    ],
    'orane-international--najafgarh': [
        'photos/orane-international--najafgarh-1.jpg',
    ],
    'orane-international--patel-nagar': [
        'photos/orane-international--patel-nagar-1.jpg',
    ],
    'orane-international--preet-vihar': [
        'photos/orane-international--preet-vihar-1.jpg',
        'photos/orane-international--preet-vihar-2.jpg',
        'photos/orane-international--preet-vihar-3.jpg',
    ],
    'orane-international--rajouri-garden': [
        'photos/orane-international--rajouri-garden-1.jpg',
        'photos/orane-international--rajouri-garden-2.jpg',
    ],
    'orane-international--vasant-kunj': [
        'photos/orane-international--vasant-kunj-1.jpg',
        'photos/orane-international--vasant-kunj-2.jpg',
        'photos/orane-international--vasant-kunj-3.jpg',
    ],
    'pachouli-school-of-aesthetics--karol-bagh': [
        'photos/pachouli-school-of-aesthetics--karol-bagh-1.jpg',
        'photos/pachouli-school-of-aesthetics--karol-bagh-2.jpg',
    ],
    'pachouli-school-of-aesthetics--model-town': [
        'photos/pachouli-school-of-aesthetics--model-town-1.jpg',
        'photos/pachouli-school-of-aesthetics--model-town-2.jpg',
    ],
    'pachouli-school-of-aesthetics--punjabi-bagh': [
        'photos/pachouli-school-of-aesthetics--punjabi-bagh-1.jpg',
        'photos/pachouli-school-of-aesthetics--punjabi-bagh-2.jpg',
    ],
    'pachouli-school-of-aesthetics-nutrition-and-wellness--shivalik': [
        'photos/pachouli-school-of-aesthetics-nutrition-and-wellness--shivalik-1.jpg',
    ],
    'pd-beauty-academy--rohini': [
        'photos/pd-beauty-academy--rohini-1.jpg',
        'photos/pd-beauty-academy--rohini-2.jpg',
        'photos/pd-beauty-academy--rohini-3.jpg',
    ],
    'preste-beauty-aesthetics-institute--lajpat-nagar': [
        'photos/preste-beauty-aesthetics-institute--lajpat-nagar-1.jpg',
        'photos/preste-beauty-aesthetics-institute--lajpat-nagar-2.jpg',
        'photos/preste-beauty-aesthetics-institute--lajpat-nagar-3.jpg',
    ],
    'ragini-makeovers-rk--nangloi': [
        'photos/ragini-makeovers-rk--nangloi-1.jpg',
    ],
    'sai-academy-makeup-hair-studio--lajpat-nagar': [
        'photos/sai-academy-makeup-hair-studio--lajpat-nagar-1.jpg',
        'photos/sai-academy-makeup-hair-studio--lajpat-nagar-2.jpg',
    ],
    'sarah-college-of-nursing--budhpur': [
        'photos/sarah-college-of-nursing--budhpur-1.jpg',
        'photos/sarah-college-of-nursing--budhpur-2.jpg',
        'photos/sarah-college-of-nursing--budhpur-3.jpg',
    ],
    'shweta-gaur-makeup-artist-bollywood-makeup-school--lajpat-nagar': [
        'photos/shweta-gaur-makeup-artist-bollywood-makeup-school--lajpat-nagar-1.jpg',
        'photos/shweta-gaur-makeup-artist-bollywood-makeup-school--lajpat-nagar-2.jpg',
        'photos/shweta-gaur-makeup-artist-bollywood-makeup-school--lajpat-nagar-3.jpg',
    ],
    'skylark-institute-of-travel--lajpat-nagar': [
        'photos/skylark-institute-of-travel--lajpat-nagar-1.jpg',
        'photos/skylark-institute-of-travel--lajpat-nagar-2.jpg',
    ],
    'skylynn-aviation--mahavir-enclave': [
        'photos/skylynn-aviation--mahavir-enclave-1.jpg',
        'photos/skylynn-aviation--mahavir-enclave-2.jpg',
        'photos/skylynn-aviation--mahavir-enclave-3.jpg',
    ],
    'sushila-college-of-nursing--narela': [
        'photos/sushila-college-of-nursing--narela-1.jpg',
        'photos/sushila-college-of-nursing--narela-2.jpg',
        'photos/sushila-college-of-nursing--narela-3.jpg',
    ],
    'swiss-school-of-beauty--dwarka': [
        'photos/swiss-school-of-beauty--dwarka-1.jpg',
        'photos/swiss-school-of-beauty--dwarka-2.jpg',
        'photos/swiss-school-of-beauty--dwarka-3.jpg',
    ],
    'swiss-school-of-beauty--rohini': [
        'photos/swiss-school-of-beauty--rohini-1.jpg',
        'photos/swiss-school-of-beauty--rohini-2.jpg',
    ],
    'taran-virdi--lajpat-nagar': [
        'photos/taran-virdi--lajpat-nagar-1.jpg',
        'photos/taran-virdi--lajpat-nagar-2.jpg',
        'photos/taran-virdi--lajpat-nagar-3.jpg',
    ],
    'the-hotel-school-ths--kapashera': [
        'photos/the-hotel-school-ths--kapashera-1.jpg',
        'photos/the-hotel-school-ths--kapashera-2.jpg',
        'photos/the-hotel-school-ths--kapashera-3.jpg',
    ],
    'the-oberoi-centre-of-learning-and-development-ocld--sham-nath-marg': [
        'photos/the-oberoi-centre-of-learning-and-development-ocld--sham-nath-marg-1.jpg',
        'photos/the-oberoi-centre-of-learning-and-development-ocld--sham-nath-marg-2.jpg',
        'photos/the-oberoi-centre-of-learning-and-development-ocld--sham-nath-marg-3.jpg',
    ],
    'the-red-fox-makeup-academy--rajouri-garden': [
        'photos/the-red-fox-makeup-academy--rajouri-garden-1.jpg',
        'photos/the-red-fox-makeup-academy--rajouri-garden-2.jpg',
        'photos/the-red-fox-makeup-academy--rajouri-garden-3.jpg',
    ],
    'tnc-aviation--nehru-place': [
        'photos/tnc-aviation--nehru-place-1.jpg',
    ],
    'toni-guy-academy--greater-kailash': [
        'photos/toni-guy-academy--greater-kailash-1.jpg',
        'photos/toni-guy-academy--greater-kailash-2.jpg',
    ],
    'tritya-air-hostess-academy-taha--south-extension': [
        'photos/tritya-air-hostess-academy-taha--south-extension-1.jpg',
        'photos/tritya-air-hostess-academy-taha--south-extension-2.jpg',
        'photos/tritya-air-hostess-academy-taha--south-extension-3.jpg',
    ],
    'uk-international-london-beauty-school--lajpat-nagar': [
        'photos/uk-international-london-beauty-school--lajpat-nagar-1.jpg',
    ],
    'vision-institute-of-aviation--dwarka-sector-7': [
        'photos/vision-institute-of-aviation--dwarka-sector-7-1.jpg',
        'photos/vision-institute-of-aviation--dwarka-sector-7-2.jpg',
        'photos/vision-institute-of-aviation--dwarka-sector-7-3.jpg',
    ],
    'vlcc-school-of-beauty--dwarka': [
        'photos/vlcc-school-of-beauty--dwarka-1.jpg',
        'photos/vlcc-school-of-beauty--dwarka-2.jpg',
        'photos/vlcc-school-of-beauty--dwarka-3.jpg',
    ],
    'vlcc-school-of-beauty--kohat-enclave': [
        'photos/vlcc-school-of-beauty--kohat-enclave-1.jpg',
        'photos/vlcc-school-of-beauty--kohat-enclave-2.jpg',
    ],
    'vlcc-school-of-beauty--lajpat-nagar': [
        'photos/vlcc-school-of-beauty--lajpat-nagar-1.jpg',
        'photos/vlcc-school-of-beauty--lajpat-nagar-2.jpg',
    ],
    'vlcc-school-of-beauty--preet-vihar': [
        'photos/vlcc-school-of-beauty--preet-vihar-1.jpg',
    ],
    'vmmc-and-safdarjung-hospital--ansari-nagar': [
        'photos/vmmc-and-safdarjung-hospital--ansari-nagar-1.jpg',
        'photos/vmmc-and-safdarjung-hospital--ansari-nagar-2.jpg',
        'photos/vmmc-and-safdarjung-hospital--ansari-nagar-3.jpg',
    ],
    'ykg-aviation-academy--dwarka-sector-1': [
        'photos/ykg-aviation-academy--dwarka-sector-1-1.jpg',
        'photos/ykg-aviation-academy--dwarka-sector-1-2.jpg',
    ],
    'triveni-kala-sangam-music-department--mandi-house': [
        'photos/triveni-kala-sangam-music-department--mandi-house-1.jpg',
        'photos/triveni-kala-sangam-music-department--mandi-house-2.jpg',
        'photos/triveni-kala-sangam-music-department--mandi-house-3.jpg',
    ],
    'kalari-kendram-delhi--netaji-subhash-place': [
        'photos/kalari-kendram-delhi--netaji-subhash-place-1.jpg',
        'photos/kalari-kendram-delhi--netaji-subhash-place-2.jpg',
        'photos/kalari-kendram-delhi--netaji-subhash-place-3.jpg',
    ],
    'shriram-bharatiya-kala-kendra-kendra-training-institute--mandi-house': [
        'photos/shriram-bharatiya-kala-kendra-kendra-training-institute--mandi-house-1.jpg',
        'photos/shriram-bharatiya-kala-kendra-kendra-training-institute--mandi-house-2.jpg',
        'photos/shriram-bharatiya-kala-kendra-kendra-training-institute--mandi-house-3.jpg',
    ],
    'faculty-of-music-university-of-delhi--north-campus': [
        'photos/faculty-of-music-university-of-delhi--north-campus-1.jpg',
        'photos/faculty-of-music-university-of-delhi--north-campus-2.jpg',
        'photos/faculty-of-music-university-of-delhi--north-campus-3.jpg',
    ],
    'pixel-photography-institute--paschim-vihar': [
        'photos/pixel-photography-institute--paschim-vihar-1.jpg',
        'photos/pixel-photography-institute--paschim-vihar-2.jpg',
        'photos/pixel-photography-institute--paschim-vihar-3.jpg',
    ],
    'pancham-acting-academy--dwarka-sector-7': [
        'photos/pancham-acting-academy--dwarka-sector-7-1.jpg',
        'photos/pancham-acting-academy--dwarka-sector-7-2.jpg',
        'photos/pancham-acting-academy--dwarka-sector-7-3.jpg',
    ],
    'padarpan-films-and-theatre-institute--jhandewalan': [
        'photos/padarpan-films-and-theatre-institute--jhandewalan-1.jpg',
    ],
    'dr-b-r-ambedkar-university-delhi-ma-performance-studies--kashmere-gate': [
        'photos/dr-b-r-ambedkar-university-delhi-ma-performance-studies--kashmere-gate-1.jpg',
        'photos/dr-b-r-ambedkar-university-delhi-ma-performance-studies--kashmere-gate-2.jpg',
        'photos/dr-b-r-ambedkar-university-delhi-ma-performance-studies--kashmere-gate-3.jpg',
    ],
    'barry-john-acting-studio-delhi--lajpat-nagar': [
        'photos/barry-john-acting-studio-delhi--lajpat-nagar-1.jpg',
        'photos/barry-john-acting-studio-delhi--lajpat-nagar-2.jpg',
        'photos/barry-john-acting-studio-delhi--lajpat-nagar-3.jpg',
    ],
    'national-school-of-drama-nsd--mandi-house': [
        'photos/national-school-of-drama-nsd--mandi-house-1.jpg',
        'photos/national-school-of-drama-nsd--mandi-house-2.jpg',
        'photos/national-school-of-drama-nsd--mandi-house-3.jpg',
    ],
    'shri-ram-centre-for-performing-arts-srcpa--mandi-house': [
        'photos/shri-ram-centre-for-performing-arts-srcpa--mandi-house-1.jpg',
        'photos/shri-ram-centre-for-performing-arts-srcpa--mandi-house-2.jpg',
        'photos/shri-ram-centre-for-performing-arts-srcpa--mandi-house-3.jpg',
    ],
    'triveni-kala-sangam-theatre-department--mandi-house': [
        'photos/triveni-kala-sangam-theatre-department--mandi-house-1.jpg',
        'photos/triveni-kala-sangam-theatre-department--mandi-house-2.jpg',
        'photos/triveni-kala-sangam-theatre-department--mandi-house-3.jpg',
    ],
    'actor-prepares-delhi--safdarjung-enclave': [
        'photos/actor-prepares-delhi--safdarjung-enclave-1.jpg',
        'photos/actor-prepares-delhi--safdarjung-enclave-2.jpg',
        'photos/actor-prepares-delhi--safdarjung-enclave-3.jpg',
    ],
    'balajee-academy-of-talents--west-patel-nagar': [
        'photos/balajee-academy-of-talents--west-patel-nagar-1.jpg',
        'photos/balajee-academy-of-talents--west-patel-nagar-2.jpg',
        'photos/balajee-academy-of-talents--west-patel-nagar-3.jpg',
    ],
    'hawk-tattoo-school--hauz-khas': [
        'photos/hawk-tattoo-school--hauz-khas-1.jpg',
        'photos/hawk-tattoo-school--hauz-khas-2.jpg',
    ],
    'inkinn-tattoo-studio-academy--south-extension': [
        'photos/inkinn-tattoo-studio-academy--south-extension-1.jpg',
        'photos/inkinn-tattoo-studio-academy--south-extension-2.jpg',
        'photos/inkinn-tattoo-studio-academy--south-extension-3.jpg',
    ],
    'sea-of-ink-tattoos-academy--punjabi-bagh': [
        'photos/sea-of-ink-tattoos-academy--punjabi-bagh-1.jpg',
        'photos/sea-of-ink-tattoos-academy--punjabi-bagh-2.jpg',
        'photos/sea-of-ink-tattoos-academy--punjabi-bagh-3.jpg',
    ],
    'tattoosphere-tattoo-piercing-academy--surajmal-vihar': [
        'photos/tattoosphere-tattoo-piercing-academy--surajmal-vihar-1.jpg',
    ],
    'the-ink-boy-tattoo-piercing-studio--lajpat-nagar': [
        'photos/the-ink-boy-tattoo-piercing-studio--lajpat-nagar-1.jpg',
        'photos/the-ink-boy-tattoo-piercing-studio--lajpat-nagar-2.jpg',
    ],
    'pure-ink-tattoo-studio-training--vishnu-garden': [
        'photos/pure-ink-tattoo-studio-training--vishnu-garden-1.jpg',
        'photos/pure-ink-tattoo-studio-training--vishnu-garden-2.jpg',
        'photos/pure-ink-tattoo-studio-training--vishnu-garden-3.jpg',
    ],
    'manjeet-tattooz-academy--tilak-nagar': [
        'photos/manjeet-tattooz-academy--tilak-nagar-1.jpg',
    ],
    'new-talent-models-grooming-school--rajouri-garden': [
        'photos/new-talent-models-grooming-school--rajouri-garden-2.jpg',
    ],
    'hkmt-models-hemant-kaila-model-trainer--malviya-nagar': [
        'photos/hkmt-models-hemant-kaila-model-trainer--malviya-nagar-1.jpg',
        'photos/hkmt-models-hemant-kaila-model-trainer--malviya-nagar-2.jpg',
    ],
    'rkaad-r-k-academy-of-art-and-design--punjabi-bagh': [
        'photos/rkaad-r-k-academy-of-art-and-design--punjabi-bagh-1.jpg',
        'photos/rkaad-r-k-academy-of-art-and-design--punjabi-bagh-2.jpg',
        'photos/rkaad-r-k-academy-of-art-and-design--punjabi-bagh-3.jpg',
    ],
    'iics-indian-institute-of-creative-skills--lajpat-nagar': [
        'photos/iics-indian-institute-of-creative-skills--lajpat-nagar-1.jpg',
        'photos/iics-indian-institute-of-creative-skills--lajpat-nagar-2.jpg',
        'photos/iics-indian-institute-of-creative-skills--lajpat-nagar-3.jpg',
    ],
    'orane-international--vikaspuri': [
        'photos/orane-international--vikaspuri-1.jpg',
    ],
    'lakme-academy-powered-by-aptech--kamla-nagar': [
        'photos/lakme-academy-powered-by-aptech--kamla-nagar-1.jpg',
        'photos/lakme-academy-powered-by-aptech--kamla-nagar-2.jpg',
        'photos/lakme-academy-powered-by-aptech--kamla-nagar-3.jpg',
    ],
    'lakme-academy-powered-by-aptech--lajpat-nagar': [
        'photos/lakme-academy-powered-by-aptech--lajpat-nagar-1.jpg',
    ],
    'lakme-academy-powered-by-aptech--preet-vihar': [
        'photos/lakme-academy-powered-by-aptech--preet-vihar-1.jpg',
    ],
    'ahilya-bai-college-of-nursing--lok-nayak': [
        'photos/ahilya-bai-college-of-nursing--lok-nayak-1.jpg',
        'photos/ahilya-bai-college-of-nursing--lok-nayak-2.jpg',
        'photos/ahilya-bai-college-of-nursing--lok-nayak-3.jpg',
    ],
    'aim-s-college-of-nursing--jwalapuri': [
        'photos/aim-s-college-of-nursing--jwalapuri-1.jpg',
        'photos/aim-s-college-of-nursing--jwalapuri-2.jpg',
    ],
    'akanksha-college-of-nursing--gopal-nagar': [
        'photos/akanksha-college-of-nursing--gopal-nagar-1.jpg',
        'photos/akanksha-college-of-nursing--gopal-nagar-2.jpg',
    ],
    'army-hospital-research-and-referral--delhi-cantt': [
        'photos/army-hospital-research-and-referral--delhi-cantt-1.jpg',
        'photos/army-hospital-research-and-referral--delhi-cantt-2.jpg',
        'photos/army-hospital-research-and-referral--delhi-cantt-3.jpg',
    ],
    'brahm-shakti-college-of-nursing--kanjhawala': [
        'photos/brahm-shakti-college-of-nursing--kanjhawala-1.jpg',
        'photos/brahm-shakti-college-of-nursing--kanjhawala-2.jpg',
    ],
    'delhi-college-of-nursing--shyam-vihar': [
        'photos/delhi-college-of-nursing--shyam-vihar-1.jpg',
        'photos/delhi-college-of-nursing--shyam-vihar-2.jpg',
        'photos/delhi-college-of-nursing--shyam-vihar-3.jpg',
    ],
    'dpmi-vocational-institute--new-ashok-nagar': [
        'photos/dpmi-vocational-institute--new-ashok-nagar-1.jpg',
        'photos/dpmi-vocational-institute--new-ashok-nagar-2.jpg',
        'photos/dpmi-vocational-institute--new-ashok-nagar-3.jpg',
    ],
    'florence-nightingale-college-of-nursing-gtb-hospital--dilshad-garden': [
        'photos/florence-nightingale-college-of-nursing-gtb-hospital--dilshad-garden-1.jpg',
        'photos/florence-nightingale-college-of-nursing-gtb-hospital--dilshad-garden-2.jpg',
    ],
    'sant-parmanand-college-of-nursing--burari': [
        'photos/sant-parmanand-college-of-nursing--burari-1.jpg',
    ],
    'lady-hardinge-medical-college--connaught-place': [
        'photos/lady-hardinge-medical-college--connaught-place-1.jpg',
        'photos/lady-hardinge-medical-college--connaught-place-2.jpg',
        'photos/lady-hardinge-medical-college--connaught-place-3.jpg',
    ],
    'kasturba-college-of-nursing--darya-ganj': [
        'photos/kasturba-college-of-nursing--darya-ganj-1.jpg',
        'photos/kasturba-college-of-nursing--darya-ganj-2.jpg',
        'photos/kasturba-college-of-nursing--darya-ganj-3.jpg',
    ],
    'rufaida-college-of-nursing--jamia-hamdard': [
        'photos/rufaida-college-of-nursing--jamia-hamdard-1.jpg',
        'photos/rufaida-college-of-nursing--jamia-hamdard-2.jpg',
        'photos/rufaida-college-of-nursing--jamia-hamdard-3.jpg',
    ],
    'institute-of-public-health-and-hygiene--mahipalpur': [
        'photos/institute-of-public-health-and-hygiene--mahipalpur-1.jpg',
        'photos/institute-of-public-health-and-hygiene--mahipalpur-2.jpg',
        'photos/institute-of-public-health-and-hygiene--mahipalpur-3.jpg',
    ],
    'hindu-rao-college-of-nursing--malka-ganj': [
        'photos/hindu-rao-college-of-nursing--malka-ganj-1.jpg',
        'photos/hindu-rao-college-of-nursing--malka-ganj-2.jpg',
        'photos/hindu-rao-college-of-nursing--malka-ganj-3.jpg',
    ],
    'm-r-bharti-college-of-nursing--mundka': [
        'photos/m-r-bharti-college-of-nursing--mundka-1.jpg',
        'photos/m-r-bharti-college-of-nursing--mundka-2.jpg',
        'photos/m-r-bharti-college-of-nursing--mundka-3.jpg',
    ],
    'rural-health-training-centre-najafgarh--najafgarh': [
        'photos/rural-health-training-centre-najafgarh--najafgarh-1.jpg',
        'photos/rural-health-training-centre-najafgarh--najafgarh-2.jpg',
        'photos/rural-health-training-centre-najafgarh--najafgarh-3.jpg',
    ],
    'impact-paramedical-and-health-institute--nangloi': [
        'photos/impact-paramedical-and-health-institute--nangloi-1.jpg',
        'photos/impact-paramedical-and-health-institute--nangloi-2.jpg',
        'photos/impact-paramedical-and-health-institute--nangloi-3.jpg',
    ],
    'holy-family-college-of-nursing--okhla': [
        'photos/holy-family-college-of-nursing--okhla-1.jpg',
        'photos/holy-family-college-of-nursing--okhla-2.jpg',
        'photos/holy-family-college-of-nursing--okhla-3.jpg',
    ],
    'tirath-ram-shah-college-of-nursing--rajpur-road': [
        'photos/tirath-ram-shah-college-of-nursing--rajpur-road-1.jpg',
        'photos/tirath-ram-shah-college-of-nursing--rajpur-road-2.jpg',
        'photos/tirath-ram-shah-college-of-nursing--rajpur-road-3.jpg',
    ],
    'saviour-college-of-nursing--ranhola': [
        'photos/saviour-college-of-nursing--ranhola-1.jpg',
        'photos/saviour-college-of-nursing--ranhola-2.jpg',
        'photos/saviour-college-of-nursing--ranhola-3.jpg',
    ],
    'salokaya-college-of-nursing--rithala': [
        'photos/salokaya-college-of-nursing--rithala-1.jpg',
        'photos/salokaya-college-of-nursing--rithala-2.jpg',
        'photos/salokaya-college-of-nursing--rithala-3.jpg',
    ],
    'shreem-college-of-nursing--roshanpura': [
        'photos/shreem-college-of-nursing--roshanpura-1.jpg',
        'photos/shreem-college-of-nursing--roshanpura-2.jpg',
        'photos/shreem-college-of-nursing--roshanpura-3.jpg',
    ],
    'indraprastha-apollo-college-of-nursing--sarita-vihar': [
        'photos/indraprastha-apollo-college-of-nursing--sarita-vihar-1.jpg',
        'photos/indraprastha-apollo-college-of-nursing--sarita-vihar-2.jpg',
    ],
    'rajmata-vijayaraje-scindia-college-of-nursing--swami-dayanand': [
        'photos/rajmata-vijayaraje-scindia-college-of-nursing--swami-dayanand-1.jpg',
        'photos/rajmata-vijayaraje-scindia-college-of-nursing--swami-dayanand-2.jpg',
        'photos/rajmata-vijayaraje-scindia-college-of-nursing--swami-dayanand-3.jpg',
    ],
    'baba-haridass-college-of-nursing--jharoda-kalan': [
        'photos/baba-haridass-college-of-nursing--jharoda-kalan-1.jpg',
        'photos/baba-haridass-college-of-nursing--jharoda-kalan-2.jpg',
    ],
    'rajiv-gandhi-cancer-institute-college-of-nursing--rohini-sector-5': [
        'photos/rajiv-gandhi-cancer-institute-college-of-nursing--rohini-sector-5-1.jpg',
        'photos/rajiv-gandhi-cancer-institute-college-of-nursing--rohini-sector-5-2.jpg',
        'photos/rajiv-gandhi-cancer-institute-college-of-nursing--rohini-sector-5-3.jpg',
    ],
    'lakshmi-bai-batra-college-of-nursing--tughlakabad': [
        'photos/lakshmi-bai-batra-college-of-nursing--tughlakabad-1.jpg',
        'photos/lakshmi-bai-batra-college-of-nursing--tughlakabad-2.jpg',
    ],
    'institute-of-liver-and-biliary-sciences--vasant-kunj': [
        'photos/institute-of-liver-and-biliary-sciences--vasant-kunj-1.jpg',
        'photos/institute-of-liver-and-biliary-sciences--vasant-kunj-2.jpg',
        'photos/institute-of-liver-and-biliary-sciences--vasant-kunj-3.jpg',
    ],

    'aarya-beauty-wellness-academy--chhatarpur': [
        'photos/aarya-beauty-wellness-academy--chhatarpur-1.jpg',
    ],

    'bird-education-society-for-travel-tourism--connaught-place': [
        'photos/bird-education-society-for-travel-tourism--connaught-place-1.jpg',
        'photos/bird-education-society-for-travel-tourism--connaught-place-2.jpg',
    ],

    'cook-bake-academy--paschim-vihar': [
        'photos/cook-bake-academy--paschim-vihar-1.jpg',
    ],

    'devil-z-tattooz-academy--greater-kailash': [
        'photos/devil-z-tattooz-academy--greater-kailash-1.jpg',
    ],

    'dcop-delhi-college-of-photography--kingsway-camp': [
        'photos/dcop-delhi-college-of-photography--kingsway-camp-1.jpg',
    ],

    'delhi-bakery-school--kohat-enclave': [
        'photos/delhi-bakery-school--kohat-enclave-1.jpg',
        'photos/delhi-bakery-school--kohat-enclave-2.jpg',
    ],

    'frankfinn-institute-of-air-hostess-training--rajouri-garden': [
        'photos/frankfinn-institute-of-air-hostess-training--rajouri-garden-1.jpg',
        'photos/frankfinn-institute-of-air-hostess-training--rajouri-garden-2.jpg',
        'photos/frankfinn-institute-of-air-hostess-training--rajouri-garden-3.jpg',
    ],

    'ice-institute-institute-of-creative-excellence-delhi--janakpuri': [
        'photos/ice-institute-institute-of-creative-excellence-delhi--janakpuri-1.jpg',
        'photos/ice-institute-institute-of-creative-excellence-delhi--janakpuri-2.jpg',
    ],

    'iica-international-institute-of-culinary-arts--hauz-khas': [
        'photos/iica-international-institute-of-culinary-arts--hauz-khas-1.jpg',
    ],

    'jamia-millia-islamia-a-j-k-mass-communication-research-centr--jamia-nagar': [
        'photos/jamia-millia-islamia-a-j-k-mass-communication-research-centr--jamia-nagar-1.jpg',
        'photos/jamia-millia-islamia-a-j-k-mass-communication-research-centr--jamia-nagar-2.jpg',
        'photos/jamia-millia-islamia-a-j-k-mass-communication-research-centr--jamia-nagar-3.jpg',
    ],

    'london-beauty-academy--paschim-vihar': [
        'photos/london-beauty-academy--paschim-vihar-1.jpg',
    ],

    'pachouli-school-of-aesthetics-nutrition-and-wellness--model-town': [
        'photos/pachouli-school-of-aesthetics-nutrition-and-wellness--model-town-1.jpg',
        'photos/pachouli-school-of-aesthetics-nutrition-and-wellness--model-town-2.jpg',
        'photos/pachouli-school-of-aesthetics-nutrition-and-wellness--model-town-3.jpg',
    ],

    'pachouli-school-of-aesthetics-nutrition-and-wellness--punjabi-bagh': [
        'photos/pachouli-school-of-aesthetics-nutrition-and-wellness--punjabi-bagh-1.jpg',
        'photos/pachouli-school-of-aesthetics-nutrition-and-wellness--punjabi-bagh-2.jpg',
        'photos/pachouli-school-of-aesthetics-nutrition-and-wellness--punjabi-bagh-3.jpg',
    ],

    'tgca-tedco-global-chefs-academy--connaught-place': [
        'photos/tgca-tedco-global-chefs-academy--connaught-place-1.jpg',
    ],

    'camrin-airhostess--south-extension': [
        'photos/camrin-airhostess--south-extension-1.jpg',
    ],
}


# 31 Dec: this file is the publisher's. The photo state of record is also kept in
# tools/photo-state.json and read back here, so the state survives even if this
# file is replaced: a build.py that arrives from the lane is refused outright, and
# the JSON is the copy that puts the frames back if one ever slips through.
_PHOTO_STATE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tools', 'photo-state.json')
if os.path.exists(_PHOTO_STATE):
    with open(_PHOTO_STATE, encoding='utf-8') as _fh:
        _st = json.load(_fh)
    PHOTOS.update(_st.get('photos') or {})
    DROPPED_PHOTOS.update(_st.get('dropped') or {})


def carried_photos():
    path = os.path.join(HERE, "academies.json")
    out = {}
    if os.path.exists(path):
        try:
            old = json.load(open(path))
        except Exception:
            return out
        for c in old.get("categories", []):
            for a in c.get("areas", []):
                for i in a.get("institutes", []):
                    if i.get("photos"):
                        out[i["id"]] = i["photos"]
    # No photos.json read: the table above is the state of record. A stale copy
    # of that file sitting next to build.py used to be able to put frames back on
    # a row that had been emptied afterwards, which is not a risk worth carrying.
    return out


SW_TEMPLATE = """/* Generated by build.py - do not edit by hand.
   The version is a hash of the shell files, so every rebuild that changes
   anything produces a new cache name and the old one is thrown away. */

const VERSION = '%(version)s';
const CACHE = 'bullseye-' + VERSION;

const SHELL = [
  './',
  './index.html',
  './styles.css',
  './app.js',
  './academies.json',
  './manifest.webmanifest',
  './icons/icon-192.png',
  './icons/icon-512.png',
  './icons/icon-maskable-512.png',
  './icons/apple-touch-icon-180.png',
  './newsreader-400.woff2',
  './inter-400.woff2',
  './inter-500.woff2',
  './inter-600.woff2'
];

self.addEventListener('install', (event) => {
  event.waitUntil((async () => {
    const cache = await caches.open(CACHE);
    await cache.addAll(SHELL.map((url) => new Request(url, { cache: 'reload' })));
    await self.skipWaiting();
  })());
});

self.addEventListener('activate', (event) => {
  event.waitUntil((async () => {
    const keys = await caches.keys();
    await Promise.all(keys
      .filter((k) => k.startsWith('bullseye-') && k !== CACHE)
      .map((k) => caches.delete(k)));
    await self.clients.claim();
  })());
});

self.addEventListener('fetch', (event) => {
  const req = event.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);
  if (url.origin !== self.location.origin) return;

  // Pages: always try the network first, so a new push shows up on the next
  // visit; fall back to the cached shell when offline.
  if (req.mode === 'navigate') {
    event.respondWith((async () => {
      try {
        const fresh = await fetch(req);
        if (fresh && fresh.ok) {
          const cache = await caches.open(CACHE);
          cache.put('./index.html', fresh.clone());
        }
        return fresh;
      } catch (err) {
        return (await caches.match('./index.html')) || (await caches.match('./')) || Response.error();
      }
    })());
    return;
  }

  // Everything else: serve the cached copy at once and refresh it behind the
  // scenes, so the next load has the newer file.
  event.respondWith((async () => {
    const cached = await caches.match(req);
    const network = fetch(req).then((res) => {
      if (res && res.ok) caches.open(CACHE).then((c) => c.put(req, res.clone()));
      return res;
    }).catch(() => null);
    return cached || (await network) || Response.error();
  })());
});
"""


SHELL_FILES = [
    "index.html", "styles.css", "app.js", "academies.json", "manifest.webmanifest",
    "icons/icon-192.png", "icons/icon-512.png", "icons/icon-maskable-512.png",
    "icons/apple-touch-icon-180.png",
    "newsreader-400.woff2", "inter-400.woff2", "inter-500.woff2", "inter-600.woff2",
]


def write_service_worker():
    """Write sw.js with a cache version hashed from every file in the shell list.

    One hash over all of them, so any change to any file - a font, an icon, a
    line of CSS - produces a new cache name and the old cache is thrown away.
    A missing file is a hard error here rather than a worker that installs and
    then 404s.
    """
    h = hashlib.sha256()
    for name in SHELL_FILES:
        path = os.path.join(HERE, name)
        if not os.path.exists(path):
            raise SystemExit("sw.js shell file missing: " + name)
        with open(path, "rb") as f:
            h.update(name.encode())
            h.update(f.read())
    # Photos are served by the same cache, and a frame can be replaced without
    # any shell file changing, so their names and sizes go into the hash too.
    try:
        import json as _json
        with open(os.path.join(HERE, "academies.json")) as _f:
            _d = _json.load(_f)
        _paths = sorted({p for c in _d["categories"] for a in c["areas"]
                         for r in a["institutes"] for p in r.get("photos", [])})
        for _p in _paths:
            _full = os.path.join(HERE, _p)
            h.update(_p.encode())
            h.update(str(os.path.getsize(_full) if os.path.exists(_full) else 0).encode())
    except Exception as _e:
        print("sw.js photo hash skipped:", _e)
    version = h.hexdigest()[:10]
    with open(os.path.join(HERE, "sw.js"), "w") as f:
        f.write(SW_TEMPLATE % {"version": version})
    print("wrote sw.js cache version", version)

    # The frame index: one entry per row id with the exact frame filenames live for it, so a lane judging
    # a trade reads what exists rather than its own numbering. Regenerated on every build.
    index = {}
    for _c in _d["categories"]:
        for _a in _c["areas"]:
            for _r in _a["institutes"]:
                index[_r["id"]] = [p.rsplit("/", 1)[-1] for p in _r.get("photos", [])]
    with open(os.path.join(HERE, "tools", "frame-index.json"), "w") as f:
        json.dump({"build": version, "rows": index}, f, ensure_ascii=False, indent=1, sort_keys=True)
        f.write("\n")
    print("wrote tools/frame-index.json:", len(index), "rows,",
          sum(len(v) for v in index.values()), "frames")


# ---- no money, no schedules -------------------------------------------------
# The owner does not want fees, prices or course lengths in the app: an entry
# says what the place teaches and whose certificate it is. This runs at build
# time over every note and every worth line, so a rebuild cannot put them back.

MONEY_RE = re.compile(r"""
    (?:\brs\.?\s*[\d,]+) | (?:[\d,]{4,}\s*(?:rs|rupees)) | (?:\u20b9) |
    \b(?:lakh|lakhs|crore|crores)\b | \b(?:fee|fees)\b | \bprice[ds]?\b |
    \b(?:cost|costs)\b | \b(?:emi|emis)\b | \binstal?ments?\b |
    \b(?:tax|gst)\b | \bmarked down\b | \bdiscount(?:ed)?\b |
    \bscholarships?\b | \brefund(?:able|s)?\b | \bdeposit\b | \bfree of cost\b
""", re.I | re.X)

MONTHS = r"(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]*"

DURATION_RE = re.compile(r"""
    \b\d+(?:\.\d+)?\s*(?:-|to)?\s*(?:week|weeks|month|months|day|days|hour|hours|
        year|years|semester|semesters|session|sessions|class|classes|weekend|weekends)\b |
    \b(?:one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|eighteen|twenty)
        [-\s](?:week|month|day|hour|year|semester|session|class|weekend)s?\b |
    \b(?:a|per)\s(?:year|month|week|day)\b | \bdays?\s(?:a|per)\sweek\b |
    \bhours?\s(?:a|per)\sday\b | \b(?:part|full)[-\s]time\b | \bsemester\b |
    \b\d{1,2}\s""" + MONTHS + r"""\s?\d{4}?(?:\s*(?:to|-|\u2013)\s*\d{1,2}\s""" + MONTHS + r"""\s?\d{4}?)? |
    \b\d{1,2}\s*(?:to|-|\u2013)\s*\d{1,2}\s""" + MONTHS + r"""\s?\d{4}?
""", re.I | re.X)

LEAD_JUNK = re.compile(r"^(?:and|from|plus|at|of|for|costing|around|about|roughly|"
                       r"approximately|approx\.?|starting|just|only|then|with|to|until|till)\s+", re.I)
TAIL_JUNK = re.compile(r"\s+(?:and|from|plus|at|of|for|with|in|the|to|until|till|a|an)$", re.I)
FILLER = {"a", "an", "the", "and", "or", "of", "in", "at", "to", "for", "with", "is",
          "are", "was", "were", "not", "published", "listed", "disclosed", "stated",
          "session", "sessions", "class", "classes", "course", "courses", "plus",
          "from", "on", "by", "it", "its", "only", "roughly", "about", "approximately",
          "approx", "around", "each", "per", "day", "days", "week", "weeks", "month",
          "months", "hour", "hours", "year", "years"}


def _contentful(clause):
    words = re.findall(r"[A-Za-z]{2,}", clause.lower())
    return any(w not in FILLER for w in words)


def strip_commercial(text):
    """Take the money and the course lengths out of a note, keep the subject.

    Clause by clause: the fee, the schedule and the batch dates are cut out of
    the clause rather than the whole clause thrown away, so "3-month
    Certificate in Fashion and Modeling" keeps its name. A clause left with
    nothing but filler, or one that only ever said what the fee or the length
    was, disappears.
    """
    if not text:
        return ""
    out = []
    for sentence in re.split(r"(?<=[.;!?])\s+", text):
        kept = []
        for clause in re.split(r"(?<!\d)[;,]\s*|(?<!\d):(?!\d)\s*", sentence):
            had_money = bool(MONEY_RE.search(clause))
            c = MONEY_RE.sub(" ", clause)
            c = DURATION_RE.sub(" ", c)
            c = re.sub(r"\(\s*(?:from|of|at)?\s*\)", " ", c)          # empty brackets
            c = re.sub(r"\bthe\s+(?:roughly|about|approximately|approx\.?|around)\b", " ", c, flags=re.I)
            c = re.sub(r"\band\s+(?:over|above|up|more|onwards)\b", " ", c, flags=re.I)
            c = re.sub(r"\b(?:of|from|and|with|in|to|at|per)\s*(?=[,;:.\)])", " ", c)
            for _ in range(3):                                        # "of and" leaves "of"
                c = re.sub(r"\s+", " ", c).strip(" ,;:-\u2013()")
                c = LEAD_JUNK.sub("", c).strip(" ,;:-\u2013()")
                c = TAIL_JUNK.sub("", c).strip(" ,;:-\u2013()")
            if re.search(r"\b(?:length|duration|fee|price|cost)\b", c, re.I):
                continue
            if len(c) < 4 or not _contentful(c):
                continue
            # "Fee is quoted on application" must not become "is quoted on application".
            if had_money and re.match(r"^(?:is|are|was|were|it|they|quoted|published|charged|not)\b", c, re.I):
                continue
            kept.append(c)
        if kept:
            s = ", ".join(kept)
            s = re.sub(r"\s+", " ", s)
            s = re.sub(r",\s*,", ",", s).strip(" ,;:")
            s = re.sub(r"\s+([.,;:])", r"\1", s)
            if s and s[0].islower():
                s = s[0].upper() + s[1:]
            if s:
                out.append(s + ".")
    res = " ".join(out)
    res = re.sub(r"\s+", " ", res).strip()
    res = re.sub(r"\s+([.,;:])", r"\1", res)
    res = re.sub(r"\.{2,}", ".", res)
    res = re.sub(r"\s*\(\s*\)", "", res)
    res = re.sub(r",\s+and\s+", ", ", res)
    res = re.sub(r",\s+", ", ", res)
    if res.count("(") != res.count(")"):                              # unbalanced bracket
        res = res.replace("(", "") if res.count("(") > res.count(")") else res.replace(")", "")
    return res.strip(" ,;")

# Notes the strip left reading badly: the sentence was built around a fee or a
# schedule, so the remainder needs a hand. Keyed by (name, area slug). These
# are the final text, subject only - no fee, no course length.
NOTE_FIX = {
    ("Royal Institute of Advanced Studies", "dwarka-sector-4"):
        "No Google Maps listing exists under this academy's name in Dwarka Sector 4, so there are no photographs of it to show.",
    ("Riya Vashist Makeup Academy & Studio", "dwarka-sector-19"):
        "No Google Maps listing could be matched to this academy's published Sector 19 address, so there are no photographs of it to show.",
    ("Lakme Academy powered by Aptech", "lajpat-nagar"):
        "Certificate and International Pathway Program. B&WSSC job-role courses. CIDESCO-approved at select centres.",
    ("DSEU, Sir CV Raman campus", "dheerpur"):
        "UG Diploma in Beauty and Wellness, Delhi government state university. Seat count comes from an aggregator, so treat it as reported, not official.",
    ("Pachouli School of Aesthetics, Nutrition and Wellness", "shivalik", "makeup-and-beauty"):
        "Beauty, aesthetics, nutrition and advanced makeup artistry. Publishes its syllabus, credits and class structure for each programme.",
    ("Pachouli School of Aesthetics, Nutrition and Wellness", "shivalik", "spa-and-wellness"):
        "Spa and aesthetics training inside the group's own working clinics, so the teaching address and the clinic address are the same. Four sites: Shivalik, 30 NWA Club Road West Punjabi Bagh, B-7 Model Town Phase 2, and 39 Samyak Tower Pusa Road Karol Bagh.",
    ("Vision Institute of Aviation", "dwarka-sector-7"):
        "Cabin crew, DGCA CAR-66 AME, which is genuinely regulated. The only published intake number on this list.",
    ("Kalakriti Academy", "vishnu-garden"):
        "Diploma covering food production, F&B service, front office and housekeeping, with industrial training.",
    ("Delhi Institute of Hotel Management & Catering Technology (DIHM&CT)", "lajpat-nagar"):
        "Delhi government's own institute, the old Food Craft Institute. Trade diplomas affiliated to Delhi's Board of Technical Education, with industrial training. Also runs the JNU B.Sc from 2023-24.",
    ("IIHM Delhi", "mohan-cooperative"):
        "Private, since 1994, own entrance test (eCHAT). Degree, diploma and certificate routes.",
    ("Institute of Bakery & Culinary Arts (IBCA)", "new-krishna-park", "hotel-training"):
        "The bakery specialist: bakery and pastry diplomas plus culinary. Approved CTH (UK) teaching centre, City & Guilds certification claimed.",
    ("Institute of Bakery & Culinary Arts (IBCA)", "new-krishna-park", "bakery-and-culinary"):
        "The bakery specialist. Advanced Diploma in Bakery and Pastry Arts Level 3, Diploma Level 2 against City and Guilds 8064-02, Bakery and Pastry Arts at THSC Commis Chef Level 1, plus culinary diplomas and a baking hobby course. Approved CTH (UK) teaching centre, City & Guilds certification claimed.",
    ("IHM Pusa", "pusa"):
        "Ministry of Tourism's flagship, NCHMCT-affiliated, certificate issued by NCHMCT. Diplomas plus craft certificates. Its brochure is the only placement document on this whole list that can be checked: it names the hotels that took its students for industrial training.",
    ("The Tourism School", "connaught-place"):
        "GDS Practical Amadeus for IATA air ticketing. Tourism, Air Ticketing and Air Hostess Foundational Diploma.",
    ("TGCA - Tedco Global Chefs Academy", "connaught-place"):
        "Diploma in Culinary Arts. Diploma in Bakery and Pastry Arts. Certificate in Bakery and Pastry Arts. Certificate in Culinary Arts. Hobby chef programmes.",
    ("Delhi Bakery School", "kohat-enclave"):
        "Prints its batch dates. Professional Advanced Diploma, Professional Diploma, a short course and Fondant Master. Eggless baking is the house specialism.",
    ("Gleamdiva Academy", "dwarka-sector-7"):
        "Pageant-led coaching: Modelling, Pageant Training, Personality Development. Run by Preeti Vashisht Joshi, aimed at Miss India and Mrs India aspirants. Certificate is its own.",
    ("FIMA - Frankfinn Institute of Modelling and Acting (Janakpuri)", "janakpuri"):
        "The same modelling course at FIMA's second Delhi centre. Age below 30. Certificate is FIMA's own.",
    ("Studio 19 Modeling Academy", "lajpat-nagar"):
        "Professional Modeling Course and a Fashion, Modeling & Event Management course: ramp walk, posing, grooming, body language, portfolio, real show and pageant practice. The modelling arm of the Alroz training group. Certificate is its own.",
    ("Aarya Beauty & Wellness Academy", "chhatarpur"):
        "Certificate in Spa Therapy, basic and advanced, and a Diploma in Spa Therapy. Swedish, deep tissue, Balinese, sports, hot stone and shiatsu massage, foot reflexology, body polish and scrubs, aromatherapy, Ayurvedic massage, facials.",
    ("Shri Ram Centre for Performing Arts (SRCPA)", "mandi-house"):
        "An acting programme plus shorter acting workshops and a children's wing: acting theory from Greek theatre to the Natyashastra, Stanislavski, Meisner and Chekhov, classical and folk movement, voice, stagecraft, mime and yoga for performers. Certificate is the Centre's own.",
    ("Barry John Acting Studio - Delhi", "lajpat-nagar"):
        "The Delhi studio of Barry John's school: a Diploma in Film Acting built on scripted and filmed scene work, student-directed projects, audition training, portfolio building and the business of acting, with screenwriting, storyboarding and directing folded in. Certificate is the studio's own.",
    ("Dr B.R. Ambedkar University Delhi - MA Performance Studies", "kashmere-gate"):
        "A master's in performance studies for graduates: performance theory and history with practical work, for people who want to think about performance as well as do it. The award is Ambedkar University Delhi's, a state university.",
    ("Padarpan Films and Theatre Institute", "jhandewalan", "acting"):
        "Acting and modelling certificate from a film and theatre institute: scene work, camera acting, improvisation and audition practice. Certificate is the institute's own.",
    ("Padarpan Films and Theatre Institute", "jhandewalan", "modelling"):
        "Certificate in Fashion and Modeling from a film and theatre institute that added modelling. Certificate is the institute's own.",
    ("iForever International Academy", "preet-vihar"):
        "50-plus courses across makeup, hair, beauty therapy, lashes, nails. Training on paying clients.",
    ("Blossom Kochhar College of Creative Arts & Design", "greater-kailash", "spa-and-wellness"):
        "CIDESCO Level 2 Aesthetic, Level 3 Skin Care, Level 4 Manual, Level 5 Body Therapy. BKCCAD Body Therapy Course aimed at body therapist, spa service expert and massage therapist.",
    ("Blossom Kochhar College of Creative Arts & Design", "greater-kailash", "makeup-and-beauty"):
        "Trains for CIDESCO, IMA London, VTCT and ITEC. The strongest recognition claim of any independent on the list.",
}

WORTH_FIX = {
    ("VLCC School of Beauty", "lajpat-nagar"):
        "VLCC's own certificate. The chain claims 25-plus years of teaching and a large alumni count.",
}


def _norm_name(s):
    s = s.lower().replace("&", " and ")
    return " ".join(re.sub(r"[^a-z0-9]+", " ", s).split())


def _dedupe_ncr(rows):
    """One row per institute. Two trades at one NCR address are one record carrying both."""
    kept = []
    for r in rows:
        r = dict(r)
        r["cats"] = [r["category"]]
        for m in kept:
            a, b = _norm_name(m["addr"]), _norm_name(r["addr"])
            same_addr = bool(a) and bool(b) and min(len(a), len(b)) >= 20 and (
                a == b or a.startswith(b) or b.startswith(a))
            if _norm_name(m["name"]) == _norm_name(r["name"]) or same_addr:
                for c in r["cats"]:
                    if c not in m["cats"]:
                        m["cats"].append(c)
                if len(r["addr"]) > len(m["addr"]):
                    m["addr"] = r["addr"]
                if len(r["area"]) > len(m["area"]):
                    m["area"] = r["area"]
                if not m.get("worth"):
                    m["worth"] = r.get("worth", "")
                extra = r["note"].replace("NCR, not Delhi.", "").strip()
                if extra and extra not in m["note"]:
                    m["note"] = (m["note"].rstrip() + " " + extra).strip()
                print("NCR duplicate merged:", r["name"], "->", m["name"])
                break
        else:
            kept.append(r)
    for m in kept:
        m["category"] = m["cats"][0]
    return kept


def _own_site_note(rid, photos, base):
    """A row that carries a picture never keeps the sentence saying where a picture was missing."""
    note = NOTE_RAW.get(rid) if rid in NOTE_RAW else strip_commercial(base or "")
    if not photos:
        # 1 Jan: a rewrite replaces what the row said, it does not extend it - "the site would not
        # load" and "the site loads and withholds the photographs" are two answers to one question,
        # and a row carrying both reads as though nobody read it back. It also suppresses the append
        # for that row, because the rewrite is the whole sentence.
        if NOTE_REWRITE.get(rid):
            return NOTE_REWRITE[rid]
        if NOTE_APPEND.get(rid):
            note = (note.rstrip() + " " + NOTE_APPEND[rid]).strip()
    return note


def _drop_photo_reason(note, photos):
    """A row that carries a frame never keeps the sentence saying it has none."""
    if photos and note and "Photos left out on purpose" in note:
        note = note.split("Photos left out on purpose")[0].strip()
    return note


# The ITI address corrections run here, after every note table exists.
for _k, _v in NOTE_ADDRESS_FIX.items():
    if _v:
        NOTE_RAW[_k] = _v
    else:
        NOTE_RAW.pop(_k, None)
        PHOTO_NOTE.pop(_k, None)
        PHOTO_APPEND.pop(_k, None)

def build():
    carry = carried_photos()
    OLD_ID = {}
    pairs = []
    for cat in CATEGORIES:
        for ent in cat["entries"]:
            pairs.append((cat["slug"], ent))
    for slug, ent in EXTRA:
        pairs.append((slug, ent))

    recs, order, ncr = {}, [], []
    for slug, ent in pairs:
        if ent.get("ncr"):
            ncr.append((slug, ent))
            continue
        key = (ent["name"], ent["area"])
        r = recs.get(key)
        if not r:
            r = dict(name=ent["name"], area=ent["area"], addrs=[], cats={},
                     station=None, km=None, basis=None, nometro=False)
            recs[key] = r
            order.append(key)
        if ent["addr"]:
            new = ent["addr"]
            toks = set(slugify(new).split("-")) - {""}
            dup = False
            for i, a in enumerate(r["addrs"]):
                old = set(slugify(a).split("-")) - {""}
                if toks <= old:
                    dup = True
                    break
                if old <= toks:
                    r["addrs"][i] = new
                    dup = True
                    break
            if not dup:
                r["addrs"].append(new)
        if ent.get("nometro"):
            r["nometro"] = True
        if ent["station"] and not r["station"]:
            r["station"], r["km"], r["basis"] = ent["station"], ent["km"], ent["basis"]
        c = r["cats"].setdefault(slug, {"seats": "", "notes": [], "worth": "", "worth_kind": "", "kind": ""})
        if ent["seats"] and not c["seats"]:
            c["seats"] = ent["seats"]
        if ent["note"] and ent["note"] not in c["notes"]:
            c["notes"].append(ent["note"])
        if ent.get("worth"):
            c["worth"], c["worth_kind"] = ent["worth"], ent["worth_kind"]
        if ent.get("kind") and not c.get("kind"):
            c["kind"] = ent["kind"]
        for sub in ent.get("subs") or []:
            if sub not in c.setdefault("subs", []):
                c["subs"].append(sub)

    for key in order:
        r = recs[key]
        slug = r["area"]
        r["areaName"] = (AREAS.get(slug, (None,))[0] or AREA_NAMES.get(slug)
                         or slug.replace("-", " ").title())
        r["id"] = slugify(r["name"])[:60] + "--" + slug

        # The address pass, the seat set and the corrections, all keyed by the
        # id the app already uses.
        f = FILLS.get(r["id"])
        if f:
            if f["addr"]:
                r["addrs"] = [f["addr"]] + [a for a in r["addrs"] if a != f["addr"]]
                r["nometro"] = False
            elif f["note"]:
                r["addnote"] = f["note"]
            if f["phone"]:
                r["phone"] = f["phone"]
        if r["id"] == "k2n-beauty-lounge-academy--rohini":
            r["addnote"] = FILLS[r["id"]]["note"]
        if r["id"] in PHOTO_NOTE:
            r["addnote"] = PHOTO_NOTE[r["id"]]
        if r["id"] in ADDNOTE:
            r["addnote"] = (ADDNOTE[r["id"]] + " " + r.get("addnote", "")).strip()
        if r["id"] in PHOTO_APPEND:
            r["addnote"] = (r.get("addnote", "").rstrip() + " " + PHOTO_APPEND[r["id"]]).strip()
        if r["id"] in SEATS:
            c = r["cats"].setdefault("nursing", {"seats": "", "notes": [], "worth": "", "worth_kind": ""})
            c["seats"] = SEATS[r["id"]]
        _pre_id = r["id"]
        if r["id"] in AREA_FIX:
            r["area"] = AREA_FIX[r["id"]]
            r["areaName"] = (AREAS.get(r["area"], (None,))[0] or AREA_NAMES.get(r["area"])
                             or r["area"].replace("-", " ").title())
            r["id"] = slugify(r["name"])[:60] + "--" + r["area"]
        if r["id"] in AREA_LABEL_FIX:
            r["area"] = AREA_LABEL_FIX[r["id"]]
            r["areaName"] = (AREAS.get(r["area"], (None,))[0] or AREA_NAMES.get(r["area"])
                             or r["area"].replace("-", " ").title())
        if r["id"] in NAME_FIX:
            r["name"] = NAME_FIX[r["id"]]
            r["id"] = slugify(r["name"])[:60] + "--" + r["area"]
        if r["id"] != _pre_id:
            # 31 Dec: the photo tables are keyed on the pre-rename id for a renamed row, and the photo
            # lookup runs after the rename, so a frame filed under the old id was silently dropped.
            # One row is renamed today (Delhi Govt ITI Khichripur) and it has no frame, so nothing was
            # lost - but the next frame filed against it would have been. The old id is remembered here
            # and consulted as a fallback below.
            OLD_ID[r["id"]] = _pre_id
        if r["id"] in NAME_ONLY:
            r["name"] = NAME_ONLY[r["id"]]
        if r["nometro"]:
            r["metro"] = None
        elif r["station"]:
            r["metro"] = {"station": STATION_LABEL.get(r["station"], r["station"]),
                          "km": r["km"], "basis": r["basis"] or "walk"}
        else:
            # The station comes from the address's own locality where the address names one; the
            # distance is left empty either way, because the point measured from is a centroid and
            # not this venue's door.
            _slug = addr_slug(r)
            # 1 Jan, main's rule: a verified area is not overridden by an address that names somewhere
            # else. Pachouli's area was corrected to Pitampura on 31 Dec evidence while its address line
            # still carries the Karol Bagh branch; where the two disagree the address is the suspect, so
            # the station comes from the area and the row does not end up naming two neighbourhoods.
            if _slug and r["id"] in AREA_LABEL_FIX and not (
                    _slug == r["area"] or _slug.startswith(r["area"] + "-")
                    or r["area"].startswith(_slug + "-")):
                _slug = None
            _src = _slug or r["area"]
            lat, lon = AREAS[_src][1], AREAS[_src][2]
            st, _centroid_km = nearest(lat, lon)
            r["metro"] = {"station": STATION_LABEL.get(st, st), "km": None,
                          "basis": "address" if _slug else "area"}
        r["maps"] = maps_url(r["name"], r["addrs"][0] if r["addrs"] else "", r["areaName"]) if r["addrs"] else None
        if r["id"] in MAPS_FIX:
            r["maps"] = MAPS_FIX[r["id"]]

    cat_names = {c["slug"]: c["name"] for c in CATEGORIES}
    out = {"version": 2, "built": datetime.date.today().isoformat(),
           "metroNote": "The station named is the nearest one. A distance is the venue's own only where the address is known, and the row says so; where only the area was pinned, the number is the area centre's distance to the station.",
           "worthNote": WORTH_NOTE,
           "scopeNote": "Delhi only. The NCR entries that have been researched are held in outsideDelhi, so widening the app to NCR is a switch rather than a rebuild.",
           "categories": []}

    for cat in CATEGORIES:
        areas = {}
        for key in order:
            r = recs[key]
            if cat["slug"] not in r["cats"]:
                continue
            c = r["cats"][cat["slug"]]
            a = areas.setdefault(r["area"], {"slug": r["area"], "name": r["areaName"], "institutes": []})
            _old = OLD_ID.get(r["id"])
            kept = [p for p in (PHOTOS.get(r["id"]) or PHOTOS.get(_old) or carry.get(r["id"]) or [])
                    if int(p.rsplit("-", 1)[-1].split(".")[0])
                    not in (DROPPED_PHOTOS.get(r["id"], []) or DROPPED_PHOTOS.get(_old, []))]
            a["institutes"].append({
                "id": r["id"], "name": r["name"], "addr": r["addrs"][0] if r["addrs"] else "",
                "addrs": r["addrs"], "seats": c["seats"],
                "note": NOTE_FIX.get((r["name"], r["area"], cat["slug"]),
                                     NOTE_FIX.get((r["name"], r["area"]),
                                                  strip_commercial(" ".join(c["notes"])))),
                "worth": WORTH_FIX.get((r["name"], r["area"]), strip_commercial(c["worth"])),
                "worthKind": c["worth_kind"],
                **({"kind": c["kind"]} if c.get("kind") else {}),
                "metro": r["metro"], "maps": r["maps"],
                "phone": r.get("phone", ""),
                "addnote": _drop_photo_reason(_own_site_note(r["id"], kept, r.get("addnote", "")), kept),
                **({"cross": CROSS[r["id"]]} if r["id"] in CROSS else {}),
                "photos": kept[:3],
                "cats": [{"slug": s, "name": cat_names[s]} for s in cat_names if s in r["cats"]],
                **({"sub": sorted(set(c.get("subs") or []))} if c.get("subs") else {}),
            })
        alist = sorted(areas.values(), key=lambda a: (-len(a["institutes"]), a["name"]))
        for a in alist:
            a["count"] = len(a["institutes"])
            a["institutes"].sort(key=lambda x: x["name"])
        out["categories"].append({
            "slug": cat["slug"], "name": cat["name"], "line": cat["line"],
            "blurb": cat["blurb"], "note": cat["note"],
            **({"cross": CROSS_CAT[cat["slug"]]} if cat["slug"] in CROSS_CAT else {}),
            "count": sum(a["count"] for a in alist),
            "academies": len({i["name"] for a in alist for i in a["institutes"]}),
            "institutions": len({i["id"] for a in alist for i in a["institutes"]}),
            "areas": alist,
        })

    # The centre floor. Applied to the finished counts, so the rule reads the
    # same data the app shows; a dropped trade leaves nothing behind - its
    # records stay in this file and the survivors lose the cross-link.
    kept = [c for c in out["categories"] if c["count"] >= MIN_CENTRES]
    under = [c for c in out["categories"] if c["count"] < MIN_CENTRES]
    out["categories"] = kept
    kept_slugs = {c["slug"] for c in kept}
    for c in kept:
        for a in c["areas"]:
            for inst in a["institutes"]:
                inst["cats"] = [x for x in inst["cats"] if x["slug"] in kept_slugs]
    if under:
        print("below the", MIN_CENTRES, "centre floor, held back:",
              ", ".join("%s %d" % (c["name"], c["count"]) for c in sorted(under, key=lambda c: c["count"])))

    out["outsideDelhi"] = _dedupe_ncr([{"category": slug, "name": ent["name"], "addr": ent["addr"],
                            "area": AREAS[ent["area"]][0], "note": ent["note"],
                            "worth": ent["worth"]} for slug, ent in ncr] + [
        {"category": x["category"], "name": x["name"], "addr": x["addr"],
         "area": x.get("area", ""), "note": x.get("note", ""), "worth": ""}
        for x in NEW_NCR if ACTING_ENABLED or x["category"] != "acting"])

    # The held-back NCR rows lose a cross-link to a trade that is no longer in
    # the app, the same way the Delhi records do; the researched trade stays in
    # their category field.
    for r in out["outsideDelhi"]:
        r["cats"] = [c for c in r.get("cats", [r["category"]]) if c in kept_slugs]
        r["note"] = strip_commercial(r.get("note", ""))
        r["worth"] = strip_commercial(r.get("worth", ""))

    path = os.path.join(HERE, "academies.json")
    json.dump(out, open(path, "w"), indent=1, ensure_ascii=False)
    total = 0
    for c in out["categories"]:
        total += c["count"]
        print(f"{c['name']}: {c['count']} entries, {len(c['areas'])} areas")
    print("institute records:", len(recs), "entries total:", total, "| NCR held back:", len(out["outsideDelhi"]))
    print("written", path, os.path.getsize(path), "bytes")
    write_service_worker()


if __name__ == "__main__":
    build()
