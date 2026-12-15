from django.contrib import admin, messages
from django.shortcuts import redirect
from django.urls import path
from django.utils.html import format_html

from .instantly_admin import register_instantly_admin_urls
from .models import Business, OutreachQueue, WebsitePreview
from .services.instantly_service import add_leads_to_campaign
from .tasks import scrape_all_businesses, audit_website_batch

register_instantly_admin_urls()

class OutdatedScoreFilter(admin.SimpleListFilter):
    title = 'Outdated Score (13+) or No Website'
    parameter_name = 'outdated_score_13_plus'

    def lookups(self, request, model_admin):
        return (
            ('yes', '13+ or No Website'),
        )

    def queryset(self, request, queryset):
        if self.value() == 'yes':
            from django.db.models import Q
            return queryset.filter(Q(outdated_score__gte=13) | Q(has_website=False))
        return queryset


class ContactInfoFilter(admin.SimpleListFilter):
    title = 'Contact Info'
    parameter_name = 'contact_info'

    def lookups(self, request, model_admin):
        return (
            ('has_email', 'Has Email'),
            ('no_email', 'No Email'),
            ('email_and_phone', 'Email and Phone'),
            ('phone_only', 'Phone Only'),
            ('none', 'None'),
        )

    def queryset(self, request, queryset):
        from django.db.models import Q
        
        has_email_q = Q(email__isnull=False) & ~Q(email__exact='')
        no_email_q = Q(email__isnull=True) | Q(email__exact='')
        
        has_phone_q = Q(phone__isnull=False) & ~Q(phone__exact='')
        no_phone_q = Q(phone__isnull=True) | Q(phone__exact='')

        if self.value() == 'has_email':
            return queryset.filter(has_email_q)
        elif self.value() == 'no_email':
            return queryset.filter(no_email_q)
        elif self.value() == 'email_and_phone':
            return queryset.filter(has_email_q & has_phone_q)
        elif self.value() == 'phone_only':
            return queryset.filter(no_email_q & has_phone_q)
        elif self.value() == 'none':
            return queryset.filter(no_email_q & no_phone_q)
        return queryset


