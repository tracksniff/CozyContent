"""Campaign operations for Instantly API v2."""

from .activate_campaign import activate_campaign
from .add_campaign_variables import add_campaign_variables
from .count_launched_campaigns import count_launched_campaigns
from .create_campaign import create_campaign
from .delete_campaign import delete_campaign
from .duplicate_campaign import duplicate_campaign
from .export_campaign import export_campaign
from .get_campaign import get_campaign
from .get_campaign_sending_status import get_campaign_sending_status
from .list_campaigns import list_campaigns
from .pause_campaign import pause_campaign
from .search_campaigns_by_contact import search_campaigns_by_contact
from .update_campaign import update_campaign

__all__ = [
    "activate_campaign",
    "add_campaign_variables",
    "count_launched_campaigns",
    "create_campaign",
    "delete_campaign",
    "duplicate_campaign",
    "export_campaign",
    "get_campaign",
    "get_campaign_sending_status",
    "list_campaigns",
    "pause_campaign",
    "search_campaigns_by_contact",
    "update_campaign",
]
