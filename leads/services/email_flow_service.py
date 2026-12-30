"""4-step outbound email flow specification, merge-tag rendering, and Instantly campaign builders.

Implements the Cosy Content `/leads/` outreach flow:
    - Email 1 (Day 1, delay 0): Introduce the preview (with A/B subject test)
    - Email 2 (Day 3, delay 2): Short nudge
    - Email 3 (Day 7, delay 4): Add value, reduce risk, and offer free audit
    - Email 4 (Day 12, delay 5): Break-up

Practical rules enforced by the builders:
    - Replies stop the sequence (`stop_on_reply=True`)
    - One link only (`{{preview_url}}`)
    - Plain-text delivery (`text_only=True`, `first_email_text_only=True`)
    - Open and click tracking disabled (`open_tracking=False`, `link_tracking=False`)
    - PECR-compliant identification and opt-out footer on every email
    - Stop-on-view support via a dedicated "Preview Viewed" subsequence (Steps 3-4)
"""

from __future__ import annotations

from dataclasses import dataclass
from html import escape
import re
from typing import Any, Literal

from django.conf import settings

from .instantly import campaigns, subsequences

SegmentType = Literal["website", "no_website", "unified"]

MERGE_TAGS = (
    "first_name",
    "business_name",
    "trade",
    "town",
    "preview_url",
    "issue",
)

DEFAULT_REGISTERED_ADDRESS = "62 Wilsden Avenue, Luton, Bedfordshire, LU1 5HP"

EMAIL_1_SUBJECT_A = "{{business_name}} website preview"
EMAIL_1_SUBJECT_B = "Quick idea for {{business_name}}"
EMAIL_2_SUBJECT = "Re: {{business_name}} website preview"
EMAIL_3_SUBJECT = "What you'd get with the new site"
EMAIL_4_SUBJECT = "Should I close this off?"

_EMAIL_1_OPENERS: dict[SegmentType, str] = {
    "website": "I was looking at {{trade}}s in {{town}} and noticed {{business_name}}'s website {{issue}}.",
    "no_website": "I was looking at {{trade}}s in {{town}} and {{issue}}.",
    "unified": "{{opening_line}}",
}

_EMAIL_1_TAIL = """I put together a preview of what a new site could look like for you:

{{preview_url}}

It's a mock-up using your business name and details, so you can see the idea before deciding anything. If you like it, it's £59/month with no upfront cost, or £349 to own it outright.

Worth a look?

Sam
Cosy Content"""

_EMAIL_2_BODY = """Hi {{first_name}},

Just checking you saw the preview I sent over:

{{preview_url}}

It takes about 30 seconds to look through on your phone. If it's not for you, no worries.

Sam"""

_EMAIL_3_BODY_WEBSITE = """Hi {{first_name}},

In case it helps, here's what's included with the {{trade}} site for {{business_name}}:

- Fast, mobile-friendly design with your phone number and quote request front and centre
- Local SEO set up so you can be found for {{trade}} searches in {{town}}
- Hosting, security, and up to 5 updates a month, all handled by us
- No contract. Cancel anytime on the monthly plan

Your preview is still live here: {{preview_url}}

If you'd rather see what's holding your current site back first, I can send you a free audit instead.

Sam"""

_EMAIL_3_BODY_NO_WEBSITE = """Hi {{first_name}},

In case it helps, here's what's included with the {{trade}} site for {{business_name}}:

- Fast, mobile-friendly design with your phone number and quote request front and centre
- Local SEO set up so you can be found for {{trade}} searches in {{town}}
- Hosting, security, and up to 5 updates a month, all handled by us
- No contract. Cancel anytime on the monthly plan

Your preview is still live here: {{preview_url}}

If you'd rather see how your business looks on Google right now first, I can send you a free audit instead.

Sam"""

_EMAIL_4_BODY = """Hi {{first_name}},

I haven't heard back, so I'll assume the timing isn't right and won't keep emailing.

Your preview will stay up for a few more days in case you change your mind: {{preview_url}}

If a better website is ever on your list, you know where to find me. All the best with the {{trade}} work in {{town}}.

Sam"""

_TAG_RE = re.compile(r"\{\{\s*([a-zA-Z0-9_]+)\s*\}\}")


