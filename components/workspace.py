"""Shared page controllers for the native Streamlit routes."""

import json

import pandas as pd


import streamlit as st

from components.navigation import get_page_config
from services.phase2 import accounts as a
from services.phase2 import files as f
from services.phase2 import gemini as g
from services.phase2 import metrics as m

S = st.session_state
PLATFORMS = ["Amazon", "Flipkart"]
COLORS = {
    "Amazon": "#FF9900",
    "Flipkart": "#2874F0",
    "Positive": "#22C55E",
    "Neutral": "#EAB308",
    "Negative": "#EF4444",
}
FORMATS = ["CSV", "Excel", "PDF"]
DASH = {
    "dashboard": "Executive",
    "amazon": "Satisfaction",
    "flipkart": "Satisfaction",
    "comparison": "Comparison",
    "sentiment": "Sentiment",
    "complaints": "Complaints",
    "ml_performance": "Model performance",
}
QUESTIONS = [
    "Which platform has higher satisfaction?",
    "Most frequent complaints?",
    "Which categories need improvement?",
    "Which model performed best?",
    "Executive summary",
    "Which products have high complaint rates?",
]


def session():
    try:
        user = a.current(S)
    except Exception:
        a.establish(S)
        st.warning("Account service unavailable. Sign in again when connected.")
        user = None
    S["_viewer"] = user
    with st.sidebar:
        if user:
            st.badge("Signed in", icon=":material/verified_user:", color="green")
            if st.button("Log out", key="side_logout"):
                a.establish(S)
                st.rerun()
        else:
            st.caption("Guest workspace  ·  Read only")


def table(frame):
    if frame.empty:
        st.info("No observations in this group.")
    else:
        st.dataframe(
            frame,
            alt=f"{len(frame):,} rows. Columns include {', '.join(map(str, frame.columns[:5]))}.",
            hide_index=True,
            width="stretch",
            height=min(345, 42 + 36 * len(frame)),
        )


def cards(row, names):
    for i in range(0, len(names), 3):
        for col, (key, title) in zip(st.columns(3), names[i : i + 3]):
            value = row[key]
            fmt = (
                f"{value:,.2f}%"
                if key in ("satisfaction", "complaint_rate")
                else f"{value:.2f} / 5"
                if key == "average"
                else f"{int(value):,}"
            )
            col.metric(title, fmt, border=True)


KPIS = [
    ("reviews", "Reviews"),
    ("products", "Products"),
    ("brands", "Known brands"),
    ("average", "Mean rating"),
    ("satisfaction", "Satisfied"),
    ("complaint_rate", "Complaint rate"),
    ("positive", "Positive"),
    ("neutral", "Neutral"),
    ("negative", "Negative"),
]


@st.cache_data(ttl=300, show_spinner=False)
def choices():
    return m.options()


def controls(page, fixed=None, compare=False):
    prefix = page + str(S.get("revision", 0))

    def reset():
        m.clear_session_cache(S)
        S.pop("filters", None)
        S["revision"] = S.get("revision", 0) + 1

    current = S.get("filters", {"platform": S.get("preferred")})
    opts = choices()
    with st.expander("Filters and product search", expanded=compare):
        term = st.text_input(
            "Find products by title or source code", max_chars=100, key="find" + prefix
        )
        found = m.cached_lookup(S, term, fixed) if term or compare else []
        with st.form("apply" + prefix):
            left, mid, right = st.columns(3)
            values = {}
            for i, (key, label, options) in enumerate(
                [
                    ("platform", "Platform", PLATFORMS),
                    ("category", "Category", opts["category"]),
                    ("brand", "Brand", opts["brand"]),
                    ("rating", "Rating", list(range(1, 6))),
                    ("sentiment", "Rating proxy", m.LABELS),
                    ("prediction", "ML prediction", m.LABELS),
                    ("issue", "Complaint", opts["issue"]),
                ]
            ):
                items = [None, *options]
                default = fixed if key == "platform" and fixed else current.get(key)
                values[key] = [left, mid, right][i % 3].selectbox(
                    label,
                    items,
                    index=items.index(default) if default in items else 0,
                    format_func=lambda x: "All" if x is None else str(x),
                    disabled=key == "platform" and bool(fixed),
                )
            values["minimum"] = mid.number_input(
                "Min reviews per product", 1, 50000, current.get("minimum", 1)
            )
            values["missing_brand"] = right.checkbox(
                "Missing brand only", value=current.get("missing_brand", False)
            )
            values["start"] = left.date_input(
                "From", current.get("start"), min_value="1990-01-01"
            )
            values["end"] = mid.date_input(
                "Through", current.get("end"), min_value="1990-01-01"
            )
            values["search"] = right.text_input(
                "Review contains", current.get("search", ""), max_chars=100
            )
            previous = current.get("items", [])[: 2 if compare else 8]
            values["items"] = st.multiselect(
                "Selected products · first 100 matches",
                list(dict.fromkeys(previous + found)),
                default=previous,
                max_selections=2 if compare else 8,
            )
            if st.form_submit_button("Apply filters", type="primary"):
                if fixed:
                    values["platform"] = current.get("platform")
                if values["missing_brand"]:
                    values["brand"] = None
                S["filters"] = current = values
        st.button("Reset filters", on_click=reset)
    filters = {k: v for k, v in current.items() if v}
    if fixed:
        filters["platform"] = fixed
    if compare and len(filters.get("items", [])) != 2:
        st.info(
            "Choose two products and apply filters. Search again to add a second selection after applying the first."
        )
        st.stop()
    return filters


