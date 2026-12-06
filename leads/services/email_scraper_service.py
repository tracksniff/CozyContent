import ipaddress
import logging
import re
import socket
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)

MAX_HTML_BYTES = 1_500_000
MAX_REDIRECTS = 5

EMAIL_REGEX = re.compile(r"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+")
BASIC_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[a-zA-Z]{2,}$")

ASSET_EXTENSIONS = (
    ".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp", ".ico",
    ".js", ".css", ".woff", ".woff2", ".ttf", ".eot", ".map",
    ".pdf", ".mp4", ".mp3", ".json", ".xml",
)

ROLE_PREFIXES = {
    "noreply", "no-reply", "donotreply", "do-not-reply",
    "postmaster", "abuse", "webmaster", "mailer-daemon", "devnull",
}

JUNK_DOMAINS = {
    "example.com", "example.org", "example.net", "test.com",
    "domain.com", "email.com", "yoursite.com", "yourdomain.com",
    "wixpress.com", "sentry.io", "sentry-next.wixpress.com",
    "wordpress.org", "w3.org", "schema.org", "googleapis.com",
    "googleusercontent.com", "cloudflare.com", "godaddy.com",
    "squarespace.com", "shopify.com",
}

PREFERRED_LOCAL_PARTS = {
    "info", "hello", "contact", "enquiries", "enquiry",
    "office", "sales", "admin", "bookings", "quotes",
}

_HEX_HASH_RE = re.compile(r"^[0-9a-f]{24,}$")


def _registrable_host(url: str | None) -> str:
    if not url:
        return ""
    if not url.startswith(("http://", "https://")):
        url = "https://" + url
    host = (urlparse(url).hostname or "").lower()
    if host.startswith("www."):
        host = host[4:]
    return host


def is_usable_email(raw: str | None) -> bool:
    """Return True if an email looks like a real, contactable business address."""
    if not raw:
        return False
    email = raw.strip().lower().rstrip(".")
    if not BASIC_EMAIL_RE.match(email):
        return False
    if email.endswith(ASSET_EXTENSIONS):
        return False
    local, domain = email.split("@", 1)
    if local in ROLE_PREFIXES or "@2x" in email or _HEX_HASH_RE.match(local):
        return False
    if domain in JUNK_DOMAINS or domain.endswith((".wixpress.com", ".sentry.io")):
        return False
    return True


def filter_and_rank_emails(
    candidates: list[str],
    site_url: str | None = None,
    mailto_emails: set[str] | None = None,
) -> list[str]:
    """Deduplicate, filter junk addresses, and rank domain-matching emails first."""
    site_host = _registrable_host(site_url)
    mailto_set = {e.strip().lower() for e in (mailto_emails or set())}

    seen: set[str] = set()
    cleaned: list[tuple[tuple[int, int, int, int], str]] = []

    for idx, raw in enumerate(candidates):
        email = raw.strip().lower().rstrip(".")
        if email in seen or not is_usable_email(email):
            continue
        seen.add(email)

        local, domain = email.split("@", 1)
        domain_match = 0 if (site_host and (domain == site_host or domain.endswith("." + site_host))) else 1
        is_mailto = 0 if email in mailto_set else 1
        preferred_local = 0 if local in PREFERRED_LOCAL_PARTS else 1
        cleaned.append(((domain_match, is_mailto, preferred_local, idx), email))

    cleaned.sort(key=lambda item: item[0])
    return [email for _, email in cleaned]


def _is_public_http_url(url: str) -> bool:
    """Return True only for http/https URLs whose resolved IPs are all public."""
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        return False
    host = parsed.hostname.strip().lower()
    if host in ("localhost", "localhost.localdomain"):
        return False
    try:
        infos = socket.getaddrinfo(host, parsed.port or (443 if parsed.scheme == "https" else 80), type=socket.SOCK_STREAM)
    except OSError:
        return False
    if not infos:
        return False
    for info in infos:
        addr_str = info[4][0]
        try:
            ip = ipaddress.ip_address(addr_str)
        except ValueError:
            return False
        if (
            ip.is_private
            or ip.is_loopback
            or ip.is_link_local
            or ip.is_multicast
            or ip.is_reserved
            or ip.is_unspecified
        ):
            return False
    return True


def _safe_fetch_html(url: str, headers: dict[str, str]) -> tuple[str, str] | None:
    """Fetch HTML safely with SSRF checks, redirect limits, and a strict byte cap."""
    current = url
    for _ in range(MAX_REDIRECTS + 1):
        if not _is_public_http_url(current):
            logger.warning("Blocked unsafe/non-public URL during email scrape: %s", current)
            return None

        with requests.get(
            current,
            timeout=15,
            headers=headers,
            allow_redirects=False,
            stream=True,
        ) as response:
            if response.is_redirect or response.status_code in (301, 302, 303, 307, 308):
                loc = response.headers.get("Location")
                if not loc:
                    return None
                current = urljoin(current, loc)
                continue

            response.raise_for_status()
            ctype = (response.headers.get("Content-Type") or "").lower()
            if ctype and not any(t in ctype for t in ("text/html", "text/plain", "application/xhtml+xml")):
                return None

            chunks: list[bytes] = []
            total = 0
            for chunk in response.iter_content(chunk_size=16384):
                if not chunk:
                    continue
                remaining = MAX_HTML_BYTES - total
                if remaining <= 0:
                    break
                chunks.append(chunk[:remaining])
                total += min(len(chunk), remaining)
                if total >= MAX_HTML_BYTES:
                    break

            encoding = response.encoding or response.apparent_encoding or "utf-8"
            html = b"".join(chunks).decode(encoding, errors="replace")
            return html, response.url or current

    return None


def extract_emails_from_url(url: str) -> list[str]:
    """Fetch a URL and extract filtered, ranked business email addresses."""
    if not url:
        return []

    if not url.startswith(("http://", "https://")):
        url = "https://" + url

    try:
        headers = {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36"
            )
        }
        fetched = _safe_fetch_html(url, headers)
        if not fetched:
            return []
        html, final_url = fetched

        mailto_emails: list[str] = []
        soup = BeautifulSoup(html, "html.parser")
        for tag in soup.find_all("a", href=True):
            href = tag["href"].strip()
            if href.lower().startswith("mailto:"):
                addr = href[7:].split("?", 1)[0].strip()
                if addr:
                    mailto_emails.append(addr)

        text_emails = EMAIL_REGEX.findall(html)
        ranked = filter_and_rank_emails(
            mailto_emails + text_emails,
            site_url=final_url,
            mailto_emails=set(mailto_emails),
        )

        if ranked:
            logger.info("Found %d usable emails on %s: %s", len(ranked), url, ranked)

        return ranked

    except Exception as exc:
        logger.warning("Failed to extract emails from %s: %s", url, exc)
        return []
