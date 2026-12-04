"""
Clean collected WordPress posts into structured scholarship opportunities.

Run from the project root:
    python -m src.clean
"""

from __future__ import annotations

import json
import re
from datetime import date, datetime
from html import unescape
from pathlib import Path

import pandas as pd
from bs4 import BeautifulSoup
from dateutil import parser as date_parser


PROJECT_ROOT = Path(__file__).resolve().parent.parent

RAW_DIR = PROJECT_ROOT / "data" / "raw"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"


# --------------------------------------------------
# 1. ACADEMIC FIELD KEYWORDS
# --------------------------------------------------

FIELD_KEYWORDS = {

    "Data science": [
        "data science",
        "data scientist",
        "data sciences"
    ],

    "Artificial intelligence": [
        "artificial intelligence",
        "machine learning",
        "deep learning",
        "generative ai",
        "natural language processing",
        "computer vision",
        "AI"
    ],

    "Statistics": [
        "statistics",
        "statistical science",
        "statistical modelling",
        "statistical modeling",
        "biostatistics",
        "probability and statistics"
    ],

    "Mathematics": [
        "mathematics",
        "mathematical science",
        "applied maths",
        "applied mathematics",
        "pure mathematics",
        "computational mathematics"
    ],

    "Computer science": [
        "computer science",
        "software engineering",
        "computing",
        "computer engineering",
        "information technology",
        "information systems",
        "cybersecurity",
        "cyber security",
        "computer programming"
    ],

    "Data analytics": [
        "data analytics",
        "data analysis",
        "big data",
        "business analytics",
        "business intelligence"
    ],

    "Actuarial science": [
        "actuarial",
        "actuarial science",
        "actuarial studies"
    ],

    "Quantitative finance": [
        "quantitative finance",
        "financial mathematics",
        "quantitative analyst",
        "financial engineering",
        "financial modelling",
        "financial modeling",
        "computational finance"
    ],

    "Finance and economics": [
        "finance",
        "financial economics",
        "economics",
        "econometrics",
        "banking",
        "investment management",
        "insurance"
    ],

    "Business and management": [
        "business administration",
        "business management",
        "entrepreneurship",
        "management studies",
        "accounting",
        "marketing"
    ],

    "Engineering": [
        "engineering",
        "electrical engineering",
        "mechanical engineering",
        "civil engineering",
        "chemical engineering",
        "industrial engineering"
    ],

    "Environmental science": [
        "environmental science",
        "climate science",
        "climate change",
        "environmental studies",
        "sustainability",
        "conservation"
    ],

    "Agriculture": [
        "agriculture",
        "agricultural science",
        "agricultural economics",
        "food science",
        "food security"
    ],

    "Health sciences": [
        "public health",
        "health sciences",
        "medical science",
        "epidemiology",
        "global health",
        "biomedical science"
    ],

    "Physics": [
        "physics",
        "applied physics",
        "theoretical physics",
        "quantum physics"
    ],

    "Chemistry": [
        "chemistry",
        "applied chemistry",
        "chemical sciences"
    ],

    "Development studies": [
        "development studies",
        "international development",
        "development economics",
        "social development"
    ]
}


# --------------------------------------------------
# 2. OPPORTUNITY TYPE KEYWORDS
# --------------------------------------------------

TYPE_KEYWORDS = {

    "Scholarship": [
        "scholarship",
        "studentship",
        "tuition award"
    ],

    "Fellowship": [
        "fellowship"
    ],

    "Internship": [
        "internship",
        "intern"
    ],

    "Conference grant": [
        "conference grant",
        "travel grant",
        "conference funding",
        "conference scholarship"
    ],

    "Other opportunity": [
        "grant",
        "competition",
        "award",
        "training",
        "program",
        "programme",
        "mentorship",
        "bootcamp"
    ]
}


# --------------------------------------------------
# 3. TEXT CLEANING
# --------------------------------------------------

def html_to_text(value):
    """Convert HTML into readable text."""

    soup = BeautifulSoup(value or "", "html.parser")

    return unescape(
        soup.get_text(" ", strip=True)
    )


# --------------------------------------------------
# 4. KEYWORD MATCHING
# --------------------------------------------------