def scope_of(filters):
    return {k: ("active" if k == "search" else str(v)) for k, v in filters.items()}


@st.cache_data(ttl=90, max_entries=3, show_spinner=False)
def public_snapshot(platform):
    """Only three public scopes are shared. Private criteria never enter this cache."""
    return m.summary({"platform": platform} if platform else {})


def refresh_data():
    # Run before controls are rendered so option lists and results refresh together.
    m.clear_session_cache(S)
    choices.clear()
    public_snapshot.clear()
    coverage.clear()


def snapshot(filters):
    st.button("Refresh data", icon=":material/refresh:", on_click=refresh_data)
    with st.spinner("Reading PostgreSQL…"):
        data = (
            public_snapshot(filters.get("platform"))
            if set(filters) <= {"platform"}
            else m.cached(S, filters)
        )
    count = data["Overall"].iloc[0].reviews
    st.text(
        f"{count:,.0f} reviews   ·   "
        + (
            "   ·   ".join(f"{k} = {v}" for k, v in scope_of(filters).items())
            or "All platforms and products"
        )
    )
    if not count:
        st.info("No matching reviews. Reset or broaden the filters.")
        st.stop()
    return data


def chart(frame, x, y, title, line=False):
    import plotly.express as px

    if frame.empty:
        st.caption(title + " · no eligible observations")
        return
    color = x if x in ("platform", "sentiment", "prediction") else None
    fig = (
        px.line(frame, x=x, y=y, title=title)
        if line
        else px.bar(
            frame, x=x, y=y, color=color, color_discrete_map=COLORS, title=title
        )
    )
    if S.get("palette") in ("Light", "Dark"):
        fig.update_layout(
            template="plotly_" + S["palette"].lower().replace("light", "white")
        )
    fig.update_layout(
        height=315,
        margin=dict(l=8, r=8, t=55, b=8),
        showlegend=isinstance(y, list),
        colorway=["#7C3AED", "#38BDF8", "#EAB308"],
    )
    series = y if isinstance(y, list) else [y]
    peaks = []
    for column in series:
        values = frame.dropna(subset=[column])
        if not values.empty:
            peak = values.sort_values(column, ascending=False).iloc[0]
            peaks.append(f"Highest {column}: {peak[column]} for {peak[x]}")
    st.plotly_chart(
        fig, width="stretch", config={"displaylogo": False},
        alt=". ".join([title, *peaks]),
    )


