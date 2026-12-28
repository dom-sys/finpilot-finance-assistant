"""Loading, cleaning, filtering and summarizing transactions."""

from pathlib import Path

import numpy as np
import pandas as pd

DATA_FOLDER = Path(__file__).resolve().parent / "data"
DEFAULT_FILE = DATA_FOLDER / "transactions.csv"

REQUIRED_COLUMNS = ["Date", "Description", "Category", "Amount"]

#load and cleans the transaction 

def load_transactions(path=DEFAULT_FILE):
    """Read a CSV file and return clean, validated transactions."""
    return validate_transactions(pd.read_csv(path))


def _row_list(bad_rows):
    """Turn a True/False column into text like 'row 3, 8'.

    Row numbers match what the user sees in a spreadsheet: the header is
    row 1, so the first transaction is row 2.
    """
    rows = [str(position + 2) for position in np.flatnonzero(bad_rows)]
    text = ", ".join(rows[:5])
    if len(rows) > 5:
        text += f" and {len(rows) - 5} more"
    return ("row " if len(rows) == 1 else "rows ") + text


def _clean_amounts(column):
    """Convert amounts to numbers. Accepts '$1,200.50' and '(45.00)'."""
    text = column.astype(str).str.strip()
    text = text.str.replace(r"^\((.*)\)$", r"-\1", regex=True)
    text = text.str.replace(r"[$,\s]", "", regex=True)
    return pd.to_numeric(text, errors="coerce")


def _clean_dates(column):
    """Convert dates. Accepts 2026-10-05 and 10/05/2026."""
    text = column.astype(str).str.strip()
    dates = pd.to_datetime(text, format="%Y-%m-%d", errors="coerce")
    us_dates = pd.to_datetime(text, format="%m/%d/%Y", errors="coerce")
    return dates.fillna(us_dates)


def validate_transactions(df):
    """Return a cleaned copy of df, or raise ValueError saying what to fix."""
    df = df.copy()

    # Accept headers such as "date" or " Amount "
    df.columns = [str(column).strip().title() for column in df.columns]

    missing = [column for column in REQUIRED_COLUMNS if column not in df.columns]
    if missing:
        raise ValueError(f"Missing columns: {', '.join(missing)}")

    if df.columns.duplicated().any():
        raise ValueError("Two columns have the same name.")

    if df.empty:
        raise ValueError("The CSV file has no transactions.")

    df = df[REQUIRED_COLUMNS]

    df["Amount"] = _clean_amounts(df["Amount"])
    bad_amounts = ~np.isfinite(df["Amount"])
    if bad_amounts.any():
        raise ValueError(f"Amount is not a number in {_row_list(bad_amounts)}.")

    for column in ["Description", "Category"]:
        blank = df[column].isna() | (df[column].astype(str).str.strip() == "")
        if blank.any():
            raise ValueError(f"{column} is blank in {_row_list(blank)}.")
        df[column] = df[column].astype(str).str.strip()

    df["Date"] = _clean_dates(df["Date"])
    if df["Date"].isna().any():
        raise ValueError(
            f"Date is not valid in {_row_list(df['Date'].isna())}. "
            "Use YYYY-MM-DD or MM/DD/YYYY."
        )

    return df


# ---------- Filtering ----------

def filter_transactions_by_month(df, selected_month):
    """Keep one month, given as 'YYYY-MM'."""
    dates = pd.to_datetime(df["Date"])
    result = df[dates.dt.strftime("%Y-%m") == selected_month].copy()
    result["Date"] = pd.to_datetime(result["Date"])
    return result


def filter_by_dates(df, start, end):
    """Keep transactions from start to end, including both days."""
    return df[(df["Date"] >= start) & (df["Date"] <= end)]


def filter_by_details(df, category="", kind=""):
    """Keep one category and/or one kind ('income' or 'expense')."""
    if category:
        df = df[df["Category"] == category]
    if kind == "income":
        df = df[df["Amount"] > 0]
    elif kind == "expense":
        df = df[df["Amount"] < 0]
    return df


def comparison_period(month, latest_date):
    """Pick the dates in the previous month to compare a month against.

    A finished month is compared with the whole previous month. The latest
    month may still be in progress, so it is compared only with the same days.
    For example, December 1-27 is compared with November 1-27.
    """
    this_month = pd.Period(month, freq="M")
    previous = this_month - 1
    start = previous.start_time.normalize()
    end = previous.end_time.normalize()

    if latest_date.to_period("M") == this_month and not latest_date.is_month_end:
        end = min(end, start + pd.Timedelta(days=latest_date.day - 1))

    return start, end


#calculates the summary of the transactions
def calculate_summary(df):
    income = df.loc[df["Amount"] > 0, "Amount"].sum()
    expenses = abs(df.loc[df["Amount"] < 0, "Amount"].sum())
    return income, expenses, income - expenses, len(df)


def calculate_savings_rate(income, net_savings):
    """Share of income that was kept, as a percentage. None if no income."""
    if income <= 0:
        return None
    return net_savings / income * 100


def calculate_category_totals(df):
    """Total spending per category, largest first."""
    expenses = df[df["Amount"] < 0]
    totals = expenses.groupby("Category")["Amount"].sum().abs()
    return totals.sort_values(ascending=False)


def calculate_monthly_totals(df):
    """Income and expenses for every month, including months with none."""
    months = df["Date"].dt.to_period("M")
    totals = pd.DataFrame({
        "Income": df["Amount"].clip(lower=0).groupby(months).sum(),
        "Expenses": df["Amount"].clip(upper=0).abs().groupby(months).sum(),
    })
    if totals.empty:
        return totals
    all_months = pd.period_range(totals.index.min(), totals.index.max(), freq="M")
    return totals.reindex(all_months, fill_value=0.0)


def calculate_running_spend(df, start, end):
    """Total spent so far on each day from start to end."""
    expenses = df[df["Amount"] < 0]
    daily = expenses.groupby("Date")["Amount"].sum().abs()
    return daily.reindex(pd.date_range(start, end), fill_value=0.0).cumsum()


def find_largest_expense(df):
    expenses = df[df["Amount"] < 0]
    if expenses.empty:
        return None
    return expenses.loc[expenses["Amount"].idxmin()]


def find_top_category(df):
    totals = calculate_category_totals(df)
    if totals.empty:
        return None, 0.0
    return totals.idxmax(), totals.max()
