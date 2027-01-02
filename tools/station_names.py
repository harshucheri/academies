"""One spelling per station, taken from the DMRC list, with the other spelling kept as an alias.

The intern data and the employer data grew separately and spelled a handful of
stations differently, which split the same station into two rows when the two
files were counted together. Everything downstream reads the canonical name and
keeps the old one only so search still finds it.
"""

CANONICAL = {
    "A.I.I.M.S.": "AIIMS",
    "Barakhambha Road": "Barakhamba Road",
    "Chawri Bazaar": "Chawri Bazar",
    "GTB Nagar": "Guru Tegh Bahadur Nagar",
    "IIT Delhi": "IIT",
    "Lal Quila": "Lal Qila",
    "Peera Garhi": "Peeragarhi",
    "Rajendra Nagar": "Major Mohit Sharma Rajendra Nagar",
    "Rohini West": "Dr. Baba Saheb Ambedkar Hospital",
    "Surajmal Stadium": "Maharaja Surajmal Stadium",
    "North Pitampura - Prashant Vihar": "Uttari Pitampura-Prashant Vihar",
    "Punjabi Bagh": "Punjabi Bagh East",
    "Mayur Vihar - I": "Mayur Vihar-I",
    "East Vinod Nagar - Mayur Vihar - II": "East Vinod Nagar - Mayur Vihar-II",
}

ALIASES = {}
for _old, _new in CANONICAL.items():
    ALIASES.setdefault(_new, []).append(_old)


def canon(name):
    return CANONICAL.get(name, name)


def alias_text(name):
    """The other spellings of a station, as one searchable string."""
    return " ".join(ALIASES.get(name, []))
