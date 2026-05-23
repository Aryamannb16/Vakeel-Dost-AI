# ============================================================
# scraper/indiankanoon.py
# ============================================================
# This file scrapes judgments from Indian Kanoon.
# It visits their website, reads judgment text, and saves
# it to our database for later searching.
#
# Be respectful — we wait 1 second between each request
# so we don't overload their server.
# ============================================================

import requests
import time
import re
from bs4 import BeautifulSoup
from datetime import datetime
from sqlalchemy.orm import Session

from config import get_settings
from database.connection import SessionLocal
from database.models import Judgment

settings = get_settings()


class IndianKanoonScraper:
    """
    Scrapes judgments from indiankanoon.org.

    Usage:
        scraper = IndianKanoonScraper()
        scraper.scrape_topic("bail application section 437", max_pages=3)
    """

    def __init__(self):
        self.base_url = settings.INDIANKANOON_BASE_URL
        self.delay = settings.SCRAPER_DELAY_SECONDS
        self.headers = {
            "User-Agent": (
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/120.0.0.0 Safari/537.36"
            )
        }

    # ── Main method: scrape by topic ─────────────────────────
    def scrape_topic(self, topic: str, max_pages: int = 5):
        """
        Search Indian Kanoon for a topic and scrape all results.

        Args:
            topic: What to search for e.g. "bail section 437 CrPC"
            max_pages: How many pages of results to scrape
        """
        print(f"\n🔍 Scraping topic: '{topic}'")
        print(f"   Max pages: {max_pages}")

        total_saved = 0

        for page in range(max_pages):
            print(f"\n📄 Page {page + 1} of {max_pages}")

            doc_ids = self._get_search_results(topic, page)

            if not doc_ids:
                print("   No more results found. Stopping.")
                break

            for doc_id in doc_ids:
                saved = self._scrape_and_save_judgment(doc_id)
                if saved:
                    total_saved += 1
                time.sleep(self.delay)

        print(f"\n✅ Done. Saved {total_saved} judgments for: '{topic}'")
        return total_saved

    # ── Get search results page ───────────────────────────────
    def _get_search_results(self, topic: str, page: int) -> list[str]:
        """
        Gets a list of document IDs from a search results page.
        """
        url = f"{self.base_url}/search/"
        params = {
            "formInput": topic,
            "pagenum": page
        }

        try:
            response = requests.get(
                url,
                params=params,
                headers=self.headers,
                timeout=10
            )
            response.raise_for_status()

        except requests.RequestException as e:
            print(f"   ❌ Failed to fetch search page: {e}")
            return []

        soup = BeautifulSoup(response.text, "html.parser")
        doc_ids = []

        for link in soup.find_all("a", href=True):
            href = link["href"]
            match = re.match(r"^/doc/(\d+)/?$", href)
            if match:
                doc_ids.append(match.group(1))

        print(f"   Found {len(doc_ids)} judgments on this page")
        return doc_ids

    # ── Scrape a single judgment ──────────────────────────────
    def _scrape_and_save_judgment(self, doc_id: str) -> bool:
        """
        Scrapes one judgment and saves to database.
        Returns True if saved, False if skipped or failed.
        """
        db: Session = SessionLocal()

        try:
            # Skip if already in database
            existing = db.query(Judgment).filter(
                Judgment.doc_id == doc_id
            ).first()

            if existing:
                print(f"   ⏭  Skipping {doc_id} — already saved")
                return False

            # Fetch the judgment page
            url = f"{self.base_url}/doc/{doc_id}/"
            response = requests.get(
                url,
                headers=self.headers,
                timeout=10
            )
            response.raise_for_status()

            # Parse the judgment
            judgment_data = self._parse_judgment(response.text, doc_id)

            if not judgment_data:
                return False

            # Save to database
            judgment = Judgment(
                doc_id=doc_id,
                title=judgment_data["title"],
                case_name=judgment_data["case_name"],
                court=judgment_data["court"],
                date=judgment_data["date"],
                year=judgment_data["year"],
                source_url=url,
                is_scraped=True
            )

            db.add(judgment)
            db.commit()

            print(f"   ✅ Saved: {judgment_data['title'][:60]}...")
            return True

        except Exception as e:
            print(f"   ❌ Failed {doc_id}: {e}")
            db.rollback()
            return False

        finally:
            db.close()

    # ── Parse judgment HTML ───────────────────────────────────
    def _parse_judgment(self, html: str, doc_id: str) -> dict | None:
        """
        Extracts judgment details from the HTML page.
        """
        soup = BeautifulSoup(html, "html.parser")

        # Get title
        title_tag = soup.find("h2", class_="doc_title")
        if not title_tag:
            title_tag = soup.find("title")
        title = (
            title_tag.get_text(strip=True)
            if title_tag
            else f"Judgment {doc_id}"
        )

        # Get content
        content_div = soup.find("div", id="judgments")
        if not content_div:
            print(f"   ⚠️  No content found for {doc_id}")
            return None

        court = self._extract_court(soup)
        date, year = self._extract_date(soup)

        return {
            "title": title,
            "case_name": title,
            "court": court,
            "date": date,
            "year": year,
            "text": content_div.get_text(separator="\n", strip=True)
        }

    # ── Extract court name ────────────────────────────────────
    def _extract_court(self, soup: BeautifulSoup) -> str:
        """Identifies which court issued this judgment."""
        doc_bench = soup.find("div", class_="doc_bench")
        if doc_bench:
            text = doc_bench.get_text()
            if "Supreme Court" in text:
                return "Supreme Court"
            hc_match = re.search(r"(\w+)\s+High Court", text)
            if hc_match:
                return f"{hc_match.group(1)} High Court"

        full_text = soup.get_text()
        if "Supreme Court" in full_text:
            return "Supreme Court"
        if "High Court" in full_text:
            return "High Court"

        return "Unknown Court"

    # ── Extract date ──────────────────────────────────────────
    def _extract_date(self, soup: BeautifulSoup):
        """Tries to extract the judgment date."""
        date_div = soup.find("div", class_="doc_date")
        if date_div:
            date_text = date_div.get_text(strip=True)
            for fmt in ["%d %B %Y", "%B %d, %Y", "%d/%m/%Y"]:
                try:
                    parsed = datetime.strptime(date_text, fmt)
                    return parsed.date(), parsed.year
                except ValueError:
                    continue
        return None, None


# ── Run the scraper ───────────────────────────────────────────
def run_initial_scrape():
    """
    Scrapes the most important topics for Indian lawyers.
    Run this once to build your initial judgment database.
    Takes 20-30 minutes. Let it run.
    """
    scraper = IndianKanoonScraper()

    topics = [
        "bail application section 437 CrPC",
        "section 138 negotiable instruments act cheque bounce",
        "wrongful termination employment",
        "landlord tenant eviction",
        "property dispute possession",
        "section 302 IPC murder",
        "domestic violence protection order",
        "consumer complaint deficiency service",
        "writ petition fundamental rights",
        "anticipatory bail section 438"
    ]

    total = 0
    for topic in topics:
        count = scraper.scrape_topic(topic, max_pages=2)
        total += count
        time.sleep(2)

    print(f"\n🎉 Scrape complete. Total judgments saved: {total}")


if __name__ == "__main__":
    run_initial_scrape()