"""Rules that turn transactions into plain-language insights.

Each rule is a small function that returns a dictionary, or None when it has
nothing useful to say. The limits below control how sensitive the rules are.
"""

import pandas as pd

from analytics import calculate_category_totals, calculate_summary

# A category change must pass both limits to be worth mentioning
MIN_CHANGE_DOLLARS = 25
MIN_CHANGE_PERCENT = 15

# An expense is unusual if it is this many times the category's typical amount
UNUSUAL_MULTIPLE = 3
UNUSUAL_MIN_DOLLARS = 50
UNUSUAL_MIN_HISTORY = 5

# A repeating charge appears once a month, for about the same amount
RECURRING_MIN_MONTHS = 3
RECURRING_AMOUNT_TOLERANCE = 0.10


def money(value):
    """Format as $1,234 (or $12.50 for small amounts)."""
    sign = "-" if value < 0 else ""
    value = abs(value)
    return f"{sign}${value:,.0f}" if value >= 100 else f"{sign}${value:,.2f}"


def compare_categories(current, previous):
    """Dollar and percent change in spending for each category."""
    table = pd.DataFrame({
        "current": calculate_category_totals(current),
        "previous": calculate_category_totals(previous),
    }).fillna(0.0)
    table["change"] = table["current"] - table["previous"]
    # A category with no earlier spending has no meaningful percentage
    table["percent"] = (
        table["change"] / table["previous"].where(table["previous"] > 0) * 100
    )
    return table


def _notable_changes(current, previous):
    table = compare_categories(current, previous)
    return table[
        (table["change"].abs() >= MIN_CHANGE_DOLLARS)
        & (table["percent"].abs() >= MIN_CHANGE_PERCENT)
    ]


def biggest_increase(current, previous, comparison_label):
    changes = _notable_changes(current, previous)
    changes = changes[changes["change"] > 0]
    if changes.empty:
        return None

    category = changes["change"].idxmax()
    row = changes.loc[category]
    return {
        "tone": "watch",
        "title": f"{category} is up {row['percent']:.0f}%",
        "detail": (
            f"You spent {money(row['current'])}, compared with "
            f"{money(row['previous'])} for {comparison_label}."
        ),
        "category": category,
    }


def biggest_decrease(current, previous, comparison_label):
    changes = _notable_changes(current, previous)
    changes = changes[changes["change"] < 0]
    if changes.empty:
        return None

    category = changes["change"].idxmin()
    row = changes.loc[category]
    if row["current"] == 0:
        title = f"No {category} spending"
    else:
        title = f"{category} is down {abs(row['percent']):.0f}%"
    return {
        "tone": "good",
        "title": title,
        "detail": (
            f"You spent {money(row['current'])}, compared with "
            f"{money(row['previous'])} for {comparison_label}."
        ),
        "category": None,
    }


def unusual_expense(current, history):
    """Find the expense that is furthest above normal for its category."""
    best = None
    for index, row in current[current["Amount"] < 0].iterrows():
        # Compare against every other expense in the same category
        others = history[
            (history["Category"] == row["Category"]) & (history["Amount"] < 0)
        ].drop(index=index, errors="ignore")
        if len(others) < UNUSUAL_MIN_HISTORY:
            continue

        amount = abs(row["Amount"])
        typical = others["Amount"].abs().median()
        is_unusual = (
            amount >= typical * UNUSUAL_MULTIPLE
            and amount - typical >= UNUSUAL_MIN_DOLLARS
        )
        if is_unusual and (best is None or amount / typical > best["multiple"]):
            best = {"row": row, "typical": typical, "multiple": amount / typical}

    if best is None:
        return None

    row = best["row"]
    return {
        "tone": "watch",
        "title": f"{row['Description']} was unusually large",
        "detail": (
            f"{money(abs(row['Amount']))} on {row['Date']:%b} {row['Date'].day}. "
            f"A typical {row['Category']} expense is {money(best['typical'])}."
        ),
        "category": row["Category"],
    }


def spending_concentration(current):
    """Point out when a few expenses make up most of the spending."""
    amounts = current.loc[current["Amount"] < 0, "Amount"].abs()
    if len(amounts) < 10:
        return None

    share = amounts.nlargest(3).sum() / amounts.sum() * 100
    if share < 40:
        return None

    names = current.loc[amounts.nlargest(3).index, "Description"].unique()
    return {
        "tone": "note",
        "title": f"Three expenses made up {share:.0f}% of spending",
        "detail": f"The largest were {', '.join(names)}.",
        "category": None,
    }


def savings_message(current):
    income, expenses, net, _ = calculate_summary(current)
    if income <= 0 or expenses <= 0:
        return None

    if net < 0:
        return {
            "tone": "watch",
            "title": f"You spent {money(abs(net))} more than you earned",
            "detail": "Start with the largest categories to close the gap.",
            "category": None,
        }
    return {
        "tone": "good",
        "title": f"You kept {net / income * 100:.0f}% of your income",
        "detail": f"{money(net)} was left after expenses.",
        "category": None,
    }


def generate_insights(current, previous, history, comparison_label):
    """Run every rule and return the insights that apply."""
    results = []
    if previous is not None and not previous.empty:
        results.append(biggest_increase(current, previous, comparison_label))
    results.append(unusual_expense(current, history))
    if previous is not None and not previous.empty:
        results.append(biggest_decrease(current, previous, comparison_label))
    results.append(savings_message(current))
    results.append(spending_concentration(current))
    return [result for result in results if result is not None]


def find_recurring_expenses(history):
    """Find charges that repeat every month for about the same amount."""
    expenses = history[history["Amount"] < 0]
    if expenses.empty:
        return []

    latest_month = history["Date"].max().to_period("M")
    recurring = []

    for name, group in expenses.groupby(expenses["Description"].str.lower()):
        months = group["Date"].dt.to_period("M")
        once_a_month = months.is_unique
        no_gaps = (months.max() - months.min()).n + 1 == len(months)
        still_active = (latest_month - months.max()).n <= 1
        if len(group) < RECURRING_MIN_MONTHS:
            continue
        if not (once_a_month and no_gaps and still_active):
            continue

        amounts = group["Amount"].abs()
        typical = amounts.median()
        spread = (amounts - typical).abs().max()
        if spread > typical * RECURRING_AMOUNT_TOLERANCE:
            continue

        newest = group.sort_values("Date").iloc[-1]
        recurring.append({
            "description": newest["Description"],
            "category": newest["Category"],
            "amount": abs(newest["Amount"]),
            "yearly": abs(newest["Amount"]) * 12,
            "day": newest["Date"].day,
        })

    return sorted(recurring, key=lambda item: item["amount"], reverse=True)
