import json
from datetime import timedelta
from unittest.mock import MagicMock, patch

from django.test import Client, TestCase, override_settings
from django.utils import timezone

from .models import Business, OutreachQueue, WebsitePreview
from .services.email_scraper_service import filter_and_rank_emails, is_usable_email
from .services.instantly_service import (
    LeadUploadResult,
    add_lead_to_campaign,
    add_leads_to_campaign,
)
from .services.scoring_service import calculate_outdated_score
from .tasks import (
    _enqueue_outreach,
    process_outreach_queue,
    reset_stuck_sending_outreach,
)


def _make_business(**overrides) -> Business:
    defaults = {
        "name": "Acme Plumbing",
        "category": "plumbing",
        "location": "Luton",
        "email": "info@acmeplumbing.co.uk",
        "website": "https://acmeplumbing.co.uk",
        "has_website": True,
        "pagespeed_mobile_performance": 35,
        "is_outdated": True,
    }
    defaults.update(overrides)
    return Business.objects.create(**defaults)


def _make_preview(business: Business, days_remaining: int = 30) -> WebsitePreview:
    return WebsitePreview.objects.create(
        business=business,
        slug=f"preview-{business.pk}",
        template_key="plumbing",
        business_name=business.name,
        town=business.location,
        trade="plumber",
        service_area=business.location,
        rendered_html="<html></html>",
        expires_at=timezone.now() + timedelta(days=days_remaining),
    )


class InstantlyServiceTests(TestCase):
    @override_settings(OUTREACH_PREVIEW_EXTEND_DAYS=30)
    @patch.dict("os.environ", {"INSTANTLY_API_KEY": "k", "INSTANTLY_CAMPAIGN_ID": "c"})
    @patch("leads.services.instantly_service.requests.post")
    def test_upload_success_sets_timestamp_and_extends_preview(self, mock_post):
        biz = _make_business()
        preview = _make_preview(biz, days_remaining=15)

        resp = MagicMock()
        resp.status_code = 200
        resp.json.return_value = {
            "leads_uploaded": 1,
            "created_leads": [{"id": "1", "email": biz.email, "index": 0}],
        }
        mock_post.return_value = resp

        res = add_lead_to_campaign(biz)
        self.assertEqual(res.status, "uploaded")

        biz.refresh_from_db()
        preview.refresh_from_db()
        self.assertIsNotNone(biz.instantly_added_at)
        self.assertGreater(preview.expires_at, timezone.now() + timedelta(days=28))

    @patch.dict("os.environ", {"INSTANTLY_API_KEY": "k", "INSTANTLY_CAMPAIGN_ID": "c"})
    @patch("leads.services.instantly_service.requests.post")
    def test_duplicate_treated_as_sent_equivalent(self, mock_post):
        biz = _make_business()
        _make_preview(biz, days_remaining=25)

        resp = MagicMock()
        resp.status_code = 200
        resp.json.return_value = {
            "leads_uploaded": 0,
            "duplicated_leads": 1,
            "skipped_count": 1,
            "in_blocklist": 0,
            "invalid_email_count": 0,
            "incomplete_count": 0,
            "created_leads": [],
        }
        mock_post.return_value = resp

        res = add_lead_to_campaign(biz)
        self.assertEqual(res.status, "duplicate")
        self.assertTrue(res.is_sent_equivalent)

    @patch.dict("os.environ", {"INSTANTLY_API_KEY": "k", "INSTANTLY_CAMPAIGN_ID": "c"})
    @patch("leads.services.instantly_service.requests.post")
    def test_blocklisted_classified_as_blocklisted(self, mock_post):
        biz = _make_business()
        _make_preview(biz, days_remaining=25)

        resp = MagicMock()
        resp.status_code = 200
        resp.json.return_value = {
            "leads_uploaded": 0,
            "in_blocklist": 1,
            "duplicated_leads": 0,
            "skipped_count": 0,
            "invalid_email_count": 0,
            "incomplete_count": 0,
            "created_leads": [],
        }
        mock_post.return_value = resp

        res = add_lead_to_campaign(biz)
        self.assertEqual(res.status, "blocklisted")

    @patch.dict("os.environ", {"INSTANTLY_API_KEY": "k", "INSTANTLY_CAMPAIGN_ID": "c"})
    @patch("leads.services.instantly_service.time.sleep")
    @patch("leads.services.instantly_service.requests.post")
    def test_transient_500_returns_retry(self, mock_post, _mock_sleep):
        biz = _make_business()
        _make_preview(biz, days_remaining=25)

        resp = MagicMock()
        resp.status_code = 503
        resp.text = "Service Unavailable"
        mock_post.return_value = resp

        res = add_lead_to_campaign(biz)
        self.assertEqual(res.status, "retry")

    @patch.dict("os.environ", {"INSTANTLY_API_KEY": "k", "INSTANTLY_CAMPAIGN_ID": "c"})
    @patch("leads.services.instantly_service.build_preview")
    @patch("leads.services.instantly_service.requests.post")
    def test_expiring_preview_refreshed_before_upload(self, mock_post, mock_build):
        biz = _make_business()
        old_preview = _make_preview(biz, days_remaining=5)

        def refresh(_biz):
            old_preview.expires_at = timezone.now() + timedelta(days=30)
            old_preview.save()
            return old_preview

        mock_build.side_effect = refresh

        resp = MagicMock()
        resp.status_code = 200
        resp.json.return_value = {
            "leads_uploaded": 1,
            "created_leads": [{"id": "1", "email": biz.email, "index": 0}],
        }
        mock_post.return_value = resp

        res = add_lead_to_campaign(biz)
        self.assertEqual(res.status, "uploaded")
        mock_build.assert_called_once_with(biz)

    @patch.dict("os.environ", {"INSTANTLY_API_KEY": "k", "INSTANTLY_CAMPAIGN_ID": "c"})
    @patch("leads.services.instantly_service.requests.post")
    def test_bulk_upload_mixed_batch_resolves_per_lead(self, mock_post):
        biz1 = _make_business(name="One", email="one@one.co.uk")
        biz2 = _make_business(name="Two", email="two@two.co.uk")
        _make_preview(biz1, days_remaining=25)
        _make_preview(biz2, days_remaining=25)

        bulk_resp = MagicMock()
        bulk_resp.status_code = 200
        bulk_resp.json.return_value = {
            "leads_uploaded": 1,
            "in_blocklist": 1,
            "duplicated_leads": 0,
            "skipped_count": 0,
            "invalid_email_count": 0,
            "incomplete_count": 0,
            "created_leads": [{"id": "1", "email": biz1.email, "index": 0}],
        }
        mock_post.return_value = bulk_resp

        results = add_leads_to_campaign([biz1, biz2])
        self.assertEqual(results[biz1.pk].status, "uploaded")
        self.assertEqual(results[biz2.pk].status, "blocklisted")


