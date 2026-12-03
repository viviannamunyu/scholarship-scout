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
