from typing import List
from pathlib import Path
from rich import print
from mercurycart.fetcher.http_client import HttpClient
from mercurycart.fetcher.browser import get_rendered_html
from mercurycart.sources.ebay.builder import search_url
from mercurycart.sources.ebay.parser import parse_listing
from mercurycart.dedupe.keys import unique_by_source_url

MAX_PER_SESSION = 60

def _browser_fetch(url: str) -> str:
    # domcontentloaded + results selector union; return container HTML if possible
    return get_rendered_html(
        url,
        result_selector="#srp-river-results, li.s-card, li.s-item, section[aria-label='Search results']",
        return_container_only=True,
        screenshot_path="debug_rendered.png",
        block_assets_first_try=False,
        retries=2,
    )

def run(query: str, limit: int = 30) -> List:
    client = HttpClient()
    collected: List = []
    page = 1

    while len(collected) < min(limit, MAX_PER_SESSION):
        # 1) Desktop flow
        url = search_url(query, page, mobile=False)
        print(f"[cyan]GET (desktop)[/] {url}")

        resp = client.get(url)
        batch = parse_listing(resp.text)

        if not batch:
            rendered = _browser_fetch(url)
            Path("debug_rendered.html").write_text(rendered, encoding="utf-8")
            print("[magenta]Saved -> debug_rendered.html (+ debug_rendered.png)[/]")
            batch = parse_listing(rendered)

        # 2) Mobile fallback if still empty
        if not batch:
            murl = search_url(query, page, mobile=True)
            print(f"[yellow]Desktop empty → trying mobile[/] {murl}")
            m_resp = client.get(murl)
            batch = parse_listing(m_resp.text)
            if not batch:
                m_rendered = _browser_fetch(murl)
                Path("debug_rendered_mobile.html").write_text(m_rendered, encoding="utf-8")
                print("[magenta]Saved -> debug_rendered_mobile.html[/]")
                batch = parse_listing(m_rendered)

        if not batch:
            print("[yellow]No items parsed; stopping[/]")
            break

        collected.extend(batch)
        collected = unique_by_source_url(collected)

        if len(batch) < 5:
            break

        page += 1
        if len(collected) >= limit:
            break

    return collected[:limit]
