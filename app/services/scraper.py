"""Web scraping utilities using requests and BeautifulSoup.

Provides safe page fetching with timeout/browser headers and extraction of
basic company metadata (title, meta description, emails, phones, links).
Network/HTML failures are caught inside extract_company_info so callers
receive a dict with an "error" key instead of an unhandled exception.
"""

import re
from typing import Any
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

DEFAULT_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/120.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
}

# Emails: avoid trailing dots and require a TLD of at least 2 letters.
EMAIL_REGEX = r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}"

# Phones: 7+ digits with optional separators, must start with + or digit.
PHONE_REGEX = r"\+?\d[\d\s\-\.\(\)]{6,}\d"


def fetch_page(url: str, timeout: int = 10) -> str:
    """Fetch raw HTML from a URL with timeout and browser-like user-agent.

    Raises requests.RequestException on network/HTTP failure.
    """
    response = requests.get(url, headers=DEFAULT_HEADERS, timeout=timeout)
    response.raise_for_status()
    return response.text


def _extract_emails(text: str) -> list[str]:
    found = re.findall(EMAIL_REGEX, text)
    # Normalise and drop obvious false positives ending in a dot.
    cleaned = {e.lower().rstrip(".") for e in found if "." in e.split("@")[-1]}
    return sorted(cleaned)


def _extract_phones(text: str) -> list[str]:
    found = re.findall(PHONE_REGEX, text)
    # Keep only strings that contain at least 7 digits.
    cleaned = {f for f in found if sum(ch.isdigit() for ch in f) >= 7}
    return sorted(cleaned)


def _first_meta(soup: BeautifulSoup, attrs: dict[str, str]) -> str:
    tag = soup.find("meta", attrs=attrs)
    return tag.get("content", "").strip() if tag else ""


def extract_company_info(url: str, timeout: int = 10) -> dict[str, Any]:
    """Extract basic company info from a web page.

    Returns a dict with keys:
        url, status_code, title, company_name, meta_description,
        emails, phones, links, error (present only on failure)
    """
    result: dict[str, Any] = {
        "url": url,
        "status_code": None,
        "title": "",
        "company_name": "",
        "meta_description": "",
        "emails": [],
        "phones": [],
        "links": [],
    }

    try:
        html = fetch_page(url, timeout=timeout)
    except requests.RequestException as exc:
        result["error"] = f"Network error: {exc}"
        return result

    try:
        soup = BeautifulSoup(html, "html.parser")
    except Exception as exc:  # pragma: no cover - defensive
        result["error"] = f"HTML parse error: {exc}"
        return result

    # Title: prefer <title>, fall back to og:title.
    title_tag = soup.find("title")
    title = title_tag.get_text(strip=True) if title_tag else ""
    og_title = _first_meta(soup, {"property": "og:title"}) or _first_meta(
        soup, {"name": "og:title"}
    )
    if not title and og_title:
        title = og_title

    # Meta description: prefer <meta name="description">, fall back to og:description.
    meta_description = _first_meta(soup, {"name": "description"})
    if not meta_description:
        meta_description = _first_meta(
            soup, {"property": "og:description"}
        ) or _first_meta(soup, {"name": "og:description"})

    # Company name: og:site_name > og:title > <title>.
    company_name = (
        _first_meta(soup, {"property": "og:site_name"})
        or _first_meta(soup, {"name": "og:site_name"})
        or og_title
        or title
    )

    page_text = soup.get_text(" ", strip=True)
    search_text = page_text + " " + html
    emails = _extract_emails(search_text)
    phones = _extract_phones(search_text)

    links: list[str] = []
    seen_links: set[str] = set()
    for anchor in soup.find_all("a", href=True):
        href = anchor["href"].strip()
        if not href or href.startswith("#"):
            continue
        absolute = urljoin(url, href)
        parsed = urlparse(absolute)
        if parsed.scheme not in ("http", "https"):
            continue
        if absolute not in seen_links:
            seen_links.add(absolute)
            links.append(absolute)

    result.update(
        {
            "status_code": 200,
            "title": title,
            "company_name": company_name,
            "meta_description": meta_description,
            "emails": emails,
            "phones": phones,
            "links": links[:50],
        }
    )
    return result