class OutreachQueueTests(TestCase):
    def test_enqueue_blocks_sent_and_do_not_contact(self):
        biz_sent = _make_business(name="Sent Biz", email="sent@biz.co.uk")
        OutreachQueue.objects.create(
            business=biz_sent,
            status=OutreachQueue.STATUS_SENT,
            sent_at=timezone.now(),
        )
        self.assertFalse(_enqueue_outreach(biz_sent, "re-audit"))

        biz_dnc = _make_business(
            name="Opted Out",
            email="dnc@biz.co.uk",
            do_not_contact=True,
            do_not_contact_reason="lead_unsubscribed",
        )
        self.assertFalse(_enqueue_outreach(biz_dnc, "audit"))

    @override_settings(OUTREACH_STALE_SENDING_MINUTES=15)
    def test_reset_stuck_sending_outreach(self):
        biz = _make_business()
        entry = OutreachQueue.objects.create(
            business=biz,
            status=OutreachQueue.STATUS_SENDING,
            scheduled_at=timezone.now() - timedelta(minutes=30),
        )
        OutreachQueue.objects.filter(pk=entry.pk).update(
            updated_at=timezone.now() - timedelta(minutes=20)
        )

        res = reset_stuck_sending_outreach()
        self.assertEqual(res["reset"], 1)
        entry.refresh_from_db()
        self.assertEqual(entry.status, OutreachQueue.STATUS_QUEUED)

    @override_settings(OUTREACH_ENABLED=True, OUTREACH_DAILY_LIMIT=50, OUTREACH_MAX_ATTEMPTS=3)
    @patch("leads.tasks.add_leads_to_campaign")
    def test_retry_backoff_and_max_attempts(self, mock_upload):
        biz = _make_business()
        entry = OutreachQueue.objects.create(
            business=biz,
            status=OutreachQueue.STATUS_QUEUED,
            scheduled_at=timezone.now() - timedelta(minutes=1),
        )
        mock_upload.return_value = {
            biz.pk: LeadUploadResult("retry", "Instantly 503")
        }

        stats = process_outreach_queue()
        self.assertEqual(stats["retried"], 1)
        entry.refresh_from_db()
        self.assertEqual(entry.status, OutreachQueue.STATUS_QUEUED)
        self.assertEqual(entry.attempts, 1)
        self.assertGreater(entry.scheduled_at, timezone.now() + timedelta(minutes=10))

        # Exhaust attempts -> failed
        entry.attempts = 2
        entry.scheduled_at = timezone.now() - timedelta(minutes=1)
        entry.save()

        stats2 = process_outreach_queue()
        self.assertEqual(stats2["failed"], 1)
        entry.refresh_from_db()
        self.assertEqual(entry.status, OutreachQueue.STATUS_FAILED)
        self.assertEqual(entry.attempts, 3)

    @override_settings(OUTREACH_ENABLED=True, OUTREACH_DAILY_LIMIT=1)
    @patch("leads.tasks.add_leads_to_campaign")
    def test_daily_limit_counts_sent_and_in_flight(self, mock_upload):
        biz1 = _make_business(name="B1", email="b1@b1.co.uk")
        biz2 = _make_business(name="B2", email="b2@b2.co.uk")
        OutreachQueue.objects.create(
            business=biz1,
            status=OutreachQueue.STATUS_SENT,
            sent_at=timezone.now(),
        )
        OutreachQueue.objects.create(
            business=biz2,
            status=OutreachQueue.STATUS_QUEUED,
            scheduled_at=timezone.now() - timedelta(minutes=1),
        )

        stats = process_outreach_queue()
        self.assertTrue(stats.get("daily_limit_reached"))
        mock_upload.assert_not_called()


class WebhookTests(TestCase):
    @override_settings(INSTANTLY_WEBHOOK_SECRET="top-secret", DEBUG=False)
    def test_webhook_rejects_bad_secret_and_processes_opt_out(self):
        biz = _make_business(email="owner@acmeplumbing.co.uk")
        queued = OutreachQueue.objects.create(
            business=biz,
            status=OutreachQueue.STATUS_QUEUED,
            scheduled_at=timezone.now(),
        )
        client = Client()
        body = json.dumps({
            "event_type": "lead_unsubscribed",
            "lead_email": "owner@acmeplumbing.co.uk",
        })

        bad = client.post(
            "/webhooks/instantly/",
            data=body,
            content_type="application/json",
            HTTP_X_WEBHOOK_SECRET="wrong",
        )
        self.assertEqual(bad.status_code, 403)

        ok = client.post(
            "/webhooks/instantly/",
            data=body,
            content_type="application/json",
            HTTP_X_WEBHOOK_SECRET="top-secret",
        )
        self.assertEqual(ok.status_code, 200)
        self.assertEqual(ok.json()["updated_businesses"], 1)

        biz.refresh_from_db()
        queued.refresh_from_db()
        self.assertTrue(biz.do_not_contact)
        self.assertEqual(biz.do_not_contact_reason, "lead_unsubscribed")
        self.assertEqual(queued.status, OutreachQueue.STATUS_SKIPPED)


class EmailAndScoringHardeningTests(TestCase):
    def test_email_filtering_and_domain_ranking(self):
        self.assertFalse(is_usable_email("noreply@acme.co.uk"))
        self.assertFalse(is_usable_email("logo@2x.png"))
        self.assertFalse(is_usable_email("abc@sentry.wixpress.com"))
        self.assertFalse(is_usable_email("dev@example.com"))

        ranked = filter_and_rank_emails(
            [
                "agency@webbuilders.co.uk",
                "icon@2x.webp",
                "support@wixpress.com",
                "dave@acmeplumbing.co.uk",
                "info@acmeplumbing.co.uk",
            ],
            site_url="https://www.acmeplumbing.co.uk",
            mailto_emails={"info@acmeplumbing.co.uk"},
        )
        self.assertEqual(
            ranked,
            [
                "info@acmeplumbing.co.uk",
                "dave@acmeplumbing.co.uk",
                "agency@webbuilders.co.uk",
            ],
        )

    def test_csr_spa_not_flagged_outdated_from_empty_html(self):
        react_shell = """
        <!doctype html>
        <html>
        <head>
            <meta name="viewport" content="width=device-width, initial-scale=1">
            <meta name="description" content="Modern React plumbing site">
            <script type="module" src="/assets/index-abc123.js"></script>
        </head>
        <body>
            <div id="root"></div>
        </body>
        </html>
        """
        score, priority = calculate_outdated_score(
            url="https://modernplumber.co.uk",
            html=react_shell,
            mobile_pagespeed=92,
        )
        self.assertEqual(score, 0)
        self.assertEqual(priority, "none")


