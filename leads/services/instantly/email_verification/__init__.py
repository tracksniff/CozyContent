"""Email verification operations for Instantly API v2."""

from .get_email_verification_status import get_email_verification_status
from .verify_email import verify_email

__all__ = [
    "get_email_verification_status",
    "verify_email",
]
