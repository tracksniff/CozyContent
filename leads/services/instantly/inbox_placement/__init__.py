"""Inbox placement test and analytics operations for Instantly API v2."""

from .create_test import create_inbox_placement_test
from .delete_test import delete_inbox_placement_test
from .get_analytics import get_inbox_placement_analytics
from .get_deliverability_insights import get_deliverability_insights
from .get_esp_options import get_esp_options
from .get_stats_by_date import get_stats_by_date
from .get_stats_by_test import get_stats_by_test
from .get_test import get_inbox_placement_test
from .list_analytics import list_inbox_placement_analytics
from .list_tests import list_inbox_placement_tests
from .update_test import update_inbox_placement_test

__all__ = [
    "create_inbox_placement_test",
    "delete_inbox_placement_test",
    "get_deliverability_insights",
    "get_esp_options",
    "get_inbox_placement_analytics",
    "get_inbox_placement_test",
    "get_stats_by_date",
    "get_stats_by_test",
    "list_inbox_placement_analytics",
    "list_inbox_placement_tests",
    "update_inbox_placement_test",
]