@admin.register(Business)
class BusinessAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "category",
        "location",
        "has_website",
        "audit_status",
        "pagespeed_mobile_performance",
        "outdated_score",
        "outdated_priority",
        "is_outdated",
        "do_not_contact",
        "instantly_added_at",
        "preview_viewed_at",
        "rating",
        "reviews",
        "last_audited_at",
    )
    list_filter = (
        "category",
        "location",
        "has_website",
        "audit_status",
        "outdated_priority",
        "is_outdated",
        "do_not_contact",
        "source",
        OutdatedScoreFilter,
        ContactInfoFilter,
    )
    search_fields = ("name", "first_name", "phone", "email", "website", "address", "audit_issue")
    readonly_fields = (
        "created_at", "updated_at", "google_id", "last_audited_at",
        "instantly_added_at", "instantly_lead_id", "instantly_campaign_id",
        "preview_viewed_at", "do_not_contact_at",
    )
    ordering = ("-updated_at",)
    actions = [
        "trigger_scrape", "trigger_audit", "audit_selected",
        "generate_previews", "backfill_previews", "push_to_instantly",
        "delete_no_website", "delete_no_contact_info", "mark_do_not_contact",
    ]

    @admin.action(description="Push selected businesses to Instantly campaign")
    def push_to_instantly(self, request, queryset):
        if queryset.count() > 100:
            self.message_user(
                request,
                "Please select at most 100 businesses per synchronous upload (or use the Outreach Queue).",
                messages.WARNING,
            )
            return
        results = add_leads_to_campaign(queryset, require_preview=True)
        uploaded = sum(1 for r in results.values() if r.status == "uploaded")
        dups = sum(1 for r in results.values() if r.status == "duplicate")
        blocked = sum(1 for r in results.values() if r.status == "blocklisted")
        failed = len(results) - uploaded - dups - blocked
        level = messages.SUCCESS if uploaded or dups else messages.WARNING
        self.message_user(
            request,
            f"Instantly upload complete — uploaded: {uploaded}, duplicate: {dups}, "
            f"blocklisted: {blocked}, failed/retry: {failed}.",
            level,
        )

    @admin.action(description="Mark selected businesses as Do Not Contact")
    def mark_do_not_contact(self, request, queryset):
        from django.utils import timezone
        now = timezone.now()
        updated = queryset.update(
            do_not_contact=True,
            do_not_contact_reason="manual_admin",
            do_not_contact_at=now,
            updated_at=now,
        )
        OutreachQueue.objects.filter(
            business__in=queryset,
            status=OutreachQueue.STATUS_QUEUED,
        ).update(
            status=OutreachQueue.STATUS_SKIPPED,
            reason="Marked Do Not Contact in admin",
            updated_at=now,
        )
        self.message_user(request, f"Marked {updated} businesses as Do Not Contact.", messages.SUCCESS)

    @admin.action(description="Generate website previews for selected")
    def generate_previews(self, request, queryset):
        from .tasks import generate_preview_for_business
        count = 0
        for biz in queryset:
            generate_preview_for_business.delay(biz.pk)
            count += 1
        self.message_user(request, f"Triggered preview generation for {count} businesses.", messages.SUCCESS)

    @admin.action(description="Backfill previews for ALL outdated businesses missing one")
    def backfill_previews(self, request, queryset):
        from .tasks import generate_missing_previews
        generate_missing_previews.delay()
        self.message_user(request, "Triggered preview backfill for outdated businesses without a preview.", messages.SUCCESS)

    @admin.action(description="Delete businesses without websites")
    def delete_no_website(self, request, queryset):
        deleted_count, _ = Business.objects.filter(has_website=False).delete()
        self.message_user(request, f"Successfully deleted {deleted_count} businesses without websites.", messages.SUCCESS)

    @admin.action(description="Delete ALL businesses with no email, website, and phone")
    def delete_no_contact_info(self, request, queryset):
        from django.db.models import Q
        deleted_count, _ = Business.objects.filter(
            Q(email__isnull=True) | Q(email__exact=''),
            Q(phone__isnull=True) | Q(phone__exact=''),
            has_website=False
        ).delete()
        self.message_user(request, f"Successfully deleted {deleted_count} businesses with no email, website, and phone.", messages.SUCCESS)

    @admin.action(description="Audit selected businesses (PageSpeed + Scoring)")
    def audit_selected(self, request, queryset):
        from .tasks import audit_single_business
        count = 0
        for biz in queryset:
            if biz.website:
                audit_single_business.delay(biz.pk)
                count += 1
        self.message_user(request, f"Triggered audit for {count} businesses.", messages.SUCCESS)

    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path("start-initial-scrape/", self.admin_site.admin_view(self.start_initial_scrape), name="start-initial-scrape"),
            path("test-single-scrape/", self.admin_site.admin_view(self.test_single_scrape), name="test-single-scrape"),
            path("trigger-audit-batch/", self.admin_site.admin_view(self.trigger_audit_batch), name="trigger-audit-batch"),
            path("<path:object_id>/audit-single/", self.admin_site.admin_view(self.audit_single_view), name="audit-single"),
        ]
        return custom_urls + urls

    def start_initial_scrape(self, request):
        scrape_all_businesses.delay()
        self.message_user(request, "Initial business scraping task has been triggered.", messages.SUCCESS)
        return redirect("admin:leads_business_changelist")

    def trigger_audit_batch(self, request):
        audit_website_batch.delay()
        self.message_user(request, "Website audit batch task has been triggered.", messages.SUCCESS)
        return redirect("admin:leads_business_changelist")

    def audit_single_view(self, request, object_id):
        from .tasks import audit_single_business
        audit_single_business.delay(object_id)
        self.message_user(request, "Single business audit task triggered.", messages.SUCCESS)
        return redirect("admin:leads_business_change", object_id)

    def test_single_scrape(self, request):
        """Trigger a single category/location scrape task and log the RAW output in Celery."""
        from .tasks import test_single_scrape_task
        test_single_scrape_task.delay()
        self.message_user(request, "Test scrape task triggered. Check CELERY WORKER logs for RAW RESPONSE.", messages.INFO)
        return redirect("admin:leads_business_changelist")

    @admin.action(description="Trigger full business scrape (Outscraper)")
    def trigger_scrape(self, request, queryset):
        scrape_all_businesses.delay()
        self.message_user(request, "Business scraping task has been triggered.", messages.SUCCESS)

    @admin.action(description="Trigger website audit batch (PageSpeed)")
    def trigger_audit(self, request, queryset):
        audit_website_batch.delay()
        self.message_user(request, "Website audit task has been triggered.", messages.SUCCESS)