@dataclass(frozen=True)
class EmailStepSpec:
    step_number: int
    day: int
    delay_days: int
    purpose: str
    subjects: tuple[str, ...]
    body_core: str
    footer: str

    @property
    def full_text(self) -> str:
        return f"{self.body_core}\n\n{self.footer}"

    @property
    def core_word_count(self) -> int:
        return len(self.body_core.split())

    def to_instantly_step(self, *, delay_override: int | None = None) -> dict[str, Any]:
        html_body = plain_to_instantly_html(self.full_text)
        return {
            "type": "email",
            "delay": self.delay_days if delay_override is None else delay_override,
            "variants": [
                {"subject": subject, "body": html_body}
                for subject in self.subjects
            ],
        }


def get_registered_address() -> str:
    """Return the configured PECR registered business address."""
    addr = (getattr(settings, "COSY_REGISTERED_ADDRESS", "") or "").strip()
    return addr or DEFAULT_REGISTERED_ADDRESS


def build_pecr_footer(registered_address: str | None = None) -> str:
    """Build the PECR identification + opt-out footer appended to every email."""
    address = (registered_address or "").strip() or get_registered_address()
    return (
        f"Sam Waihenya, Cosy Content Limited, {address}\n"
        'Not relevant? Reply "no" and I won\'t contact you again.'
    )


def plain_to_instantly_html(text: str) -> str:
    """Convert plain-text paragraphs into minimal HTML for Instantly's text_only editor.

    Avoids ``<a>`` tags, styles, and tracking markup so Instantly's ``text_only``
    sender outputs clean plain text with preserved paragraph breaks and a single
    bare ``{{preview_url}}`` link.
    """
    paragraphs = [p.strip() for p in text.strip().split("\n\n") if p.strip()]
    parts = []
    for para in paragraphs:
        lines = [escape(line) for line in para.splitlines()]
        parts.append(f"<p>{'<br>'.join(lines)}</p>")
    return "".join(parts)


def get_email_steps(
    *,
    segment: SegmentType = "website",
    registered_address: str | None = None,
) -> list[EmailStepSpec]:
    """Return the 4 ordered step definitions for the `/leads/` outreach flow."""
    opener = _EMAIL_1_OPENERS.get(segment, _EMAIL_1_OPENERS["website"])
    email_1_core = f"Hi {{{{first_name}}}},\n\n{opener}\n\n{_EMAIL_1_TAIL}"
    email_3_core = _EMAIL_3_BODY_NO_WEBSITE if segment == "no_website" else _EMAIL_3_BODY_WEBSITE
    footer = build_pecr_footer(registered_address)

    return [
        EmailStepSpec(
            step_number=1,
            day=1,
            delay_days=0,
            purpose="Introduce the preview",
            subjects=(EMAIL_1_SUBJECT_A, EMAIL_1_SUBJECT_B),
            body_core=email_1_core,
            footer=footer,
        ),
        EmailStepSpec(
            step_number=2,
            day=3,
            delay_days=2,
            purpose="Short nudge",
            subjects=(EMAIL_2_SUBJECT,),
            body_core=_EMAIL_2_BODY,
            footer=footer,
        ),
        EmailStepSpec(
            step_number=3,
            day=7,
            delay_days=4,
            purpose="Add value and reduce risk",
            subjects=(EMAIL_3_SUBJECT,),
            body_core=email_3_core,
            footer=footer,
        ),
        EmailStepSpec(
            step_number=4,
            day=12,
            delay_days=5,
            purpose="Break-up",
            subjects=(EMAIL_4_SUBJECT,),
            body_core=_EMAIL_4_BODY,
            footer=footer,
        ),
    ]


def build_outreach_sequence(
    *,
    segment: SegmentType = "website",
    registered_address: str | None = None,
) -> list[dict[str, Any]]:
    """Build the Instantly API v2 ``sequences`` payload for Emails 1-4."""
    steps = get_email_steps(segment=segment, registered_address=registered_address)
    return [{"steps": [step.to_instantly_step() for step in steps]}]


