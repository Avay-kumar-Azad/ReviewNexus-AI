
"""
ReviewNexus AI
Streamlit Session Manager
"""

import streamlit as st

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
    update_last_activity,
    reset_session
)


class SessionManager:

    @staticmethod
    def initialize():

        return initialize_session(
            st.session_state
        )

    @staticmethod
    def get_session():

        return get_session(
            st.session_state
        )

    @staticmethod
    def get_page(page_key):

        return get_page_state(
            st.session_state,
            page_key
        )

    @staticmethod
    def set_page(page_key, values):

        set_page_state(
            st.session_state,
            page_key,
            values
        )

    @staticmethod
    def update_page(page_key, values):

        update_page_state(
            st.session_state,
            page_key,
            values
        )

    @staticmethod
    def reset_page(page_key):

        reset_page_state(
            st.session_state,
            page_key
        )

    @staticmethod
    def save_filters(
        page_key,
        draft_filters,
        applied_filters
    ):

        save_filter_state(
            st.session_state,
            page_key,
            draft_filters,
            applied_filters
        )

    @staticmethod
    def get_filters(page_key):

        return get_filter_state(
            st.session_state,
            page_key
        )

    @staticmethod
    def reset_filters(page_key):

        reset_filter_state(
            st.session_state,
            page_key
        )

    @staticmethod
    def get_preferences():

        return get_preferences(
            st.session_state
        )

    @staticmethod
    def update_preferences(**preferences):

        update_preferences(
            st.session_state,
            **preferences
        )

    @staticmethod
    def get_authentication():

        return get_authentication(
            st.session_state
        )

    @staticmethod
    def is_authenticated():

        return is_authenticated(
            st.session_state
        )

    @staticmethod
    def clear_authentication():

        clear_authentication(
            st.session_state
        )

    @staticmethod
    def log_activity(action, page=None):

        record_activity(
            st.session_state,
            action,
            page
        )

    @staticmethod
    def get_history():

        return get_activity_history(
            st.session_state
        )

    @staticmethod
    def touch():

        update_last_activity(
            st.session_state
        )

    @staticmethod
    def reset():

        return reset_session(
            st.session_state
        )
