# Resilient eBay parser:
# - Scope to the main results container if present
# - Anchor-scan within results for '/itm/' links (robust across layout changes)
# - Stronger extraction for:
#     * Price: handles ISO codes, symbols, "US $", ranges, "From", and auction bid prices
#     * Image: supports src, data-src, data-image-src, and srcset
#     * Rating/Reviews: supports clipped text and aria-label patterns
# - Noise filtering for promo/rating-title cards
# - Returns core fields; fields not present on search page (e.g., seller) remain None
#
# Note: seller is typically missing on search results; enrich on item page if needed.

from bs4 import BeautifulSoup
from typing import List, Optional, Tuple
from datetime import datetime
import re

from mercurycart.models.product import Product
from mercurycart.normalizers.price import parse_price
from mercurycart.normalizers.text import clean_text

# ---- Noise guards -------------------------------------------------------------

SKIP_TITLES = {"shop on ebay", "explore more"}
RATING_TITLE_RE = re.compile(r"^\s*\d+(?:\.\d+)?\s+out of 5 stars", re.I)

# A permissive price token pattern to search nearby text if dedicated spans aren't found
PRICE_NEARBY_RE = re.compile(
    r"(?:USD|EUR|GBP|AUD|CAD|A\$|C\$|US\s*\$|AU\s*\$|£|€|\$)\s*\d[\d,]*(?:\.\d+)?",
    re.I,
)

# ---- Helpers -----------------------------------------------------------------

def _scope_results(soup: BeautifulSoup):
    """Prefer the main results container to reduce noise."""
    scope = soup.select_one("#srp-river-results")
    if not scope:
        scope = soup.select_one("section[aria-label='Search results']")
    return scope if scope else soup

def _extract_title_from_node(node) -> str:
    """Extract a clean product title from a card-like node."""
    # Try common heading/title containers across layouts
    t_el = (
        node.select_one(".s-card__title") or
        node.select_one("h3.s-item__title") or
        node.select_one(".s-item__title") or
        node.select_one("[role='heading']")
    )
    if t_el:
        t = clean_text(t_el.get_text(" ", strip=True))
    else:
        # fallback: any heading-ish element
        any_el = node.find(["h3", "h2", "strong", "span"])
        t = clean_text(any_el.get_text(" ", strip=True)) if any_el else ""

    low = (t or "").lower()
    if not t or low in SKIP_TITLES or RATING_TITLE_RE.search(t):
        return ""
    return t

def _extract_price_text(node) -> Optional[str]:
    """
    Price extraction:
      - Try multiple known selectors (new/old/auction)
      - Fallback to any span whose text matches a price pattern
      - Fallback to scanning node text with a regex
    """
    cand = (
        node.select_one(".s-card__price") or
        node.select_one(".s-item__price") or
        node.select_one(".s-item__bidPrice") or
        node.select_one(".x-price__amount") or
        node.find("span", string=PRICE_NEARBY_RE)
    )
    if cand:
        return cand.get_text(" ", strip=True)

    txt = node.get_text(" ", strip=True)
    m = PRICE_NEARBY_RE.search(txt or "")
    return m.group(0) if m else None

def _extract_image(node) -> Optional[str]:
    """
    Image extraction:
      - Prefer src, then data-src / data-image-src
      - If srcset exists, take the first URL
    """
    img = node.select_one("img")
    if not img:
        return None
    for attr in ("src", "data-src", "data-image-src"):
        val = img.get(attr)
        if val:
            return val
    ss = img.get("srcset")
    if ss:
        # e.g., "https://... 1x, https://... 2x"
        first = ss.split(",")[0].strip().split(" ")[0]
        if first:
            return first
    return None

def _extract_rating_reviews(node) -> Tuple[Optional[float], Optional[int]]:
    """
    Rating/Reviews extraction:
      - rating: "4.8 out of 5 stars" (clipped or aria-label)
      - reviews: "(123)" or "123 product ratings"
    """
    rating = None
    # common clipped text or aria-label pattern
    rnode = node.select_one("div.x-star-rating span.clipped") or node.select_one(
        "span[aria-label*='out of 5']"
    )
    if rnode:
        raw = rnode.get("aria-label") or rnode.get_text(" ", strip=True)
        m = re.search(r"(\d+(?:\.\d+)?)\s+out of 5", raw or "", re.I)
        if m:
            try:
                rating = float(m.group(1))
            except Exception:
                rating = None

    review_count = None
    rc = node.select_one("span.s-item__reviews-count span") or node.find(
        "span", string=re.compile(r"\b\d[\d,]*\b.*product rating", re.I)
    )
    if rc:
        m = re.search(r"\d[\d,]*", rc.get_text(" ", strip=True))
        if m:
            try:
                review_count = int(m.group(0).replace(",", ""))
            except Exception:
                review_count = None

    return rating, review_count

# ---- Main parse --------------------------------------------------------------

def parse_listing(html: str) -> List[Product]:
    """
    Parse any eBay search HTML (desktop/mobile) into a list of Product.
    Strategy:
      - Early block detection
      - Scope to results container
      - Anchor-scan restricted to '/itm/' links (robust across DOM churn)
      - For each anchor/card, extract title/price/image/rating/reviews
    """
    soup = BeautifulSoup(html, "lxml")

    # Early detection of blocked/consent pages
    page_text = soup.get_text(" ", strip=True).lower()
    if any(k in page_text for k in ("captcha", "consent", "access denied")):
        return []

    scope = _scope_results(soup)
    items: List[Product] = []

    # Anchor-scan within results to avoid promos/sidebars
    for a in scope.select("a[href*='/itm/']"):
        href = (a.get("href") or "").strip()
        if not href:
            continue

        # Find a reasonable "card" container around the link
        card = a.find_parent("li") or a.find_parent("div") or scope
        title = _extract_title_from_node(card)
        if not title:
            # fallback to link text / aria-label
            title = clean_text(a.get("aria-label") or a.get_text(" ", strip=True))

        # Final noise filter on title
        low = (title or "").lower()
        if (not title) or (low in SKIP_TITLES) or RATING_TITLE_RE.search(title):
            continue

        # Price / Image / Rating+Reviews
        price_text = _extract_price_text(card) or ""
        price, currency = parse_price(price_text)
        image = _extract_image(card)
        rating, review_count = _extract_rating_reviews(card)

        items.append(
            Product(
                source="ebay",
                title=title,
                price=price,
                currency=currency,
                url=href,
                images=[image] if image else [],
                rating=rating,
                review_count=review_count,
                availability=None,  # typically not present on search page
                seller=None,        # typically not present on search page
                extracted_at=datetime.utcnow(),
            )
        )

    return items