@admin.register(OutreachQueue)
class OutreachQueueAdmin(admin.ModelAdmin):
    list_display = (
        "business",
        "status",
        "reason",
        "attempts",
        "scheduled_at",
        "sent_at",
        "created_at",
    )
    list_filter = ("status",)
    search_fields = ("business__name", "business__email", "reason")
    readonly_fields = ("created_at", "updated_at")
    autocomplete_fields = ("business",)
    actions = ["requeue_failed", "reset_stuck_sending"]

    @admin.action(description="Re-queue selected failed/skipped entries")
    def requeue_failed(self, request, queryset):
        from django.db import IntegrityError, transaction
        from django.utils import timezone
        now = timezone.now()
        eligible = queryset.filter(
            status__in=(OutreachQueue.STATUS_FAILED, OutreachQueue.STATUS_SKIPPED),
            business__do_not_contact=False,
        )
        updated = 0
        for entry in eligible:
            try:
                with transaction.atomic():
                    entry.status = OutreachQueue.STATUS_QUEUED
                    entry.scheduled_at = now
                    entry.attempts = 0
                    entry.last_error = ""
                    entry.save(update_fields=["status", "scheduled_at", "attempts", "last_error", "updated_at"])
                    updated += 1
            except IntegrityError:
                continue
        self.message_user(request, f"Re-queued {updated} outreach entries.", messages.SUCCESS)

    @admin.action(description="Reset stale 'sending' entries back to 'queued'")
    def reset_stuck_sending(self, request, queryset):
        from .tasks import _reset_stale_sending
        count = _reset_stale_sending()
        self.message_user(request, f"Reset {count} stale sending entries.", messages.SUCCESS)

    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path("process-queue/", self.admin_site.admin_view(self.process_queue_view), name="process-queue"),
            path("check-unadded/", self.admin_site.admin_view(self.check_unadded_view), name="check-unadded"),
        ]
        return custom_urls + urls

    def process_queue_view(self, request):
        from .tasks import process_outreach_queue
        process_outreach_queue.delay()
        self.message_user(request, "Outreach queue processing task has been triggered.", messages.SUCCESS)
        return redirect("admin:leads_outreachqueue_changelist")

    def check_unadded_view(self, request):
        from .tasks import check_unadded_emails
        check_unadded_emails.delay()
        self.message_user(request, "Un-added email check & queueing task has been triggered.", messages.SUCCESS)
        return redirect("admin:leads_outreachqueue_changelist")


@admin.register(WebsitePreview)
class WebsitePreviewAdmin(admin.ModelAdmin):
    list_display = (
        "business_name",
        "template_key",
        "town",
        "preview_link",
        "color_swatch",
        "color_source",
        "is_claimed",
        "view_count",
        "first_viewed_at",
        "expires_at",
    )
    list_filter = ("template_key", "is_claimed", "color_source")
    search_fields = ("business_name", "slug", "town", "business__name")
    readonly_fields = (
        "created_at", "updated_at", "view_count", "first_viewed_at",
        "preview_link", "color_swatch", "rendered_html",
    )
    autocomplete_fields = ("business",)
    ordering = ("-created_at",)

    @admin.display(description="URL")
    def preview_link(self, obj):
        return format_html('<a href="{}" target="_blank">{}</a>', obj.public_url, obj.slug)

    @admin.display(description="Colours")
    def color_swatch(self, obj):
        return format_html(
            '<span style="display:inline-block;width:16px;height:16px;border-radius:3px;'
            'background:{};border:1px solid #ccc;vertical-align:middle"></span> '
            '<span style="display:inline-block;width:16px;height:16px;border-radius:3px;'
            'background:{};border:1px solid #ccc;vertical-align:middle"></span>',
            obj.color_primary, obj.color_accent,
        )
