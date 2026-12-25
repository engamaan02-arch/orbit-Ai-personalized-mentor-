"""Optional real-browser suite. Run with manage.py test study.browser_checks."""

import os
import secrets

from django.contrib.auth.models import User
from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from django.core.management import call_command
from playwright.sync_api import expect, sync_playwright

from .models import Attempt, Profile, Question


class BrowserChecks(StaticLiveServerTestCase):
    def test_desktop(self):
        self.exercise(1440, 900)

    def test_mobile(self):
        self.exercise(390, 844)

    def exercise(self, width, height):
        call_command("seed_demo")
        password = secrets.token_urlsafe()
        user = User.objects.create_user("fixture", password=password)
        Profile.objects.create(user=user, name="Fixture")
        diagnostic = Question.objects.get(family="demo-ohm-0")
        retest = Question.objects.get(family="demo-ohm-4")
        with sync_playwright() as driver:
            browser = driver.chromium.launch(
                channel=os.getenv("ORBIT_BROWSER", "chrome")
            )
            context = browser.new_context(viewport={"width": width, "height": height})
            page = context.new_page()
            page.set_default_timeout(5000)
            page.goto(self.live_server_url + "/login/")
            page.locator("#id_username").fill(user.username)
            page.locator("#id_password").fill(password)
            page.get_by_text("Sign in", exact=True).click()
            page.get_by_text("Start diagnostic", exact=False).click()
            url = page.url
            retry = page.locator("#retry")
            submit = page.locator("#submitAnswer")
            output = page.locator("output")
            options = page.locator("input[name=answer]")
            expect(output).to_have_text("Ready")
            expect(retry).to_be_hidden()
            self.assertLessEqual(page.locator("body").bounding_box()["width"], width)
            options.first.check()
            expect(output).to_have_text("Saved")
            page.locator("select").select_option(label="Fully confident")
            expect(submit).to_be_enabled()
            page.reload()
            expect(options.first).to_be_checked()
            expect(page.locator("select")).to_have_value("Fully confident")
            context.set_offline(True)
            page.locator("#clear").click()
            expect(retry).to_be_visible()
            expect(submit).to_be_disabled()
            context.set_offline(False)
            expect(output).to_have_text("Saved")
            expect(retry).to_be_hidden()
            page.reload()
            expect(page.locator("input:checked")).to_have_count(0)
            page.route(url, lambda route: route.abort(), times=1)
            options.nth(1).check()
            expect(retry).to_be_visible()
            retry.click()
            expect(output).to_have_text("Saved")
            expect(retry).to_be_hidden()
            other = context.new_page()
            other.goto(url)
            options.nth(2).check()
            expect(submit).to_be_enabled()
            other.locator("input[name=answer]").first.check()
            expect(other.locator("#compare")).to_be_visible()
            expect(other.locator("#retry")).to_be_hidden()
            expect(other.locator("#submitAnswer")).to_be_disabled()
            other.close()
            page.goto(self.live_server_url)
            page.get_by_text("Resume", exact=False).click()
            expect(options.nth(2)).to_be_checked()

            def lose_ack(route):
                route.fetch()
                route.abort()

            page.route(url, lose_ack, times=1)
            options.last.check()
            expect(retry).to_be_visible()
            retry.click()
            expect(page.locator("#compare")).to_be_visible()
            expect(retry).to_be_hidden()
            with page.expect_popup() as comparison:
                page.locator("#compare").click()
            fresh = comparison.value
            expect(fresh.locator("input[name=answer]").last).to_be_checked()
            fresh.route(url, lambda route: route.abort(), times=1)
            fresh.locator("#clear").click()
            expect(fresh.locator("#retry")).to_be_visible()
            with fresh.expect_event("dialog") as warning:
                fresh.close(run_before_unload=True)
            self.assertEqual(warning.value.type, "beforeunload")
            warning.value.accept()
            recovered = context.new_page()
            recovered.goto(url)
            expect(recovered.locator("input[name=answer]").last).to_be_checked()
            recovered.on("dialog", lambda dialog: dialog.accept())

            def answer(text):
                recovered.get_by_label(text, exact=True).check()
                expect(recovered.locator("#submitAnswer")).to_be_enabled()
                recovered.locator("#submitAnswer").click()

            answer(diagnostic.options[(diagnostic.key + 1) % 4])
            expect(recovered.locator("h1")).to_have_text("Incorrect")
            recovered.locator("input[name=completed]").check()
            recovered.get_by_text("Start retest", exact=False).click()
            answer(retest.options[retest.key])
            expect(recovered.locator("h1")).to_have_text("Correct")
            recovered.get_by_text("Back to Today", exact=True).click()
            expect(
                recovered.get_by_text("Awaiting delayed check", exact=False)
            ).to_be_visible()
            self.assertTrue(
                recovered.evaluate("document.documentElement.scrollWidth <= innerWidth")
            )
            browser.close()
        self.assertTrue(Attempt.objects.get(question=retest).correct)
