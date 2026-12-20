
import streamlit as st


def render_feature_card(
    title,
    description,
    icon="📊",
    features=None,
    button_label=None,
    target_page=None,
    key=None
):
    """Render a reusable feature card."""

    features = features or []

    with st.container(border=True):

        st.subheader(f"{icon} {title}")

        st.write(description)

        for feature in features:
            st.write(f"• {feature}")

        if button_label and target_page:

            if st.button(
                button_label,
                width="stretch",
                key=key
            ):
                st.switch_page(target_page)


def render_stat_card(
    label,
    value,
    description=None
):
    """Render a homepage statistic card."""

    with st.container(border=True):

        st.metric(
            label=label,
            value=value
        )

        if description:
            st.caption(description)


def render_workflow_card(
    step,
    title,
    description,
    icon
):
    """Render a project workflow stage."""

    with st.container(border=True):

        st.caption(f"STEP {step:02d}")

        st.subheader(f"{icon} {title}")

        st.write(description)