def first_match(text, mapping):
    """Find the first matching keyword."""

    lower = text.casefold()

    for label, keywords in mapping.items():

        for keyword in keywords:

            if keyword.casefold() == "ai":
                matched = bool(
                    re.search(r"\bAI\b", text, re.I)
                )
            else:
                matched = keyword.casefold() in lower

            if matched:
                return label

    return "Unknown"


def find_field_matches(text):
    """Find all academic fields mentioned in the text."""

    lower = text.casefold()

    found = []

    for field, keywords in FIELD_KEYWORDS.items():

        for keyword in keywords:

            if keyword.casefold() == "ai":

                matched = bool(
                    re.search(r"\bAI\b", text, re.I)
                )

            else:

                matched = keyword.casefold() in lower

            if matched:
                found.append(field)
                break

    return " | ".join(found) if found else "Unknown"


# --------------------------------------------------
# 5. DEADLINE EXTRACTION
# --------------------------------------------------

def parse_date(value):
    """Convert a recognizable date into YYYY-MM-DD."""

    if not value:
        return ""

    value = re.sub(
        r"\s+",
        " ",
        str(value)
    ).strip(" \t\r\n:,-.")

    has_month = bool(
        re.search(
            r"\b(jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|"
            r"apr(?:il)?|may|jun(?:e)?|jul(?:y)?|"
            r"aug(?:ust)?|sep(?:tember)?|oct(?:ober)?|"
            r"nov(?:ember)?|dec(?:ember)?)\b",
            value,
            re.I
        )
    )

    has_numeric_date = bool(
        re.search(
            r"\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b",
            value
        )
        or re.search(
            r"\b\d{4}-\d{1,2}-\d{1,2}\b",
            value
        )
        or re.search(
            r"\b\d{1,2}(?:st|nd|rd|th)?\s+"
            r"(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|"
            r"apr(?:il)?|may|jun(?:e)?|jul(?:y)?|"
            r"aug(?:ust)?|sep(?:tember)?|oct(?:ober)?|"
            r"nov(?:ember)?|dec(?:ember)?)\s+\d{4}\b",
            value,
            re.I
        )
    )

    if not (has_month or has_numeric_date):
        return ""

    try:

        default_date = datetime(
            date.today().year,
            1,
            1
        )

        parsed = date_parser.parse(
            value,
            fuzzy=True,
            default=default_date,
            dayfirst=False
        )

        return parsed.date().isoformat()

    except (ValueError, OverflowError, TypeError):

        return ""


def extract_deadline(text):
    """Extract an application deadline."""

    patterns = [

        r"(?:application\s+)?deadline\s*"
        r"(?:is|:|-)?\s*([^.;\n]{1,100})",

        r"apply\s+by\s*[:\-]?\s*([^.;\n]{1,100})",

        r"closing\s+date\s*"
        r"(?:is|:|-)?\s*([^.;\n]{1,100})",

        r"applications?\s+close\s*"
        r"(?:on|:|-)?\s*([^.;\n]{1,100})",

        r"last\s+date\s+to\s+apply\s*"
        r"(?:is|:|-)?\s*([^.;\n]{1,100})"
    ]

    for pattern in patterns:

        match = re.search(
            pattern,
            text,
            flags=re.IGNORECASE
        )

        if match:

            candidate = match.group(1).strip()

            parsed = parse_date(candidate)

            if parsed:

                return (
                    parsed,
                    "Verify on source page"
                )

            return (
                "",
                "Deadline phrase found but date needs manual review"
            )

    if re.search(
        r"rolling admissions|rolling basis|"
        r"applications? accepted year.round",
        text,
        re.I
    ):

        return (
            "",
            "Rolling deadline; verify on source"
        )

    return (
        "",
        "Not found; check source"
    )


# --------------------------------------------------
# 6. ELIGIBILITY CLASSIFICATION
# --------------------------------------------------