def breakdown(data, page):
    import plotly.graph_objects as go
    import plotly.express as px

    with st.container(border=True):
        one, two = st.columns(2)
        with one:
            chart(data["Platform"], "platform", "reviews", "Reviews by platform")
            chart(data["Proxy"], "sentiment", "reviews", "Rating-derived sentiment")
        with two:
            chart(
                data["Rating"].sort_values("rating"),
                "rating",
                "reviews",
                "Star ratings",
            )
            chart(data["Prediction"], "prediction", "reviews", "Stored ML predictions")
    if not data["Month"].empty:
        mo = data["Month"].sort_values("month")
        y = {
            "sentiment": ["positive", "neutral", "negative"],
            "complaints": "complaint_rate",
        }.get(page, "reviews")
        chart(mo, "month", y, "Monthly history · dated reviews only", True)
    st.subheader("Performance breakdown")
    keys = ["Platform", "Category", "Product", "Brand", "Agreement"]
    key = st.segmented_control("Group by", keys, default="Platform") or "Platform"
    frame = data[key]
    first = {
        "Platform": ["platform"],
        "Category": ["category"],
        "Product": ["item", "brand", "category"],
        "Brand": ["brand"],
        "Agreement": ["sentiment", "prediction"],
    }[key]
    table(
        frame[
            first
            + [
                "reviews",
                "average",
                "satisfaction",
                "complaint_rate",
                "positive",
                "neutral",
                "negative",
                "flagged",
                "associations",
            ]
        ]
    )
    st.caption(
        "Brand and product lists show up to 100 groups by volume. Agreement compares stored predictions with rating proxies, including training rows."
    )
    one, two = st.columns(2)
    with one:
        chart(data["Category"], "category", "satisfaction", "Satisfied by category (%)")
    with two:
        chart(data["Product"].head(8), "item", "reviews", "Most reviewed products")
    issues = data["Issues"]
    st.subheader("Complaint signals")
    if issues.empty:
        st.info("No detected associations.")
    else:
        totals = (
            issues.groupby("issue", as_index=False)
            .associations.sum()
            .sort_values("associations", ascending=False)
        )
        fig = go.Figure(
            go.Bar(
                x=totals.issue,
                y=totals.associations,
                name="Associations",
                marker_color="#7C3AED",
            )
        )
        fig.add_scatter(
            x=totals.issue,
            y=100 * totals.associations.cumsum() / totals.associations.sum(),
            yaxis="y2",
            name="Cumulative %",
            line_color="#38BDF8",
        )
        fig.update_layout(
            yaxis2=dict(overlaying="y", side="right", range=[0, 105]),
            height=360,
            legend_orientation="h",
            title="Complaint Pareto · overlapping issues",
        )
        st.plotly_chart(
            fig,
            alt=f"{totals.issue.iloc[0]} leads with {totals.associations.iloc[0]} associations. Issues can overlap.",
        )
        if page == "complaints":
            pivot = issues.pivot_table(
                index="issue",
                columns="category",
                values="associations",
                aggfunc="sum",
                fill_value=0,
            )
            st.plotly_chart(
                px.imshow(
                    pivot,
                    color_continuous_scale="Purples",
                    title="Associations by issue and category",
                ),
                alt=f"Complaint associations across {len(pivot)} issues and {len(pivot.columns)} categories. Counts follow in the table.",
            )
            table(issues)
    st.markdown("**Improvement candidates**")
    table(
        data["Product"]
        .sort_values(["flagged", "reviews"], ascending=False)[
            ["item", "category", "reviews", "flagged", "complaint_rate", "satisfaction"]
        ]
        .head(10)
    )
    st.caption(
        "Issues use heuristic detection. A complaint filter selects reviews and includes their co-occurring issues."
    )


def model_page():
    data = m.performance()
    report = m.evaluation()
    st.info(
        f"Selected {report['selected']} by validation macro F1. Linear SVM had higher accuracy but weaker equal-class performance. Neutral reviews remain difficult."
    )
    table(data["Performance"])
    chart(
        data["Performance"],
        "model",
        "macro_f1",
        "Validation, held-out and baseline macro F1",
    )
    table(data["Classes"])
    st.markdown("**Held-out confusion matrix · rows are rating proxies**")
    table(data["Confusion"])
    st.caption(
        "Precision and recall are macro averages. Model rows use validation. Test and baseline use held-out examples. Targets are rating proxies. Human sentiment accuracy is unknown."
    )
    return data


def saved(user):
    if not user:
        st.page_link("pages/login.py", label="Sign in for saved insights")
        return
    st.markdown("**Saved insights**")
    for row in a.history(user, True):
        with st.expander(
            f"{row['insight_type']} · {row['generated_at']:%Y-%m-%d %H:%M}"
        ):
            st.text(row["summary"])


