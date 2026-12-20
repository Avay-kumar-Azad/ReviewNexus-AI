
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
PAGES_DIR = BASE_DIR / "pages"

PAGES_DIR.mkdir(parents=True, exist_ok=True)

PAGES = {
    "login.py": (
        "Login",
        "Secure access to ReviewNexus AI.",
        [
            "Email and password login",
            "Input validation",
            "Session management"
        ]
    ),

    "register.py": (
        "Registration",
        "Create your ReviewNexus AI account.",
        [
            "Account creation",
            "Password hashing",
            "Duplicate account validation"
        ]
    ),

    "about.py": (
        "About ReviewNexus AI",
        "Learn about the project and its objectives.",
        [
            "Business problem",
            "Project objectives",
            "System architecture",
            "Technology stack"
        ]
    ),

    "dashboard.py": (
        "Executive Intelligence Dashboard",
        "Monitor overall customer review performance.",
        [
            "Business KPIs",
            "Customer satisfaction",
            "Monthly review trends",
            "Platform comparison",
            "Gemini executive insights"
        ]
    ),

    "amazon.py": (
        "Amazon Review Analytics",
        "Analyze Amazon customer feedback.",
        [
            "Product performance",
            "Brand performance",
            "Rating distribution",
            "Sentiment analytics",
            "Gemini review summaries"
        ]
    ),

    "flipkart.py": (
        "Flipkart Review Analytics",
        "Analyze Flipkart customer feedback.",
        [
            "Product performance",
            "Customer satisfaction",
            "Complaint analysis",
            "Review trends",
            "Gemini review summaries"
        ]
    ),

    "comparison.py": (
        "Product Comparison Intelligence",
        "Compare compatible e-commerce products.",
        [
            "Matched product comparison",
            "Rating comparison",
            "Sentiment comparison",
            "AI purchase recommendations"
        ]
    ),

    "sentiment.py": (
        "Sentiment Intelligence",
        "Understand customer emotions and feedback.",
        [
            "Positive sentiment",
            "Negative sentiment",
            "Neutral sentiment",
            "Real-time sentiment prediction",
            "Gemini sentiment insights"
        ]
    ),

    "complaints.py": (
        "Complaint Intelligence",
        "Identify recurring customer complaints.",
        [
            "Complaint categories",
            "Complaint frequency",
            "Pareto analysis",
            "Complaint heatmap",
            "AI improvement recommendations"
        ]
    ),

    "ml_performance.py": (
        "Machine Learning Performance",
        "Evaluate sentiment classification models.",
        [
            "Logistic Regression",
            "Multinomial Naive Bayes",
            "Linear SVM",
            "Confusion matrix",
            "Model performance comparison"
        ]
    ),

    "ai_insights.py": (
        "GenAI Insights Studio",
        "Generate customer review intelligence.",
        [
            "Gemini review summarization",
            "Product pros and cons",
            "Business recommendations",
            "Executive summaries"
        ]
    ),

    "chatbot.py": (
        "AI Review Assistant",
        "Ask questions about customer review data.",
        [
            "AI chat interface",
            "Database-grounded responses",
            "Product-related questions",
            "Customer satisfaction insights"
        ]
    ),

    "upload.py": (
        "Upload Dataset",
        "Import and validate customer review datasets.",
        [
            "CSV upload",
            "Excel upload",
            "JSON upload",
            "Data validation",
            "PostgreSQL import"
        ]
    ),

    "reports.py": (
        "Reports & Downloads",
        "Generate professional analytical reports.",
        [
            "Excel reports",
            "CSV reports",
            "PDF reports",
            "Power BI report access"
        ]
    ),

    "profile.py": (
        "Profile & Settings",
        "Manage your account and preferences.",
        [
            "User profile",
            "Change password",
            "Analysis history",
            "Theme preferences",
            "Logout"
        ]
    )
}


def main():

    created = 0
    skipped = 0

    for filename, details in PAGES.items():

        file_path = PAGES_DIR / filename

        title, description, features = details

        # Protect existing application code
        if file_path.exists():
            if file_path.read_text(
                encoding="utf-8"
            ).strip():

                print(f"Skipped: {filename}")
                skipped += 1
                continue

        content = (
            "from components.placeholder "
            "import render_placeholder\n\n"
            "render_placeholder(\n"
            f"    title={title!r},\n"
            f"    description={description!r},\n"
            f"    features={features!r}\n"
            ")\n"
        )

        file_path.write_text(
            content,
            encoding="utf-8"
        )

        print(f"Created: {filename}")
        created += 1

    print("\n" + "=" * 45)
    print("Page generation completed.")
    print(f"Created: {created}")
    print(f"Skipped: {skipped}")
    print("=" * 45)


if __name__ == "__main__":
    main()
