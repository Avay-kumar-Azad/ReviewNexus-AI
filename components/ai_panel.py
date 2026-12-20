
import streamlit as st

from datetime import datetime


def render_ai_panel(
    page_key,
    title="AI Business Intelligence",
    summary=None,
    findings=None,
    risks=None,
    opportunities=None,
    recommendations=None
):
    """Render a reusable AI insights panel."""

    findings = findings or []
    risks = risks or []
    opportunities = opportunities or []
    recommendations = recommendations or []

    with st.container(border=True):

        # AI panel heading
        st.subheader(f"✨ {title}")

        st.caption(
            "ReviewNexus AI | Google Gemini Integration"
        )

        st.warning(
            "Demo mode: Live Gemini API integration "
            "is not connected. All displayed insights "
            "are predefined demonstration content."
        )

        st.divider()

        # Executive summary
        st.markdown("#### Executive Summary")

        if summary:
            st.info(summary)
        else:
            st.write("No summary available.")

        # Key business findings
        st.markdown("#### Key Business Findings")

        if findings:
            for finding in findings:
                st.write(f"• {finding}")
        else:
            st.caption("No findings available.")

        # Business risks and opportunities
        col1, col2 = st.columns(2)

        with col1:

            st.markdown("#### ⚠️ Business Risks")

            if risks:
                for risk in risks:
                    st.warning(risk)
            else:
                st.caption("No risks available.")

        with col2:

            st.markdown("#### 📈 Opportunities")

            if opportunities:
                for opportunity in opportunities:
                    st.success(opportunity)
            else:
                st.caption(
                    "No opportunities available."
                )

        # Business recommendations
        st.markdown(
            "#### Recommended Business Actions"
        )

        for index, recommendation in enumerate(
            recommendations,
            start=1
        ):
            st.write(
                f"{index}. {recommendation}"
            )

        st.divider()

        # Generate AI insights button
        if st.button(
            "✨ Generate AI Insights",
            type="primary",
            width="stretch",
            key=f"{page_key}_generate_ai"
        ):
            st.info(
                "Live AI generation will be enabled "
                "after Gemini API integration."
            )

        # Prepare downloadable report
        export_time = datetime.now().strftime(
            "%Y-%m-%d %H:%M:%S"
        )

        report = [
            "ReviewNexus AI",
            title,
            "Mode: Predefined demonstration content",
            f"Report prepared: {export_time}",
            "",
            "EXECUTIVE SUMMARY",
            summary or "Not available",
            "",
            "KEY BUSINESS FINDINGS"
        ]

        report.extend(findings)

        report.append("\nBUSINESS RISKS")
        report.extend(risks)

        report.append("\nOPPORTUNITIES")
        report.extend(opportunities)

        report.append("\nRECOMMENDATIONS")
        report.extend(recommendations)

        report_text = "\n".join(report)

        # Download insights button
        st.download_button(
            label="📥 Download Insights",
            data=report_text,
            file_name=f"{page_key}_demo_insights.txt",
            mime="text/plain",
            width="stretch",
            key=f"{page_key}_download_ai"
        )

        # AI connection status
        st.caption(
            "AI Status: Not connected | Demo mode"
        )