class InstantlyModularApiTests(TestCase):
    def test_registry_has_all_operations_and_unique_paths(self):
        from .services.instantly import OPERATIONS

        self.assertGreaterEqual(len(OPERATIONS), 140)
        for key in (
            "campaigns.create",
            "campaigns.list",
            "campaigns.get",
            "campaigns.update",
            "campaigns.activate",
            "campaigns.pause",
            "leads.create",
            "leads.add",
            "leads.list",
            "leads.get",
            "leads.update",
            "leads.delete",
            "accounts.list",
            "accounts.pause",
            "lead_lists.create",
            "subsequences.create",
            "emails.reply",
            "analytics.campaigns_overview",
            "webhooks.create",
            "block_list.download",
            "workspaces.current",
        ):
            self.assertIn(key, OPERATIONS)

    @patch.dict("os.environ", {"INSTANTLY_API_KEY": ""}, clear=False)
    def test_missing_api_key_raises_config_error(self):
        from .services.instantly import InstantlyConfigError, campaigns

        with self.assertRaises(InstantlyConfigError):
            campaigns.list_campaigns()

    @patch.dict("os.environ", {"INSTANTLY_API_KEY": "test-bearer-key"})
    @patch("leads.services.instantly.client.requests.request")
    def test_campaign_and_lead_operations_send_expected_requests(self, mock_req):
        from .services.instantly import campaigns, invoke_operation, leads as leads_api

        resp = MagicMock()
        resp.status_code = 200
        resp.text = '{"id": "camp-1", "name": "UK Trades"}'
        resp.json.return_value = {"id": "camp-1", "name": "UK Trades"}
        mock_req.return_value = resp

        created = campaigns.create_campaign("UK Trades", daily_limit=40)
        self.assertEqual(created["id"], "camp-1")
        _, kwargs = mock_req.call_args
        self.assertEqual(kwargs["method"], "POST")
        self.assertEqual(kwargs["url"], "https://api.instantly.ai/api/v2/campaigns")
        self.assertEqual(kwargs["headers"]["Authorization"], "Bearer test-bearer-key")
        self.assertEqual(kwargs["json"]["daily_limit"], 40)

        campaigns.update_campaign("camp-1", name="UK Trades v2", stop_on_reply=True)
        _, kwargs = mock_req.call_args
        self.assertEqual(kwargs["method"], "PATCH")
        self.assertEqual(kwargs["url"], "https://api.instantly.ai/api/v2/campaigns/camp-1")
        self.assertEqual(kwargs["json"], {"name": "UK Trades v2", "stop_on_reply": True})

        leads_api.update_lead("lead-9", first_name="Jane", custom_variables={"tier": "gold"})
        _, kwargs = mock_req.call_args
        self.assertEqual(kwargs["method"], "PATCH")
        self.assertEqual(kwargs["url"], "https://api.instantly.ai/api/v2/leads/lead-9")
        self.assertEqual(
            kwargs["json"],
            {"first_name": "Jane", "custom_variables": {"tier": "gold"}},
        )

        # Path segment encoding for emails containing '+'
        invoke_operation("accounts.get", {"email": "ops+1@cosycontent.com"})
        _, kwargs = mock_req.call_args
        self.assertEqual(kwargs["method"], "GET")
        self.assertEqual(
            kwargs["url"],
            "https://api.instantly.ai/api/v2/accounts/ops%2B1%40cosycontent.com",
        )

    @patch.dict("os.environ", {"INSTANTLY_API_KEY": "test-bearer-key"})
    @patch("leads.services.instantly.client.time.sleep")
    @patch("leads.services.instantly.client.requests.request")
    def test_client_retries_429_and_raises_api_error_on_400(self, mock_req, mock_sleep):
        from .services.instantly import InstantlyAPIError, campaigns

        rate_resp = MagicMock()
        rate_resp.status_code = 429
        rate_resp.headers = {"Retry-After": "1"}
        rate_resp.text = "Rate limit exceeded"

        ok_resp = MagicMock()
        ok_resp.status_code = 200
        ok_resp.text = '{"items": []}'
        ok_resp.json.return_value = {"items": []}

        mock_req.side_effect = [rate_resp, ok_resp]
        res = campaigns.list_campaigns()
        self.assertEqual(res, {"items": []})
        mock_sleep.assert_called_once()

        bad_resp = MagicMock()
        bad_resp.status_code = 400
        bad_resp.reason = "Bad Request"
        bad_resp.text = '{"message": "Invalid payload"}'
        bad_resp.json.return_value = {"message": "Invalid payload"}
        mock_req.side_effect = [bad_resp]

        with self.assertRaises(InstantlyAPIError) as ctx:
            campaigns.get_campaign("missing")
        self.assertEqual(ctx.exception.status_code, 400)


