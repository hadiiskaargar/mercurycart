from typing import List
from mercurycart.models.product import Product
from mercurycart.events import DATA, END
from rich import print

def run_scrape(source: str, query: str, limit: int = 30) -> List[Product]:
    if source != "ebay":
        raise ValueError("This MVP includes only source=ebay")

    from mercurycart.sources.ebay.strategy import run as run_ebay

    items = run_ebay(query=query, limit=limit)
    for it in items:
        print({"event": DATA, "title": it.title, "price": it.price, "currency": it.currency})
    print({"event": END, "count": len(items)})
    return items
