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