class InstantlyAdminViewsTests(TestCase):
    def setUp(self):
        from django.contrib.auth import get_user_model

        User = get_user_model()
        self.staff_user = User.objects.create_user(
            email="admin@cosycontent.com",
            password="strong-test-password-123",
            is_staff=True,
            is_superuser=True,
        )
        self.client = Client()

    def test_admin_leads_and_instantly_routes_require_staff(self):
        resp = self.client.get("/admin/leads/instantly/")
        self.assertEqual(resp.status_code, 302)
        self.assertIn("/admin/login/", resp.url)

    @patch.dict("os.environ", {"INSTANTLY_API_KEY": ""}, clear=False)
    def test_staff_can_render_admin_leads_and_all_instantly_pages(self):
        self.client.force_login(self.staff_user)
        for url in (
            "/admin/leads/",
            "/admin/leads/business/",
            "/admin/leads/outreachqueue/",
            "/admin/leads/websitepreview/",
            "/admin/leads/instantly/",
            "/admin/leads/instantly/email-flow/",
            "/admin/leads/instantly/campaigns/",
            "/admin/leads/instantly/campaigns/camp-test-1/",
            "/admin/leads/instantly/leads/",
            "/admin/leads/instantly/lead-lists/",
            "/admin/leads/instantly/accounts/",
            "/admin/leads/instantly/subsequences/",
            "/admin/leads/instantly/emails/",
            "/admin/leads/instantly/analytics/",
            "/admin/leads/instantly/organization/",
            "/admin/leads/instantly/webhooks/",
            "/admin/leads/instantly/growth/",
            "/admin/leads/instantly/workspace/",
            "/admin/leads/instantly/explorer/",
        ):
            resp = self.client.get(url)
            self.assertEqual(resp.status_code, 200, f"Failed rendering {url}")

    @patch.dict("os.environ", {"INSTANTLY_API_KEY": "test-key"})
    @patch("leads.services.instantly.client.requests.request")
    def test_api_execute_endpoint_runs_operation(self, mock_req):
        self.client.force_login(self.staff_user)
        ok_resp = MagicMock()
        ok_resp.status_code = 200
        ok_resp.text = '{"items": [{"id": "c1", "name": "Test Camp"}]}'
        ok_resp.json.return_value = {"items": [{"id": "c1", "name": "Test Camp"}]}
        mock_req.return_value = ok_resp

        resp = self.client.post(
            "/admin/leads/instantly/api/execute/",
            data=json.dumps({"operation": "campaigns.list", "params": {"limit": 10}}),
            content_type="application/json",
        )
        self.assertEqual(resp.status_code, 200)
        payload = resp.json()
        self.assertTrue(payload["ok"])
        self.assertEqual(payload["data"]["items"][0]["id"], "c1")

    @patch.dict("os.environ", {"INSTANTLY_API_KEY": "test-key"})
    @patch("leads.services.instantly_service.requests.post")
    def test_push_businesses_endpoint_uses_selected_campaign_id(self, mock_post):
        self.client.force_login(self.staff_user)
        biz = _make_business(email="owner@lutonplumb.co.uk")
        _make_preview(biz, days_remaining=25)

        resp_api = MagicMock()
        resp_api.status_code = 200
        resp_api.json.return_value = {
            "leads_uploaded": 1,
            "created_leads": [{"id": "l1", "email": biz.email, "index": 0}],
        }
        mock_post.return_value = resp_api

        resp = self.client.post(
            "/admin/leads/instantly/api/push-businesses/",
            data=json.dumps({
                "business_ids": [biz.pk],
                "campaign_id": "custom-camp-99",
                "require_preview": True,
            }),
            content_type="application/json",
        )
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertTrue(data["ok"])
        self.assertEqual(data["results"][str(biz.pk)]["status"], "uploaded")
        _, kwargs = mock_post.call_args
        self.assertEqual(kwargs["json"]["campaign_id"], "custom-camp-99")

    def test_push_businesses_rejects_oversized_batch(self):
        self.client.force_login(self.staff_user)
        resp = self.client.post(
            "/admin/leads/instantly/api/push-businesses/",
            data=json.dumps({"business_ids": list(range(1, 105))}),
            content_type="application/json",
        )
        self.assertEqual(resp.status_code, 400)
        self.assertFalse(resp.json()["ok"])


class SecurityHardeningTests(TestCase):
    @patch("leads.services.email_scraper_service.requests.get")
    def test_email_scraper_blocks_loopback_and_metadata_ssrf(self, mock_get):
        from .services.email_scraper_service import extract_emails_from_url

        self.assertEqual(extract_emails_from_url("http://127.0.0.1:8000/admin"), [])
        self.assertEqual(extract_emails_from_url("http://169.254.169.254/latest/meta-data/"), [])
        self.assertEqual(extract_emails_from_url("http://localhost/secret"), [])
        mock_get.assert_not_called()

    def test_instantly_client_repr_masks_api_key(self):
        from .services.instantly import InstantlyClient

        client = InstantlyClient(api_key="super-secret-live-key")
        self.assertNotIn("super-secret-live-key", repr(client))
        self.assertIn("***", repr(client))

    @override_settings(INSTANTLY_WEBHOOK_SECRET="top-secret", DEBUG=False)
    def test_webhook_rejects_oversized_event_batch(self):
        client = Client()
        body = json.dumps([{"event_type": "lead_unsubscribed", "lead_email": "a@b.co.uk"}] * 501)
        resp = client.post(
            "/webhooks/instantly/",
            data=body,
            content_type="application/json",
            HTTP_X_WEBHOOK_SECRET="top-secret",
        )
        self.assertEqual(resp.status_code, 400)


class EmailFlowSequenceTests(TestCase):
    def test_4_step_sequence_copy_timing_word_count_pecr_and_single_link(self):
        from .services.email_flow_service import (
            build_outreach_sequence,
            build_viewed_subsequence_sequences,
            default_campaign_options,
            get_email_steps,
        )

        steps = get_email_steps(
            segment="website",
            registered_address="62 Wilsden Avenue, Luton, LU1 5HP",
        )
        self.assertEqual([s.day for s in steps], [1, 3, 7, 12])
        self.assertEqual([s.delay_days for s in steps], [0, 2, 4, 5])
        self.assertEqual(
            steps[0].subjects,
            ("{{business_name}} website preview", "Quick idea for {{business_name}}"),
        )
        self.assertEqual(steps[1].subjects, ("Re: {{business_name}} website preview",))
        self.assertEqual(steps[2].subjects, ("What you'd get with the new site",))
        self.assertEqual(steps[3].subjects, ("Should I close this off?",))

        # Keep Email 1 under ~90 words (excluding footer)
        self.assertLess(steps[0].core_word_count, 90)

        for step in steps:
            self.assertIn("Sam Waihenya, Cosy Content Limited, 62 Wilsden Avenue, Luton, LU1 5HP", step.full_text)
            self.assertIn('Not relevant? Reply "no" and I won\'t contact you again.', step.full_text)
            # Single link only: only {{preview_url}}, no http(s) links or <a> tags
            self.assertEqual(step.full_text.count("{{preview_url}}"), 1)
            self.assertNotIn("http://", step.full_text)
            self.assertNotIn("https://", step.full_text)

        seq = build_outreach_sequence(segment="website")
        self.assertEqual(len(seq[0]["steps"]), 4)
        for inst_step in seq[0]["steps"]:
            for variant in inst_step["variants"]:
                self.assertNotIn("<a ", variant["body"].lower())

        viewed_seq = build_viewed_subsequence_sequences()
        self.assertEqual(len(viewed_seq[0]["steps"]), 2)
        self.assertEqual(viewed_seq[0]["steps"][0]["variants"][0]["subject"], "What you'd get with the new site")
        self.assertEqual(viewed_seq[0]["steps"][1]["variants"][0]["subject"], "Should I close this off?")

        opts = default_campaign_options()
        self.assertTrue(opts["stop_on_reply"])
        self.assertFalse(opts["open_tracking"])
        self.assertFalse(opts["link_tracking"])
        self.assertTrue(opts["text_only"])
        self.assertTrue(opts["first_email_text_only"])

    @patch.dict("os.environ", {"INSTANTLY_API_KEY": "test-key"})
    @patch("leads.services.instantly.client.requests.request")
    def test_deploy_outreach_campaign_creates_campaign_vars_and_subsequence(self, mock_req):
        from .services.email_flow_service import deploy_outreach_campaign

        camp_resp = MagicMock(status_code=200, text='{"id": "camp-new"}')
        camp_resp.json.return_value = {"id": "camp-new", "name": "Trade Flow"}
        vars_resp = MagicMock(status_code=200, text='{"ok": true}')
        vars_resp.json.return_value = {"ok": True}
        sub_resp = MagicMock(status_code=200, text='{"id": "sub-viewed"}')
        sub_resp.json.return_value = {"id": "sub-viewed", "name": "Preview Viewed"}

        mock_req.side_effect = [camp_resp, vars_resp, sub_resp]

        res = deploy_outreach_campaign("Trade Flow", email_list=["sam@cosycontent.com"])
        self.assertEqual(res["campaign"]["id"], "camp-new")
        self.assertEqual(res["viewed_subsequence"]["id"], "sub-viewed")

        camp_payload = mock_req.call_args_list[0].kwargs["json"]
        self.assertTrue(camp_payload["stop_on_reply"])
        self.assertFalse(camp_payload["open_tracking"])
        self.assertFalse(camp_payload["link_tracking"])
        self.assertTrue(camp_payload["text_only"])
        self.assertEqual(len(camp_payload["sequences"][0]["steps"]), 4)


