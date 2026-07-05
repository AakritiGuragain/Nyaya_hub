import re
import time
import requests
from bs4 import BeautifulSoup
from typing import List, Optional, Tuple
from urllib.parse import urlparse

from src.domain.models.statute import StatuteChunk

BASE_URL = "https://nepallaws.com"

# All Acts to ingest — (display title, URL slug on nepallaws.com)
ACTS_TO_SCRAPE: List[Tuple[str, str]] = [
    ("Labour Act 2074",            "labour-act-2074"),
    ("National Civil Code 2074",   "the-national-civil-code-act-2074"),
    ("Constitution of Nepal 2072", "constitution-of-nepal-2072"),
    ("Contract Act 2056",          "contract-act-2056"),
]

_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    )
}

# CSS selectors tried in order for extracting section body text
_CONTENT_SELECTORS = [
    ("div", "entry-content"),
    ("div", "post-content"),
    ("div", "article-content"),
    ("div", "content-area"),
    ("div", "eazydocs-content"),
]


class NepalLawsScraperAdapter:

    def __init__(self, delay_seconds: float = 0.3):
        self._session = requests.Session()
        self._session.headers.update(_HEADERS)
        self._delay = delay_seconds

    # ── Public API ───────────────────────────────────────────────────────────

    def fetch_all_acts(self) -> List[StatuteChunk]:
        all_chunks: List[StatuteChunk] = []
        for act_title, act_slug in ACTS_TO_SCRAPE:
            print(f"[StatuteScraper] Scraping '{act_title}' ...")
            chunks = self._fetch_act(act_title, act_slug)
            print(f"[StatuteScraper] '{act_title}': {len(chunks)} sections collected")
            all_chunks.extend(chunks)
        print(f"[StatuteScraper] Total sections scraped: {len(all_chunks)}")
        return all_chunks

    # ── Internal crawl helpers ────────────────────────────────────────────────

    def _fetch_act(self, act_title: str, act_slug: str) -> List[StatuteChunk]:
        act_url = f"{BASE_URL}/Laws/{act_slug}/"
        html = self._get(act_url)
        if html is None:
            return []

        chapter_links = self._extract_chapter_links(html, act_slug)
        chunks: List[StatuteChunk] = []
        for chapter_url, chapter_title in chapter_links:
            chunks.extend(
                self._fetch_chapter(act_title, act_slug, chapter_url, chapter_title)
            )
        return chunks

    def _fetch_chapter(
        self,
        act_title: str,
        act_slug: str,
        chapter_url: str,
        chapter_title: str,
    ) -> List[StatuteChunk]:
        html = self._get(chapter_url)
        if html is None:
            return []

        section_links = self._extract_section_links(html, chapter_url, act_slug)
        chunks: List[StatuteChunk] = []
        for section_url, section_number in section_links:
            chunk = self._fetch_section(act_title, chapter_title, section_url, section_number)
            if chunk:
                chunks.append(chunk)
            time.sleep(self._delay)
        return chunks

    def _fetch_section(
        self,
        act_title: str,
        chapter_title: str,
        section_url: str,
        section_number: str,
    ) -> Optional[StatuteChunk]:
        html = self._get(section_url)
        if html is None:
            return None

        text = self._extract_section_text(html)
        if not text or len(text.strip()) < 20:
            return None

        return StatuteChunk(
            act_title=act_title,
            chapter_title=chapter_title,
            section_number=section_number,
            text_content=text.strip(),
        )

    # ── Link extraction ──────────────────────────────────────────────────────

    def _extract_chapter_links(self, html: str, act_slug: str) -> List[Tuple[str, str]]:
        soup = BeautifulSoup(html, "html.parser")
        prefix = f"/Laws/{act_slug}/"
        seen: set = set()
        result: List[Tuple[str, str]] = []

        for a in soup.find_all("a", href=True):
            path = self._to_path(a["href"])
            if not path.startswith(prefix):
                continue
            remainder = path[len(prefix):].strip("/")
            # Chapter: exactly one path segment after the act slug
            if remainder and "/" not in remainder and remainder not in seen:
                seen.add(remainder)
                chapter_title = self._slug_to_title(remainder)
                result.append((f"{BASE_URL}{prefix}{remainder}/", chapter_title))

        return result

    def _extract_section_links(
        self, html: str, chapter_url: str, act_slug: str
    ) -> List[Tuple[str, str]]:
        soup = BeautifulSoup(html, "html.parser")
        chapter_path = urlparse(chapter_url).path.rstrip("/")
        prefix = chapter_path + "/"
        seen: set = set()
        result: List[Tuple[str, str]] = []

        for a in soup.find_all("a", href=True):
            path = self._to_path(a["href"])
            if not path.startswith(prefix):
                continue
            remainder = path[len(prefix):].strip("/")
            # Section: exactly one path segment after the chapter
            if remainder and "/" not in remainder and remainder not in seen:
                seen.add(remainder)
                section_number = self._slug_to_section_number(remainder)
                result.append((f"{BASE_URL}{prefix}{remainder}/", section_number))

        return result

    # ── HTML text extraction ─────────────────────────────────────────────────

    def _extract_section_text(self, html: str) -> str:
        soup = BeautifulSoup(html, "html.parser")

        # Strip boilerplate
        for tag in soup(["nav", "header", "footer", "aside", "script", "style"]):
            tag.decompose()

        # Try known content container classes
        for tag_name, cls in _CONTENT_SELECTORS:
            div = soup.find(tag_name, class_=cls)
            if div:
                return div.get_text(separator="\n", strip=True)

        # Fall back to <article>
        article = soup.find("article")
        if article:
            return article.get_text(separator="\n", strip=True)

        # Last resort: <main>
        main = soup.find("main")
        if main:
            return main.get_text(separator="\n", strip=True)

        return ""

    # ── Utilities ────────────────────────────────────────────────────────────

    def _get(self, url: str) -> Optional[str]:
        try:
            r = self._session.get(url, timeout=15)
            r.raise_for_status()
            return r.text
        except Exception as exc:
            print(f"[StatuteScraper] GET failed {url}: {exc}")
            return None

    @staticmethod
    def _to_path(href: str) -> str:
        if href.startswith("http"):
            return urlparse(href).path
        return href if href.startswith("/") else "/" + href

    @staticmethod
    def _slug_to_title(slug: str) -> str:
        return slug.replace("-", " ").title()

    @staticmethod
    def _slug_to_section_number(slug: str) -> str:
        parts = slug.split("-")
        # "section-144-notice-to-be-given" → "Section 144: Notice To Be Given"
        # "article-25-right-relating-to-property" → "Article 25: Right Relating To Property"
        if len(parts) >= 2 and parts[0] in ("section", "article") and parts[1].isdigit():
            kind = parts[0].title()
            num = parts[1]
            rest = " ".join(parts[2:]).title()
            return f"{kind} {num}: {rest}"
        return slug.replace("-", " ").title()
