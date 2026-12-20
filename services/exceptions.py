
"""
ReviewNexus AI
Custom Application Exceptions

Day 3 - Step 3.6.2
"""


# ==========================================
# BASE APPLICATION EXCEPTION
# ==========================================

class ReviewNexusError(Exception):

    error_code = "RN-000"

    default_message = (
        "An unexpected application error occurred."
    )

    retryable = False

    def __init__(self, message=None):

        self.user_message = (
            message or self.default_message
        )

        super().__init__(self.user_message)

    def to_dict(self):

        return {
            "error_code": self.error_code,
            "error_type": self.__class__.__name__,
            "message": self.user_message,
            "retryable": self.retryable
        }


# ==========================================
# DATABASE EXCEPTION
# ==========================================

class DatabaseError(ReviewNexusError):

    error_code = "RN-101"

    default_message = (
        "Unable to connect to the database. "
        "Please try again."
    )

    retryable = True


# ==========================================
# DATASET EXCEPTION
# ==========================================

class DatasetError(ReviewNexusError):

    error_code = "RN-201"

    default_message = (
        "Unable to process the selected dataset. "
        "Please verify the file."
    )


# ==========================================
# VALIDATION EXCEPTION
# ==========================================

class ValidationError(ReviewNexusError):

    error_code = "RN-202"

    default_message = (
        "The provided information is invalid. "
        "Please check your input."
    )


# ==========================================
# EMPTY DATA EXCEPTION
# ==========================================

class EmptyDataError(DatasetError):

    error_code = "RN-203"

    default_message = (
        "No records are available for the "
        "selected criteria."
    )


# ==========================================
# MACHINE LEARNING EXCEPTION
# ==========================================

class ModelError(ReviewNexusError):

    error_code = "RN-301"

    default_message = (
        "The machine learning model could not "
        "complete the requested operation."
    )


# ==========================================
# GEMINI AI EXCEPTION
# ==========================================

class GeminiAIError(ReviewNexusError):

    error_code = "RN-401"

    default_message = (
        "AI insights are temporarily unavailable. "
        "Please try again later."
    )

    retryable = True


# ==========================================
# AUTHENTICATION EXCEPTION
# ==========================================

class AuthenticationError(ReviewNexusError):

    error_code = "RN-501"

    default_message = (
        "Authentication failed. "
        "Please verify your credentials."
    )


# ==========================================
# AUTHORIZATION EXCEPTION
# ==========================================

class AuthorizationError(ReviewNexusError):

    error_code = "RN-502"

    default_message = (
        "You do not have permission "
        "to perform this operation."
    )


# ==========================================
# CONFIGURATION EXCEPTION
# ==========================================

class ConfigurationError(ReviewNexusError):

    error_code = "RN-601"

    default_message = (
        "An application configuration "
        "issue was detected."
    )


# ==========================================
# REPORT GENERATION EXCEPTION
# ==========================================

class ReportError(ReviewNexusError):

    error_code = "RN-701"

    default_message = (
        "Unable to generate the requested report."
    )


# ==========================================
# EXTERNAL SERVICE EXCEPTION
# ==========================================

class ServiceError(ReviewNexusError):

    error_code = "RN-801"

    default_message = (
        "The requested service is temporarily "
        "unavailable."
    )

    retryable = True


# ==========================================
# SAFE ERROR INFORMATION
# ==========================================

def get_error_information(error):

    if isinstance(error, ReviewNexusError):

        return error.to_dict()

    # Never expose raw internal exception
    # messages to application users.

    return {
        "error_code": "RN-999",
        "error_type": "UnexpectedError",
        "message": (
            "Something went wrong. "
            "Please try again or contact support."
        ),
        "retryable": False
    }
