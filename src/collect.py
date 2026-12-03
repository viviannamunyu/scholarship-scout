"""Collect opportunity posts from Opportunities for Africans' WordPress REST API.

Run from the project root:
    python -m src.collection.collect
"""
from __future__ import annotations

import json
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse
from urllib.robotparser import RobotFileParser

import requests

PROJECT_ROOT = Path(__file__).resolve().parents[2]
SITE = "https://www.opportunitiesforafricans.com"
API = f"{SITE}/wp-json/wp/v2/posts"
USER_AGENT = "ScholarshipScoutStudentProject/1.0 (educational use)"
RAW_DIR = PROJECT_ROOT / "data" / "raw"


def robots_allows(url: str) -> bool:
    """Return True only if robots.txt can be read and permits this URL."""
    parsed = urlparse(url)
    robots_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"
    parser = RobotFileParser()
    try:
        response = requests.get(
            robots_url, headers={"User-Agent": USER_AGENT}, timeout=20
        )
        response.raise_for_status()
        parser.parse(response.text.splitlines())
        return parser.can_fetch(USER_AGENT, url)
    except requests.RequestException as exc:
        print(f"Could not verify robots.txt ({exc}). Collection stopped.")
        return False


def collect_posts(max_pages: int = 10, per_page: int = 50) -> list[dict]:
    """Collect a limited number of pages and save the untouched API response."""
    if not robots_allows(API):
        raise RuntimeError(
            "Collection stopped: robots.txt could not be verified or disallows "
            "access. Review the website's terms or contact its owner."
        )

    session = requests.Session()
    session.headers.update({"User-Agent": USER_AGENT})
    collected: list[dict] = []

    for page in range(1, max_pages + 1):
        response = session.get(
            API,
            params={
                "page": page,
                "per_page": per_page,
                "_fields": "id,date,link,title,content",
            },
            timeout=30,
        )

        if response.status_code == 400:
            # WordPress commonly returns 400 when a page is beyond the last page.
            break

        response.raise_for_status()
        batch = response.json()
        if not batch:
            break

        collected.extend(batch)
        total_pages = int(response.headers.get("X-WP-TotalPages", page))
        print(
            f"Collected page {page} of {total_pages}; "
            f"posts so far: {len(collected)}"
        )

        if page >= total_pages:
            break
        time.sleep(2)

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    raw_path = RAW_DIR / f"opportunities_for_africans_{timestamp}.json"
    raw_path.write_text(
        json.dumps(collected, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"Saved original response to {raw_path.relative_to(PROJECT_ROOT)}")
    return collected


if __name__ == "__main__":
    posts = collect_posts()
    print(f"Finished. Total posts collected: {len(posts)}")
