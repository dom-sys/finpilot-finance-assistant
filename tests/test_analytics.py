
import pandas as pd
import pytest
from analytics import (
    calculate_monthly_totals,
    calculate_savings_rate,
    calculate_summary,
    comparison_period,
    find_largest_expense,
    validate_transactions,
    filter_transactions_by_month
)


def test_calculate_summary():

    # Create sample transactions
    df = pd.DataFrame({
        "Description": ["Salary", "Rent", "Groceries"],
        "Category": ["Income", "Housing", "Food"],
        "Amount": [3000, -1200, -150]
    })

    # Call the function we want to test
    income, expenses, savings, total = calculate_summary(df)

    # Check the expected results
    assert income == 3000
    assert expenses == 1350
    assert savings == 1650
    assert total == 3

def test_no_expenses():
    df = pd.DataFrame({
        "Description": ["Salary", "Bonus"],
        "Category": ["Income", "Income"],
        "Amount": [3000, 500]
    })

    income, expenses, savings, total = calculate_summary(df)

    assert income == 3500
    assert expenses == 0
    assert savings == 3500
    assert total == 2

    # There should be no largest expense
    assert find_largest_expense(df) is None

def test_invalid_amount():
    df = pd.DataFrame({
        "Date": ["2026-10-01", "2026-10-02"],
        "Description": ["Salary", "Coffee"],
        "Category": ["Income", "Food"],
        "Amount": [3000, "hello"]
    })

    with pytest.raises(ValueError):
        validate_transactions(df)


def test_filter_transactions_by_month():
    df = pd.DataFrame({
        "Date": [
            "2026-09-01",
            "2026-10-05",
            "2026-10-12",
            "2026-11-01"
        ],
        "Description": [
            "Salary", "Rent", "Coffee", "Salary"
        ],
        "Category": [
            "Income", "Housing", "Food", "Income"
        ],
        "Amount": [2800, -1200, -25, 3200]
    })

    result = filter_transactions_by_month(df, "2026-10")

    assert len(result) == 2
    assert result["Amount"].sum() == -1225
    assert set(result["Description"]) == {"Rent", "Coffee"}


def test_missing_columns():
    df = pd.DataFrame({
        "Date": ["2026-10-01"],
        "Description": ["Coffee"],
        "Amount": [-5]
    })

    with pytest.raises(ValueError, match="Missing columns"):
        validate_transactions(df)


def test_accepts_common_bank_formats():
    df = validate_transactions(pd.DataFrame({
        "date": ["10/05/2026", "2026-10-06"],
        "description": ["Rent", "Refund"],
        "category": ["Housing", "Shopping"],
        "amount": ["($1,200.50)", "$20.00"],
    }))

    assert df["Amount"].tolist() == [-1200.50, 20.00]
    assert df["Date"].iloc[0] == pd.Timestamp("2026-10-05")


def test_error_names_the_spreadsheet_row():
    df = pd.DataFrame({
        "Date": ["2026-10-01", "2026-10-02"],
        "Description": ["Salary", "Coffee"],
        "Category": ["Income", "Food"],
        "Amount": ["3000", "hello"],
    })

    with pytest.raises(ValueError, match="row 3"):
        validate_transactions(df)


def test_savings_rate():
    assert calculate_savings_rate(2000, 500) == 25
    assert calculate_savings_rate(0, -100) is None


def test_unfinished_month_compares_the_same_days():
    start, end = comparison_period("2026-12", pd.Timestamp("2026-12-27"))
    assert (start, end) == (pd.Timestamp("2026-11-01"), pd.Timestamp("2026-11-27"))


def test_finished_month_compares_the_whole_month():
    start, end = comparison_period("2026-11", pd.Timestamp("2026-12-27"))
    assert (start, end) == (pd.Timestamp("2026-10-01"), pd.Timestamp("2026-10-31"))


def test_comparison_when_previous_month_is_shorter():
    _, end = comparison_period("2026-03", pd.Timestamp("2026-03-30"))
    assert end == pd.Timestamp("2026-02-28")


def test_monthly_totals_include_empty_months():
    df = pd.DataFrame({
        "Date": pd.to_datetime(["2026-01-10", "2026-03-10"]),
        "Amount": [100.0, -40.0],
    })

    totals = calculate_monthly_totals(df)

    assert totals["Income"].tolist() == [100, 0, 0]
    assert totals["Expenses"].tolist() == [0, 0, 40]