def panel(data, kind, filters, user, page):
    rows, legend = g.evidence(data, kind)
    scope = {"page": page, **scope_of(filters), "groups": legend}
    with st.container(border=True):
        st.subheader("Gemini insights", anchor=False)
        st.caption(
            "Only anonymous aggregate metrics leave this device. Group minimum is ten reviews or issue associations. Check interpretations against the evidence."
        )
        if not rows:
            st.info("No eligible evidence for this question.")
            return
        table(
            pd.DataFrame([dict(ref=k, group=legend[k], **v) for k, v in rows.items()])
        )
        old = S.get("_brief", (None, None, None))[2]
        current = (
            old
            and old["scope"] == scope
            and old["kind"] == kind
            and old["evidence"] == rows
        )
        if st.button(
            "Regenerate insight" if current else "Generate insight",
            icon=":material/auto_awesome:",
            type="primary",
        ):
            try:
                with st.spinner("Requesting a grounded summary…"):
                    old = g.generate(kind, rows, scope, S, bool(current))
                current = True
                if page == "chatbot":
                    S["chat"].append(("assistant", old["body"]["summary"]))
            except g.Unavailable as exc:
                st.warning(str(exc))
        if current:
            for name, value in old["body"].items():
                st.markdown("**" + name.title() + "**")
                st.text(value if isinstance(value, str) else ", ".join(value))
            st.caption(
                f"{old['model']} · {old['generated']} · {old['tokens']} tokens · {S.get('_requests', 0)} session requests"
            )
            st.download_button(
                "Download insight", json.dumps(old, indent=2), "insight.json", on_click="ignore"
            )
            if user and st.button("Save to my account"):
                a.save(user, old)
                a.record(user, page, "Saved insight")
                st.success("Insight saved.")
            elif not user:
                st.caption("Sign in to save insights.")


def assistant(user):
    if st.button("Clear conversation"):
        for key in ["chat", "intent", "_brief"]:
            S.pop(key, None)
    for role, text in S.setdefault("chat", []):
        st.chat_message(role).text(text)
    question = st.selectbox("Suggested questions", QUESTIONS, index=None)
    message = st.chat_input("Ask about this review sample", max_chars=400)
    if question and st.button("Ask selected question"):
        message = question
    if message:
        kind = g.intent(message)
        S["intent"] = kind
        S["chat"].append(("user", message))
        S["chat"] = S["chat"][-20:]
        st.chat_message("user").text(message)
    kind = S.get("intent")
    if not kind:
        st.info("Choose a supported analytics question. Messages stay in this session.")
        return
    with st.chat_message("assistant"):
        st.write("Evidence for " + kind.lower())
        filters = {} if kind == "Model performance" else S.get("filters", {})
        data = m.performance() if kind == "Model performance" else snapshot(filters)
        panel(data, kind, filters, user, "chatbot")


def dashboard(page, user):
    kind = DASH.get(page)
    if page == "ai_insights":
        kind = st.selectbox("Analysis and insight type", list(g.TOPICS))
        with st.expander("My saved insights"):
            saved(user)
    if kind == "Model performance":
        panel(model_page(), kind, {}, user, page)
        return
    fixed = page.title() if page in ("amazon", "flipkart") else None
    if fixed:
        st.badge(fixed + " sample", color="orange" if fixed == "Amazon" else "blue")
    st.caption(
        "Satisfaction = ratings 4–5. Sentiment labels derive from ratings. Flipkart dates and customer IDs are unavailable. Date filters exclude undated reviews."
    )
    if page == "comparison":
        table(coverage()["Platform"][["platform", "products", "reviews"]])
        st.info(
            "Compare selected products only. Platform coverage differs substantially. Similar names do not establish equivalence. Prices are excluded."
        )
    filters = controls(page, fixed, page == "comparison")
    data = snapshot(filters)
    row = data["Overall"].iloc[0]
    if page == "comparison":
        if len(data["Product"]) != 2:
            st.warning("Both products must match your filters.")
            return
        table(
            data["Product"]
            .set_index("item")
            .T.astype(str)
            .rename_axis("Metric")
            .reset_index()
        )
    if page == "sentiment":
        text = st.text_area("Try a private local sentiment prediction", max_chars=5000)
        if st.button("Predict locally") and text.strip():
            st.success(f.predict([text])[0])
    cards(
        row,
        (
            [
                ("flagged", "Flagged reviews"),
                ("associations", "Associations"),
                ("dated", "Dated reviews"),
            ]
            if page == "complaints"
            else []
        )
        + KPIS,
    )
    if page != "ai_insights":
        breakdown(data, page)
    panel(data, kind, filters, user, page)