class LeadMergeTagsAndIssueTests(TestCase):
    def test_detect_primary_issue_and_merge_variables(self):
        from .services.instantly_service import build_lead_merge_variables
        from .services.scoring_service import detect_primary_issue

        self.assertEqual(
            detect_primary_issue(url="http://acme.co.uk", html="<html></html>", mobile_pagespeed=40),
            "isn't secure (no HTTPS)",
        )
        self.assertEqual(
            detect_primary_issue(url="https://acme.co.uk", html="<html><body>Hi</body></html>", mobile_pagespeed=32),
            "doesn't load properly on a phone",
        )
        self.assertEqual(
            detect_primary_issue(
                url="https://acme.co.uk",
                html='<html><head><meta name="viewport" content="width=device-width"></head><body><h1>Plumbing</h1></body></html>',
                mobile_pagespeed=88,
                mobile_seo=55,
                trade="plumber",
                town="Luton",
            ),
            "doesn't show up on Google for plumber searches in Luton",
        )
        self.assertEqual(
            detect_primary_issue(has_website=False, business_name="No Site Roofing"),
            "I couldn't find a website for No Site Roofing",
        )

        biz = _make_business(
            name="Dave's Plumbing",
            first_name="Dave",
            category="plumbing",
            location="Luton",
            website="http://davesplumbing.co.uk",
            audit_issue="isn't secure (no HTTPS)",
        )
        variables = build_lead_merge_variables(biz, "https://preview.cosycontent.com/daves-plumbing-luton")
        self.assertEqual(variables["first_name"], "Dave")
        self.assertEqual(variables["business_name"], "Dave's Plumbing")
        self.assertEqual(variables["trade"], "plumber")
        self.assertEqual(variables["town"], "Luton")
        self.assertEqual(variables["preview_url"], "https://preview.cosycontent.com/daves-plumbing-luton")
        self.assertEqual(variables["issue"], "isn't secure (no HTTPS)")

    @patch.dict(
        "os.environ",
        {
            "INSTANTLY_API_KEY": "k",
            "INSTANTLY_CAMPAIGN_ID": "camp-web",
            "INSTANTLY_NO_WEBSITE_CAMPAIGN_ID": "camp-noweb",
        },
    )
    @patch("leads.services.instantly_service.requests.post")
    def test_no_website_lead_routes_and_captures_instantly_ids(self, mock_post):
        biz = _make_business(
            name="No Web Locksmiths",
            category="locksmiths",
            location="Bedford",
            email="keys@noweblock.co.uk",
            website=None,
            has_website=False,
            pagespeed_mobile_performance=None,
        )
        _make_preview(biz, days_remaining=25)

        resp = MagicMock(status_code=200)
        resp.json.return_value = {
            "leads_uploaded": 1,
            "created_leads": [{"id": "lead-uuid-77", "email": biz.email, "index": 0}],
        }
        mock_post.return_value = resp

        res = add_lead_to_campaign(biz)
        self.assertEqual(res.status, "uploaded")

        biz.refresh_from_db()
        self.assertEqual(biz.instantly_lead_id, "lead-uuid-77")
        self.assertEqual(biz.instantly_campaign_id, "camp-noweb")

        payload = mock_post.call_args.kwargs["json"]
        self.assertEqual(payload["campaign_id"], "camp-noweb")
        lead_vars = payload["leads"][0]["custom_variables"]
        self.assertEqual(lead_vars["first_name"], "there")
        self.assertEqual(lead_vars["trade"], "locksmith")
        self.assertEqual(lead_vars["issue"], "I couldn't find a website for No Web Locksmiths")


