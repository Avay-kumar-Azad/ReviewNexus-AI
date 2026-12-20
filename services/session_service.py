
"""
ReviewNexus AI
Centralized Session State Service

Day 3 - Step 3.5
"""

from copy import deepcopy
from datetime import datetime, timezone
from uuid import uuid4


SESSION_KEY = "reviewnexus_session"


def current_timestamp():

    return datetime.now(timezone.utc).isoformat()


# ==========================================
# DEFAULT SESSION STRUCTURE
# ==========================================

def create_default_session():

    return {
        "session_id": str(uuid4()),

        "created_at": current_timestamp(),

        "last_activity": current_timestamp(),

        "authentication": {
            "is_authenticated": False,
            "user_id": None,
            "username": None,
            "email": None,
            "role": "guest"
        },

        "preferences": {
            "theme": "system",
            "default_platform": "All Platforms",
            "rows_per_page": 25,
            "show_ai_insights": True
        },

        "page_states": {},

        "activity_history": []
    }


# ==========================================
# SESSION INITIALIZATION
# ==========================================

def initialize_session(state):

    if SESSION_KEY not in state:

        state[SESSION_KEY] = create_default_session()

    return state[SESSION_KEY]


def get_session(state):

    return initialize_session(state)


def update_last_activity(state):

    session = get_session(state)

    session["last_activity"] = current_timestamp()


# ==========================================
# PAGE-SPECIFIC STATE
# ==========================================

def get_page_state(state, page_key):

    session = get_session(state)

    page_states = session["page_states"]

    if page_key not in page_states:

        page_states[page_key] = {}

    return deepcopy(page_states[page_key])


def set_page_state(state, page_key, values):

    if not isinstance(values, dict):

        raise TypeError(
            "Page state must be a dictionary."
        )

    session = get_session(state)

    session["page_states"][page_key] = deepcopy(
        values
    )

    update_last_activity(state)


def update_page_state(state, page_key, values):

    if not isinstance(values, dict):

        raise TypeError(
            "Page state updates must be a dictionary."
        )

    existing = get_page_state(
        state,
        page_key
    )

    existing.update(
        deepcopy(values)
    )

    set_page_state(
        state,
        page_key,
        existing
    )


def reset_page_state(state, page_key):

    session = get_session(state)

    session["page_states"].pop(
        page_key,
        None
    )

    update_last_activity(state)


# ==========================================
# FILTER STATE MANAGEMENT
# ==========================================

def save_filter_state(
    state,
    page_key,
    draft_filters,
    applied_filters
):

    update_page_state(
        state,
        page_key,
        {
            "draft_filters": deepcopy(
                draft_filters
            ),

            "applied_filters": deepcopy(
                applied_filters
            )
        }
    )


def get_filter_state(state, page_key):

    page_state = get_page_state(
        state,
        page_key
    )

    return {
        "draft_filters": page_state.get(
            "draft_filters",
            {}
        ),

        "applied_filters": page_state.get(
            "applied_filters",
            {}
        )
    }


def reset_filter_state(state, page_key):

    page_state = get_page_state(
        state,
        page_key
    )

    page_state.pop(
        "draft_filters",
        None
    )

    page_state.pop(
        "applied_filters",
        None
    )

    set_page_state(
        state,
        page_key,
        page_state
    )


# ==========================================
# USER PREFERENCES
# ==========================================

def get_preferences(state):

    session = get_session(state)

    return deepcopy(
        session["preferences"]
    )


def update_preferences(state, **preferences):

    session = get_session(state)

    current = session["preferences"]

    for key in preferences:

        if key not in current:

            raise ValueError(
                f"Unknown preference: {key}"
            )

    current.update(
        deepcopy(preferences)
    )

    update_last_activity(state)


# ==========================================
# AUTHENTICATION SESSION FOUNDATION
# ==========================================

def get_authentication(state):

    session = get_session(state)

    return deepcopy(
        session["authentication"]
    )


def is_authenticated(state):

    authentication = get_authentication(
        state
    )

    return authentication["is_authenticated"]


def clear_authentication(state):

    session = get_session(state)

    session["authentication"] = {
        "is_authenticated": False,
        "user_id": None,
        "username": None,
        "email": None,
        "role": "guest"
    }

    session["page_states"].clear()

    session["activity_history"].clear()

    update_last_activity(state)


# ==========================================
# ACTIVITY HISTORY
# ==========================================

def record_activity(
    state,
    action,
    page=None
):

    session = get_session(state)

    activity = {
        "action": str(action),
        "page": page,
        "timestamp": current_timestamp()
    }

    session["activity_history"].append(
        activity
    )

    # Keep only the latest 100 activities.

    session["activity_history"] = (
        session["activity_history"][-100:]
    )

    update_last_activity(state)


def get_activity_history(state):

    session = get_session(state)

    return deepcopy(
        session["activity_history"]
    )


# ==========================================
# COMPLETE SESSION RESET
# ==========================================

def reset_session(state):

    state[SESSION_KEY] = (
        create_default_session()
    )

    return state[SESSION_KEY]
