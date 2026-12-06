"""Email / Unibox operations for Instantly API v2."""

from .delete_email import delete_email
from .forward_email import forward_email
from .get_email import get_email
from .get_unread_count import get_unread_count
from .list_emails import list_emails
from .mark_thread_as_read import mark_thread_as_read
from .reply_email import reply_email
from .send_test_email import send_test_email
from .update_email import update_email

__all__ = [
    "delete_email",
    "forward_email",
    "get_email",
    "get_unread_count",
    "list_emails",
    "mark_thread_as_read",
    "reply_email",
    "send_test_email",
    "update_email",
]
