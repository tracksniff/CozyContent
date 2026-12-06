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
