"""
policy.py - loads the HR policy pack and holds the city-tier list.

The whole policy pack (~2-3k tokens) is sent to the LLM on every call,
so there is no chunking / retrieval here: we just read the Markdown file.
"""

from pathlib import Path

DATA_DIR = Path(__file__).parent / "data"
POLICY_FILE = DATA_DIR / "Kavach_HR_Policy_Pack.md"

# Tier 1 cities, copied from the "City tiers" section at the top of the pack.
# Delhi NCR is defined in the pack as exactly Delhi, Gurugram and Noida.
# (Faridabad / Ghaziabad are NOT listed -> we treat them as Tier 2/3;
#  see docs/policy_gaps.md.)
# Stored lowercase so lookups are case-insensitive.
TIER1_CITIES = {
    "mumbai",
    "delhi",
    "new delhi",   # same city as "Delhi"; added so the common name also matches
    "gurugram",
    "gurgaon",     # old name of Gurugram
    "noida",
    "bengaluru",
    "bangalore",   # old name of Bengaluru
    "hyderabad",
    "chennai",
    "kolkata",
    "pune",
}


def load_policy_text() -> str:
    """Return the full policy pack as one Markdown string."""
    return POLICY_FILE.read_text(encoding="utf-8")


def city_tier(city: str) -> str:
    """Return 'Tier 1' or 'Tier 2/3' for a city name, using the pack's list."""
    if city and city.strip().lower() in TIER1_CITIES:
        return "Tier 1"
    return "Tier 2/3"