def account(page, user):
    if user:
        st.text(user["display_name"] or "Viewer")
        st.text(user["email"])
        st.caption(
            f"Role · {user['account_role']}   Joined · {user['created_at']:%Y-%m-%d}"
        )
        st.info(
            "Preferences last for this session. Use Streamlit Settings to switch the app theme. The chart preference changes Plotly rendering."
        )
        for key, label, options in [
            ("preferred", "Default platform", [None, *PLATFORMS]),
            ("format", "Report format", FORMATS),
            ("palette", "Chart theme", ["Auto", "Light", "Dark"]),
        ]:
            S[key] = st.selectbox(
                label,
                options,
                index=options.index(S.get(key, options[0])),
                format_func=lambda v: v or "All",
            )
        with st.form("password", clear_on_submit=True):
            old = st.text_input("Current password", type="password", max_chars=128)
            new = st.text_input("New password", type="password", max_chars=128)
            if st.form_submit_button("Change password"):
                try:
                    a.change(user, old, new)
                except Exception:
                    st.error(
                        "Unable to change password. Check the current password and strength."
                    )
                else:
                    a.establish(S)
                    st.switch_page("pages/login.py")
        saved(user)
        st.markdown("**Analysis history**")
        table(pd.DataFrame(a.history(user)))
        if st.button("Log out"):
            a.establish(S)
            st.rerun()
        return
    if page == "profile":
        st.info("Sign in to view your profile, history and saved insights.")
        st.page_link("pages/login.py", label="Log in")
        return
    register = page == "register"
    with st.form("credentials", clear_on_submit=True):
        name = st.text_input("Display name", max_chars=80) if register else ""
        address = st.text_input("Email", max_chars=254)
        value = st.text_input("Password", type="password", max_chars=128)
        if register:
            st.caption(
                "Use 12–128 characters with at least three of uppercase, lowercase, digits and symbols."
            )
        if st.form_submit_button(
            "Create account" if register else "Sign in", type="primary"
        ):
            try:
                if register:
                    a.register(address, name, value)
                else:
                    a.establish(S, a.login(address, value))
            except Exception:
                st.error(
                    "Unable to complete request. Check details or try again later."
                )
            else:
                if register:
                    st.success("Account created. You can sign in.")
                else:
                    st.switch_page("pages/profile.py")
    st.page_link(
        "pages/login.py" if register else "pages/register.py",
        label="Log in" if register else "Register",
    )


def upload():
    st.caption(
        "Local session only · UTF-8 CSV or first XLSX sheet · 2 MB · 2,000 rows · 40 columns · no formulas"
    )
    file = st.file_uploader("Choose a file", type=["csv", "xlsx"], max_upload_size=2)
    if file:
        try:
            frame = f.read(file.name, file.getvalue())
        except Exception:
            st.error("Unsupported, malformed or oversized file.")
            return
        table(frame.head())
        table(frame.isna().sum().rename("Missing").rename_axis("Field").reset_index())
        body = st.selectbox("Review text", frame.columns)
        stars = st.selectbox("Rating", frame.columns, index=1)
        if body == stars:
            st.info("Select different fields.")
        elif st.button("Analyze locally"):
            out = f.analyze(frame, body, stars)
            st.write(
                f"{len(out)} rows · {out.duplicate.sum()} duplicate candidates · {(~out.valid_rating).sum()} invalid ratings · {(~out.valid_text).sum()} invalid texts"
            )
            table(out)
            st.download_button(
                "Download row results", out.to_csv(index=False), "local-analysis.csv", on_click="ignore"
            )


