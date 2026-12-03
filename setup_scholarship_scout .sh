#!/usr/bin/env bash
# Scholarship Scout project setup for Ubuntu/Linux.
# Run this from the ROOT of your scholarship-scout repository:
#   bash setup_scholarship_scout.sh

set -euo pipefail

echo "Setting up Scholarship Scout in: $(pwd)"

# Create the project folders.
mkdir -p src outputs data/raw data/processed

# Python dependencies.
cat > requirements.txt <<'EOF'
requests
pandas
beautifulsoup4
python-dotenv
python-dateutil
pyarrow
EOF

# Keep secrets and generated data out of Git.
cat > .gitignore <<'EOF'
.venv/
__pycache__/
*.py[cod]
.env
data/raw/
data/processed/
outputs/*.csv
outputs/*.parquet
outputs/*.log
EOF

# Environment-variable template. Copy this to .env and fill it in later.
cat > .env.example <<'EOF'
# Gmail sender account. Use a Google App Password, not your normal password.
EMAIL_ADDRESS=
EMAIL_PASSWORD=

# Comma-separated recipient email addresses.
RECIPIENTS=
EOF

# Collector: uses the publicly exposed WordPress REST API of Opportunities for Africans.
cat > src/collect.py <<'PY'
"""Collect opportunity posts from Opportunities for Africans' WordPress REST API.

Before running, review the website's terms and robots.txt. An accessible API is
not, by itself, permission for unlimited collection. This script checks robots.txt,
uses a descriptive User-Agent, pauses between pages, and stores raw responses.
"""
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
RAW_DIR = Path("data/raw")


def robots_allows(url: str) -> bool:
    """Return True only when robots.txt can be read and permits this URL."""
    parsed = urlparse(url)
    robots_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"
    parser = RobotFileParser()
    parser.set_url(robots_url)
    try:
        response = requests.get(
            robots_url, headers={"User-Agent": USER_AGENT}, timeout=20
        )
        response.raise_for_status()
        parser.parse(response.text.splitlines())
        return parser.can_fetch(USER_AGENT, url)
    except requests.RequestException as exc:
        print(f"Could not verify robots.txt ({exc}). Stopping collection.")
        return False


def collect_posts(max_pages: int = 10, per_page: int = 50) -> list[dict]:
    """Collect a limited number of pages from the site's REST API."""
    if not robots_allows(API):
        raise RuntimeError(
            "Collection stopped: robots.txt could not be verified or disallows access. "
            "Check the site's terms and contact the site owner if needed."
        )

    session = requests.Session()
    session.headers.update({"User-Agent": USER_AGENT})
    collected: list[dict] = []

    for page in range(1, max_pages + 1):
        response = session.get(
            API,
            params={"page": page, "per_page": per_page, "_fields": "id,date,link,title,content"},
            timeout=30,
        )
        if response.status_code == 400:
            # WordPress commonly returns 400 when the requested page is past the end.
            break
        response.raise_for_status()
        batch = response.json()
        if not batch:
            break

        collected.extend(batch)
        total_pages = int(response.headers.get("X-WP-TotalPages", page))
        print(f"Collected page {page} of {total_pages}; posts so far: {len(collected)}")
        if page >= total_pages:
            break
        time.sleep(2)  # Be polite to the website.

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    raw_path = RAW_DIR / f"opportunities_for_africans_{stamp}.json"
    raw_path.write_text(json.dumps(collected, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Saved original response to {raw_path}")
    return collected


if __name__ == "__main__":
    posts = collect_posts()
    print(f"Finished. Total posts collected: {len(posts)}")
PY

# Cleaning and extraction.
cat > src/clean.py <<'PY'
"""Convert collected WordPress posts into a structured opportunity table."""
from __future__ import annotations

import re
from datetime import date
from html import unescape
from pathlib import Path

import pandas as pd
from bs4 import BeautifulSoup
from dateutil import parser as date_parser

PROCESSED_DIR = Path("data/processed")
RAW_DIR = Path("data/raw")

FIELD_KEYWORDS = {
    "Data science": ["data science", "data scientist"],
    "Artificial intelligence": ["artificial intelligence", " AI ", "machine learning", "deep learning"],
    "Statistics": ["statistics", "statistical"],
    "Mathematics": ["mathematics", "mathematical", "applied maths", "applied mathematics"],
    "Computer science": ["computer science", "software engineering", "computing"],
    "Data analytics": ["data analytics", "data analysis", "big data"],
    "Actuarial science": ["actuarial"],
    "Quantitative finance": ["quantitative finance", "financial mathematics", "quantitative analyst"],
}

TYPE_KEYWORDS = {
    "Scholarship": ["scholarship", "studentship"],
    "Fellowship": ["fellowship"],
    "Internship": ["internship"],
    "Conference grant": ["conference grant", "travel grant", "conference funding"],
    "Other opportunity": ["grant", "competition", "award", "training", "program"],
}


def html_to_text(value: str) -> str:
    soup = BeautifulSoup(value or "", "html.parser")
    return unescape(soup.get_text(" ", strip=True))


def first_match(text: str, mapping: dict[str, list[str]]) -> str:
    lower = f" {text.lower()} "
    for label, keywords in mapping.items():
        if any(keyword.lower() in lower for keyword in keywords):
            return label
    return "Unknown"


def extract_deadline(text: str) -> tuple[str, str]:
    """Extract a likely deadline; mark uncertain cases for manual checking."""
    patterns = [
        r"(?:application\s+)?deadline\s*[:\-]?\s*([^.;\n]{4,80})",
        r"apply\s+by\s*[:\-]?\s*([^.;\n]{4,80})",
        r"closing\s+date\s*[:\-]?\s*([^.;\n]{4,80})",
        r"applications?\s+close\s*[:\-]?\s*([^.;\n]{4,80})",
    ]
    for pattern in patterns:
        match = re.search(pattern, text, flags=re.IGNORECASE)
        if match:
            candidate = match.group(1).strip()
            try:
                parsed = date_parser.parse(candidate, fuzzy=True, default=None)
                return parsed.date().isoformat(), "Check extracted date against source"
            except (ValueError, OverflowError, TypeError):
                return "", f"Could not parse: {candidate[:60]}"
    if re.search(r"rolling admissions|rolling basis|applications? accepted year.round", text, re.I):
        return "", "Rolling deadline; verify on source"
    return "", "Not found; check source"


def eligibility_status(text: str) -> str:
    """Conservative eligibility label; generic 'international' wording needs review."""
    lower = text.lower()
    if any(term in lower for term in ["rwanda only", "rwandan citizens only"]):
        return "Rwanda eligible (explicit)"
    if any(term in lower for term in ["african countries", "african nationals", "citizens of africa", "sub-saharan africa"]):
        return "Africa eligible (likely; verify country list)"
    if any(term in lower for term in ["international students", "all nationalities", "open worldwide"]):
        return "International eligibility mentioned (verify)"
    if any(term in lower for term in ["rwanda is not eligible", "african applicants are not eligible"]):
        return "Not eligible (explicit exclusion)"
    return "Unclear; check eligibility"


def infer_level(text: str) -> str:
    lower = text.lower()
    found = []
    for label, terms in {
        "Masters": ["master's", "masters", " postgraduate", "graduate degree"],
        "PhD": ["phd", "doctoral", "doctorate"],
        "Postdoctoral": ["postdoctoral", "post-doc", "postdoc"],
        "Early career": ["early career", "young professionals", "recent graduates"],
        "Undergraduate": ["undergraduate", "bachelor"],
    }.items():
        if any(term in lower for term in terms):
            found.append(label)
    return "; ".join(found) if found else "Not stated"


def infer_funding(text: str) -> str:
    lower = text.lower()
    if any(term in lower for term in ["fully funded", "full scholarship", "all expenses covered", "tuition and stipend"]):
        return "Full funding mentioned (verify details)"
    if any(term in lower for term in ["partial scholarship", "partially funded", "partial funding"]):
        return "Partial funding mentioned (verify details)"
    if any(term in lower for term in ["funding", "stipend", "tuition", "travel costs"]):
        return "Funding mentioned; amount/type unclear"
    return "Not stated"


def extract_provider(text: str) -> str:
    # Heuristic only: provider must be checked against the opportunity page.
    patterns = [
        r"(?:offered|provided|funded|sponsored)\s+by\s+([A-Z][A-Za-z0-9&.,'’()\- ]{2,70})",
        r"(?:organised|organized)\s+by\s+([A-Z][A-Za-z0-9&.,'’()\- ]{2,70})",
    ]
    for pattern in patterns:
        match = re.search(pattern, text)
        if match:
            return match.group(1).strip()
    return "Not identified; check source"


def build_table(posts: list[dict]) -> pd.DataFrame:
    rows = []
    for post in posts:
        title = html_to_text(post.get("title", {}).get("rendered", ""))
        body = html_to_text(post.get("content", {}).get("rendered", ""))
        combined = f"{title}. {body}"
        deadline, deadline_note = extract_deadline(combined)
        rows.append({
            "title": title,
            "provider": extract_provider(body),
            "opportunity_type": first_match(combined, TYPE_KEYWORDS),
            "level": infer_level(combined),
            "eligibility": eligibility_status(combined),
            "field": first_match(combined, FIELD_KEYWORDS),
            "funding": infer_funding(combined),
            "deadline": deadline,
            "deadline_note": deadline_note,
            "posted_date": post.get("date", "")[:10],
            "link": post.get("link", ""),
            "source": "Opportunities for Africans",
            "review_required": True,
        })
    return pd.DataFrame(rows)


def latest_raw_file() -> Path:
    files = sorted(RAW_DIR.glob("opportunities_for_africans_*.json"))
    if not files:
        raise FileNotFoundError("No raw JSON file found. Run python -m src.collect first.")
    return files[-1]


def clean_latest() -> pd.DataFrame:
    import json
    raw_path = latest_raw_file()
    posts = json.loads(raw_path.read_text(encoding="utf-8"))
    df = build_table(posts)
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    out = PROCESSED_DIR / "all_extracted_opportunities.csv"
    df.to_csv(out, index=False)
    print(f"Saved {len(df)} extracted records to {out}")
    return df


if __name__ == "__main__":
    clean_latest()
PY

# Filtering, deduplication and export.
cat > src/filter.py <<'PY'
"""Filter opportunities and save deadline-sorted CSV and Parquet outputs."""
from __future__ import annotations

from pathlib import Path

import pandas as pd

PROCESSED = Path("data/processed")
OUTPUTS = Path("outputs")


def make_relevant_report(df: pd.DataFrame) -> pd.DataFrame:
    today = pd.Timestamp.today().normalize()
    df = df.copy()
    df["deadline_date"] = pd.to_datetime(df["deadline"], errors="coerce")

    relevant = df["field"].ne("Unknown")
    eligibility = df["eligibility"].str.contains(
        r"Rwanda eligible|Africa eligible|International eligibility",
        case=False, na=False
    )
    # Keep only explicit future deadlines in the main "open" report.
    # Missing/rolling/ambiguous dates remain in the review file, not the open report.
    still_open = df["deadline_date"].notna() & (df["deadline_date"] >= today)
    report = df[relevant & eligibility & still_open].copy()

    # Avoid deleting records solely because titles happen to be similar.
    report["link_key"] = report["link"].str.rstrip("/")
    report = report.drop_duplicates(subset=["link_key"], keep="first")
    report = report.sort_values("deadline_date", ascending=True)
    return report.drop(columns=["link_key"])


def save_reports(df: pd.DataFrame) -> tuple[Path, Path]:
    OUTPUTS.mkdir(parents=True, exist_ok=True)
    PROCESSED.mkdir(parents=True, exist_ok=True)
    df.to_csv(PROCESSED / "all_extracted_opportunities.csv", index=False)

    report = make_relevant_report(df)
    csv_path = OUTPUTS / "open_relevant_opportunities.csv"
    parquet_path = OUTPUTS / "open_relevant_opportunities.parquet"
    report.to_csv(csv_path, index=False)
    report.to_parquet(parquet_path, index=False)
    print(f"Open, relevant opportunities: {len(report)}")
    print(f"CSV: {csv_path}")
    print(f"Parquet: {parquet_path}")
    return csv_path, parquet_path


if __name__ == "__main__":
    from src.clean import clean_latest
    save_reports(clean_latest())
PY

# Email report.
cat > src/email_report.py <<'PY'
"""Email the CSV report and list the five nearest dated deadlines."""
from __future__ import annotations

import os
import smtplib
from email.message import EmailMessage
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv

REPORT = Path("outputs/open_relevant_opportunities.csv")


def send_report() -> None:
    load_dotenv()
    sender = os.getenv("EMAIL_ADDRESS", "").strip()
    password = os.getenv("EMAIL_PASSWORD", "").strip()
    recipients = [x.strip() for x in os.getenv("RECIPIENTS", "").split(",") if x.strip()]

    if not sender or not password or not recipients:
        raise RuntimeError("Fill EMAIL_ADDRESS, EMAIL_PASSWORD and RECIPIENTS in your .env file.")
    if not REPORT.exists():
        raise FileNotFoundError(f"{REPORT} does not exist. Run the pipeline first.")

    df = pd.read_csv(REPORT)
    if "deadline" in df.columns:
        df["deadline_date"] = pd.to_datetime(df["deadline"], errors="coerce")
        top = df[df["deadline_date"].notna()].sort_values("deadline_date").head(5)
    else:
        top = pd.DataFrame()

    lines = ["Scholarship Scout report", "", f"Open relevant opportunities: {len(df)}", ""]
    if top.empty:
        lines.append("No dated opportunities were found in the current report.")
    else:
        lines.append("Five closest deadlines:")
        for _, row in top.iterrows():
            lines.append(f"- {row.get('deadline', '')}: {row.get('title', '')} — {row.get('link', '')}")

    message = EmailMessage()
    message["Subject"] = "Scholarship Scout: opportunities and upcoming deadlines"
    message["From"] = sender
    message["To"] = ", ".join(recipients)
    message.set_content("\n".join(lines))
    message.add_attachment(
        REPORT.read_bytes(),
        maintype="text",
        subtype="csv",
        filename=REPORT.name,
    )

    # Gmail SMTP over SSL. Use a Google App Password, never your normal password.
    with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=30) as smtp:
        smtp.login(sender, password)
        smtp.send_message(message)
    print(f"Email sent to {len(recipients)} recipient(s).")


if __name__ == "__main__":
    send_report()
PY

# Main pipeline.
cat > main.py <<'PY'
"""Run the Scholarship Scout collection, cleaning, filtering and export pipeline."""
from src.collect import collect_posts
from src.clean import build_table
from src.filter import save_reports
import pandas as pd


def main():
    posts = collect_posts(max_pages=10, per_page=50)
    extracted = build_table(posts)
    save_reports(extracted)
    print("Pipeline complete. Review the CSV before sharing or emailing it.")
    print("Important: provider, eligibility and deadline fields are heuristic and require manual verification.")


if __name__ == "__main__":
    main()
PY

# Make src importable.
touch src/__init__.py

# Project guide.
cat > README.md <<'EOF'
# Scholarship Scout

A student project that collects opportunity announcements, extracts useful fields,
filters opportunities relevant to data-related disciplines, and exports CSV/Parquet.

## 1. Important checks before collecting
- Review the source website's terms of use and robots.txt.
- This starter currently implements only the Opportunities for Africans WordPress REST API.
- An accessible API does not automatically mean unlimited collection is permitted.
- The collector stops if it cannot verify robots.txt permission.
- The extraction rules are heuristics. Always open each source page and verify provider,
  eligibility (including Rwanda), funding and deadline before relying on a record.

## 2. Setup on Ubuntu
Open this project folder in VS Code. Open Terminal > New Terminal, then run:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

In VS Code, press Ctrl+Shift+P, choose "Python: Select Interpreter", and select
the interpreter inside `.venv`.

## 3. Run the pipeline
From the project root:

```bash
python main.py
```

Raw API responses are stored in `data/raw/`. Extracted data is stored in
`data/processed/`. The filtered CSV and Parquet files are stored in `outputs/`.

## 4. Email setup (optional)
Copy `.env.example` to `.env`. Add your Gmail address, Google App Password,
and comma-separated recipients. Do not share `.env` or commit it to Git.
Test first by entering only your own email as the recipient.

Then run:

```bash
python -m src.email_report
```

Use a Google App Password with 2-Step Verification enabled. Never use your normal
Google password.

## 5. Schedule twice weekly (optional)
On Ubuntu, open the cron editor with `crontab -e`. Add this line after replacing
`/FULL/PATH/TO/scholarship-scout` with the real project path:

```cron
0 8 * * 1,4 cd /FULL/PATH/TO/scholarship-scout && /FULL/PATH/TO/scholarship-scout/.venv/bin/python main.py >> /FULL/PATH/TO/scholarship-scout/outputs/cron.log 2>&1
```

This runs Monday and Thursday at 08:00 in the computer's local time. The computer
must be on and connected to the internet. Cron does not automatically catch up
missed runs.

## 6. Before submission
- Manually verify the extracted rows against the original web pages.
- Document the source, date collected, limitations and manual validation.
- Do not describe this as a three-source system: this starter implements one source.
- Include screenshots or a short slide deck explaining collection, cleaning,
  filtering, storage and limitations.
EOF

echo
echo "Project files created:"
find . -maxdepth 3 -type f \
  ! -path "./.git/*" ! -path "./.venv/*" | sort
echo
echo "NEXT:"
echo "1. Create/activate the virtual environment:"
echo "   python3 -m venv .venv"
echo "   source .venv/bin/activate"
echo "2. Install dependencies:"
echo "   python -m pip install -r requirements.txt"
echo "3. Review source terms/robots.txt, then run:"
echo "   python main.py"
