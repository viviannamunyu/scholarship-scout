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