class StopOnViewAndWebhookTests(TestCase):
    @patch("leads.tasks.handle_preview_viewed.delay")
    def test_preview_detail_triggers_stop_on_view_only_for_real_prospect(self, mock_delay):
        biz = _make_business(instantly_added_at=timezone.now())
        preview = _make_preview(biz)
        client = Client()

        # Bot UA is ignored
        bot_resp = client.get(f"/{preview.slug}/", HTTP_USER_AGENT="Mozilla/5.0 (compatible; Googlebot/2.1)")
        self.assertEqual(bot_resp.status_code, 200)
        mock_delay.assert_not_called()

        # Prefetch header is ignored
        pref_resp = client.get(f"/{preview.slug}/", HTTP_USER_AGENT="Mozilla/5.0", HTTP_SEC_PURPOSE="prefetch")
        self.assertEqual(pref_resp.status_code, 200)
        mock_delay.assert_not_called()

        # Real browser triggers handle_preview_viewed and sets first_viewed_at
        real_resp = client.get(f"/{preview.slug}/", HTTP_USER_AGENT="Mozilla/5.0 (iPhone; CPU iPhone OS 17_0)")
        self.assertEqual(real_resp.status_code, 200)
        mock_delay.assert_called_once_with(preview.pk)
        preview.refresh_from_db()
        self.assertIsNotNone(preview.first_viewed_at)

    @patch.dict("os.environ", {"INSTANTLY_API_KEY": "k", "INSTANTLY_VIEWED_SUBSEQUENCE_ID": "sub-e3"})
    @patch("leads.services.instantly_service.instantly_leads_api.move_lead_subsequence")
    def test_handle_preview_viewed_moves_to_email3_subsequence_idempotently(self, mock_move):
        from .tasks import handle_preview_viewed

        biz = _make_business(
            instantly_added_at=timezone.now(),
            instantly_lead_id="lead-123",
            instantly_campaign_id="camp-1",
        )
        preview = _make_preview(biz)

        res1 = handle_preview_viewed(preview.pk)
        self.assertEqual(res1["status"], "moved_subsequence")
        mock_move.assert_called_once_with(id="lead-123", subsequence_id="sub-e3")

        biz.refresh_from_db()
        self.assertIsNotNone(biz.preview_viewed_at)

        # Second call is a no-op
        res2 = handle_preview_viewed(preview.pk)
        self.assertEqual(res2["status"], "skipped")
        self.assertEqual(res2["reason"], "already_handled")
        self.assertEqual(mock_move.call_count, 1)

    @patch.dict("os.environ", {"INSTANTLY_API_KEY": "k", "INSTANTLY_VIEWED_SUBSEQUENCE_ID": "sub-e3"})
    @patch("leads.services.instantly_service.instantly_leads_api.move_lead_subsequence")
    def test_handle_preview_viewed_skips_replied_prospect(self, mock_move):
        from .tasks import handle_preview_viewed

        biz = _make_business(
            instantly_added_at=timezone.now(),
            instantly_lead_id="lead-456",
            do_not_contact=True,
            do_not_contact_reason="reply_received",
        )
        preview = _make_preview(biz)

        res = handle_preview_viewed(preview.pk)
        self.assertEqual(res["status"], "skipped")
        self.assertEqual(res["reason"], "do_not_contact")
        mock_move.assert_not_called()

    @patch.dict(
        "os.environ",
        {
            "INSTANTLY_API_KEY": "k",
            "INSTANTLY_CAMPAIGN_ID": "camp-web",
            "INSTANTLY_NO_WEBSITE_CAMPAIGN_ID": "camp-noweb",
            "INSTANTLY_VIEWED_SUBSEQUENCE_ID": "sub-web",
            "INSTANTLY_NO_WEBSITE_VIEWED_SUBSEQUENCE_ID": "sub-noweb",
        },
    )
    @patch("leads.services.instantly_service.instantly_leads_api.move_lead_subsequence")
    def test_handle_preview_viewed_routes_no_website_to_its_subsequence(self, mock_move):
        from .tasks import handle_preview_viewed

        biz = _make_business(
            name="No Site Electric",
            website=None,
            has_website=False,
            pagespeed_mobile_performance=None,
            instantly_added_at=timezone.now(),
            instantly_lead_id="lead-nw-1",
            instantly_campaign_id="camp-noweb",
        )
        preview = _make_preview(biz)

        res = handle_preview_viewed(preview.pk)
        self.assertEqual(res["status"], "moved_subsequence")
        self.assertEqual(res["subsequence_id"], "sub-noweb")
        mock_move.assert_called_once_with(id="lead-nw-1", subsequence_id="sub-noweb")

    @override_settings(INSTANTLY_WEBHOOK_SECRET="top-secret", DEBUG=False)
    @patch.dict("os.environ", {"INSTANTLY_API_KEY": "k"})
    @patch("leads.services.instantly_service.instantly_leads_api.remove_lead_subsequence")
    def test_reply_webhook_removes_lead_from_viewed_subsequence(self, mock_remove):
        biz = _make_business(
            email="sam@roofing.co.uk",
            instantly_added_at=timezone.now(),
            instantly_lead_id="lead-789",
            preview_viewed_at=timezone.now(),
        )
        client = Client()
        resp = client.post(
            "/webhooks/instantly/",
            data=json.dumps({"event_type": "reply_received", "lead_email": "sam@roofing.co.uk"}),
            content_type="application/json",
            HTTP_X_WEBHOOK_SECRET="top-secret",
        )
        self.assertEqual(resp.status_code, 200)
        biz.refresh_from_db()
        self.assertTrue(biz.do_not_contact)
        mock_remove.assert_called_once_with(id="lead-789")

    @patch.dict("os.environ", {"INSTANTLY_API_KEY": "test-key"})
    @patch("leads.services.instantly.client.requests.request")
    def test_admin_deploy_email_flow_endpoint(self, mock_req):
        from django.contrib.auth import get_user_model

        User = get_user_model()
        staff = User.objects.create_user(
            email="flowadmin@cosycontent.com",
            password="strong-test-password-123",
            is_staff=True,
            is_superuser=True,
        )
        client = Client()
        client.force_login(staff)

        camp_resp = MagicMock(status_code=200, text='{"id": "c-flow"}')
        camp_resp.json.return_value = {"id": "c-flow"}
        vars_resp = MagicMock(status_code=200, text='{"ok": true}')
        vars_resp.json.return_value = {"ok": True}
        sub_resp = MagicMock(status_code=200, text='{"id": "s-flow"}')
        sub_resp.json.return_value = {"id": "s-flow"}
        mock_req.side_effect = [camp_resp, vars_resp, sub_resp]

        resp = client.post(
            "/admin/leads/instantly/api/deploy-email-flow/",
            data=json.dumps({"mode": "create", "name": "UK Plumbers", "segment": "website"}),
            content_type="application/json",
        )
        self.assertEqual(resp.status_code, 200)
        payload = resp.json()
        self.assertTrue(payload["ok"])
        self.assertEqual(payload["data"]["campaign"]["id"], "c-flow")
        self.assertEqual(payload["data"]["viewed_subsequence"]["id"], "s-flow")


