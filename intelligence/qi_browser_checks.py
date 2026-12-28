"""Separate Chrome browser acceptance for Phase 5C staff /qi/ workspace."""

import os
import secrets
from unittest.mock import patch

from django.contrib.auth.models import User
from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from django.core.management import call_command
from django.test import override_settings
from playwright.sync_api import expect, sync_playwright

from study.models import AcademicSource, Concept, Profile

from .documents import ingest
from .retrieval import index_document


@override_settings(
    ORBIT_AI_MODE="offline", ORBIT_AI_STOP=False, ORBIT_AI_VECTOR="portable"
)
class QiBrowserChecks(StaticLiveServerTestCase):
    def test_staff_qi_desktop_and_mobile(self):
        call_command("seed_demo")
        password = secrets.token_urlsafe()
        staff = User.objects.create_superuser("qi-ui-staff", password=password)
        Profile.objects.create(user=staff, name="QI Staff")
        concept = Concept.objects.filter(version="demo-v1", subject="Physics").first()
        doc = ingest(
            staff,
            AcademicSource.objects.get(pk="orbit-demo"),
            concept,
            code="qi-ui-ohm",
            title="Synthetic Ohm Doc",
            filename="ohm.md",
            data=b"# Ohm\n\nOhm law states voltage equals current multiplied by resistance V = I R.",
        )
        index_document(staff, doc)

        with sync_playwright() as driver:
            browser = driver.chromium.launch(
                channel=os.getenv("ORBIT_BROWSER", "chrome")
            )
            page = browser.new_page(viewport={"width": 390, "height": 844})
            page.set_default_timeout(5000)
            page.goto(self.live_server_url + "/login/")
            page.locator("#id_username").fill(staff.username)
            page.locator("#id_password").fill(password)
            page.get_by_text("Sign in", exact=True).click()
            with patch(
                "intelligence.qi_views.staged_inventory_summary",
                return_value={
                    "total": 10000,
                    "structural": 10000,
                    "eligible": 2725,
                    "quarantined": 7275,
                    "correction": 0,
                    "rejected": 0,
                    "families": 115,
                    "mapping_high": 471,
                    "numerical_verified": 2500,
                },
            ):
                page.goto(self.live_server_url + "/qi/")
                expect(
                    page.get_by_role("heading", name="Orbit 10K staging")
                ).to_be_visible()
                self.assertLessEqual(
                    page.evaluate("document.documentElement.scrollWidth"), 390
                )
                page.set_viewport_size({"width": 1440, "height": 900})
                expect(
                    page.get_by_role("heading", name="Orbit 10K staging")
                ).to_be_visible()
                page.set_viewport_size({"width": 390, "height": 844})
            page.goto(self.live_server_url + "/qi/")
            expect(page.get_by_text("Question Intelligence")).to_be_visible()
            page.locator("select[name=concept]").select_option(concept.pk)
            page.locator("input[name=learning_objective]").fill("Apply Ohm law")
            page.get_by_role("button", name="Generate drafts").click()
            expect(page.get_by_text("Candidate queue (1)")).to_be_visible()
            self.assertLessEqual(
                page.evaluate("document.documentElement.scrollWidth"), 390
            )
            page.set_viewport_size({"width": 1440, "height": 900})
            page.locator(".row h3 a").first.click()
            expect(page.get_by_text("Screening findings")).to_be_visible()
            page.locator("select[name=decision]").select_option("Eligible for import")
            page.locator("textarea[name=notes]").fill("UI acceptance check")
            page.get_by_role("button", name="Save decision").click()
            expect(
                page.get_by_role(
                    "button", name="Hand off to canonical bank (Pending only)"
                )
            ).to_be_visible()
            browser.close()
