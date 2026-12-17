"""Documentation extraction with online and deterministic offline fallbacks."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional
from urllib.parse import quote

import requests
from bs4 import BeautifulSoup


CALENDLY_URL = "https://developer.calendly.com/api-docs/4b402d5ab3edd-calendly-developer"

CALENDLY_OFFLINE_SUMMARY = """# Calendly API documentation (offline summary)

The Calendly API uses OAuth 2.0 or personal access tokens and JSON over HTTPS.
Base URL: https://api.calendly.com

Useful read-only resources:
- GET /users/me — retrieve the authenticated user.
- GET /users — list users; supports page_token and count query parameters.
- GET /scheduled_events — list scheduled events; supports page_token and count.
- GET /event_types — list event types; supports page_token and count.

Pagination is cursor-based. A response may contain pagination.next_page_token;
send that value as page_token to fetch the next page. Read-only integrations
should use GET requests only and keep tokens in environment variables.
"""


@dataclass
class ExtractedDocs:
    """Normalized documentation payload returned to the UI and generator."""

    url: str
    title: str
    content: str
    source: str


def _clean_html(html: str) -> tuple[str, str]:
    soup = BeautifulSoup(html, "html.parser")
    title = soup.title.get_text(" ", strip=True) if soup.title else "API Documentation"
    for node in soup(["script", "style", "noscript"]):
        node.decompose()
    content = soup.get_text("\n", strip=True)
    return title, content[:50000]


def extract_docs(url: str, timeout: int = 15) -> ExtractedDocs:
    """Fetch docs through Jina Reader, then direct HTML, then offline fallback."""

    url = url.strip()
    errors: list[str] = []
    try:
        response = requests.get(f"https://r.jina.ai/{quote(url, safe=':/?=&%')}", timeout=timeout)
        response.raise_for_status()
        content = response.text.strip()
        if content:
            return ExtractedDocs(url, "Extracted API Documentation", content[:50000], "Jina Reader")
    except requests.RequestException as exc:
        errors.append(f"Jina Reader: {exc}")

    try:
        response = requests.get(url, timeout=timeout, headers={"User-Agent": "CloudEagle-Integration-Builder/1.0"})
        response.raise_for_status()
        title, content = _clean_html(response.text)
        if content:
            return ExtractedDocs(url, title, content, "BeautifulSoup fallback")
    except requests.RequestException as exc:
        errors.append(f"Direct fetch: {exc}")

    if "calendly" in url.lower() or url == CALENDLY_URL:
        return ExtractedDocs(url, "Calendly API Documentation (offline)", CALENDLY_OFFLINE_SUMMARY, "Offline Calendly summary")
    detail = "\n".join(errors) or "No documentation content was returned."
    raise RuntimeError(f"Unable to extract documentation from {url}. {detail}")

