
"""Run the complete Scholarship Scout pipeline."""

from src.collect import collect_posts
from src.clean import build_table
from src.filter import save_reports
from src.email_report import send_report


def main():
    print("\nStarting Scholarship Scout pipeline...")

    # Step 1: Collect website posts.
    print("\n[1/4] Collecting opportunities...")
    posts = collect_posts(max_pages=10, per_page=50)

    # Step 2: Extract and clean information.
    print("\n[2/4] Cleaning collected opportunities...")
    extracted = build_table(posts)

    # Step 3: Filter and export reports.
    print("\n[3/4] Filtering opportunities and saving reports...")
    save_reports(extracted)

    # Step 4: Generate and send the email report.
    print("\n[4/4] Sending email report...")
    send_report()

    print("\nScholarship Scout pipeline completed.")
    print(
        "Please review the CSV and verify deadlines, "
        "eligibility and funding against the original pages."
    )


if __name__ == "__main__":
    main()