def reports(user):
    with st.expander("Power BI | Local report"):
        st.write("Open the saved Desktop report locally. It shows a snapshot of the PostgreSQL sample.")
        st.code("powerbi/project/ReviewNexus_AI_Final.pbix", language=None)
        guide = m.ROOT / "powerbi/documentation/guide.md"
        if guide.is_file():
            st.download_button("Download Desktop guide", guide.read_bytes(), "ReviewNexus_Desktop.md", on_click="ignore")
    kind = st.selectbox(
        "Report",
        [
            "Executive",
            *PLATFORMS,
            "Platform comparison",
            "Product",
            "Sentiment",
            "Complaints",
            "ML performance",
            "Saved AI insights",
        ],
    )
    filters = {}
    if kind == "Saved AI insights":
        if not user:
            st.info("Sign in to download your saved insights.")
            return
        data = {"Saved": pd.DataFrame(a.history(user, True))}
    elif kind == "ML performance":
        data = m.performance()
    else:
        filters = controls("reports" + kind, kind if kind in PLATFORMS else None)
        data = snapshot(filters)
        keys = {
            "Platform comparison": ["Platform"],
            "Product": ["Product"],
            "Sentiment": ["Proxy", "Prediction", "Agreement"],
            "Complaints": ["Issues", "Category"],
        }.get(kind, list(data))
        data = {k: data[k] for k in dict.fromkeys(["Overall", *keys])}
    table(next(iter(data.values())))
    fmt = st.radio(
        "File format",
        FORMATS,
        index=FORMATS.index(S.get("format", "CSV")),
        horizontal=True,
    )
    if st.button("Prepare report", type="primary"):
        raw = f.export(data, fmt, kind + " " + json.dumps(scope_of(filters)))
        st.download_button(
            "Download report",
            raw,
            "reviewnexus." + ("xlsx" if fmt == "Excel" else fmt.lower()),
            on_click="ignore",
        )
        if user:
            a.record(user, kind, "Prepared report")


def render_platform_dashboard(page):
    render(page)


def render(page):
    user = S.get("_viewer")
    st.caption("REVIEWNEXUS AI    /    REVIEW INTELLIGENCE")
    st.title(
        "Turn Reviews Into Intelligence."
        if page == "home"
        else get_page_config(page)["title"]
    )
    try:
        if page == "home":
            st.write("E-Commerce Review Intelligence & Generative AI Insights")
            with st.container(horizontal=True):
                st.page_link(
                    "pages/dashboard.py",
                    label="Open executive dashboard",
                    icon=":material/monitoring:",
                )
                st.page_link("pages/login.py", label="Log in")
                st.page_link("pages/register.py", label="Register")
            with st.spinner("Checking sample coverage…"):
                data = coverage()
            cards(data["Overall"].iloc[0], KPIS[:3])
            table(
                data["Platform"][
                    ["platform", "reviews", "average", "satisfaction", "flagged"]
                ]
            )
            for col, title, desc in zip(
                st.columns(3),
                ["Explore the sample", "Diagnose feedback", "Explain the evidence"],
                [
                    "Compare products, brands and categories across marketplaces.",
                    "Inspect complaint patterns and run a local sentiment classifier.",
                    "Request Gemini interpretations of anonymous aggregates and export reports.",
                ],
            ):
                with col.container(border=True):
                    st.markdown("**" + title + "**")
                    st.write(desc)
            st.caption(
                "Python ETL → PostgreSQL → scikit-learn → Streamlit & Plotly → optional Gemini summaries"
            )
        elif page == "about":
            st.markdown("""An individual final-year B.Tech CSE project exploring how to prioritize improvements across fragmented marketplace feedback.

**Data and method**\x20\x20
Amazon and Flipkart samples pass through extraction, missing-value handling, duplicate investigation, text cleaning, type checks, category and brand normalization, then quarantine checks. Potential duplicates are retained.

**Architecture**\x20\x20
Streamlit and Plotly present parameterized SQLAlchemy queries against PostgreSQL and two analytical views. TF-IDF classifiers were compared on grouped splits. The selected model predicts sentiment learned from rating proxies. Original Flipkart sentiment stays separate.

**Limits**\x20\x20
Heuristic complaint matches may miss context. Sample coverage differs by marketplace. Missing dates and incomparable currencies limit comparisons. Optional Gemini summaries interpret anonymous aggregate evidence and require review. Keep licensed data local. This is an academic prototype.""")
        elif page in ("register", "login", "profile"):
            account(page, user)
        elif page == "upload":
            upload()
        elif page == "reports":
            reports(user)
        elif page == "chatbot":
            assistant(user)
        else:
            dashboard(page, user)
            if user and S.get("_last_view") != page:
                a.record(user, page, "Viewed analysis")
                S["_last_view"] = page
    except Exception as exc:
        st.error(
            "Unable to load this view. Check local PostgreSQL, model files and input, then retry."
        )
        st.caption("Diagnostic category · " + type(exc).__name__)


@st.cache_data(ttl=90, show_spinner=False)
def coverage():
    return m.coverage()