def eligibility_status(text):
    """Identify possible applicant eligibility."""

    lower = text.casefold()

    # Explicit exclusions must take priority.

    excluded_terms = [
        "rwanda is not eligible",
        "rwandan citizens are not eligible",
        "african applicants are not eligible",
        "african students are not eligible",
        "not open to african applicants",
        "not open to international students",
        "citizens of africa are not eligible"
    ]

    if any(term in lower for term in excluded_terms):

        return "Not eligible (explicit exclusion)"

    # Rwanda eligibility.

    rwanda_terms = [
        "rwanda only",
        "rwandan citizens only",
        "citizens of rwanda",
        "rwandan nationals",
        "rwanda eligible"
    ]

    if any(term in lower for term in rwanda_terms):

        return "Rwanda eligible (verify conditions)"

    # African eligibility.

    africa_terms = [
        "african countries",
        "african nationals",
        "african students",
        "african applicants",
        "citizens of africa",
        "applicants from africa",
        "nationals of african countries",
        "students from africa",
        "sub-saharan africa",
        "sub saharan african",
        "east african",
        "west african",
        "southern african",
        "central african",
        "eligible african countries",
        "countries in africa"
    ]

    if any(term in lower for term in africa_terms):

        return "Africa eligible (verify country list)"

    # International eligibility.

    international_terms = [
        "international students",
        "international applicants",
        "all nationalities",
        "open worldwide",
        "worldwide applicants",
        "students from any country",
        "citizens of any country",
        "foreign students",
        "non-national applicants"
    ]

    if any(term in lower for term in international_terms):

        return "International eligibility mentioned (verify)"

    return "check eligibility"


# --------------------------------------------------
# 7. ACADEMIC LEVEL
# --------------------------------------------------

def infer_level(text):
    """Identify the academic level of the opportunity."""

    lower = text.casefold()

    terms = {

        "Masters": [
            "master's",
            "masters",
            "master degree",
            "master's degree",
            "postgraduate",
            "graduate degree",
            "msc",
            "mba"
        ],

        "PhD": [
            "phd",
            "doctoral",
            "doctorate",
            "doctor of philosophy"
        ],

        "Postdoctoral": [
            "postdoctoral",
            "post-doc",
            "postdoc"
        ],

        "Early career": [
            "early career",
            "young professionals",
            "recent graduates"
        ],

        "Undergraduate": [
            "undergraduate",
            "bachelor",
            "bsc",
            "bachelor's degree"
        ]
    }

    found = []

    for label, keywords in terms.items():

        if any(
            keyword in lower
            for keyword in keywords
        ):

            found.append(label)

    return " | ".join(found) if found else "Not stated"


# --------------------------------------------------
# 8. FUNDING INFORMATION
# --------------------------------------------------

def infer_funding(text):
    """Identify funding information and benefits."""

    text = re.sub(
        r"\s+",
        " ",
        text
    )

    lower = text.casefold()

    details = []

    if any(term in lower for term in [
        "fully funded",
        "full scholarship",
        "all expenses covered",
        "full tuition coverage",
        "fully-funded"
    ]):

        details.append("Full funding mentioned")

    elif any(term in lower for term in [
        "partial scholarship",
        "partially funded",
        "partial funding"
    ]):

        details.append("Partial funding mentioned")

    amounts = re.findall(
        r"(?:USD|US\$|\$|EUR|€|GBP|£)\s?"
        r"\d[\d,]*(?:\.\d+)?",
        text,
        flags=re.I
    )

    if amounts:

        details.append(
            "Amounts: " + ", ".join(
                dict.fromkeys(amounts)
            )
        )

    benefits = {

        "stipend": "Stipend",
        "tuition": "Tuition support",
        "accommodation": "Accommodation",
        "travel costs": "Travel support",
        "travel expenses": "Travel support",
        "living expenses": "Living expenses",
        "health insurance": "Health insurance",
        "equity-free": "Equity-free support"
    }

    for keyword, label in benefits.items():

        if keyword in lower and label not in details:

            details.append(label)

    if not details:

        return "Not stated"

    return ", ".join(details) + " (verify details)"


# --------------------------------------------------
# 9. PROVIDER EXTRACTION
# --------------------------------------------------

def extract_provider(title, text):
    """Identify the organisation offering the opportunity."""

    combined = f"{title}. {text}"

    known_providers = {

        "Qualcomm": r"\bQualcomm\b",

        "American University of Beirut": (
            r"\bAmerican University of Beirut\b|\bAUB\b"
        ),

        "Mastercard Foundation": (
            r"\bMastercard Foundation\b"
        ),

        "U.S. Department of State": (
            r"\bU\.?S\.? Department of State\b"
        )
    }

    for provider, pattern in known_providers.items():

        if re.search(pattern, combined, re.I):

            return provider

    patterns = [

        r"(?:offered|provided|funded|sponsored)\s+by\s+"
        r"([A-Z][A-Za-z0-9&.,'’()\- ]{2,70})",

        r"(?:organised|organized|hosted)\s+by\s+"
        r"([A-Z][A-Za-z0-9&.,'’()\- ]{2,70})"
    ]

    for pattern in patterns:

        match = re.search(
            pattern,
            text
        )

        if match:

            return match.group(1).strip(" ,.;:-")

    return "check source"


