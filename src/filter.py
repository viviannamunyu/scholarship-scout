"""
Filter and validate scholarship opportunities.

Run from the project root:
    python -m src.filter
"""

from __future__ import annotations

from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parent.parent

PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
OUTPUT_DIR = PROJECT_ROOT / "outputs"


# --------------------------------------------------
# 1. EXPECTED COLUMNS
# --------------------------------------------------

EXPECTED_COLUMNS = [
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


# --------------------------------------------------
# 2. VALIDATE DATA
# --------------------------------------------------

def validate_data(df):
    """Check that extracted data has the correct structure."""

    missing = [
        col for col in EXPECTED_COLUMNS
        if col not in df.columns
    ]

    if missing:

        raise ValueError(
            f"Missing columns: {missing}"
        )

    if df.columns.duplicated().any():

        raise ValueError(
            "Duplicate column names detected."
        )

    if df.empty:

        print(
            "Warning: No opportunities were extracted."
        )

    if df["post_id"].duplicated().any():

        print(
            "Warning: Duplicate post IDs detected."
        )

    return True


# --------------------------------------------------
# 3. NORMALISE LINKS
# --------------------------------------------------

def normalise_link(link):
    """Standardise URLs for duplicate detection."""

    if not link or not str(link).strip():

        return ""

    try:

        parts = urlsplit(
            str(link).strip()
        )

        return urlunsplit((
            parts.scheme.lower(),
            parts.netloc.lower(),
            parts.path.rstrip("/"),
            "",
            ""
        ))

    except ValueError:

        return str(link).strip().rstrip("/")


# --------------------------------------------------
# 4. CHECK ACADEMIC FIELD
# --------------------------------------------------

def is_relevant_field(value):
    """Check whether an academic field was identified."""

    if not isinstance(value, str):

        return False

    invalid_values = [
        "",
        "unknown",
        "not stated",
        "not identified"
    ]

    return value.strip().casefold() not in invalid_values


# --------------------------------------------------
# 5. CHECK ELIGIBILITY
# --------------------------------------------------

def check_eligibility(value):
    """Classify eligibility."""

    if not isinstance(value, str):

        return "unclear"

    text = value.casefold()

    # Explicit exclusions take priority.

    excluded_terms = [
        "not eligible",
        "not open to african",
        "african applicants are not eligible",
        "rwanda is not eligible",
        "rwandan citizens are not eligible"
    ]

    if any(term in text for term in excluded_terms):

        return "excluded"

    # Potentially eligible categories.

    accepted_terms = [
        "rwanda eligible",
        "africa eligible",
        "international eligibility"
    ]

    if any(term in text for term in accepted_terms):

        return "potentially eligible"

    return "unclear"


# --------------------------------------------------
# 6. PREPARE DATAFRAME
# --------------------------------------------------

def prepare_dataframe(df):
    """Standardise data before filtering."""

    df = df.copy()

    for column in EXPECTED_COLUMNS:

        df[column] = (
            df[column]
            .fillna("")
            .astype(str)
            .str.strip()
        )

    df["deadline_date"] = pd.to_datetime(
        df["deadline"],
        format="%Y-%m-%d",
        errors="coerce"
    )

    df["eligibility_status"] = (
        df["eligibility"].apply(
            check_eligibility
        )
    )

    df["field_valid"] = (
        df["field"].apply(
            is_relevant_field
        )
    )

    df["link_key"] = (
        df["link"].apply(
            normalise_link
        )
    )

    return df


# --------------------------------------------------
# 7. REMOVE DUPLICATES
# --------------------------------------------------

def remove_duplicates(df):
    """Remove duplicates without deleting blank IDs or links."""

    df = df.copy()

    # Remove duplicate post IDs only when IDs exist.

    has_id = df["post_id"].ne("")

    identified = df.loc[has_id].drop_duplicates(
        subset=["post_id"],
        keep="first"
    )

    unidentified = df.loc[~has_id]

    df = pd.concat(
        [identified, unidentified]
    )

    # Remove duplicate links only when links exist.

    has_link = df["link_key"].ne("")

    linked = df.loc[has_link].drop_duplicates(
        subset=["link_key"],
        keep="first"
    )

    unlinked = df.loc[~has_link]

    result = pd.concat(
        [linked, unlinked]
    )

    return result.sort_index()


# --------------------------------------------------
# 8. GENERATE OPEN RELEVANT OPPORTUNITIES
# --------------------------------------------------

def make_relevant_report(df):
    """Return relevant, potentially eligible and non-expired opportunities."""

    df = prepare_dataframe(df)

    today = pd.Timestamp.now().normalize()

    valid_deadline = (
        df["deadline_date"].notna()
        & (df["deadline_date"] >= today)
    )

    report = df.loc[
        df["field_valid"]
        & (
            df["eligibility_status"]
            == "potentially eligible"
        )
        & valid_deadline
    ].copy()

    report = remove_duplicates(report)

    report = report.sort_values(
        "deadline_date",
        ascending=True
    )

    return report.drop(
        columns=[
            "deadline_date",
            "eligibility_status",
            "field_valid",
            "link_key"
        ]
    )


# --------------------------------------------------
# 9. GENERATE MANUAL REVIEW REPORT
# --------------------------------------------------

def make_review_report(df):
    """
    Keep potentially useful opportunities that need
    manual eligibility or deadline verification.
    """

    df = prepare_dataframe(df)

    today = pd.Timestamp.now().normalize()

    missing_deadline = (
        df["deadline_date"].isna()
    )

    unclear_eligibility = (
        df["eligibility_status"] == "unclear"
    )

    review = df.loc[
        df["field_valid"]
        & (
            missing_deadline
            | unclear_eligibility
        )
    ].copy()

    review["review_reason"] = ""

    review.loc[
        missing_deadline,
        "review_reason"
    ] += "Missing or invalid deadline; "

    review.loc[
        unclear_eligibility,
        "review_reason"
    ] += "Eligibility needs verification; "

    # Exclude explicitly expired opportunities.

    expired = (
        df["deadline_date"].notna()
        & (df["deadline_date"] < today)
    )

    review = review.loc[
        ~expired.loc[review.index]
    ].copy()

    review = remove_duplicates(review)

    return review.drop(
        columns=[
            "deadline_date",
            "eligibility_status",
            "field_valid",
            "link_key"
        ]
    )


# --------------------------------------------------
# 10. SAVE REPORTS
# --------------------------------------------------

def save_reports(df):
    """Save extracted, open and manual-review reports."""

    validate_data(df)

    PROCESSED_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    # File paths.

    all_path = (
        PROCESSED_DIR
        / "all_extracted_opportunities.csv"
    )

    open_path = (
        OUTPUT_DIR
        / "open_relevant_opportunities.csv"
    )

    review_path = (
        OUTPUT_DIR
        / "opportunities_needing_review.csv"
    )

    parquet_path = (
        OUTPUT_DIR
        / "open_relevant_opportunities.parquet"
    )

    # Save all extracted records.

    df.to_csv(
        all_path,
        index=False,
        encoding="utf-8-sig"
    )

    # Generate reports.

    report = make_relevant_report(df)

    review = make_review_report(df)

    # Save open opportunities.

    report.to_csv(
        open_path,
        index=False,
        encoding="utf-8-sig"
    )

    # Save opportunities needing review.

    review.to_csv(
        review_path,
        index=False,
        encoding="utf-8-sig"
    )

    # Save Parquet file.

    try:

        report.to_parquet(
            parquet_path,
            index=False
        )

        print(
            f"\nParquet saved: {parquet_path}"
        )

    except (ImportError, ModuleNotFoundError):

        print(
            "\nParquet skipped. Install pyarrow if needed."
        )

    # Summary.

    print("\n" + "=" * 55)
    print("SCHOLARSHIP SCOUT - FILTERING SUMMARY")
    print("=" * 55)

    print(f"Total extracted: {len(df)}")

    print(
        f"Open relevant opportunities: {len(report)}"
    )

    print(
        f"Opportunities needing review: {len(review)}"
    )

    print(f"\nAll records: {all_path}")

    print(f"Open opportunities: {open_path}")

    print(f"Manual review: {review_path}")

    print("\nFirst five open opportunities:")

    if not report.empty:

        print(
            report[
                [
                    "title",
                    "field",
                    "eligibility",
                    "funding",
                    "deadline"
                ]
            ].head(5).to_string(index=False)
        )

    else:

        print(
            "No matching opportunities found."
        )

    return open_path, parquet_path


# --------------------------------------------------
# 11. RUN THE COMPLETE PIPELINE
# --------------------------------------------------

if __name__ == "__main__":

    from src.clean import clean_latest

    extracted = clean_latest()

    save_reports(extracted)