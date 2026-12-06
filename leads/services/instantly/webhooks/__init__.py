"""Webhook operations for Instantly API v2."""

from .create_webhook import create_webhook
from .delete_webhook import delete_webhook
from .get_webhook import get_webhook
from .get_webhook_aggregates import get_webhook_aggregates
from .list_webhook_event_types import list_webhook_event_types
from .list_webhooks import list_webhooks
from .resume_webhook import resume_webhook
from .test_webhook import test_webhook
from .update_webhook import update_webhook

__all__ = [
    "create_webhook",
    "delete_webhook",
    "get_webhook",
    "get_webhook_aggregates",
    "list_webhook_event_types",
    "list_webhooks",
    "resume_webhook",
    "test_webhook",
    "update_webhook",
]
