
"""
ReviewNexus AI
Automated Session State Audit

Day 3 - Step 3.5.8
"""

import sys

from pathlib import Path
from datetime import date


PROJECT_ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(PROJECT_ROOT))


from services.session_service import (
    initialize_session,
    get_session,
    get_page_state,
    set_page_state,
    update_page_state,
    reset_page_state,
    save_filter_state,
    get_filter_state,
    reset_filter_state,
    get_preferences,
    update_preferences,
    get_authentication,
    is_authenticated,
    clear_authentication,
    record_activity,
    get_activity_history,
    reset_session
)


def run_audit():

    print("=" * 70)
    print("REVIEWNEXUS AI - SESSION STATE AUDIT")
    print("=" * 70)

    state = {}

    passed = 0
    failed = 0

    def check(name, condition):

        nonlocal passed, failed

        if condition:

            passed += 1
            print(f"[PASS] {name}")

        else:

            failed += 1
            print(f"[FAIL] {name}")


    # ======================================
    # SESSION INITIALIZATION
    # ======================================

    session = initialize_session(state)

    check(
        "Session initialization",
        "session_id" in session
        and "created_at" in session
        and "last_activity" in session
    )

    original_id = session["session_id"]

    check(
        "Session ID persistence",
        initialize_session(state)["session_id"]
        == original_id
    )

    second_state = {}

    check(
        "Independent session identifiers",
        initialize_session(second_state)["session_id"]
        != original_id
    )


    # ======================================
    # AUTHENTICATION FOUNDATION
    # ======================================

    check(
        "Default guest authentication",
        not is_authenticated(state)
        and get_authentication(state)["role"]
        == "guest"
    )


    # ======================================
    # DEFAULT PREFERENCES
    # ======================================

    preferences = get_preferences(state)

    check(
        "Default user preferences",
        preferences["theme"] == "system"
        and preferences["default_platform"]
        == "All Platforms"
        and preferences["rows_per_page"] == 25
        and preferences["show_ai_insights"] is True
    )


    # ======================================
    # PAGE STATE MANAGEMENT
    # ======================================

    set_page_state(
        state,
        "amazon",
        {"category": "Smartphones"}
    )

    check(
        "Save page state",
        get_page_state(state, "amazon")["category"]
        == "Smartphones"
    )

    update_page_state(
        state,
        "amazon",
        {"brand": "Samsung"}
    )

    amazon_state = get_page_state(
        state,
        "amazon"
    )

    check(
        "Update page state",
        amazon_state["category"] == "Smartphones"
        and amazon_state["brand"] == "Samsung"
    )

    set_page_state(
        state,
        "flipkart",
        {"category": "Laptops"}
    )

    check(
        "Independent dashboard states",
        get_page_state(state, "amazon")["category"]
        == "Smartphones"
        and get_page_state(state, "flipkart")["category"]
        == "Laptops"
    )

    copied_state = get_page_state(
        state,
        "amazon"
    )

    copied_state["category"] = "Headphones"

    check(
        "Page state copy protection",
        get_page_state(state, "amazon")["category"]
        == "Smartphones"
    )


    # ======================================
    # FILTER STATE MANAGEMENT
    # ======================================

    draft_filters = {
        "platform": "Amazon",
        "category": "Smartphones",
        "brand": "Samsung",
        "rating": 5,
        "start_date": date(2026, 1, 1)
    }

    applied_filters = {
        "platform": "Amazon",
        "category": "Smartphones",
        "brand": None,
        "rating": None,
        "start_date": date(2026, 1, 1)
    }

    save_filter_state(
        state,
        "amazon",
        draft_filters,
        applied_filters
    )

    saved_filters = get_filter_state(
        state,
        "amazon"
    )

    check(
        "Draft filter persistence",
        saved_filters["draft_filters"]
        == draft_filters
    )

    check(
        "Applied filter persistence",
        saved_filters["applied_filters"]
        == applied_filters
    )

    check(
        "Draft and applied filter separation",
        saved_filters["draft_filters"]
        != saved_filters["applied_filters"]
    )

    save_filter_state(
        state,
        "flipkart",
        {"platform": "Flipkart"},
        {"platform": "Flipkart"}
    )

    check(
        "Independent platform filter states",
        get_filter_state(
            state,
            "amazon"
        )["draft_filters"]["platform"] == "Amazon"
        and get_filter_state(
            state,
            "flipkart"
        )["draft_filters"]["platform"] == "Flipkart"
    )

    draft_filters["brand"] = "Apple"

    check(
        "Filter state copy protection",
        get_filter_state(
            state,
            "amazon"
        )["draft_filters"]["brand"] == "Samsung"
    )

    reset_filter_state(
        state,
        "amazon"
    )

    reset_filters = get_filter_state(
        state,
        "amazon"
    )

    check(
        "Filter state reset",
        reset_filters["draft_filters"] == {}
        and reset_filters["applied_filters"] == {}
        and get_page_state(
            state,
            "amazon"
        )["category"] == "Smartphones"
        and get_filter_state(
            state,
            "flipkart"
        )["draft_filters"]["platform"] == "Flipkart"
    )

    reset_page_state(
        state,
        "amazon"
    )

    check(
        "Individual page state reset",
        get_page_state(state, "amazon") == {}
        and get_page_state(state, "flipkart") != {}
    )


    # ======================================
    # USER PREFERENCES
    # ======================================

    update_preferences(
        state,
        theme="dark",
        default_platform="Amazon",
        rows_per_page=50,
        show_ai_insights=False
    )

    preferences = get_preferences(state)

    check(
        "User preferences update",
        preferences["theme"] == "dark"
        and preferences["default_platform"] == "Amazon"
        and preferences["rows_per_page"] == 50
        and preferences["show_ai_insights"] is False
    )

    preferences["theme"] = "light"

    check(
        "Preferences copy protection",
        get_preferences(state)["theme"] == "dark"
    )

    try:

        update_preferences(
            state,
            invalid_preference=True
        )

        check(
            "Unknown preference validation",
            False
        )

    except ValueError:

        check(
            "Unknown preference validation",
            True
        )


    # ======================================
    # ACTIVITY HISTORY
    # ======================================

    record_activity(
        state,
        "Page visited",
        "Amazon Analytics"
    )

    history = get_activity_history(state)

    check(
        "Activity history recording",
        len(history) == 1
        and history[0]["action"] == "Page visited"
        and history[0]["page"] == "Amazon Analytics"
        and "timestamp" in history[0]
    )

    for number in range(110):

        record_activity(
            state,
            f"Test Activity {number}",
            "Audit"
        )

    check(
        "Activity history limit",
        len(get_activity_history(state)) == 100
        and get_activity_history(state)[-1]["action"]
        == "Test Activity 109"
    )


    # ======================================
    # AUTHENTICATION CLEARANCE
    # ======================================

    clear_authentication(state)

    check(
        "Authentication clearance",
        not is_authenticated(state)
        and get_authentication(state)["role"]
        == "guest"
        and get_activity_history(state) == []
        and get_session(state)["page_states"] == {}
    )


    # ======================================
    # COMPLETE SESSION RESET
    # ======================================

    reset_session(state)

    new_session = get_session(state)

    check(
        "Complete session reset",
        new_session["session_id"] != original_id
        and new_session["page_states"] == {}
        and new_session["activity_history"] == []
        and not is_authenticated(state)
    )

    check(
        "Default preferences restored",
        get_preferences(state)["theme"] == "system"
        and get_preferences(state)["rows_per_page"] == 25
        and get_preferences(state)["default_platform"]
        == "All Platforms"
        and get_preferences(state)["show_ai_insights"]
        is True
    )


    # ======================================
    # AUDIT SUMMARY
    # ======================================

    print("-" * 70)

    print(f"Total Tests : {passed + failed}")
    print(f"Passed Tests: {passed}")
    print(f"Failed Tests: {failed}")

    print("-" * 70)

    if failed == 0:

        print(
            "FINAL RESULT: ALL SESSION TESTS PASSED"
        )

    else:

        print(
            "FINAL RESULT: SESSION AUDIT FAILED"
        )

    print("=" * 70)

    return 0 if failed == 0 else 1


if __name__ == "__main__":

    raise SystemExit(run_audit())
