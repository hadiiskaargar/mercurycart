# Build eBay search URLs for desktop and mobile variants
from urllib.parse import urlencode

BASE_DESKTOP = "https://www.ebay.com/sch/i.html"
BASE_MOBILE  = "https://m.ebay.com/sch/i.html"

def search_url(query: str, page: int = 1, mobile: bool = False) -> str:
    qs = {"_nkw": query, "_pgn": page, "_ipg": 120, "rt": "nc"}
    base = BASE_MOBILE if mobile else BASE_DESKTOP
    return f"{base}?{urlencode(qs)}"
