from __future__ import annotations

import json
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse
from urllib.robotparser import RobotFileParser

import requests

SITE = "https://www.opportunitiesforafricans.com"
API = f"{SITE}/wp-json/wp/v2/posts"
USER_AGENT = "ScholarshipScoutStudentProject/1.0 (educational use)"

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = PROJECT_ROOT / "data" / "raw"


def robots_allows(url):
    """Check whether robots.txt permits collection."""
    parsed = urlparse(url)
    robots_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"

    try:
        response = requests.get(
            robots_url,
            headers={"User-Agent": USER_AGENT},
            timeout=20
        )

        if response.status_code == 404:
            return True

        response.raise_for_status()

        parser = RobotFileParser()
        parser.parse(response.text.splitlines())

        return parser.can_fetch(USER_AGENT, url)

    except requests.RequestException as error:
        print(f"Could not check robots.txt: {error}")
        return False


def collect_posts(max_pages=10, per_page=50):
    """Collect posts and save the original JSON data."""

    if not robots_allows(API):
        raise RuntimeError(
            "Collection stopped: robots.txt could not be checked "
            "or does not allow this request."
        )

    RAW_DIR.mkdir(parents=True, exist_ok=True)

    posts = []

    with requests.Session() as session:
        session.headers.update({"User-Agent": USER_AGENT})

        for page in range(1, max_pages + 1):

            response = session.get(
                API,
                params={
                    "page": page,
                    "per_page": per_page,
                    "_fields": "id,date,link,title,content"
                },
                timeout=30
            )

            if response.status_code == 400:
                break

            response.raise_for_status()

            batch = response.json()

            if not isinstance(batch, list) or not batch:
                break

            posts.extend(batch)

            total_pages = int(
                response.headers.get("X-WP-TotalPages", page)
            )

            print(
                f"Collected page {page}/{total_pages}: "
                f"{len(posts)} posts"
            )

            if page >= total_pages:
                break

            time.sleep(2)

    timestamp = datetime.now(timezone.utc).strftime(
        "%Y%m%dT%H%M%SZ"
    )

    output = RAW_DIR / (
        f"opportunities_for_africans_{timestamp}.json"
    )

    output.write_text(
        json.dumps(posts, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    print(f"Saved raw data to: {output}")

    return posts


if __name__ == "__main__":
    result = collect_posts()
    print(f"Finished: {len(result)} posts collected.")