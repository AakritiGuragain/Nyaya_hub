import re
import time
import requests
from bs4 import BeautifulSoup
from typing import List, Optional

from src.ports.output.scraper_port import PrecedentScraperPort
from src.domain.models.precedent import RawCase

BASE_URL = "https://nkp.gov.np"
_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    )
}


class NKPScraperAdapter(PrecedentScraperPort):

    def __init__(self):
        self._session = requests.Session()
        self._session.headers.update(_HEADERS)

    def fetch_cases(self, limit: int) -> List[RawCase]:
        # 1. Fetch homepage to discover the highest case ID
        resp = self._session.get(BASE_URL + "/", timeout=15)
        resp.raise_for_status()
        links = self._parse_list_page(resp.text)
        if not links:
            return []

        # Extract numeric IDs and find max
        ids = []
        for link in links:
            part = link.rstrip("/").split("/")[-1]
            if part.isdigit():
                ids.append(int(part))
        if not ids:
            return []

        start_id = max(ids)
        collected: List[RawCase] = []
        current_id = start_id

        while len(collected) < limit and current_id > 0:
            url = f"{BASE_URL}/full_detail/{current_id}"
            try:
                r = self._session.get(url, timeout=15)
                if r.status_code == 404:
                    current_id -= 1
                    continue
                r.raise_for_status()
                case = self._parse_detail_page(r.text)
                if case:
                    collected.append(case)
            except Exception as exc:
                print(f"[NKPScraper] skipping {url}: {exc}")
            current_id -= 1
            time.sleep(0.5)

        return collected

    def _parse_list_page(self, html: str) -> List[str]:
        soup = BeautifulSoup(html, "html.parser")
        return [
            tag["href"]
            for tag in soup.find_all("a", href=True)
            if "full_detail" in tag["href"]
        ]

    def _parse_detail_page(self, html: str) -> Optional[RawCase]:
        soup = BeautifulSoup(html, "html.parser")

        index_tag = soup.find("h1", class_="post-title")
        # The live site's id attribute contains a trailing space: id="faisala_detail "
        # Use a regex to match regardless of surrounding whitespace.
        text_tag = soup.find("div", id=re.compile(r"faisala_detail"))

        if not index_tag or not text_tag:
            return None

        nkp_index = index_tag.get_text(separator=" ", strip=True)
        case_text = text_tag.get_text(separator="\n", strip=True)

        if not case_text:
            return None

        return RawCase(
            nkp_index=nkp_index,
            case_text=case_text,
            statute_source=""
        )
