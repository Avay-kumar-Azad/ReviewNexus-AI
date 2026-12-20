
"""
ReviewNexus AI
Standardize Existing Placeholder Pages

Day 3 - Step 3.2
"""

from pathlib import Path
from datetime import datetime
import shutil


PROJECT_ROOT = Path(__file__).resolve().parents[1]

PAGES_DIR = PROJECT_ROOT / "pages"

PAGE_KEYS = [
    "about",
    "amazon",
    "flipkart",
    "comparison",
    "sentiment",
    "complaints",
    "ml_performance",
    "ai_insights",
    "chatbot",
    "upload",
    "reports",
    "login",
    "register",
    "profile"
]


def standardize_pages():

    print("=" * 65)

    print("REVIEWNEXUS AI - STANDARDIZE PAGES")

    print("=" * 65)

    # Validate all files before modifying any.

    for page_key in PAGE_KEYS:

        file_path = PAGES_DIR / f"{page_key}.py"

        if not file_path.is_file():

            print(f"ERROR: Missing file: {file_path.name}")

            return 1

        source = file_path.read_text(
            encoding="utf-8-sig"
        )

        line_count = len(source.splitlines())

        if line_count > 15:

            print(
                f"STOP: {file_path.name} contains "
                f"{line_count} lines."
            )

            print(
                "Manual review required before replacement."
            )

            return 1

        if "placeholder" not in source.lower():

            print(
                f"STOP: {file_path.name} does not appear "
                "to be a placeholder."
            )

            return 1

    # Create a unique backup directory.

    timestamp = datetime.now().strftime(
        "%Y%m%d_%H%M%S_%f"
    )

    backup_dir = (
        PROJECT_ROOT
        / "backups"
        / f"day3_layout_{timestamp}"
    )

    backup_dir.mkdir(
        parents=True,
        exist_ok=False
    )

    # Back up all original pages.

    for page_key in PAGE_KEYS:

        file_path = PAGES_DIR / f"{page_key}.py"

        shutil.copy2(
            file_path,
            backup_dir / file_path.name
        )

    # Update placeholder pages.

    updated = 0

    for page_key in PAGE_KEYS:

        file_path = PAGES_DIR / f"{page_key}.py"

        content = (
            '"""ReviewNexus AI - '
            f'{page_key.replace("_", " ").title()} Page."""\n'
            "\n"
            "from components.placeholder import "
            "render_placeholder_page\n"
            "\n"
            f'render_placeholder_page("{page_key}")\n'
        )

        file_path.write_text(
            content,
            encoding="utf-8"
        )

        updated += 1

        print(
            f"[UPDATED] {file_path.name}"
        )

    print("-" * 65)

    print(f"Total Updated Pages: {updated}")

    print("Protected Pages: home.py, dashboard.py")

    print(f"Backup Location: {backup_dir}")

    print("FINAL RESULT: PAGE STANDARDIZATION COMPLETED")

    print("=" * 65)

    return 0


if __name__ == "__main__":

    raise SystemExit(
        standardize_pages()
    )
