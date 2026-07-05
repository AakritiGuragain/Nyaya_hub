import httpx
from bs4 import BeautifulSoup
import logging
from typing import List
from src.domain.models.statute import StatuteChunk

logger = logging.getLogger(__name__)

class NLCScraperAdapter:
    """
    Adapter to scrape and parse statutes from the Nepal Law Commission website.
    """
    BASE_URL = "https://lawcommission.gov.np/en"

    async def fetch_act_html(self, url: str) -> str:
        """Fetches the raw HTML of an act."""
        async with httpx.AsyncClient() as client:
            try:
                response = await client.get(url)
                response.raise_for_status()
                return response.text
            except Exception as e:
                logger.error(f"Failed to fetch NLC page {url}: {e}")
                raise

    def parse_act_html(self, html_content: str, act_title: str) -> List[StatuteChunk]:
        """
        Parses the HTML content of a Nepalese Act and extracts sections hierarchically.
        Note: NLC's DOM structure can vary. This parser relies on common heuristics.
        """
        soup = BeautifulSoup(html_content, 'html.parser')
        chunks = []
        
        current_chapter = "General Provisions"
        
        # Typically, text is inside <p> or <div> tags
        elements = soup.find_all(['p', 'div', 'h1', 'h2', 'h3', 'h4'])
        
        for el in elements:
            text = el.get_text(strip=True)
            if not text:
                continue
                
            # Heuristic for Chapter/Part detection
            lower_text = text.lower()
            if ("chapter" in lower_text or "part" in lower_text or "परिच्छेद" in text or "खण्ड" in text) and len(text) < 150:
                current_chapter = text
                continue
            
            # Heuristic for Section detection (e.g. "45.", "Section 45", "दफा ४५")
            is_section = False
            section_label = "Section"
            
            if lower_text.startswith("section ") or text.startswith("दफा "):
                is_section = True
                parts = text.split(" ", 2)
                if len(parts) >= 2:
                    section_label = f"{parts[0]} {parts[1]}"
            elif text and text[0].isdigit():
                # E.g. "45. Provisions relating to..."
                dot_idx = text.find('.')
                if dot_idx != -1 and dot_idx < 5:
                    is_section = True
                    section_label = f"Section {text[:dot_idx]}"
            
            if is_section:
                chunk = StatuteChunk(
                    act_title=act_title,
                    chapter_title=current_chapter,
                    section_number=section_label,
                    text_content=text
                )
                chunks.append(chunk)
                
        return chunks
