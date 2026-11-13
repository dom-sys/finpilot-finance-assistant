
import os
import pandas as pd
from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    flash
)
import plotly.express as px

from analytics import (
    load_transactions,
    calculate_summary,
    calculate_category_totals,
    find_largest_expense,
    find_top_category,
    validate_transactions,
    filter_transactions_by_month,
    UPLOADED_FILE
)


app = Flask(__name__)

app.secret_key = os.environ.get(
    "FLASK_SECRET_KEY", "local-development-only"
)

# Maximum upload size: 2 MB
app.config["MAX_CONTENT_LENGTH"] = 2 * 1024 * 1024



def create_category_chart(category_totals):
    fig = px.bar(
        x=category_totals.index,
        y=category_totals.values,
        labels={"x": "Category", "y": "Amount($)"},
        title="Spending by Category"
    )

    fig.update_layout(
    height=400,
    autosize=True,
    margin=dict(l=40, r=20, t=60, b=40)
)

    fig.update_traces(
    marker_color="#6366f1"
)

    return fig.to_html(
    full_html=False,
    config={"responsive": True}
)



@app.route("/")
def home():
    df = load_transactions()

    # Convert the Date column to datetime
    df["Date"] = pd.to_datetime(df["Date"])

    # Find all available months in the dataset
    available_months = sorted(
        df["Date"].dt.strftime("%Y-%m").unique(),
        reverse=True
    )

    # Read selected month from the URL
    selected_month = request.args.get("month")

    # Default to the most recent month
    if not selected_month or selected_month not in available_months:
        selected_month = available_months[0]

    # Filter transactions to the selected month
    filtered_df = filter_transactions_by_month(
        df, selected_month
    )

    # Calculate results using filtered transactions
    income, expenses, net_savings, total_transactions = (
        calculate_summary(filtered_df)
    )


    category_totals = calculate_category_totals(filtered_df)
    chart_html = create_category_chart(category_totals)

    largest_expense = find_largest_expense(filtered_df)

    if largest_expense is not None:
        largest_expense_desc = largest_expense["Description"]
        largest_expense_amount = abs(largest_expense["Amount"])
    else:
        largest_expense_desc = "No expenses recorded"
        largest_expense_amount = 0.0

    top_category, top_category_amount = find_top_category(filtered_df)

    
    # Prepare transactions for the HTML table
    transactions = filtered_df.sort_values(
    by="Date",
    ascending=False
    ).copy()

    # Format dates as strings
    transactions["Date"] = transactions["Date"].dt.strftime(
    "%Y-%m-%d"
    )

    # Convert DataFrame rows to dictionaries
    transactions = transactions.to_dict(orient="records")

    
    return render_template(
        "index.html",
        total_transactions=total_transactions,
        income=f"{income:.2f}",
        expenses=f"{expenses:.2f}",
        net_savings=f"{net_savings:.2f}",
        chart_html=chart_html,
        largest_expense_desc=largest_expense_desc,
        largest_expense_amount=f"{largest_expense_amount:.2f}",
        top_category=top_category,
        top_category_amount=f"{top_category_amount:.2f}",
        available_months=available_months,
        selected_month=selected_month,
        transactions=transactions

    )


@app.route("/upload", methods=["POST"])
def upload_transactions():

    # Check if a file was submitted
    if "file" not in request.files:
        flash("No file was selected.", "error")
        return redirect(url_for("home"))

    file = request.files["file"]

    # Check the filename
    if file.filename == "":
        flash("Please select a CSV file.", "error")
        return redirect(url_for("home"))

    if not file.filename.lower().endswith(".csv"):
        flash("Only CSV files are supported.", "error")
        return redirect(url_for("home"))

    try:
        # Read the uploaded file into a DataFrame
        df = pd.read_csv(file)

        # Check the data before saving
        df = validate_transactions(df)

        # Save validated data locally
        UPLOADED_FILE.parent.mkdir(
            parents=True, exist_ok=True
        )
        df.to_csv(UPLOADED_FILE, index=False)

        flash(
            "Transactions uploaded successfully!",
            "success"
        )

    except (
        ValueError,
        pd.errors.ParserError,
        pd.errors.EmptyDataError,
        UnicodeDecodeError
    ) as error:
        flash(f"Upload failed: {error}", "error")

    return redirect(url_for("home"))


@app.errorhandler(413)
def file_too_large(error):
    flash("The CSV file must be smaller than 2 MB.", "error")
    return redirect(url_for("home"))

if __name__ == "__main__":
    app.run(debug=True)
