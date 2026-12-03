"""Convert collected WordPress posts into a structured opportunity table.

Run from the project root:
    python -m src.cleaning.clean
"""
from __future__ import annotations

import json
import re
from datetime import date
from html import unescape
from pathlib import Path

import pandas as pd
from bs4 import BeautifulSoup
from dateutil import parser as date_parser

PROJECT_ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = PROJECT_ROOT / "data" / "raw"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"

# Keep a fixed column order so every record is written under the same heading.
COLUMNS = [
    "title", "provider", "opportunity_type", "level", "eligibility",
    "field", "funding", "deadline", "deadline_note", "posted_date",
    "link", "source", "review_required",
]

FIELD_KEYWORDS = {
    "Data science": ["data science", "data scientist"],
    "Artificial intelligence": [
        "artificial intelligence", "machine learning", "deep learning"
    ],
    "Statistics": ["statistics", "statistical"],
    "Mathematics": ["mathematics", "mathematical", "applied maths", "applied mathematics"],
    "Computer science": ["computer science", "software engineering", "computing"],
    "Data analytics": ["data analytics", "data analysis", "big data"],
    "Actuarial science": ["actuarial"],
    "Quantitative finance": [
        "quantitative finance", "financial mathematics", "quantitative analyst"
    ],
}

TYPE_KEYWORDS = {
    "Scholarship": ["scholarship", "studentship"],
    "Fellowship": ["fellowship"],
    "Internship": ["internship"],
    "Conference grant": ["conference grant", "travel grant", "conference funding"],
    "Other opportunity": ["grant", "competition", "award", "training", "program"],
}

# Date expressions are deliberately extracted before parsing. This avoids
# fuzzy parsing of whole sentences, which caused company names to be read
# as timezone abbreviations (for example, "LVMH" or "KPMG").
DATE_EXPRESSIONS = [
    # 15 January 2027 / January 15, 2027 / 15th January 2027
    r"\b\d{1,2}(?:st|nd|rd|th)?\s+"
    r"(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|"
    r"Jul(?:y)?|Aug(?:ust)?|Sep(?:t(?:ember)?)?|Oct(?:ober)?|"
    r"Nov(?:ember)?|Dec(?:ember)?)\s*,?\s*\d{4}\b",
    r"\b(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|"
    r"Jul(?:y)?|Aug(?:ust)?|Sep(?:t(?:ember)?)?|Oct(?:ober)?|"
    r"Nov(?:ember)?|Dec(?:ember)?)\s+\d{1,2}(?:st|nd|rd|th)?"
    r",?\s+\d{4}\b",
    # ISO dates and unambiguous numeric dates
    r"\b\d{4}-\d{2}-\d{2}\b",
    r"\b\d{1,2}/\d{1,2}/\d{4}\b",
]

DEADLINE_LABELS = re.compile(
    r"(?:application\s+)?deadline|apply\s+by|closing\s+date|"
    r"applications?\s+close|last\s+date\s+to\s+apply",
    re.IGNORECASE,
)


def html_to_text(value: str) -> str:
    """Convert HTML to readable plain text."""
    soup = BeautifulSoup(value or "", "html.parser")
    return unescape(soup.get_text(" ", strip=True))


def first_match(text: str, mapping: dict[str, list[str]]) -> str:
    """Return the first matching category, or Unknown."""
    lower = f" {text.lower()} "
    for label, keywords in mapping.items():
        if any(keyword.lower() in lower for keyword in keywords):
            return label
    return "Unknown"


def find_date_candidates(text: str) -> list[str]:
    candidates: list[str] = []
    for pattern in DATE_EXPRESSIONS:
        candidates.extend(match.group(0) for match in re.finditer(pattern, text, re.I))
    # Keep candidates in the order they appear in the source text.
    unique = list(dict.fromkeys(candidates))
    return unique


def extract_deadline(text: str) -> tuple[str, str]:
    """Extract a date close to a deadline label; never fuzzy-parse whole sentences."""
    for label_match in DEADLINE_LABELS.finditer(text):
        # Look only shortly after the deadline label, not across the whole post.
        window = text[label_match.end(): label_match.end() + 180]
        candidates = find_date_candidates(window)
        for candidate in candidates:
            try:
                parsed = date_parser.parse(
                    candidate.replace("st", "").replace("nd", "")
                    .replace("rd", "").replace("th", ""),
                    fuzzy=False,
                    default=date(2000, 1, 1),
                )
                return parsed.date().isoformat(), "Check extracted date against source"
            except (ValueError, OverflowError, TypeError):
                continue
        return "", "Deadline label found, but no reliable date was parsed"

    if re.search(r"rolling admissions|rolling basis|applications? accepted year.round", text, re.I):
        return "", "Rolling deadline; verify on source"

    return "", "Not found; check source"


