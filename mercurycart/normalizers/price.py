

from typing import Optional, Tuple
import re

# Map common signs and ISO codes to canonical currency codes
CURRENCY_MAP = {
    "$": "USD",
    "€": "EUR",
    "£": "GBP",
    "A$": "AUD",
    "C$": "CAD",
    "USD": "USD",
    "EUR": "EUR",
    "GBP": "GBP",
    "AUD": "AUD",
    "CAD": "CAD",
}

# Examples we want to catch:
# "$1,234.56", "€49.90", "£12.99", "USD 15.00", "AUD 79", "C$ 25"
# "$10.99 to $12.99", "From $9.99", "starting at $19.99"
_SYM = r"(?:A\$|C\$|[$€£])"
_ISO = r"(?:USD|EUR|GBP|AUD|CAD)"
_NUM = r"(?:\d{1,3}(?:,\d{3})*|\d+)(?:\.\d+)?"

# Ordered patterns: we try to grab the earliest, most concrete occurrence
PATTERNS = [
    re.compile(rf"(?P<sym>{_SYM})\s*(?P<num>{_NUM})", re.I),
    re.compile(rf"(?P<iso>{_ISO})\s*(?P<num>{_NUM})", re.I),
]

def _norm_currency(sym: Optional[str], iso: Optional[str]) -> Optional[str]:
    if sym:
        # Normalize 'A$' and 'C$' first; else single char like '$'
        cur = CURRENCY_MAP.get(sym, None)
        if cur:
            return cur
        if sym == "$":
            return "USD"
    if iso:
        return CURRENCY_MAP.get(iso.upper(), iso.upper())
    return None

def parse_price(text: str) -> Tuple[Optional[float], Optional[str]]:
    if not text:
        return None, None

    # Normalize separators and remove common words
    t = text.strip()
    t = re.sub(r"\b(from|starting at|starting|to|up to|approx)\b", " ", t, flags=re.I)
    t = " ".join(t.split())

    # If a range exists, keep the first price-like token
    # Example: "$10.99 to $12.99" -> we want "$10.99"
    for pat in PATTERNS:
        m = pat.search(t)
        if m:
            sym = m.groupdict().get("sym")
            iso = m.groupdict().get("iso")
            num = m.group("num").replace(",", "")
            try:
                return float(num), _norm_currency(sym, iso)
            except Exception:
                continue

    return None, None