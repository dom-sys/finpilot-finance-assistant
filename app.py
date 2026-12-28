import os
import time
import uuid
from datetime import timedelta
from functools import lru_cache

import pandas as pd
from flask import (
    Flask,
    Response,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from plotly.offline import get_plotlyjs

import charts
from analytics import (
    DATA_FOLDER,
    calculate_category_totals,
    calculate_monthly_totals,
    calculate_running_spend,
    calculate_savings_rate,
    calculate_summary,
    comparison_period,
    filter_by_dates,
    filter_by_details,
    load_transactions,
    validate_transactions,
)
from insights import find_recurring_expenses, generate_insights, money

UPLOAD_DAYS = 30

app = Flask(__name__)
app.config.update(
    # Set FLASK_SECRET_KEY to a long random value when you deploy
    SECRET_KEY=os.environ.get("FLASK_SECRET_KEY", "local-development-only"),
    MAX_CONTENT_LENGTH=2 * 1024 * 1024,  # 2 MB
    SESSION_COOKIE_SAMESITE="Lax",
    PERMANENT_SESSION_LIFETIME=timedelta(days=UPLOAD_DAYS),
    UPLOAD_FOLDER=DATA_FOLDER / "uploads",
)
app.jinja_env.filters["money"] = money



def uploaded_file():
    """Path of this visitor's upload, or None if they have not uploaded one."""
    try:
        # Building a UUID guarantees the name cannot contain a path like ../
        upload_id = uuid.UUID(session.get("upload_id", ""))
    except ValueError:
        return None
    path = app.config["UPLOAD_FOLDER"] / f"{upload_id}.csv"
    return path if path.exists() else None


def remove_old_uploads():
    oldest_allowed = time.time() - UPLOAD_DAYS * 24 * 60 * 60
    for path in app.config["UPLOAD_FOLDER"].glob("*.csv"):
        if path.stat().st_mtime < oldest_allowed:
            path.unlink(missing_ok=True)


#reads the date from the transaction file and converts it to a datetime object
def format_day(date):
    return f"{date:%b} {date.day}"


def parse_date(text, default):
    date = pd.to_datetime(text, format="%Y-%m-%d", errors="coerce")
    return default if pd.isna(date) else date


def read_period(args, df):
    """Work out which dates to show, and which dates to compare them with."""
    first, last = df["Date"].min(), df["Date"].max()
    months = sorted(df["Date"].dt.strftime("%Y-%m").unique(), reverse=True)

    # "month" keeps links from the first version of FinPilot working
    choice = args.get("period") or args.get("month") or months[0]
    if choice not in months + ["all", "custom"]:
        choice = months[0]

    period = {"choice": choice, "months": months, "compare": None}

    if choice == "all":
        period.update(start=first, end=last, label="all months")
    elif choice == "custom":
        start = parse_date(args.get("start"), first)
        end = parse_date(args.get("end"), last)
        if start > end:
            start, end = end, start
        # Keep the range inside the data so charts are not mostly empty
        start = min(max(start, first), last)
        end = max(min(end, last), first)
        period.update(
            start=start, end=end,
            label=f"{format_day(start)} to {format_day(end)}",
        )
    else:
        month = pd.Period(choice, freq="M")
        end = min(month.end_time.normalize(), last)
        period.update(
            start=month.start_time.normalize(), end=end,
            label=month.strftime("%B %Y"),
        )
        before = comparison_period(choice, last)
        # Only compare when the data covers the whole previous period
        if first.to_period("M") <= before[0].to_period("M"):
            period["compare"] = before
            whole_month = before[1].is_month_end
            period["compare_label"] = (
                f"{before[0]:%B}" if whole_month
                else f"{format_day(before[0])}\u2013{before[1].day}"
            )
    return period


def make_headline(period, expenses, previous_expenses):
    """One sentence that answers 'how am I doing?'"""
    if expenses == 0:
        return f"No spending in {period['label']}"
    text = f"You spent {money(expenses)} in {period['label']}"
    if period["choice"] == "custom":
        text = f"You spent {money(expenses)} from {period['label']}"
    if not previous_expenses:
        return text

    difference = expenses - previous_expenses
    if abs(difference) < 1:
        return f"{text}, the same as {period['compare_label']}"
    direction = "more" if difference > 0 else "less"
    return (
        f"{text}, {money(abs(difference))} {direction} "
        f"than {period['compare_label']}"
    )



@app.route("/")
def home():
    path = uploaded_file()
    df = load_transactions(path) if path else load_transactions()

    period = read_period(request.args, df)
    categories = sorted(df["Category"].unique())
    category = request.args.get("category", "")
    if category not in categories:
        category = ""
    kind = request.args.get("type", "")
    if kind not in ("income", "expense"):
        kind = ""

    # Everything on the page uses the same category and type filters
    matching = filter_by_details(df, category, kind)
    current = filter_by_dates(matching, period["start"], period["end"])
    history = matching[matching["Date"] <= period["end"]]
    previous = None
    if period["compare"]:
        previous = filter_by_dates(matching, *period["compare"])

    income, expenses, net_savings, count = calculate_summary(current)
    previous_expenses = 0
    if previous is not None:
        previous_expenses = calculate_summary(previous)[1]

    pace_chart = category_chart = monthly_chart = None
    if expenses > 0:
        previous_pace = None
        if previous_expenses:
            previous_pace = calculate_running_spend(previous, *period["compare"])
        pace_chart = charts.create_pace_chart(
            calculate_running_spend(current, period["start"], period["end"]),
            previous_pace,
            period["label"].capitalize() if period["choice"] == "all"
            else period["label"],
            period.get("compare_label"),
        )
        category_chart = charts.create_category_chart(
            calculate_category_totals(current)
        )
    if not matching.empty:
        monthly_chart = charts.create_monthly_chart(
            calculate_monthly_totals(matching)
        )

    recurring = find_recurring_expenses(history)

    return render_template(
        "index.html",
        period=period,
        month_names={
            month: pd.Period(month).strftime("%B %Y")
            for month in period["months"]
        },
        categories=categories,
        category=category,
        kind=kind,
        is_filtered=bool(category or kind),
        using_upload=path is not None,
        filename=session.get("filename"),
        headline=make_headline(period, expenses, previous_expenses),
        income=income,
        expenses=expenses,
        net_savings=net_savings,
        savings_rate=calculate_savings_rate(income, net_savings),
        count=count,
        pace_chart=pace_chart,
        category_chart=category_chart,
        monthly_chart=monthly_chart,
        insights=generate_insights(
            current, previous, history, period.get("compare_label")
        ),
        recurring=recurring,
        recurring_total=sum(item["amount"] for item in recurring),
        transactions=current.sort_values(
            "Date", ascending=False, kind="stable"
        ).to_dict(orient="records"),
    )


@app.route("/upload", methods=["POST"])
def upload_transactions():
    file = request.files.get("file")

    if file is None or file.filename == "":
        flash("Choose a CSV file first.", "error")
        return redirect(url_for("home"))

    if not file.filename.lower().endswith(".csv"):
        flash("That file is not a CSV. Export your transactions as CSV.", "error")
        return redirect(url_for("home"))

    try:
        # Check the data before saving anything
        df = validate_transactions(pd.read_csv(file, encoding="utf-8-sig"))
    except pd.errors.EmptyDataError:
        flash("Upload failed: the file is empty.", "error")
    except UnicodeDecodeError:
        flash("Upload failed: save the file as UTF-8 CSV and try again.", "error")
    except pd.errors.ParserError:
        flash("Upload failed: the rows do not all have the same columns.", "error")
    except ValueError as error:
        flash(f"Upload failed: {error}", "error")
    else:
        app.config["UPLOAD_FOLDER"].mkdir(parents=True, exist_ok=True)
        remove_old_uploads()
        old_file = uploaded_file()
        if old_file:
            old_file.unlink(missing_ok=True)

        upload_id = str(uuid.uuid4())
        df.to_csv(app.config["UPLOAD_FOLDER"] / f"{upload_id}.csv", index=False)
        session.permanent = True
        session["upload_id"] = upload_id
        session["filename"] = file.filename[:60]
        noun = "transaction" if len(df) == 1 else "transactions"
        flash(f"Uploaded {len(df):,} {noun}.", "success")

    return redirect(url_for("home"))


@app.route("/reset", methods=["POST"])
def reset_data():
    """Delete this visitor's upload and go back to the sample data."""
    path = uploaded_file()
    if path:
        path.unlink(missing_ok=True)
    session.pop("upload_id", None)
    session.pop("filename", None)
    flash("Your file was deleted. You are viewing sample data.", "success")
    return redirect(url_for("home"))


@lru_cache(maxsize=1)
def plotly_source():
    return get_plotlyjs()


@app.route("/plotly.js")
def plotly_js():
    """Serve the Plotly library from the installed package, so no CDN is needed."""
    response = Response(plotly_source(), mimetype="text/javascript")
    response.cache_control.public = True
    response.cache_control.max_age = 7 * 24 * 60 * 60
    return response


@app.errorhandler(413)
def file_too_large(error):
    flash("The CSV file must be smaller than 2 MB.", "error")
    return redirect(url_for("home"))


if __name__ == "__main__":
    # Set FLASK_DEBUG=1 while developing. Never use debug mode on a public site.
    app.run(debug=os.environ.get("FLASK_DEBUG") == "1")