def eligibility_status(text: str) -> str:
    """Use cautious labels; explicit exclusions take precedence."""
    lower = text.lower()
    if any(term in lower for term in [
        "rwanda is not eligible", "rwandan citizens are not eligible",
        "african applicants are not eligible", "african countries are not eligible",
    ]):
        return "Not eligible (explicit exclusion)"
    if any(term in lower for term in ["rwanda only", "rwandan citizens only"]):
        return "Rwanda eligible (explicit)"
    if any(term in lower for term in [
        "african countries", "african nationals", "citizens of africa",
        "sub-saharan africa",
    ]):
        return "Africa eligible (likely; verify country list)"
    if any(term in lower for term in [
        "international students", "all nationalities", "open worldwide",
    ]):
        return "International eligibility mentioned (verify)"
    return "Unclear; check eligibility"


def infer_level(text: str) -> str:
    lower = text.lower()
    rules = {
        "Masters": [r"\bmaster'?s\b", r"\bmasters\b", r"\bpostgraduate\b", r"\bgraduate degree\b"],
        "PhD": [r"\bph\.?d\.?\b", r"\bdoctoral\b", r"\bdoctorate\b"],
        "Postdoctoral": [r"\bpostdoctoral\b", r"\bpost-doc\b", r"\bpostdoc\b"],
        "Early career": [r"\bearly career\b", r"\byoung professionals\b", r"\brecent graduates\b"],
        "Undergraduate": [r"\bundergraduate\b", r"\bbachelor'?s?\b"],
    }
    found = [
        label for label, patterns in rules.items()
        if any(re.search(pattern, lower) for pattern in patterns)
    ]
    return "; ".join(found) if found else "Not stated"


def infer_funding(text: str) -> str:
    lower = text.lower()
    if any(term in lower for term in [
        "fully funded", "full scholarship", "all expenses covered", "tuition and stipend",
    ]):
        return "Full funding mentioned (verify details)"
    if any(term in lower for term in [
        "partial scholarship", "partially funded", "partial funding",
    ]):
        return "Partial funding mentioned (verify details)"
    if any(term in lower for term in ["funding", "stipend", "tuition", "travel costs"]):
        return "Funding mentioned; amount/type unclear"
    return "Not stated"


def extract_provider(text: str) -> str:
    """Extract a short provider phrase; return a review label if uncertain."""
    patterns = [
        r"\b(?:offered|provided|funded|sponsored)\s+by\s+([^.;\n]{2,100})",
        r"\b(?:organised|organized)\s+by\s+([^.;\n]{2,100})",
    ]
    for pattern in patterns:
        match = re.search(pattern, text, flags=re.IGNORECASE)
        if match:
            candidate = re.split(
                r"\s+(?:for|to|under|through|in partnership with)\s+",
                match.group(1),
                maxsplit=1,
                flags=re.IGNORECASE,
            )[0].strip(" ,:-")
            # Reject overly long captures: likely a whole sentence, not a name.
            if 2 <= len(candidate) <= 80:
                return candidate
    return "Not identified; check source"


def get_rendered(post: dict, key: str) -> str:
    value = post.get(key, "")
    if isinstance(value, dict):
        return str(value.get("rendered", ""))
    return str(value or "")


def build_table(posts: list[dict]) -> pd.DataFrame:
    rows = []
    for post in posts:
        title = html_to_text(get_rendered(post, "title"))
        body = html_to_text(get_rendered(post, "content"))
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
            "posted_date": str(post.get("date", ""))[:10],
            "link": post.get("link", ""),
            "source": "Opportunities for Africans",
            "review_required": True,
        })

    return pd.DataFrame(rows, columns=COLUMNS)


def latest_raw_file() -> Path:
    files = sorted(RAW_DIR.glob("opportunities_for_africans_*.json"))
    if not files:
        raise FileNotFoundError(
            "No raw JSON file found. Run: python -m src.collection.collect"
        )
    return files[-1]


def clean_latest() -> pd.DataFrame:
    raw_path = latest_raw_file()
    posts = json.loads(raw_path.read_text(encoding="utf-8"))
    df = build_table(posts)

    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    output_path = PROCESSED_DIR / "all_extracted_opportunities.csv"
    # utf-8-sig improves compatibility with Excel; pandas quotes commas safely.
    df.to_csv(output_path, index=False, encoding="utf-8-sig")

    print(f"Read {len(posts)} posts from {raw_path.name}")
    print(f"Saved {len(df)} records to {output_path.relative_to(PROJECT_ROOT)}")
    print("All records are flagged for manual review; extracted details are not verified.")
    return df


if __name__ == "__main__":
    clean_latest()
