"""Small, opt-in connectors for public job-board APIs.

This is intentionally not a general web scraper. It does not log in, bypass
CAPTCHAs/robots.txt/rate limits, scrape LinkedIn, or submit applications.
"""

from __future__ import annotations

import json
from typing import Any
from urllib.request import Request, urlopen


USER_AGENT = "application-tracker-mcp/0.1 (public job-board discovery)"


def discover_public_jobs(provider: str, board: str, location_contains: str = "", limit: int = 20) -> list[dict[str, str]]:
    """Fetch listed jobs from a configured public Greenhouse, Lever, or Ashby board."""

    provider = provider.casefold().strip()
    if not board.strip():
        raise ValueError("board is required.")
    if limit < 1 or limit > 100:
        raise ValueError("limit must be between 1 and 100.")
    if provider == "greenhouse":
        payload = _fetch_json(f"https://boards-api.greenhouse.io/v1/boards/{board}/jobs?content=true")
        rows = [
            {
                "title": str(item.get("title", "")),
                "location": str((item.get("location") or {}).get("name", "")),
                "url": str(item.get("absolute_url", "")),
                "source": "greenhouse",
            }
            for item in payload.get("jobs", [])
        ]
    elif provider == "lever":
        payload = _fetch_json(f"https://api.lever.co/v0/postings/{board}?mode=json")
        rows = [
            {
                "title": str(item.get("text", "")),
                "location": str((item.get("categories") or {}).get("location", "")),
                "url": str(item.get("hostedUrl") or item.get("applyUrl") or ""),
                "source": "lever",
            }
            for item in payload
        ]
    elif provider == "ashby":
        payload = _fetch_json(f"https://api.ashbyhq.com/posting-api/job-board/{board}")
        rows = [
            {
                "title": str(item.get("title", "")),
                "location": str(item.get("location", "")),
                "url": str(item.get("jobUrl", "")),
                "source": "ashby",
            }
            for item in payload.get("jobs", [])
            if item.get("isListed", True)
        ]
    else:
        raise ValueError("provider must be one of: greenhouse, lever, ashby")
    needle = location_contains.casefold().strip()
    if needle:
        rows = [row for row in rows if needle in row["location"].casefold()]
    return rows[:limit]


def _fetch_json(url: str) -> Any:
    request = Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    with urlopen(request, timeout=25) as response:
        return json.loads(response.read().decode("utf-8", errors="replace"))
