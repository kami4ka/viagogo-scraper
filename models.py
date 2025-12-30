"""Data models for Viagogo scraper."""

from dataclasses import dataclass, field, asdict
from datetime import datetime
from typing import Optional, List


@dataclass
class Event:
    """Represents a Viagogo event listing."""

    url: str
    title: str
    date: str  # Format: "Jan 3 2026" or "TBA"
    time: str  # Format: "4:30 PM" or "TBA"
    venue: str
    location: str  # City, State, Country
    event_id: str
    category: Optional[str] = None
    date_scraped: str = ""

    def __post_init__(self):
        """Set scrape timestamp if not provided."""
        if not self.date_scraped:
            self.date_scraped = datetime.now().isoformat()

        # Extract event ID from URL if not set
        if not self.event_id and "/E-" in self.url:
            try:
                self.event_id = self.url.split("/E-")[1].split("?")[0]
            except (IndexError, AttributeError):
                self.event_id = ""

    def to_dict(self) -> dict:
        """Convert to dictionary for CSV export."""
        return asdict(self)

    @staticmethod
    def field_names() -> List[str]:
        """Return field names for CSV header."""
        return [
            "url",
            "title",
            "date",
            "time",
            "venue",
            "location",
            "event_id",
            "category",
            "date_scraped",
        ]
