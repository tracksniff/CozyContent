"""Thin wrapper around the official Outscraper Python SDK.

Docs: https://github.com/outscraper/outscraper-python
Endpoint used: google_maps_search — returns Google Maps business listings.
"""

import logging
import os
from typing import Iterable

from outscraper import ApiClient

logger = logging.getLogger(__name__)


def _client() -> ApiClient:
    api_key = os.getenv("OUTSCRAPER_API_KEY")
    if not api_key:
        raise RuntimeError("OUTSCRAPER_API_KEY is not set in the environment.")
    return ApiClient(api_key=api_key)


from .email_scraper_service import extract_emails_from_url, filter_and_rank_emails

def _normalize(row: dict, *, category: str, location: str) -> dict:
    """Map an Outscraper Google-Maps result into our Business field shape."""
    # Outscraper uses "website" in recent API versions
    website = row.get("website") or row.get("site") or None

    raw_candidates = []
    emails_list = row.get("emails")
    if isinstance(emails_list, list):
        raw_candidates.extend(e for e in emails_list if isinstance(e, str))
    for key in ("email_1", "email", "email_2"):
        val = row.get(key)
        if isinstance(val, str) and val.strip():
            raw_candidates.append(val)

    usable = filter_and_rank_emails(raw_candidates, site_url=website)
    email = usable[0] if usable else None

    # 2. If no usable email from Outscraper but we HAVE a website, scrape it ourselves!
    if not email and website:
        scraped_emails = extract_emails_from_url(website)
        if scraped_emails:
            email = scraped_emails[0]

    return {

        "name": (row.get("name") or "").strip(),
        "category": category,
        "location": location,
        "phone": row.get("phone") or None,
        "email": email,
        "website": website,
        "has_website": bool(website),
        "address": row.get("full_address") or row.get("address") or None,
        "rating": row.get("rating"),
        "reviews": row.get("reviews"),
        "google_id": row.get("place_id") or row.get("google_id") or None,
        "source": "outscraper",
    }


def search(query: str, location: str, *, category: str, limit: int = 100) -> Iterable[dict]:
    """Run a single Outscraper Google Maps search.

    `query` is the business type (e.g. "plumbers"), `location` is the town/city.
    Results are yielded as normalized dicts ready for Business.update_or_create.
    """
    client = _client()
    search_term = f"{query} in {location}, UK"
    logger.info("Outscraper search: %r (limit=%s)", search_term, limit)

    # The SDK returns a list of result-batches (one per query passed in).
    response = client.google_maps_search(
        search_term,
        limit=limit,
        language="en",
        region="GB",
        enrichment=['contacts_n_leads'],
    )

    if not response:
        return

    batch = response[0] if isinstance(response, list) else response
    if not isinstance(batch, list):
        logger.warning("Unexpected Outscraper response shape for %r", search_term)
        return

    for row in batch:
        if not row or not row.get("name"):
            continue
        yield _normalize(row, category=category, location=location)
