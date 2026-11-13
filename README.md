# FinPilot — Personal Finance Analytics Dashboard

FinPilot is a Python-based web application designed to help users understand their financial activity through interactive visualizations and transaction analysis.

The project aims to evolve from a financial dashboard into a personal finance intelligence platform that identifies spending patterns and generates actionable financial insights.

## Features

- **CSV Transaction Uploads:** Import and analyze financial transactions.
- **Data Validation:** Detect missing columns and invalid transaction data.
- **Financial Overview:** Calculate income, expenses, net savings, and transaction counts.
- **Monthly Filtering:** Analyze transactions for specific months.
- **Spending Visualization:** Explore expenses by category using interactive charts.
- **Transaction History:** Search and review transactions.
- **Automated Testing:** Validate financial calculations and data-processing functions with pytest.

## Tech Stack

- **Backend:** Python, Flask
- **Data Analysis:** Pandas
- **Data Visualization:** Plotly
- **Frontend:** HTML, CSS, JavaScript
- **Testing:** pytest

## Installation

Clone the repository:

```bash
git clone https://github.com/YOUR_USERNAME/finpilot-ai-finance-assistant.git
cd finpilot-ai-finance-assistant
```

Install the dependencies:

```bash
python -m pip install -r requirements.txt
```

Run the application:

```bash
python app.py
```

Open `http://127.0.0.1:5000` in your browser.

## CSV Format

FinPilot accepts transactions in the following format:

```csv
Date,Description,Category,Amount

```

Use fictional or anonymized financial data when testing the application.
