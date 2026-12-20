
import streamlit as st


def render_kpi_card(
    label,
    value,
    delta=None,
    help_text=None,
    delta_color="normal",
    icon=None
):
    """Render a reusable business KPI card."""

    display_label = (
        f"{icon} {label}" if icon else label
    )

    st.metric(
        label=display_label,
        value=value,
        delta=delta,
        delta_color=delta_color,
        help=help_text,
        border=True
    )


def render_kpi_row(kpis, columns=3):
    """Display multiple KPI cards in rows."""

    if columns < 1:
        raise ValueError(
            "Columns must be at least 1."
        )

    for start in range(0, len(kpis), columns):

        row_data = kpis[start:start + columns]

        cols = st.columns(columns)

        for col, kpi in zip(cols, row_data):

            with col:

                render_kpi_card(
                    label=kpi["label"],
                    value=kpi["value"],
                    delta=kpi.get("delta"),
                    help_text=kpi.get("help_text"),
                    delta_color=kpi.get(
                        "delta_color", "normal"
                    ),
                    icon=kpi.get("icon")
                )


def format_number(value):
    """Format numerical counts."""

    if value is None:
        return "N/A"

    return f"{value:,.0f}"


def format_percentage(value):
    """Format percentage values."""

    if value is None:
        return "N/A"

    return f"{value:.1f}%"


def format_rating(value):
    """Format ratings out of five."""

    if value is None:
        return "N/A"

    return f"{value:.1f} / 5"


def calculate_percentage(numerator, denominator):
    """Calculate a percentage safely."""

    if numerator is None or denominator is None:
        return None

    if denominator == 0:
        return None

    return (numerator / denominator) * 100


def calculate_growth(current, previous):
    """Calculate percentage growth."""

    if current is None or previous is None:
        return None

    if previous == 0:
        return None

    return ((current - previous) / previous) * 100


def format_delta(value, suffix="%"):
    """Format changes with positive or negative signs."""

    if value is None:
        return None

    return f"{value:+.1f}{suffix}"