def build_viewed_subsequence_sequences(
    *,
    segment: SegmentType = "website",
    registered_address: str | None = None,
    step3_delay_days: int = 3,
    step4_delay_days: int = 5,
) -> list[dict[str, Any]]:
    """Build the Email 3 -> Email 4 sequence used when a prospect views their preview.

    Skipping Email 2 ("Just checking you saw the preview I sent over") avoids
    asking a redundant question once a real view has already been recorded.
    """
    steps = get_email_steps(segment=segment, registered_address=registered_address)
    step3 = steps[2].to_instantly_step(delay_override=step3_delay_days)
    step4 = steps[3].to_instantly_step(delay_override=step4_delay_days)
    return [{"steps": [step3, step4]}]


def default_campaign_options() -> dict[str, Any]:
    """Campaign settings enforcing deliverability, reply-stop, and plain-text rules."""
    return {
        "stop_on_reply": True,
        "stop_on_auto_reply": False,
        "open_tracking": False,
        "link_tracking": False,
        "text_only": True,
        "first_email_text_only": True,
        "daily_limit": getattr(settings, "OUTREACH_DAILY_LIMIT", 50),
        "email_gap": 9,
        "campaign_schedule": {
            "schedules": [
                {
                    "name": "UK Business Hours",
                    "timing": {"from": "09:00", "to": "17:00"},
                    "days": {
                        "0": False,
                        "1": True,
                        "2": True,
                        "3": True,
                        "4": True,
                        "5": True,
                        "6": False,
                    },
                    # Instantly API v2 rejects "Europe/London"; Europe/Isle_of_Man is the UK GMT/BST enum value.
                    "timezone": "Europe/Isle_of_Man",
                }
            ]
        },
    }


def render_merge_tags(template: str, variables: dict[str, str]) -> str:
    """Substitute ``{{tag}}`` placeholders using pipeline variable values."""
    return _TAG_RE.sub(lambda m: str(variables.get(m.group(1), m.group(0))), template)


def deploy_outreach_campaign(
    name: str,
    *,
    segment: SegmentType = "website",
    email_list: list[str] | None = None,
    daily_limit: int | None = None,
    registered_address: str | None = None,
    create_viewed_subsequence: bool = True,
) -> dict[str, Any]:
    """Create a 4-step Instantly campaign (and optional stop-on-view subsequence)."""
    opts = default_campaign_options()
    if daily_limit is not None:
        opts["daily_limit"] = daily_limit
    if email_list:
        opts["email_list"] = email_list

    campaign = campaigns.create_campaign(
        name=name,
        sequences=build_outreach_sequence(
            segment=segment,
            registered_address=registered_address,
        ),
        **opts,
    )

    campaign_id = campaign.get("id")
    if campaign_id:
        try:
            campaigns.add_campaign_variables(
                campaign_id,
                list(MERGE_TAGS) + ["opening_line", "has_website"],
            )
        except Exception:  # noqa: BLE001 — non-fatal metadata registration
            pass

    subsequence = None
    if create_viewed_subsequence and campaign_id:
        subsequence = deploy_viewed_subsequence(
            campaign_id,
            segment=segment,
            registered_address=registered_address,
        )

    return {"campaign": campaign, "viewed_subsequence": subsequence}


def apply_sequence_to_campaign(
    campaign_id: str,
    *,
    segment: SegmentType = "website",
    registered_address: str | None = None,
) -> dict[str, Any]:
    """Update an existing Instantly campaign with the 4-step sequence and deliverability flags."""
    return campaigns.update_campaign(
        campaign_id,
        sequences=build_outreach_sequence(
            segment=segment,
            registered_address=registered_address,
        ),
        stop_on_reply=True,
        open_tracking=False,
        link_tracking=False,
        text_only=True,
        first_email_text_only=True,
    )


def deploy_viewed_subsequence(
    parent_campaign_id: str,
    *,
    name: str = "Preview Viewed — Skip to Email 3",
    segment: SegmentType = "website",
    registered_address: str | None = None,
) -> dict[str, Any]:
    """Create the Email 3-4 Instantly subsequence used by stop-on-view."""
    return subsequences.create_subsequence(
        parent_campaign=parent_campaign_id,
        name=name,
        conditions={},
        sequences=build_viewed_subsequence_sequences(
            segment=segment,
            registered_address=registered_address,
        ),
    )