class DailyCheckUnaddedEmailsAndOutreachTests(TestCase):
    @patch("leads.tasks.generate_preview_for_business.delay")
    def test_check_unadded_emails_queues_eligible_and_categorizes_ineligible(self, mock_gen_preview):
        from .tasks import check_unadded_emails

        # 1. Outdated with email, no preview yet -> queued + preview triggered
        biz_outdated = _make_business(
            name="Outdated Heating",
            email="hello@outdatedheat.co.uk",
            is_outdated=True,
        )
        # 2. No website with email, already has preview -> queued without re-triggering preview
        biz_noweb = _make_business(
            name="No Web Electric",
            category="electricians",
            email="spark@nowebelec.co.uk",
            has_website=False,
            website=None,
            is_outdated=False,
            pagespeed_mobile_performance=None,
        )
        _make_preview(biz_noweb)
        # 3. HTML failed with email -> queued + preview triggered
        biz_html_fail = _make_business(
            name="Broken Site Roofing",
            category="roofing",
            email="boss@brokenroof.co.uk",
            audit_status=Business.AUDIT_HTML_FAILED,
            is_outdated=False,
            pagespeed_mobile_performance=None,
        )
        # 4. Modern site -> pending_audit_or_modern_site
        _make_business(
            name="Modern Cleaners",
            category="cleaners",
            email="clean@modern.co.uk",
            audit_status=Business.AUDIT_SCORED,
            is_outdated=False,
            pagespeed_mobile_performance=95,
        )
        # 5. Do not contact -> skipped_do_not_contact
        _make_business(
            name="DNC Plumbers",
            email="stop@dnc.co.uk",
            do_not_contact=True,
        )
        # 6. Invalid role email -> skipped_invalid_email
        _make_business(
            name="Role Email Biz",
            email="noreply@role.co.uk",
        )
        # 7. Already failed in OutreachQueue -> skipped_previous_queue
        biz_prev_fail = _make_business(
            name="Prev Failed",
            email="prev@failed.co.uk",
        )
        OutreachQueue.objects.create(business=biz_prev_fail, status=OutreachQueue.STATUS_FAILED)

        stats = check_unadded_emails(sync_instantly=False, enqueue_eligible=True)
        self.assertEqual(stats["unadded_total"], 7)
        self.assertEqual(stats["eligible_unadded"], 4)
        self.assertEqual(stats["newly_queued"], 3)
        self.assertEqual(stats["previews_queued"], 2)
        self.assertEqual(stats["skipped_do_not_contact"], 1)
        self.assertEqual(stats["skipped_invalid_email"], 1)
        self.assertEqual(stats["skipped_previous_queue"], 1)
        self.assertEqual(stats["pending_audit_or_modern_site"], 1)

        self.assertEqual(
            set(OutreachQueue.objects.filter(status=OutreachQueue.STATUS_QUEUED).values_list("business_id", flat=True)),
            {biz_outdated.pk, biz_noweb.pk, biz_html_fail.pk},
        )
        self.assertEqual(mock_gen_preview.call_count, 2)

        # Running again is idempotent (already_queued == 3, newly_queued == 0)
        stats2 = check_unadded_emails(sync_instantly=False, enqueue_eligible=True)
        self.assertEqual(stats2["newly_queued"], 0)
        self.assertEqual(stats2["already_queued"], 3)

    @patch.dict("os.environ", {"INSTANTLY_API_KEY": "k", "INSTANTLY_CAMPAIGN_ID": "camp-main"})
    @patch("leads.tasks.instantly_leads_api.list_leads")
    def test_check_unadded_emails_reconciles_leads_already_in_instantly(self, mock_list_leads):
        from .tasks import check_unadded_emails

        biz_in_instantly = _make_business(
            name="Already Imported",
            email="owner@imported.co.uk",
            instantly_added_at=None,
        )
        q = OutreachQueue.objects.create(
            business=biz_in_instantly,
            status=OutreachQueue.STATUS_QUEUED,
            scheduled_at=timezone.now(),
        )
        mock_list_leads.return_value = {
            "items": [{"id": "inst-uuid-9", "email": "owner@imported.co.uk"}],
            "next_starting_after": None,
        }

        stats = check_unadded_emails(sync_instantly=True, enqueue_eligible=True)
        self.assertEqual(stats["already_in_instantly_synced"], 1)
        self.assertEqual(stats["newly_queued"], 0)

        biz_in_instantly.refresh_from_db()
        q.refresh_from_db()
        self.assertIsNotNone(biz_in_instantly.instantly_added_at)
        self.assertEqual(biz_in_instantly.instantly_lead_id, "inst-uuid-9")
        self.assertEqual(biz_in_instantly.instantly_campaign_id, "camp-main")
        self.assertEqual(q.status, OutreachQueue.STATUS_SENT)

    @override_settings(OUTREACH_ENABLED=True, OUTREACH_DAILY_LIMIT=50)
    @patch.dict("os.environ", {"INSTANTLY_API_KEY": "k", "INSTANTLY_CAMPAIGN_ID": "camp-main"})
    @patch("leads.services.instantly_service.requests.post")
    @patch("leads.tasks.instantly_leads_api.list_leads")
    def test_daily_check_then_process_outreach_pushes_leads(self, mock_list_leads, mock_post):
        from .tasks import check_unadded_emails

        mock_list_leads.return_value = {"items": [], "next_starting_after": None}
        biz = _make_business(name="Daily Ready", email="ready@dailyplumb.co.uk")
        _make_preview(biz, days_remaining=25)

        post_resp = MagicMock(status_code=200)
        post_resp.json.return_value = {
            "leads_uploaded": 1,
            "created_leads": [{"id": "lead-daily-1", "email": biz.email, "index": 0}],
        }
        mock_post.return_value = post_resp

        check_stats = check_unadded_emails(sync_instantly=True, enqueue_eligible=True)
        self.assertEqual(check_stats["newly_queued"], 1)

        outreach_stats = process_outreach_queue()
        self.assertEqual(outreach_stats["sent"], 1)
        biz.refresh_from_db()
        self.assertIsNotNone(biz.instantly_added_at)
        self.assertEqual(biz.instantly_lead_id, "lead-daily-1")

    @patch("leads.tasks.generate_preview_for_business.delay")
    def test_generate_missing_previews_includes_no_website_with_email(self, mock_delay):
        from .tasks import generate_missing_previews

        biz_noweb = _make_business(
            name="No Web With Email",
            email="info@noweb.co.uk",
            has_website=False,
            website=None,
            is_outdated=False,
        )
        _make_business(
            name="No Web No Email",
            email=None,
            has_website=False,
            website=None,
            is_outdated=False,
        )

        res = generate_missing_previews()
        self.assertEqual(res["queued"], 1)
        mock_delay.assert_called_once_with(biz_noweb.pk)

    @patch("leads.tasks.check_unadded_emails.delay")
    def test_admin_check_unadded_endpoint_triggers_task(self, mock_delay):
        from django.contrib.auth import get_user_model

        User = get_user_model()
        staff = User.objects.create_user(
            email="queueadmin@cosycontent.com",
            password="strong-test-password-123",
            is_staff=True,
            is_superuser=True,
        )
        client = Client()
        client.force_login(staff)
        resp = client.get("/admin/leads/outreachqueue/check-unadded/")
        self.assertEqual(resp.status_code, 302)
        mock_delay.assert_called_once()


