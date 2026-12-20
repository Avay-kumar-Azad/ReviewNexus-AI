
"""
ReviewNexus AI
Professional Error Handling Components

Day 3 - Step 3.6.4
"""

import streamlit as st

from services.exceptions import (
    ReviewNexusError,
    DatabaseError,
    DatasetError,
    ValidationError,
    EmptyDataError,
    ModelError,
    GeminiAIError,
    AuthenticationError,
    AuthorizationError,
    ConfigurationError,
    ReportError,
    ServiceError,
    get_error_information
)

from services.logger_service import get_logger


logger = get_logger("ErrorHandler")


# ==========================================
# ERROR DISPLAY CONFIGURATION
# ==========================================

ERROR_CONFIG = {
    "RN-101": {
        "title": "Database Connection Unavailable",
        "icon": "🗄️",
        "level": "error",
        "suggestions": [
            "Check whether PostgreSQL is running.",
            "Verify the database configuration.",
            "Try again after restoring the connection."
        ]
    },

    "RN-201": {
        "title": "Dataset Processing Failed",
        "icon": "📂",
        "level": "error",
        "suggestions": [
            "Verify the dataset format.",
            "Check the required columns.",
            "Upload a valid dataset."
        ]
    },

    "RN-202": {
        "title": "Invalid Input",
        "icon": "⚠️",
        "level": "warning",
        "suggestions": [
            "Review the entered information.",
            "Correct the invalid values."
        ]
    },

    "RN-203": {
        "title": "No Data Available",
        "icon": "📊",
        "level": "info",
        "suggestions": [
            "Change the selected filters.",
            "Expand the selected date range.",
            "Check whether review data is available."
        ]
    },

    "RN-301": {
        "title": "Machine Learning Model Unavailable",
        "icon": "🧠",
        "level": "error",
        "suggestions": [
            "Verify that the trained model exists.",
            "Check the input dataset."
        ]
    },

    "RN-401": {
        "title": "AI Insights Temporarily Unavailable",
        "icon": "✨",
        "level": "warning",
        "suggestions": [
            "Check the internet connection.",
            "Verify the Gemini API configuration.",
            "Try again after some time."
        ]
    },

    "RN-501": {
        "title": "Authentication Failed",
        "icon": "🔐",
        "level": "error",
        "suggestions": [
            "Verify your login credentials.",
            "Try signing in again."
        ]
    },

    "RN-502": {
        "title": "Access Denied",
        "icon": "🔒",
        "level": "warning",
        "suggestions": [
            "Verify your account permissions.",
            "Contact the administrator if necessary."
        ]
    },

    "RN-601": {
        "title": "Configuration Error",
        "icon": "⚙️",
        "level": "error",
        "suggestions": [
            "Verify the application configuration.",
            "Contact the application administrator."
        ]
    },

    "RN-701": {
        "title": "Report Generation Failed",
        "icon": "📄",
        "level": "error",
        "suggestions": [
            "Verify that analytical data is available.",
            "Check the selected report options."
        ]
    },

    "RN-801": {
        "title": "Service Temporarily Unavailable",
        "icon": "🌐",
        "level": "warning",
        "suggestions": [
            "Check the service connection.",
            "Try again later."
        ]
    },

    "RN-999": {
        "title": "Unexpected Application Error",
        "icon": "⚠️",
        "level": "error",
        "suggestions": [
            "Try the operation again.",
            "Contact support if the problem continues."
        ]
    }
}


# ==========================================
# GET ERROR CONFIGURATION
# ==========================================

def get_error_config(error_code):

    return ERROR_CONFIG.get(
        error_code,
        ERROR_CONFIG["RN-999"]
    )


# ==========================================
# SAFE APPLICATION LOGGING
# ==========================================

def log_application_error(
    error,
    module="Application"
):

    information = get_error_information(error)

    level = get_error_config(
        information["error_code"]
    )["level"]

    log_message = (
        f"Module: {module} | "
        f"Code: {information['error_code']} | "
        f"Type: {information['error_type']}"
    )

    if level == "info":

        logger.info(log_message)

    elif level == "warning":

        logger.warning(log_message)

    else:

        logger.error(log_message)


# ==========================================
# DISPLAY ERROR MESSAGE
# ==========================================

def display_error_message(message, level):

    if level == "warning":

        st.warning(message)

    elif level == "info":

        st.info(message)

    elif level == "success":

        st.success(message)

    else:

        st.error(message)


# ==========================================
# MAIN ERROR PANEL
# ==========================================

def render_error_panel(
    error,
    module="Application",
    show_suggestions=True
):

    information = get_error_information(error)

    configuration = get_error_config(
        information["error_code"]
    )

    log_application_error(
        error,
        module
    )

    with st.container(border=True):

        st.subheader(
            f"{configuration['icon']} "
            f"{configuration['title']}"
        )

        display_error_message(
            information["message"],
            configuration["level"]
        )

        st.caption(
            f"Error Reference: "
            f"{information['error_code']}"
        )

        if show_suggestions:

            st.markdown("**Suggested Actions**")

            for suggestion in configuration[
                "suggestions"
            ]:

                st.markdown(f"- {suggestion}")

        if information["retryable"]:

            st.caption(
                "This operation may be retried "
                "after resolving the issue."
            )

    return information


# ==========================================
# REUSABLE DATABASE ERROR
# ==========================================

def render_database_error():

    return render_error_panel(
        DatabaseError(),
        module="Database"
    )


# ==========================================
# REUSABLE DATASET ERROR
# ==========================================

def render_dataset_error():

    return render_error_panel(
        DatasetError(),
        module="Dataset"
    )


# ==========================================
# REUSABLE VALIDATION ERROR
# ==========================================

def render_validation_error(message=None):

    return render_error_panel(
        ValidationError(message),
        module="Validation"
    )


# ==========================================
# REUSABLE EMPTY DATA STATE
# ==========================================

def render_no_data_error():

    return render_error_panel(
        EmptyDataError(),
        module="Analytics"
    )


# ==========================================
# REUSABLE ML ERROR
# ==========================================

def render_model_error():

    return render_error_panel(
        ModelError(),
        module="Machine Learning"
    )


# ==========================================
# REUSABLE AI ERROR
# ==========================================

def render_ai_error():

    return render_error_panel(
        GeminiAIError(),
        module="Gemini AI"
    )


# ==========================================
# REUSABLE AUTHENTICATION ERROR
# ==========================================

def render_authentication_error():

    return render_error_panel(
        AuthenticationError(),
        module="Authentication"
    )


# ==========================================
# REUSABLE AUTHORIZATION ERROR
# ==========================================

def render_authorization_error():

    return render_error_panel(
        AuthorizationError(),
        module="Authorization"
    )


# ==========================================
# REUSABLE CONFIGURATION ERROR
# ==========================================

def render_configuration_error():

    return render_error_panel(
        ConfigurationError(),
        module="Configuration"
    )


# ==========================================
# REUSABLE REPORT ERROR
# ==========================================

def render_report_error():

    return render_error_panel(
        ReportError(),
        module="Reports"
    )


# ==========================================
# REUSABLE SERVICE ERROR
# ==========================================

def render_service_error():

    return render_error_panel(
        ServiceError(),
        module="External Services"
    )


# ==========================================
# REUSABLE UNEXPECTED ERROR
# ==========================================

def render_unexpected_error(error):

    return render_error_panel(
        error,
        module="Application"
    )
