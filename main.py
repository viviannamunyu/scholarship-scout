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
