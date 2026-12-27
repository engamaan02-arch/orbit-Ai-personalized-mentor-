import os
import secrets

from django.contrib.auth.models import User
from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from django.core.management import call_command
from django.test import override_settings
from playwright.sync_api import expect, sync_playwright

from study.models import Profile

from .retrieval import index_document
from .tests import sample


@override_settings(
    ORBIT_AI_MODE="offline", ORBIT_AI_STOP=False, ORBIT_AI_VECTOR="portable"
)
class Lab(StaticLiveServerTestCase):
    def test_source_flow(self):
        call_command("seed_demo")
        staff = User.objects.create_superuser("publisher")
        index_document(staff, sample(staff))
        password = secrets.token_urlsafe()
        user = User.objects.create_user("lab-student", password=password)
        Profile.objects.create(user=user, name="Lab")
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
            page.get_by_text("Source lab", exact=False).first.click()
            page.get_by_label("Question", exact=True).fill("voltage")
            page.get_by_role("button", name="Find evidence").click()
            expect(page.locator("blockquote")).to_contain_text("Voltage")
            expect(
                page.get_by_text("Source · Synthetic circuits", exact=False)
            ).to_be_visible()
            self.assertLessEqual(
                page.evaluate("document.documentElement.scrollWidth"), 390
            )
            page.set_viewport_size({"width": 1280, "height": 900})
            page.locator("#ask input[name=query]").fill("unrelated")
            page.get_by_role("button", name="Find evidence").click()
            expect(
                page.get_by_text("Insufficient evidence", exact=False)
            ).to_be_visible()
            browser.close()
