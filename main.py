"""Print a summary in the terminal.

Usage: python main.py [path/to/transactions.csv]
"""

import sys

from analytics import (
    DEFAULT_FILE,
    calculate_category_totals,
    calculate_summary,
    find_largest_expense,
    find_top_category,
    load_transactions,
)


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_FILE
    try:
        df = load_transactions(path)
    except (OSError, ValueError) as error:
        sys.exit(f"Could not read {path}: {error}")

    income, expenses, net_savings, count = calculate_summary(df)
    print(f"Transactions:  {count}")
    print(f"Income:        ${income:,.2f}")
    print(f"Expenses:      ${expenses:,.2f}")
    print(f"Net savings:   ${net_savings:,.2f}")

    print("\nSpending by category")
    for category, total in calculate_category_totals(df).items():
        print(f"  {category:<16} ${total:>10,.2f}")

    largest = find_largest_expense(df)
    if largest is not None:
        category, total = find_top_category(df)
        print(f"\nLargest expense: {largest['Description']} "
              f"(${abs(largest['Amount']):,.2f})")
        print(f"Top category:    {category} (${total:,.2f})")


if __name__ == "__main__":
    main()
