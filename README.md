# FinPilot

FinPilot turns a CSV of transactions into a clear picture of your spending. It shows how this month compares with the last one, points out unusual expenses and lists the charges that repeat every month.

![FinPilot dashboard with sample data](docs/dashboard.png)

## Features

- **Spending pace:** compares your running total with the same days of the previous month.
- **Insights:** finds large category changes, unusual expenses and your savings rate, and explains each one in plain language.
- **Repeating charges:** detects subscriptions and bills, with their monthly and yearly cost.
- **Interactive charts:** hover for exact amounts, or select a category bar to filter the page.
- **Filters:** by month, custom dates, category and type. Filters are stored in the URL, so a view can be bookmarked.
- **CSV upload:** checks the file and names the exact rows that need fixing.
- **Separate uploads:** each visitor sees only their own file and can delete it at any time.

## Run it

```bash
git clone https://github.com/dom-sys/finpilot-finance-assistant.git
cd finpilot-finance-assistant
python -m venv .venv
```

Activate the environment with `.venv\Scripts\activate` on Windows, or `source .venv/bin/activate` on macOS and Linux. Then:

```bash
python -m pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:5000. The app starts with fictional sample data, so you can try it without uploading anything.

For a summary in the terminal, run `python main.py`.

## CSV format

```csv
Date,Description,Category,Amount
2026-12-01,Salary,Income,1600
2026-12-04,Corner Market,Groceries,-52.10
```

Use negative amounts for spending. Dates can be `YYYY-MM-DD` or `MM/DD/YYYY`. Amounts such as `$1,200.50` and `(45.00)` also work.

## How the insights work

The rules are in `insights.py`, with their limits at the top of the file.

| Insight | Rule |
| --- | --- |
| Category change | At least $25 and 15% different from the previous month |
| Unusual expense | At least 3 times the median for its category, and $50 above it |
| Repeating charge | Once a month for 3 or more months in a row, within 10% of the usual amount |

A month still in progress is compared with the same days of the previous month, so the comparison is fair.

## Project structure

| File | Purpose |
| --- | --- |
| `app.py` | Flask routes, filters and uploads |
| `analytics.py` | Data cleaning and calculations with pandas |
| `insights.py` | Insight rules |
| `charts.py` | Plotly charts |
| `tests/` | pytest tests for the calculations, insights and pages |

## Tests

```bash
pytest
```

## Settings

| Variable | Purpose |
| --- | --- |
| `FLASK_SECRET_KEY` | Signs session cookies. Set a long random value on a public site. |
| `FLASK_DEBUG` | Set to `1` while developing. Leave it unset on a public site. |

Uploaded files are stored unencrypted in `data/uploads/`, which Git ignores. Files older than 30 days are removed the next time someone uploads. Use fictional or anonymized data on any public copy.

The interface uses the [B612](https://github.com/polarsys/b612) typeface under the SIL Open Font License.
