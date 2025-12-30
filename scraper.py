"""Main scraper class for Viagogo."""

import base64
import logging
import time
from typing import List, Optional

import requests

from config import (
    SCRAPINGANT_API_URL,
    REQUEST_TIMEOUT,
    MAX_RETRIES,
    RETRY_DELAY,
    DEFAULT_PAGES,
    BASE_URL,
    JS_WAIT_EVENTS,
    JS_CLICK_PAGE,
)
from models import Event
from utils import parse_events, extract_category_from_url

logger = logging.getLogger(__name__)


class ViagogoScraper:
    """Scraper for Viagogo event listings."""

    def __init__(self, api_key: str):
        """Initialize scraper with API key.

        Args:
            api_key: ScrapingAnt API key
        """
        self.api_key = api_key
        self.session = requests.Session()

    def fetch_page(self, url: str, page: int = 1) -> Optional[str]:
        """Fetch page HTML via ScrapingAnt.

        Args:
            url: URL to fetch
            page: Page number (1-indexed). For pages > 1, uses JS click.

        Returns:
            HTML content or None on failure
        """
        # Choose JS snippet based on page
        if page > 1:
            js_code = JS_CLICK_PAGE % page
        else:
            js_code = JS_WAIT_EVENTS

        params = {
            "url": url,
            "x-api-key": self.api_key,
            "browser": "true",
            "js_snippet": base64.b64encode(js_code.encode()).decode(),
        }

        for attempt in range(MAX_RETRIES):
            try:
                logger.info(f"Fetching {url} page {page} (attempt {attempt + 1}/{MAX_RETRIES})")

                response = self.session.get(
                    SCRAPINGANT_API_URL,
                    params=params,
                    timeout=REQUEST_TIMEOUT,
                )

                if response.status_code == 200:
                    html = response.text
                    logger.info(f"Successfully fetched page {page} ({len(html)} bytes)")
                    return html
                else:
                    logger.warning(
                        f"Request failed with status {response.status_code}: "
                        f"{response.text[:200]}"
                    )

            except requests.exceptions.Timeout:
                logger.warning(f"Request timed out (attempt {attempt + 1})")
            except requests.exceptions.RequestException as e:
                logger.warning(f"Request failed: {e}")

            if attempt < MAX_RETRIES - 1:
                logger.info(f"Retrying in {RETRY_DELAY} seconds...")
                time.sleep(RETRY_DELAY)

        logger.error(f"Failed to fetch {url} page {page} after {MAX_RETRIES} attempts")
        return None

    def scrape(
        self,
        url: Optional[str] = None,
        pages: int = DEFAULT_PAGES,
        limit: Optional[int] = None,
    ) -> List[Event]:
        """Scrape events from Viagogo.

        Args:
            url: URL to scrape (default: NFL)
            pages: Number of pages to scrape
            limit: Maximum number of events to return

        Returns:
            List of Event objects
        """
        if url is None:
            url = f"{BASE_URL}/Sports-Tickets/NFL"

        # Extract category from URL
        category = extract_category_from_url(url)
        logger.info(f"Scraping category: {category}")

        all_events = []
        seen_ids = set()

        for page in range(1, pages + 1):
            logger.info(f"Scraping page {page}/{pages}: {url}")

            html = self.fetch_page(url, page=page)
            if not html:
                logger.warning(f"Failed to fetch page {page}")
                continue

            # Parse events
            event_dicts = parse_events(html, category=category)

            # Add unique events
            for event_data in event_dicts:
                event_id = event_data.get("event_id", "")
                if event_id and event_id not in seen_ids:
                    seen_ids.add(event_id)
                    all_events.append(Event(**event_data))

            logger.info(f"Page {page}: Found {len(event_dicts)} events, total: {len(all_events)}")

            # Check limit
            if limit and len(all_events) >= limit:
                all_events = all_events[:limit]
                break

            # Brief delay between pages
            if page < pages:
                time.sleep(1)

        logger.info(f"Scraped {len(all_events)} total events")
        return all_events

    def scrape_multiple_categories(
        self,
        urls: List[str],
        pages: int = DEFAULT_PAGES,
    ) -> List[Event]:
        """Scrape events from multiple category URLs.

        Args:
            urls: List of category URLs to scrape
            pages: Number of pages per category

        Returns:
            Combined list of Event objects
        """
        all_events = []

        for url in urls:
            logger.info(f"Scraping: {url}")
            events = self.scrape(url=url, pages=pages)
            all_events.extend(events)

            # Brief delay between categories
            if url != urls[-1]:
                time.sleep(2)

        logger.info(f"Total events scraped: {len(all_events)}")
        return all_events
