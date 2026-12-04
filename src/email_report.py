
"""
Send Scholarship Scout opportunity reports by email.

Run from the project root:
    python -m src.email_report
"""

from __future__ import annotations

import html
import os
import smtplib

from datetime import datetime
from email.message import EmailMessage
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv


PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Possible locations of the filtered CSV.
REPORT_CANDIDATES = [
    PROJECT_ROOT / "outputs" / "open_relevant_opportunities.csv",
    PROJECT_ROOT / "data" / "processed" / "open_relevant_opportunities.csv",
]

SMTP_SERVER = "smtp.gmail.com"
SMTP_PORT = 587


def get_report_path() -> Path:
    """Find the latest available filtered CSV."""

    configured_path = os.getenv("REPORT_PATH", "").strip()

    if configured_path:
        path = Path(configured_path)

        if not path.is_absolute():
            path = PROJECT_ROOT / path

        if not path.is_file():
            raise FileNotFoundError(
                f"Configured report does not exist: {path}"
            )

        return path

    existing = [
        path for path in REPORT_CANDIDATES
        if path.is_file()
    ]

    if not existing:
        raise FileNotFoundError(
            "Filtered CSV not found. Expected it in outputs/ "
            "or data/processed/. Run python -m src.main first."
        )

    # If both locations exist, use the most recently updated file.
    return max(existing, key=lambda path: path.stat().st_mtime)


def get_email_configuration():
    """Load and validate email settings."""

    load_dotenv(PROJECT_ROOT / ".env", override=False)

    sender = os.getenv("EMAIL_ADDRESS", "").strip()
    password = os.getenv("EMAIL_PASSWORD", "").strip()

    # Support both recipient variable names.
    recipient_string = (
        os.getenv("RECIPIENTS", "").strip()
        or os.getenv("RECIPIENT_EMAILS", "").strip()
    )

    recipients = list(dict.fromkeys(
        item.strip()
        for item in recipient_string.split(",")
        if item.strip()
    ))

    if not sender or not password or not recipients:
        raise RuntimeError(
            "Email configuration is incomplete. Check "
            "EMAIL_ADDRESS, EMAIL_PASSWORD and RECIPIENTS "
            "in your .env file."
        )

    if "@" not in sender or any("@" not in r for r in recipients):
        raise ValueError(
            "Check the sender and recipient email addresses."
        )

    return sender, password, recipients


def prepare_deadlines(df: pd.DataFrame) -> pd.DataFrame:
    """Identify the five closest valid future deadlines."""

    if "deadline" not in df.columns:
        return pd.DataFrame()

    result = df.copy()

    result["_deadline_date"] = pd.to_datetime(
        result["deadline"],
        errors="coerce",
        utc=True
    )

    today = pd.Timestamp.now(tz="UTC").normalize()

    result = result.dropna(subset=["_deadline_date"])

    result = result[
        result["_deadline_date"] >= today
    ]

    return (
        result.sort_values("_deadline_date")
        .head(5)
    )


def safe_value(value) -> str:
    """Convert missing values into clean display text."""

    if pd.isna(value):
        return "Not stated"

    return str(value).strip()


def create_email_content(df: pd.DataFrame):
    """Generate plain-text and HTML email content."""

    top = prepare_deadlines(df)

    plain_lines = [
        "SCHOLARSHIP SCOUT REPORT",
        "",
        f"Open relevant opportunities: {len(df)}",
        "",
        "FIVE CLOSEST DEADLINES",
        ""
    ]

    html_rows = []

    if top.empty:

        plain_lines.append(
            "No upcoming dated opportunities were found."
        )

        html_rows.append(
            "<p>No upcoming dated opportunities were found.</p>"
        )

    else:

        for _, row in top.iterrows():

            title = safe_value(row.get("title", "Untitled"))
            deadline = row["_deadline_date"].strftime("%d %B %Y")

            link = safe_value(
                row.get("link", row.get("url", ""))
            )

            plain_lines.append(
                f"- {deadline}: {title}\n  {link}"
            )

            safe_title = html.escape(title)
            safe_link = html.escape(link, quote=True)

            link_html = (
                f'<a href="{safe_link}">View opportunity</a>'
                if link.startswith(("https://", "http://"))
                else "No link available"
            )

            html_rows.append(
                f"""
                <tr>
                    <td>{html.escape(deadline)}</td>
                    <td>{safe_title}</td>
                    <td>{link_html}</td>
                </tr>
                """
            )

    plain_lines.extend([
        "",
        "The complete list of opportunities is attached.",
        "",
        "Good luck with your applications!",
        "",
        "Scholarship Scout"
    ])

    html_content = f"""
    <html>
    <body style="font-family: Arial, sans-serif;
                 color: #333333; line-height: 1.6;">

        <h2>Scholarship Scout Report</h2>

        <p>Hello Applicant,</p>

        <p>
            Here are the latest relevant scholarship,
            fellowship, internship and research opportunities.
        </p>

        <p>
            <strong>Total open opportunities:</strong>
            {len(df)}
        </p>

        <h3>Five Closest Deadlines</h3>

        <table border="1" cellpadding="8" cellspacing="0"
               style="border-collapse: collapse; width: 100%;">

            <tr>
                <th>Deadline</th>
                <th>Opportunity</th>
                <th>Application</th>
            </tr>

            {''.join(html_rows)}

        </table>

        <p>
            Please find the complete CSV report attached.
        </p>

        <p>Good luck with your applications!</p>

        <p>
            <strong>Scholarship Scout</strong><br>
            Automated Opportunity Monitoring
        </p>

    </body>
    </html>
    """

    return "\n".join(plain_lines), html_content


def send_report():
    """Send the filtered opportunities report by email."""

    sender, password, recipients = get_email_configuration()

    report = get_report_path()

    df = pd.read_csv(report)

    required_columns = {"title", "deadline"}

    missing = required_columns - set(df.columns)

    if missing:
        raise ValueError(
            f"The CSV is missing required columns: {missing}"
        )

    plain_content, html_content = create_email_content(df)

    message = EmailMessage()

    message["Subject"] = (
        "Scholarship Scout | Opportunities and Upcoming Deadlines"
    )

    message["From"] = sender
    message["To"] = "Undisclosed recipients"
    message["Bcc"] = ", ".join(recipients)

    message.set_content(plain_content)

    message.add_alternative(
        html_content,
        subtype="html"
    )

    # Attach the filtered CSV.
    message.add_attachment(
        report.read_bytes(),
        maintype="text",
        subtype="csv",
        filename=report.name
    )

    try:

        with smtplib.SMTP(
            SMTP_SERVER,
            SMTP_PORT,
            timeout=30
        ) as smtp:

            smtp.ehlo()
            smtp.starttls()
            smtp.ehlo()

            smtp.login(sender, password)

            smtp.send_message(
                message,
                from_addr=sender,
                to_addrs=recipients
            )

        print("SUCCESS: Email sent successfully.")
        print(f"Recipients: {len(recipients)}")
        print(f"Attachment: {report.name}")
        print(f"Opportunities: {len(df)}")

    except smtplib.SMTPAuthenticationError as error:

        raise RuntimeError(
            "Gmail authentication failed. Check your "
            "email address and Google App Password."
        ) from error

    except (smtplib.SMTPException, OSError) as error:

        raise RuntimeError(
            f"Email delivery failed: {error}"
        ) from error


if __name__ == "__main__":
    send_report()
