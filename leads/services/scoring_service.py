import logging
import re
from urllib.parse import urlparse

from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)

_SPA_ROOT_IDS = {"root", "app", "__next", "___gatsby"}
_SPA_HTML_MARKERS = (
    "__next_data__",
    "/_next/static/",
    "window.__nuxt__",
    "data-reactroot",
    "<app-root",
    "ng-version=",
    "/assets/index-",
)


def is_js_rendered_shell(html: str, soup: BeautifulSoup, word_count: int) -> bool:
    """Detect client-side rendered SPAs whose raw HTML lacks hydrated DOM text."""
    if word_count >= 150:
        return False

    html_lower = html.lower()
    has_spa_marker = any(marker in html_lower for marker in _SPA_HTML_MARKERS)
    has_empty_root = any(
        (tag := soup.find(id=root_id)) is not None and not tag.get_text(strip=True)
        for root_id in _SPA_ROOT_IDS
    )
    noscript = soup.find("noscript")
    noscript_js = bool(noscript and "javascript" in noscript.get_text(" ", strip=True).lower())
    has_module_scripts = bool(soup.find("script", src=True))

    return has_module_scripts and (has_spa_marker or has_empty_root or noscript_js)


def calculate_outdated_score(url: str, html: str, mobile_pagespeed: int | None) -> tuple[int, str]:
    """
    Calculate the outdated score for a website based on specific criteria.
    Returns: (total_score, priority)
    Priority can be: "high", "medium", "none"
    """
    score = 0
    soup = BeautifulSoup(html, "html.parser")
    text_content = soup.get_text(separator=" ", strip=True)
    text_lower = text_content.lower()
    words = text_content.split()
    html_lower = html.lower()

    js_shell = is_js_rendered_shell(html, soup, len(words))

    # --- Non-JS-dependent checks (reliable even on client-rendered SPAs) ---

    # 1. Mobile PageSpeed below 50: 3 points
    if mobile_pagespeed is not None and mobile_pagespeed < 50:
        score += 3

    # 2. No SSL: 3 points
    if url.startswith("http://"):
        score += 3

    # 3. Fails mobile-friendly test (Viewport meta tag absent): 3 points
    viewport_meta = soup.find("meta", attrs={"name": "viewport"})
    if not viewport_meta:
        score += 3

    # 4. No meta description: 1 point (always in <head>)
    meta_desc = soup.find("meta", attrs={"name": "description"})
    if not meta_desc or not meta_desc.get("content"):
        score += 1

    # 5. Free hosting platform: 3 points
    parsed_url = urlparse(url)
    domain = parsed_url.netloc.lower()
    free_hosts = ["wixsite.com", "weebly.com", "wordpress.com", "yolasite.com"]
    if any(host in domain for host in free_hosts):
        score += 3

    # 6. Outdated platform detected: 2 points
    outdated_platform_signals = ["wp-content", "wix", "weebly", "yola"]
    jquery_ancient = re.search(r"jquery[.-]1\.\d", html_lower)
    flash_detected = "application/x-shockwave-flash" in html_lower or ".swf" in html_lower
    has_tables = soup.find("table") and not soup.find("div", class_=True)

    if any(sig in html_lower for sig in outdated_platform_signals) or jquery_ancient or flash_detected or has_tables:
        score += 2

    # --- DOM-content-dependent checks (skipped on unhydrated CSR SPA shells) ---
    if not js_shell:
        # 7. Copyright year 2022 or earlier: 2 points
        copyright_match = re.search(r"(?:©|copyright)\s*(?:[a-zA-Z\s,]+)?(20[0-2][0-2]|199\d)", text_lower)
        recent_copyright_match = re.search(r"(?:©|copyright)\s*(?:[a-zA-Z\s,]+)?(202[3-9]|20[3-9]\d)", text_lower)
        if copyright_match and not recent_copyright_match:
            score += 2

        # 8. No schema markup: 2 points
        if not soup.find("script", type="application/ld+json"):
            score += 2

        # 9. No H1: 1 point
        if not soup.find("h1"):
            score += 1

        # 10. Fewer than 300 words: 2 points
        if len(words) < 300:
            score += 2

        # 11. No CTA or phone number: 3 points
        if not soup.find_all("a", href=re.compile(r"^tel:")):
            score += 3

        # 12. No reviews on site: 1 point
        if "review" not in text_lower and "testimonial" not in text_lower:
            score += 1

        # 13. No analytics detected: 1 point
        if (
            "google-analytics.com" not in html_lower
            and "googletagmanager.com" not in html_lower
            and "gtag(" not in html_lower
        ):
            score += 1

    # Score thresholding
    if score >= 8:
        priority = "high"
    elif score >= 5:
        priority = "medium"
    else:
        priority = "none"

    return score, priority
