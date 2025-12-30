"""Parsing utilities for Viagogo scraper."""

import re
import logging
from typing import List, Dict, Optional
from bs4 import BeautifulSoup

from config import BASE_URL, SELECTORS

logger = logging.getLogger(__name__)


def parse_event_link(link_element, category: Optional[str] = None) -> Optional[Dict]:
    """Parse a single event link element into event data.

    Args:
        link_element: BeautifulSoup element containing event link
        category: Category name (e.g., "NFL")

    Returns:
        Dictionary with event data or None if parsing fails
    """
    try:
        href = link_element.get("href", "")
        if not href or "/E-" not in href:
            return None

        # Full URL
        url = href if href.startswith("http") else f"{BASE_URL}{href}"

        # Remove query params for clean URL
        clean_url = url.split("?")[0]

        # Extract event ID
        event_id = ""
        if "/E-" in href:
            try:
                event_id = href.split("/E-")[1].split("?")[0]
            except (IndexError, AttributeError):
                pass

        # Get all text content
        text = link_element.get_text(separator="\n", strip=True)
        lines = [line.strip() for line in text.split("\n") if line.strip()]

        if not lines:
            return None

        # Parse the text structure
        # Expected format:
        # ['JAN', '3', '2026', 'This weekend', 'Title', 'Time | Venue | Location', 'See Tickets']
        # or ['TBA', '', 'Title', 'TBA | Venue | Location', 'See Tickets']

        date = "TBA"
        time = "TBA"
        title = ""
        venue = ""
        location = ""

        # Find month patterns (JAN, FEB, etc.) or TBA
        month_pattern = re.compile(r"^(JAN|FEB|MAR|APR|MAY|JUN|JUL|AUG|SEP|OCT|NOV|DEC)$", re.IGNORECASE)

        i = 0
        # Check for date components
        if lines and month_pattern.match(lines[0]):
            month = lines[0].upper()
            day = lines[1] if len(lines) > 1 else ""
            year = ""

            # Find year (4 digits)
            for j, line in enumerate(lines[2:6], start=2):
                if re.match(r"^\d{4}$", line):
                    year = line
                    i = j + 1
                    break

            date = f"{month} {day} {year}".strip()
        elif lines and lines[0].upper() == "TBA":
            date = "TBA"
            i = 1

        # Skip labels like "This weekend", "MLK Day weekend"
        while i < len(lines) and (
            lines[i].lower() in ["this weekend", "mlk day weekend", ""]
            or re.match(r"^\d{4}$", lines[i])
        ):
            i += 1

        # Next non-empty line should be the title
        if i < len(lines):
            title = lines[i]
            i += 1

        # Look for time | venue | location pattern
        for j in range(i, len(lines)):
            line = lines[j]
            if "|" in line and "See Tickets" not in line:
                parts = [p.strip() for p in line.split("|")]
                if len(parts) >= 3:
                    time = parts[0] if parts[0] else "TBA"
                    venue = parts[1] if parts[1] else ""
                    location = parts[2] if parts[2] else ""
                elif len(parts) == 2:
                    time = parts[0] if parts[0] else "TBA"
                    venue = parts[1] if parts[1] else ""
                break

        # Clean up time - handle "TBA" prefix
        if time.upper().startswith("TBA"):
            time = "TBA"

        return {
            "url": clean_url,
            "title": title,
            "date": date,
            "time": time,
            "venue": venue,
            "location": location,
            "event_id": event_id,
            "category": category,
        }

    except Exception as e:
        logger.warning(f"Failed to parse event link: {e}")
        return None


def parse_events(html: str, category: Optional[str] = None) -> List[Dict]:
    """Parse all events from HTML content.

    Args:
        html: HTML content of the page
        category: Category name for events

    Returns:
        List of event dictionaries
    """
    soup = BeautifulSoup(html, "lxml")
    events = []
    seen_ids = set()

    # Find all event links using the CSS selector
    event_links = soup.select(SELECTORS["event_link"])
    logger.debug(f"Found {len(event_links)} event links")

    for link in event_links:
        event_data = parse_event_link(link, category)
        if event_data and event_data["event_id"] and event_data["event_id"] not in seen_ids:
            seen_ids.add(event_data["event_id"])
            events.append(event_data)

    logger.info(f"Parsed {len(events)} unique events")
    return events


def extract_category_from_url(url: str) -> str:
    """Extract category name from URL.

    Args:
        url: URL like 'https://www.viagogo.com/Sports-Tickets/NFL'

    Returns:
        Category name like 'NFL'
    """
    # Extract last path segment
    path = url.rstrip("/").split("?")[0].split("/")[-1]

    # Convert to readable name
    category = path.replace("-Tickets", "").replace("-", " ")

    return category
