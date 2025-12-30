"""Configuration constants for Viagogo scraper."""

import os

# ScrapingAnt API configuration
SCRAPINGANT_API_URL = "https://api.scrapingant.com/v2/general"
SCRAPINGANT_API_KEY = os.environ.get("SCRAPINGANT_API_KEY", "")

# Target URLs
BASE_URL = "https://www.viagogo.com"
DEFAULT_CATEGORY_URL = f"{BASE_URL}/Sports-Tickets/NFL"

# JavaScript snippet to click pagination button and wait for events
# This runs in the browser context via ScrapingAnt
# %d is replaced with the target page number
JS_CLICK_PAGE = """
async function clickPage(targetPage) {
    const delay = ms => new Promise(r => setTimeout(r, ms));

    // Wait for initial page load
    await delay(3000);

    // Scroll down to pagination area
    window.scrollTo(0, document.body.scrollHeight);
    await delay(1000);

    // Find and click the page button
    const buttons = document.querySelectorAll('button');
    for (const btn of buttons) {
        if (btn.textContent.trim() === String(targetPage)) {
            btn.scrollIntoView({ behavior: 'instant', block: 'center' });
            await delay(500);
            btn.click();
            await delay(3000);  // Wait for new content
            break;
        }
    }

    return document.documentElement.outerHTML;
}
await clickPage(%d);
"""

# JavaScript snippet to wait for events on page 1
JS_WAIT_EVENTS = """
async function waitForEvents() {
    const delay = ms => new Promise(r => setTimeout(r, ms));

    // Wait for initial load
    await delay(3000);

    // Wait for event links to appear
    let attempts = 0;
    while (attempts < 10) {
        const links = document.querySelectorAll('a[href*="/E-"]');
        if (links.length > 0) {
            await delay(500);
            break;
        }
        await delay(500);
        attempts++;
    }

    return document.documentElement.outerHTML;
}
await waitForEvents();
"""

# CSS selectors for event extraction
SELECTORS = {
    "event_link": 'a[href*="/E-"]',
    "event_count": "60 events",  # Text indicator for total events
}

# Request settings
REQUEST_TIMEOUT = 120  # seconds (longer for JS execution)
MAX_RETRIES = 3
RETRY_DELAY = 5  # seconds
DEFAULT_PAGES = 2  # Number of pages to scrape by default
EVENTS_PER_PAGE = 20  # Viagogo shows 20 events per page
