import pandas as pd

from insights import biggest_increase, find_recurring_expenses, unusual_expense


def make(rows):
    df = pd.DataFrame(rows, columns=["Date", "Description", "Category", "Amount"])
    df["Date"] = pd.to_datetime(df["Date"])
    return df


def test_biggest_increase():
    previous = make([["2026-10-02", "Cafe", "Dining", -100]])
    current = make([["2026-11-02", "Cafe", "Dining", -150]])

    result = biggest_increase(current, previous, "October")

    assert result["title"] == "Dining is up 50%"


def test_small_changes_are_ignored():
    previous = make([["2026-10-02", "Cafe", "Dining", -10]])
    current = make([["2026-11-02", "Cafe", "Dining", -20]])

    assert biggest_increase(current, previous, "October") is None


def test_new_category_has_no_percentage():
    previous = make([["2026-10-02", "Cafe", "Dining", -10]])
    current = make([["2026-11-02", "Flight", "Travel", -400]])

    assert biggest_increase(current, previous, "October") is None


def test_unusual_expense():
    rows = [[f"2026-10-0{day}", "Shop", "Shopping", -20] for day in range(1, 7)]
    history = make(rows + [["2026-10-09", "Laptop repair", "Shopping", -300]])

    result = unusual_expense(history, history)

    assert result["title"] == "Laptop repair was unusually large"


def test_recurring_needs_a_steady_monthly_amount():
    history = make([
        ["2026-08-05", "Gym", "Health", -35],
        ["2026-09-05", "Gym", "Health", -35],
        ["2026-10-05", "Gym", "Health", -36],
        # Same shop every month, but the amount varies too much
        ["2026-08-07", "Market", "Food", -20],
        ["2026-09-07", "Market", "Food", -90],
        ["2026-10-07", "Market", "Food", -45],
    ])

    result = find_recurring_expenses(history)

    assert [item["description"] for item in result] == ["Gym"]
    assert result[0]["yearly"] == 36 * 12


def test_cancelled_charge_is_not_recurring():
    history = make([
        ["2026-05-05", "Gym", "Health", -35],
        ["2026-06-05", "Gym", "Health", -35],
        ["2026-07-05", "Gym", "Health", -35],
        ["2026-10-07", "Market", "Food", -20],
    ])

    assert find_recurring_expenses(history) == []
