"""Plotly charts. Each function returns HTML ready to place in the page."""

import plotly.graph_objects as go

# Income is always blue and spending is always orange
INCOME = "#1F6FB5"
SPENDING = "#D9622B"
PREVIOUS = "#8A9BAB"
INK = "#10263A"
MUTED = "#51667A"
GRID = "#E3E9EE"


def _to_html(fig, height, chart_id, left=60):
    fig.update_layout(
        height=height,
        margin=dict(l=left, r=8, t=8, b=0),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="B612, Verdana, sans-serif", size=12, color=MUTED),
        hoverlabel=dict(bgcolor=INK, bordercolor=INK, font_color="white"),
        legend=dict(orientation="h", x=0, y=1.02, yanchor="bottom", font_color=INK),
        dragmode=False,
    )
    fig.update_xaxes(showgrid=False, automargin=True, fixedrange=True)
    fig.update_yaxes(gridcolor=GRID, zeroline=False, automargin=True, fixedrange=True)
    return fig.to_html(
        full_html=False,
        include_plotlyjs=False,  # loaded once, in the page header
        div_id=chart_id,
        config={"responsive": True, "displayModeBar": False},
    )


def create_pace_chart(current, previous, current_label, previous_label):
    """Running total of spending, with the previous period for comparison."""
    fig = go.Figure()

    if previous is not None:
        # Line the two periods up by day, starting from day 1
        days = min(len(current), len(previous))
        fig.add_scatter(
            x=current.index[:days],
            y=previous.values[:days],
            name=previous_label,
            mode="lines",
            line=dict(color=PREVIOUS, width=2),
            hovertemplate="$%{y:,.2f}",
        )

    fig.add_scatter(
        x=current.index,
        y=current.values,
        name=current_label,
        mode="lines",
        line=dict(color=SPENDING, width=2.5),
        fill="tozeroy",
        fillcolor="rgba(217,98,43,0.10)",
        hovertemplate="$%{y:,.2f}",
    )
    fig.add_scatter(
        x=[current.index[-1]],
        y=[current.values[-1]],
        mode="markers",
        marker=dict(size=10, color=SPENDING, line=dict(color="white", width=2)),
        showlegend=False,
        hoverinfo="skip",
        cliponaxis=False,
    )

    fig.update_layout(hovermode="x unified", hoverlabel_font_color="white")
    fig.update_xaxes(tickformat="%b %-d", hoverformat="%b %-d", nticks=7)
    fig.update_yaxes(tickprefix="$", tickformat=",", rangemode="tozero", nticks=5)
    return _to_html(fig, 300, "pace-chart")


def create_category_chart(category_totals):
    """Horizontal bars, largest at the top. Clicking a bar filters the page."""
    totals = category_totals.sort_values()
    fig = go.Figure(go.Bar(
        x=totals.values,
        y=totals.index,
        orientation="h",
        marker=dict(color=SPENDING, cornerradius=4),
        text=[f"${value:,.0f}" for value in totals.values],
        textposition="outside",
        textfont=dict(color=INK),
        cliponaxis=False,
        hovertemplate="%{y}: $%{x:,.2f}<extra></extra>",
    ))
    fig.update_xaxes(visible=False, range=[0, totals.max() * 1.3])
    fig.update_yaxes(type="category", ticksuffix="  ", tickfont_color=INK, showgrid=False)
    fig.update_layout(bargap=0.45)
    longest_name = max(len(str(name)) for name in totals.index)
    return _to_html(
        fig,
        height=max(110, 34 * len(totals) + 16),
        chart_id="category-chart",
        left=min(8 * longest_name + 16, 180),
    )


def create_monthly_chart(monthly_totals):
    """Income next to expenses for each month."""
    months = [month.strftime("%b<br>%Y") for month in monthly_totals.index]
    fig = go.Figure()
    for name, color in [("Income", INCOME), ("Expenses", SPENDING)]:
        fig.add_bar(
            x=months,
            y=monthly_totals[name],
            name=name,
            marker=dict(color=color, cornerradius=4),
            hovertemplate="$%{y:,.2f}",
        )
    fig.update_layout(
        barmode="group", bargap=0.5, bargroupgap=0.08, hovermode="x unified"
    )
    fig.update_xaxes(type="category", nticks=8)
    fig.update_yaxes(tickprefix="$", tickformat=",", nticks=5)
    return _to_html(fig, 280, "monthly-chart")
