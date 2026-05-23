# ============================================================
# scraper/__init__.py
# ============================================================
# Makes the scraper folder a Python package.
# ============================================================

from scraper.indiankanoon import IndianKanoonScraper, run_initial_scrape
from scraper.cleaner import JudgmentCleaner