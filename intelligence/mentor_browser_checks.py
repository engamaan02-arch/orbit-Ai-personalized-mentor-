"""Separate Chrome browser acceptance for Phase 5B /mentor/ workspace."""

import os
import secrets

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
class MentorBrowserChecks(StaticLiveServerTestCase):
    def test_mentor_desktop_and_mobile_flow(self):
        call_command("seed_demo")
        staff = User.objects.create_superuser("mentor-ui-staff")
        concept = Concept.objects.filter(version="demo-v1").order_by("pk").first()
        doc = ingest(
            staff,
            AcademicSource.objects.get(pk="orbit-demo"),
            concept,
            code="ui-ohm",
            title="Synthetic Ohm Notes",
            filename="ohm.md",
            data=(
                b"# Ohm Law\n\n"
                b"Voltage equals current times resistance: \\(V = I R\\). "
                b"At constant resistance, current rises with voltage."
            ),
        )
        index_document(staff, doc)
        password = secrets.token_urlsafe()
        user = User.objects.create_user("mentor-ui-student", password=password)
        Profile.objects.create(user=user, name="Mentor UI")

        with sync_playwright() as driver:
            browser = driver.chromium.launch(
                channel=os.getenv("ORBIT_BROWSER", "chrome")
            )
            page = browser.new_page(viewport={"width": 390, "height": 844})
            page.set_default_timeout(5000)
            page.goto(self.live_server_url + "/login/")
            page.locator("#id_username").fill(user.username)
            page.locator("#id_password").fill(password)
            page.get_by_text("Sign in", exact=True).click()
            page.get_by_text("AI Mentor", exact=False).first.click()
            expect(page.get_by_text("Offline guidance", exact=False)).to_be_visible()
            page.locator("#mentor-form select[name=mode]").select_option("numerical")
            page.locator("#mentor-form textarea[name=query]").fill("voltage resistance")
            page.get_by_role("button", name="Ask Mentor").click()
            expect(page.locator(".mentor-turn.is-mentor")).to_be_visible()
            expect(page.get_by_text("Synthetic Ohm Notes", exact=False)).to_be_visible()
            self.assertLessEqual(
                page.evaluate("document.documentElement.scrollWidth"), 390
            )
            # Desktop viewport: persistence across reload, feedback, insufficient, delete.
            page.set_viewport_size({"width": 1440, "height": 900})
            page.reload()
            expect(page.locator(".mentor-turn.is-mentor")).to_be_visible()
            page.locator(".mentor-fb summary").click()
            page.get_by_role("button", name="Save feedback").click()
            expect(page.get_by_text("Feedback saved", exact=False)).to_be_visible()
            page.locator("#mentor-form textarea[name=query]").fill("unrelated botany")
            page.get_by_role("button", name="Ask Mentor").click()
            expect(
                page.get_by_text("Insufficient evidence", exact=False)
            ).to_be_visible()
            page.locator(".mentor-list form button").first.click()
            expect(
                page.get_by_text("Conversation deleted", exact=False)
            ).to_be_visible()
            browser.close()
