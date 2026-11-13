
import pandas as pd
import pytest
from analytics import (
    calculate_summary,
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
