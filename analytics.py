
import pandas as pd


from pathlib import Path

DATA_FOLDER = Path(__file__).resolve().parent / "data"
DEFAULT_FILE = DATA_FOLDER / "transactions.csv"
UPLOADED_FILE = DATA_FOLDER / "active_transactions.csv"


def load_transactions():
    if UPLOADED_FILE.exists():
        return pd.read_csv(UPLOADED_FILE)

    return pd.read_csv(DEFAULT_FILE)



def calculate_summary(df):
    income = df[df["Amount"] > 0]["Amount"].sum()
    expenses = abs(df[df["Amount"] < 0]["Amount"].sum())

    net_savings = income - expenses
    total_transactions = len(df)

    return income, expenses, net_savings, total_transactions


def calculate_category_totals(df):
    expenses = df[df["Amount"] < 0]

    category_totals = (
        expenses.groupby("Category")["Amount"].sum().abs()
    )

    return category_totals


def find_largest_expense(df):
    expenses = df[df["Amount"] < 0]

    if expenses.empty:
        return None

    return expenses.loc[expenses["Amount"].idxmin()]


def find_top_category(df):
    category_totals = calculate_category_totals(df)

    if category_totals.empty:
        return None, 0.0

    return category_totals.idxmax(), category_totals.max()


def validate_transactions(df):
    required_columns = ["Date" , "Description", "Category", "Amount"]

    # Check if the CSV contains the required columns
    missing_columns = [
        column
        for column in required_columns
        if column not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing columns: {', '.join(missing_columns)}"
        )

    # Check that the file contains transactions
    if df.empty:
        raise ValueError("The CSV file is empty.")

    # Work on a copy of the original DataFrame
    df = df.copy()

    # Convert the Amount column to numbers
    df["Amount"] = pd.to_numeric(
        df["Amount"], errors="coerce"
    )

    # Reject transactions without valid amounts
    if df["Amount"].isna().any():
        raise ValueError(
            "The Amount column contains invalid values."
        )

    # Reject non-finite amounts
    import numpy as np

    if not np.isfinite(df["Amount"]).all():
        raise ValueError(
            "Transaction amounts must be finite numbers."
        )

    # Check descriptions and categories
    for column in ["Description", "Category"]:
        if df[column].isna().any():
            raise ValueError(
                f"The {column} column contains missing values."
            )

        df[column] = df[column].astype(str).str.strip()

        if (df[column] == "").any():
            raise ValueError(
                f"The {column} column cannot be blank."
            )
    #Convert dates into datetime objects
    df["Date"] = pd.to_datetime(
    df["Date"],
    format="%Y-%m-%d",
    errors="coerce"
)

# Check if any dates are invalid
    if df["Date"].isna().any():
     raise ValueError(
        "Invalid date found. Use YYYY-MM-DD format."
     )
    return df

#filters data by date
def filter_transactions_by_month(df, selected_month):
    df = df.copy()

    df["Date"] = pd.to_datetime(df["Date"]) #converts date strings into actual datetime values that Pandas can work with.

    filtered_df = df[
        df["Date"].dt.strftime("%Y-%m") == selected_month #extracts the year and month, such as "2026-10"
    ]

    return filtered_df
