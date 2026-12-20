
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from plotly.subplots import make_subplots


# ReviewNexus AI brand colors
PRIMARY = "#7C3AED"
SECONDARY = "#38BDF8"

PLATFORM_COLORS = {
    "Amazon": "#FF9900",
    "Flipkart": "#2874F0"
}

SENTIMENT_COLORS = {
    "Positive": "#22C55E",
    "Negative": "#EF4444",
    "Neutral": "#EAB308"
}

BRAND_PALETTE = [
    "#7C3AED",
    "#38BDF8",
    "#22C55E",
    "#F59E0B",
    "#EF4444",
    "#2874F0"
]


# Common chart styling
def apply_chart_theme(fig, title, height=350):

    fig.update_layout(
        title=dict(
            text=title,
            font=dict(size=18),
            x=0.02
        ),
        height=height,
        template="plotly_white",
        font=dict(
            family="Segoe UI, Arial",
            size=12
        ),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(
            l=25,
            r=25,
            t=60,
            b=40
        ),
        legend=dict(
            orientation="h",
            y=-0.18
        ),
        hoverlabel=dict(
            font_size=12
        )
    )

    return fig


# 1. Vertical bar chart
def create_bar_chart(
    df, x, y, title, color=None
):

    fig = px.bar(
        df,
        x=x,
        y=y,
        color=color,
        text_auto=True,
        color_discrete_sequence=BRAND_PALETTE,
        color_discrete_map=PLATFORM_COLORS
    )

    fig.update_traces(
        textposition="outside"
    )

    fig.update_yaxes(
        rangemode="tozero"
    )

    return apply_chart_theme(fig, title)


# 2. Line chart
def create_line_chart(
    df, x, y, title, color=None
):

    fig = px.line(
        df,
        x=x,
        y=y,
        color=color,
        markers=True,
        color_discrete_sequence=BRAND_PALETTE,
        color_discrete_map=PLATFORM_COLORS
    )

    fig.update_traces(
        line=dict(width=3),
        marker=dict(size=7)
    )

    fig.update_layout(
        hovermode="x unified"
    )

    return apply_chart_theme(fig, title)


# 3. Donut chart
def create_donut_chart(
    df, names, values, title
):

    fig = px.pie(
        df,
        names=names,
        values=values,
        hole=0.65,
        color=names,
        color_discrete_map=SENTIMENT_COLORS,
        color_discrete_sequence=BRAND_PALETTE
    )

    fig.update_traces(
        textposition="inside",
        textinfo="percent"
    )

    total = df[values].sum()

    fig.add_annotation(
        text=f"<b>{total:,.0f}</b>",
        x=0.5,
        y=0.5,
        showarrow=False,
        font=dict(size=20)
    )

    return apply_chart_theme(fig, title)


# 4. Horizontal bar chart
def create_horizontal_bar(
    df, x, y, title
):

    sorted_df = df.sort_values(x)

    fig = px.bar(
        sorted_df,
        x=x,
        y=y,
        orientation="h",
        text_auto=True,
        color_discrete_sequence=[PRIMARY]
    )

    fig.update_traces(
        textposition="outside"
    )

    fig.update_xaxes(
        rangemode="tozero"
    )

    return apply_chart_theme(fig, title)


# 5. Stacked bar chart
def create_stacked_bar(
    df, x, y, color, title
):

    fig = px.bar(
        df,
        x=x,
        y=y,
        color=color,
        barmode="stack",
        color_discrete_map=SENTIMENT_COLORS,
        color_discrete_sequence=BRAND_PALETTE
    )

    return apply_chart_theme(fig, title)


# 6. Heatmap
def create_heatmap(df, title):

    fig = px.imshow(
        df,
        text_auto=True,
        aspect="auto",
        color_continuous_scale=[
            "#EDE9FE",
            "#A78BFA",
            "#5B21B6"
        ]
    )

    return apply_chart_theme(
        fig,
        title,
        height=400
    )


# 7. Pareto chart
def create_pareto_chart(
    df, category, value, title
):

    data = df.sort_values(
        value,
        ascending=False
    ).copy()

    total = data[value].sum()

    if total <= 0:
        raise ValueError(
            "Pareto chart requires a positive total."
        )

    data["Cumulative Percentage"] = (
        data[value].cumsum() / total * 100
    )

    fig = make_subplots(
        specs=[[{"secondary_y": True}]]
    )

    fig.add_trace(
        go.Bar(
            x=data[category],
            y=data[value],
            name="Complaints",
            marker_color=PRIMARY
        ),
        secondary_y=False
    )

    fig.add_trace(
        go.Scatter(
            x=data[category],
            y=data["Cumulative Percentage"],
            name="Cumulative %",
            mode="lines+markers",
            line=dict(
                color="#F59E0B",
                width=3
            )
        ),
        secondary_y=True
    )

    fig.update_yaxes(
        title_text="Complaint Count",
        secondary_y=False
    )

    fig.update_yaxes(
        title_text="Cumulative %",
        range=[0, 105],
        secondary_y=True
    )

    return apply_chart_theme(
        fig,
        title,
        height=400
    )


# 8. Rating distribution chart
def create_rating_distribution(
    df, rating, count, title
):

    rating_colors = {
        "1": "#EF4444",
        "2": "#F97316",
        "3": "#EAB308",
        "4": "#84CC16",
        "5": "#22C55E"
    }

    data = df.copy()

    data[rating] = data[rating].astype(str)

    fig = px.bar(
        data,
        x=rating,
        y=count,
        color=rating,
        text_auto=True,
        color_discrete_map=rating_colors,
        category_orders={
            rating: ["1", "2", "3", "4", "5"]
        }
    )

    fig.update_layout(
        showlegend=False
    )

    fig.update_traces(
        textposition="outside"
    )

    return apply_chart_theme(fig, title)