# --------------------------------------------------
# 10. PUBLICATION DATE
# --------------------------------------------------

def normalise_post_date(value):
    """Convert WordPress publication dates into YYYY-MM-DD."""

    if not value:

        return ""

    parsed = pd.to_datetime(
        value,
        errors="coerce",
        utc=True
    )

    if pd.isna(parsed):

        return ""

    return parsed.strftime("%Y-%m-%d")


# --------------------------------------------------
# 11. BUILD CLEAN DATAFRAME
# --------------------------------------------------

def build_table(posts):
    """Convert WordPress posts into structured records."""

    rows = []

    for post in posts:

        title_data = post.get("title") or {}
        content_data = post.get("content") or {}

        title = html_to_text(
            title_data.get("rendered", "")
        )

        body = html_to_text(
            content_data.get("rendered", "")
        )

        combined = f"{title}. {body}"

        deadline, deadline_note = extract_deadline(
            combined
        )

        record = {

            "post_id": post.get("id", ""),

            "title": title,

            "provider": extract_provider(
                title,
                body
            ),

            "opportunity_type": first_match(
                combined,
                TYPE_KEYWORDS
            ),

            "level": infer_level(combined),

            "eligibility": eligibility_status(
                combined
            ),

            "field": find_field_matches(
                combined
            ),

            "funding": infer_funding(
                combined
            ),

            "deadline": deadline,

            "deadline_note": deadline_note,

            "posted_date": normalise_post_date(
                post.get("date", "")
            ),

            "link": post.get("link", ""),

            "source": "Opportunities for Africans",

            "review_required": True
        }

        rows.append(record)

    columns = [
        "post_id",
        "title",
        "provider",
        "opportunity_type",
        "level",
        "eligibility",
        "field",
        "funding",
        "deadline",
        "deadline_note",
        "posted_date",
        "link",
        "source",
        "review_required"
    ]

    return pd.DataFrame(
        rows,
        columns=columns
    )


# --------------------------------------------------
# 12. FIND LATEST RAW FILE
# --------------------------------------------------

def latest_raw_file():

    files = sorted(
        RAW_DIR.glob(
            "opportunities_for_africans_*.json"
        )
    )

    if not files:

        raise FileNotFoundError(
            "No raw JSON file found. Run: python -m src.collect"
        )

    return files[-1]


# --------------------------------------------------
# 13. CLEAN LATEST DATA
# --------------------------------------------------

def clean_latest():

    raw_path = latest_raw_file()

    print(f"\nReading raw data: {raw_path}")

    with raw_path.open(
        "r",
        encoding="utf-8"
    ) as file:

        posts = json.load(file)

    if not isinstance(posts, list):

        raise ValueError(
            "Expected a list of posts in raw JSON file."
        )

    df = build_table(posts)

    PROCESSED_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    output = (
        PROCESSED_DIR /
        "all_extracted_opportunities.csv"
    )

    df.to_csv(
        output,
        index=False,
        encoding="utf-8-sig"
    )

    check = pd.read_csv(
        output,
        dtype=str,
        keep_default_na=False
    )

    print("\n" + "=" * 50)
    print("CLEANING SUMMARY")
    print("=" * 50)

    print(f"Total records: {len(check)}")

    print(f"Records with identified fields: "
          f"{check['field'].ne('Unknown').sum()}")

    print(f"Records with identified eligibility: "
          f"{check['eligibility'].ne('check eligibility').sum()}")

    print(f"Records with deadlines: "
          f"{check['deadline'].ne('').sum()}")

    print(f"\nSaved to: {output}")

    print("\nSample records:")

    print(
        check[
            [
                "title",
                "field",
                "level",
                "eligibility",
                "deadline"
            ]
        ].head(5).to_string(index=False)
    )

    return df


if __name__ == "__main__":

    clean_latest()