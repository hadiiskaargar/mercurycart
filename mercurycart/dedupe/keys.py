from __future__ import annotations
from collections.abc import Iterable
from mercurycart.models.product import Product

def unique_by_source_url(items: Iterable[Product]) -> list[Product]:
    seen: set[tuple[str, str]] = set()
    out: list[Product] = []
    for it in items:
        key = (getattr(it, "source", None), getattr(it, "url", None))
        if key in seen:
            continue
        seen.add(key)
        out.append(it)
    return out