class LeadsManagerListingAndSyncTests(TestCase):
    def setUp(self):
        from django.contrib.auth import get_user_model

        User = get_user_model()
        self.staff = User.objects.create_user(
            email="leadsadmin@cosycontent.com",
            password="strong-test-password-123",
            is_staff=True,
            is_superuser=True,
        )
        self.client = Client()
        self.client.force_login(self.staff)

    @patch.dict("os.environ", {"INSTANTLY_API_KEY": ""}, clear=False)
    def test_leads_page_shows_more_than_50_businesses_and_supports_filters_and_all(self):
        # Create 120 businesses with emails (105 ready, 15 added)
        for i in range(120):
            Business.objects.create(
                name=f"Trade Biz {i:03d}",
                category="plumbing" if i % 2 == 0 else "roofing",
                location="Luton",
                email=f"biz{i:03d}@trades.co.uk",
                website=f"https://biz{i:03d}.co.uk" if i % 3 else None,
                has_website=bool(i % 3),
                is_outdated=bool(i % 2 == 0),
                instantly_added_at=timezone.now() if i >= 105 else None,
            )

        # Default page 1 shows 100 (not capped at 50)
        resp1 = self.client.get("/admin/leads/instantly/leads/")
        self.assertEqual(resp1.status_code, 200)
        self.assertEqual(resp1.context["local_total_count"], 120)
        self.assertEqual(resp1.context["local_ready_count"], 105)
        self.assertEqual(resp1.context["local_added_count"], 15)
        self.assertEqual(len(resp1.context["local_businesses"]), 100)

        # Page 2 shows remaining 20
        resp2 = self.client.get("/admin/leads/instantly/leads/?local_page=2")
        self.assertEqual(len(resp2.context["local_businesses"]), 20)

        # Show all returns all 120
        resp_all = self.client.get("/admin/leads/instantly/leads/?local_show=all")
        self.assertEqual(len(resp_all.context["local_businesses"]), 120)

        # Status=ready filters to 105; search narrows cleanly
        resp_ready = self.client.get("/admin/leads/instantly/leads/?local_status=ready&local_show=all")
        self.assertEqual(len(resp_ready.context["local_businesses"]), 105)
        resp_search = self.client.get("/admin/leads/instantly/leads/?local_search=biz042")
        self.assertEqual(len(resp_search.context["local_businesses"]), 1)

    @patch.dict(
        "os.environ",
        {"INSTANTLY_API_KEY": "k", "INSTANTLY_CAMPAIGN_ID": "camp-main"},
    )
    @patch("leads.services.instantly.campaigns.list_campaigns")
    @patch("leads.tasks.instantly_leads_api.list_leads")
    def test_sync_endpoint_marks_added_and_clears_removed_from_instantly(self, mock_list_leads, mock_list_campaigns):
        # 1. Local business still marked un-added, but exists in Instantly -> mark Added
        biz_present = _make_business(
            name="Present Biz",
            email="present@biz.co.uk",
            instantly_added_at=None,
        )
        # 2. Local business marked Added in camp-main, but REMOVED from Instantly -> clear back to Ready
        biz_removed = _make_business(
            name="Removed Biz",
            email="removed@biz.co.uk",
            instantly_added_at=timezone.now(),
            instantly_lead_id="lead-old-1",
            instantly_campaign_id="camp-main",
        )
        mock_list_campaigns.return_value = {
            "items": [{"id": "camp-main", "name": "Main"}],
            "next_starting_after": None,
        }
        mock_list_leads.return_value = {
            "items": [{"id": "lead-new-1", "email": "present@biz.co.uk"}],
            "next_starting_after": None,
        }

        resp = self.client.post(
            "/admin/leads/instantly/api/sync-leads/",
            data="{}",
            content_type="application/json",
        )
        self.assertEqual(resp.status_code, 200)
        data = resp.json()["data"]
        self.assertEqual(data["marked_added"], 1)
        self.assertEqual(data["cleared_removed"], 1)

        biz_present.refresh_from_db()
        biz_removed.refresh_from_db()
        self.assertIsNotNone(biz_present.instantly_added_at)
        self.assertEqual(biz_present.instantly_lead_id, "lead-new-1")
        self.assertIsNone(biz_removed.instantly_added_at)
        self.assertEqual(biz_removed.instantly_lead_id, "")
        self.assertEqual(biz_removed.instantly_campaign_id, "")

    @patch.dict("os.environ", {"INSTANTLY_API_KEY": "k", "INSTANTLY_CAMPAIGN_ID": "camp-main"})
    @patch("leads.tasks.instantly_leads_api.list_leads")
    def test_reconcile_does_not_clear_when_pagination_truncated(self, mock_list_leads):
        from .tasks import reconcile_instantly_leads

        biz_added = _make_business(
            name="Safe Biz",
            email="safe@biz.co.uk",
            instantly_added_at=timezone.now(),
            instantly_lead_id="lead-safe",
            instantly_campaign_id="camp-main",
        )
        # Never finishes pagination within max_pages=1
        mock_list_leads.return_value = {
            "items": [{"id": "other", "email": "other@biz.co.uk"}],
            "next_starting_after": "cursor-2",
        }
        res = reconcile_instantly_leads(campaign_ids=["camp-main"], clear_missing=True, max_pages=1)
        self.assertFalse(res["complete"])
        self.assertEqual(res["cleared_removed"], 0)
        biz_added.refresh_from_db()
        self.assertIsNotNone(biz_added.instantly_added_at)

    @patch.dict("os.environ", {"INSTANTLY_API_KEY": "test-key"})
    @patch("leads.services.instantly.client.requests.request")
    def test_delete_lead_in_admin_clears_local_added_status(self, mock_req):
        biz = _make_business(
            name="Deleted In UI",
            email="delui@biz.co.uk",
            instantly_added_at=timezone.now(),
            instantly_lead_id="lead-del-99",
            instantly_campaign_id="camp-1",
        )
        ok_resp = MagicMock(status_code=200, text='{"deleted": true}')
        ok_resp.json.return_value = {"deleted": True}
        mock_req.return_value = ok_resp

        resp = self.client.post(
            "/admin/leads/instantly/api/execute/",
            data=json.dumps({"operation": "leads.delete", "params": {"lead_id": "lead-del-99"}}),
            content_type="application/json",
        )
        self.assertEqual(resp.status_code, 200)
        biz.refresh_from_db()
        self.assertIsNone(biz.instantly_added_at)
        self.assertEqual(biz.instantly_lead_id, "")
        self.assertEqual(biz.instantly_campaign_id, "")
