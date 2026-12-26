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


class ContentBrowser(StaticLiveServerTestCase):
    def test_review_to_correction(self):
        from django.utils.timezone import localdate

        from .models import AcademicSource, Concept
        from .test_content import BANK, payload, sample

        password = secrets.token_urlsafe()
        User.objects.create_superuser("reviewer", password=password)
        Profile.objects.create(
            user=User.objects.create_user("student", password=password), name="Fixture"
        )
        Concept.objects.create(
            code="motion",
            name="Fixture",
            subject="Physics",
            chapter="Demo",
            version="fixture",
            task="Recheck",
        )
        AcademicSource.objects.create(
            code="fixture",
            category="Original",
            name="Test",
            provider="Synthetic",
            reference="Fixture",
            syllabus="fixture",
            verified=True,
            checked=localdate(),
            can_import=True,
            can_store=True,
            can_redistribute=True,
        )
        raw = payload(
            sample(
                stem=r"Test \(\frac{2^3}{\sqrt{4}}\) · \(\ce{2H2 + O2 -> 2H2O}\)",
                notation="TeX",
                explanation="|Value|Unit|\n|4|m|",
            )
        )
        with sync_playwright() as driver:
            browser = driver.chromium.launch(
                channel=os.getenv("ORBIT_BROWSER", "chrome")
            )

            def login(username, width, height):
                page = browser.new_page(viewport={"width": width, "height": height})
                page.set_default_timeout(5000)
                page.goto(self.live_server_url + "/login/")
                page.locator("#id_username").fill(username)
                page.locator("#id_password").fill(password)
                page.get_by_text("Sign in", exact=True).click()
                return page

            staff = login("reviewer", 1440, 900)
            staff.goto(self.live_server_url + BANK + "import/")
            staff.locator("input[type=file]").set_input_files(
                {"name": "sample.json", "mimeType": "application/json", "buffer": raw}
            )
            staff.get_by_text("Validate & preview").click()
            staff.get_by_text("Confirm import to Pending").click()
            staff.get_by_text("Review →").click()
            expect(staff.locator(".orbit-table td")).to_have_count(4)
            staff.locator("textarea[name=evidence]").fill("Synthetic verification")
            staff.locator("button[value=Approved]").click()
            student = login("student", 390, 844)
            student.locator("select[name=workspace]").select_option(label="Reviewed")
            student.get_by_text("Switch", exact=True).click()
            student.get_by_text("Start diagnostic", exact=False).click()
            expect(student.locator("h1 .katex")).to_have_count(2)
            expect(student.locator(".katex-error")).to_have_count(0)
            self.assertTrue(
                student.evaluate("document.documentElement.scrollWidth <= innerWidth")
            )
            student.get_by_label("4", exact=True).check()
            expect(student.locator("output")).to_have_text("Saved")
            student.on("dialog", lambda dialog: dialog.accept())
            student.locator("#submitAnswer").click()
            expect(student.locator("h1")).to_have_text("Incorrect")
            staff.get_by_text("Preview correction or invalidation").click()
            staff.locator("#id_key").select_option("2")
            staff.locator("#id_reason").fill("Synthetic fixture")
            staff.locator("#id_explanation").fill("Corrected answer is four.")
            staff.get_by_text("Preview impact").click()
            staff.get_by_text("Confirm correction and regrade").click()
            student.reload()
            expect(student.locator("h1")).to_have_text("Correct")
            expect(student.get_by_text("Corrected answer is four.")).to_be_visible()
            browser.close()


class MapChecks(StaticLiveServerTestCase):
    def test_import_publish_and_mobile_map(self):
        pw = secrets.token_urlsafe()
        User.objects.create_superuser("publisher", password=pw)
        u = User.objects.create_user("map-reader", password=pw)
        Profile.objects.create(user=u, name="Fixture")
        with sync_playwright() as driver:
            browser = driver.chromium.launch(
                channel=os.getenv("ORBIT_BROWSER", "chrome")
            )

            def login(username, width):
                p = browser.new_page(viewport={"width": width, "height": 844})
                p.set_default_timeout(5000)
                p.goto(self.live_server_url + "/login/")
                p.fill("#id_username", username)
                p.fill("#id_password", pw)
                p.get_by_text("Sign in", exact=True).click()
                return p

            staff = login("publisher", 1440)
            staff.goto(self.live_server_url + "/admin/study/syllabusversion/inventory/")
            staff.locator("input[type=file]").set_input_files(
                "examples/syllabus/template.csv"
            )
            staff.get_by_text("Validate & preview").click()
            staff.get_by_text("Confirm draft import").click()
            expect(staff.get_by_text("Imported draft", exact=False)).to_be_visible()
            staff.goto(
                self.live_server_url
                + "/admin/study/syllabusversion/training-map/change/"
            )
            staff.select_option("#id_state", "Provisional")
            staff.locator("input[name=_save]").click()
            expect(staff.get_by_text("Provisional", exact=True).first).to_be_visible()
            mobile = login("map-reader", 390)
            mobile.get_by_text("Explore knowledge map").click()
            mobile.select_option("select[name=subject]", label="Physics")
            mobile.select_option("select[name=status]", label="Not assessed")
            mobile.get_by_text("Apply filters").click()
            mobile.locator(".branch > summary").first.click()
            mobile.locator(".branch details > summary").first.click()
            expect(
                mobile.get_by_role("link", name="Find projectile", exact=False)
            ).to_be_visible()
            mobile.fill("input[name=q]", "level ground")
            mobile.get_by_text("Apply filters").click()
            expect(mobile.get_by_text("0 of 1 concepts", exact=False)).to_be_visible()
            self.assertLessEqual(
                mobile.evaluate("document.documentElement.scrollWidth"), 390
            )
            mobile.get_by_role("link", name="Find projectile", exact=False).click()
            expect(mobile.get_by_text("Not assessed yet")).to_be_visible()
            expect(
                mobile.get_by_text("No reviewed resource available.")
            ).to_be_visible()
            expect(
                mobile.get_by_text("Required · Candidate", exact=False)
            ).to_be_visible()
            self.assertLessEqual(
                mobile.evaluate("document.documentElement.scrollWidth"), 390
            )
            browser.close()


class DiagnosticBrowser(StaticLiveServerTestCase):
    def test_diagnostic_mobile_to_report(self):
        call_command("seed_demo")
        password = secrets.token_urlsafe()
        user = User.objects.create_user("fixture", password=password)
        with sync_playwright() as driver:
            browser = driver.chromium.launch(
                channel=os.getenv("ORBIT_BROWSER", "chrome")
            )
            page = browser.new_page(viewport={"width": 390, "height": 844})
            page.set_default_timeout(6000)
            page.on("dialog", lambda d: d.accept())
            page.goto(self.live_server_url + "/login/")
            page.locator("#id_username").fill(user.username)
            page.locator("#id_password").fill(password)
            page.get_by_text("Sign in", exact=True).click()
            page.locator("#id_name").fill("Synthetic")
            page.locator("#id_exam_year").fill("2027")
            page.get_by_text("Save changes").click()
            page.get_by_text("Diagnostics →").click()
            page.get_by_role("button", name="Start diagnostic").click()
            expect(page.locator("#quiz")).to_be_visible()
            page.locator("input[name=answer]").first.check()
            expect(page.locator("output")).to_have_text("Saved")
            page.locator("select[name=confidence]").select_option("Unsure")
            expect(page.locator("#quiz input[name=revision]")).to_have_value("2")
            with page.expect_response(
                lambda r: (
                    r.request.method == "POST"
                    and "action" in (r.request.post_data or "")
                    and "heartbeat" in r.request.post_data
                )
            ) as pulse:
                page.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
            assert pulse.value.status == 200
            page.locator("button[value=pause]").click()
            page.get_by_text("Practice other concepts").click()
            expect(page).to_have_url(self.live_server_url + "/practice/")
            page.go_back()
            page.reload()
            page.locator("button[value=resume]").click()
            expect(page.locator("input[name=answer]").first).to_be_checked()
            page.locator("#submitAnswer").click()
            page.locator("button[value=next]").click()
            page.locator("button[value=unknown]").click()
            page.locator("button[value=next]").click()
            page.locator("button[value=skip]").click()
            page.get_by_text("End early", exact=True).click()
            page.locator("button[value=finish]").click()
            expect(page.locator("h1")).to_have_text("Diagnostic report")
            page.locator("summary").first.click()
            expect(
                page.get_by_text("1 explicitly unknown", exact=False)
            ).to_be_visible()
            self.assertLessEqual(
                page.evaluate("document.documentElement.scrollWidth"), 390
            )
            page.set_viewport_size({"width": 1280, "height": 800})
            page.reload()
            page.get_by_text("See original snapshot").click()
            expect(page.get_by_text("See current grades")).to_be_visible()
            browser.close()
        self.assertEqual(user.diagnostics.get().state, "Partial")


class RevisionBrowser(StaticLiveServerTestCase):
    def test_mobile_delayed_delivery(self):
        from datetime import timedelta

        from django.utils.timezone import now

        call_command("seed_demo")
        password = secrets.token_urlsafe()
        user = User.objects.create_user("revision", password=password)
        Profile.objects.create(user=user, name="Revision")
        q = Question.objects.get(family="demo-ohm-0")
        old = now() - timedelta(days=5)
        a = Attempt.objects.create(
            user=user,
            question=q,
            family=q.family,
            submitted=old,
            independent=True,
            answer=q.key,
            correct=True,
        )
        Attempt.objects.filter(pk=a.pk).update(started=old)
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
            page.locator('a[href="/learning/"]').click()
            page.get_by_text("2 days overdue", exact=False).wait_for()
            self.assertLessEqual(
                page.evaluate("document.documentElement.scrollWidth"), 390
            )
            page.get_by_text("Start retention check").click()
            page.locator("#quiz").wait_for()
            page.locator("input[name=answer]").first.check()
            expect(page.locator("output")).to_have_text("Saved")
            page.reload()
            expect(page.locator("input[name=answer]").first).to_be_checked()
            page.on("dialog", lambda dialog: dialog.accept())
            page.locator("#submitAnswer").click()
            page.get_by_text("Learning evidence and revision schedule").click()
            expect(page.get_by_text("Revision history")).to_be_visible()
            expect(page.get_by_text("Recorded changes")).to_be_visible()
            browser.close()
        self.assertEqual(user.attempt_set.filter(submitted__isnull=False).count(), 2)

    def test_complete_demo(self):
        call_command("seed_demo")
        password = secrets.token_urlsafe()
        user = User.objects.create_user("fixture", password=password)
        Profile.objects.create(user=user, name="Fixture")
        answers = {
            q.stem: q.options[q.key]
            for q in Question.objects.filter(purpose="Diagnostic")
        }
        with sync_playwright() as driver:
            browser = driver.chromium.launch(
                channel=os.getenv("ORBIT_BROWSER", "chrome")
            )
            page = browser.new_page(viewport={"width": 1280, "height": 800})
            page.set_default_timeout(6000)
            page.on("dialog", lambda d: d.accept())
            page.goto(self.live_server_url + "/login/")
            page.locator("#id_username").fill(user.username)
            page.locator("#id_password").fill(password)
            page.get_by_text("Sign in", exact=True).click()
            page.get_by_text("Diagnostics →").click()
            page.get_by_role("button", name="Start diagnostic").click()
            for _ in range(6):
                key = answers[page.locator("h1").inner_text().strip()]
                wrong = next(
                    label
                    for label in page.locator(".option").all()
                    if label.inner_text().strip() != key
                )
                wrong.click()
                expect(page.locator("output")).to_have_text("Saved")
                page.locator("#submitAnswer").click()
                page.locator("button[value=next]").click()
            expect(page.locator("h1")).to_have_text("Diagnostic report")
            expect(page.get_by_text("Repeated difficulty", exact=False)).to_have_count(
                3
            )
            expect(
                page.get_by_role("button", name="Start retest", exact=False)
            ).to_have_count(3)
            expect(page.get_by_text("Current corrective work")).to_be_visible()
            page.locator("input[name=completed]").first.check()
            page.get_by_role("button", name="Start retest", exact=False).first.click()
            expect(page.locator("#quiz")).to_be_visible()
            browser.close()
        self.assertEqual(user.diagnostics.get().state, "Partial")


class PlannerBrowser(StaticLiveServerTestCase):
    def test_plan_replan_and_execute(self):
        from unittest.mock import patch

        from django.utils import timezone

        call_command("seed_demo")
        password = secrets.token_urlsafe()
        u = User.objects.create_user("planning", password=password)
        Profile.objects.create(user=u, name="Planner")
        # Leave room in today's windows even for a test started near midnight.
        at = timezone.localtime().replace(hour=9, minute=0, second=0, microsecond=0)
        with (
            patch("django.utils.timezone.now", return_value=at),
            sync_playwright() as driver,
        ):
            browser = driver.chromium.launch(
                channel=os.getenv("ORBIT_BROWSER", "chrome")
            )
            page = browser.new_page(viewport={"width": 390, "height": 844})
            page.set_default_timeout(6000)
            page.goto(self.live_server_url + "/login/")
            page.locator("#id_username").fill(u.username)
            page.locator("#id_password").fill(password)
            page.get_by_text("Sign in", exact=True).click()
            page.get_by_text("Study planner →").click()
            page.get_by_text("Planning preferences", exact=True).click()
            page.locator("#id_weekend_minutes").fill("60")
            page.get_by_text("Save changes", exact=True).click()
            page.get_by_text("Preview study plan", exact=True).click()
            expect(page.get_by_text("Rolling roadmap", exact=True)).to_be_visible()
            self.assertLessEqual(
                page.evaluate("document.documentElement.scrollWidth"), 390
            )
            page.get_by_text("Use this plan", exact=True).click()
            page.get_by_text("Protect task", exact=True).last.click()
            page.get_by_text("Preview study plan", exact=True).click()
            page.get_by_text("Use this plan", exact=True).click()
            expect(page.get_by_text("Unlock", exact=True).first).to_be_visible()
            page.get_by_text("Start task", exact=True).first.click()
            page.locator("input[name=answer]").first.check()
            expect(page.locator("output")).to_have_text("Saved")
            page.on("dialog", lambda d: d.accept())
            page.locator("#submitAnswer").click()
            page.wait_for_selector("#quiz", state="detached")
            page.set_viewport_size({"width": 1280, "height": 800})
            page.goto(self.live_server_url + "/planner/")
            expect(
                page.get_by_text("Planning inputs changed.", exact=False)
            ).to_be_visible()
            page.get_by_text("Preview study plan", exact=True).click()
            page.get_by_text("Use this plan", exact=True).click()
            expect(page.get_by_text("Plan history", exact=True)).to_be_visible()
            browser.close()
        self.assertEqual(u.attempt_set.filter(submitted__isnull=False).count(), 1)


class CoachingBrowser(StaticLiveServerTestCase):
    def test_import_and_report(self):
        import json
        from datetime import timedelta

        from django.utils import timezone

        from .models import CoachingActivity

        call_command("seed_demo")
        password = secrets.token_urlsafe()
        u = User.objects.create_user("coach-student", password=password)
        Profile.objects.create(user=u, name="Learner", minutes=360)
        dt = timezone.localtime().replace(second=0, microsecond=0) - timedelta(hours=3)
        raw = json.dumps(
            [
                dict(
                    external="mobile",
                    subject="Physics",
                    title="Circuits",
                    kind="Live",
                    minutes=30,
                    start=dt.isoformat(),
                    end=(dt + timedelta(minutes=30)).isoformat(),
                )
            ]
        )
        with sync_playwright() as driver:
            browser = driver.chromium.launch(
                channel=os.getenv("ORBIT_BROWSER", "chrome")
            )
            p = browser.new_page(viewport={"width": 390, "height": 844})
            p.set_default_timeout(5000)
            p.goto(self.live_server_url + "/login/")
            p.locator("#id_username").fill(u.username)
            p.locator("#id_password").fill(password)
            p.get_by_text("Sign in", exact=True).click()
            p.get_by_text("Coaching →", exact=True).click()
            p.get_by_text("Add course", exact=True).click()
            p.locator("#id_provider").fill("Local")
            p.locator("#id_category").select_option("Offline")
            p.locator("#id_batch").fill("Group")
            p.locator("#id_subjects").fill("Physics")
            p.get_by_text("Save course", exact=True).click()
            p.get_by_text("Add or import schedule", exact=True).click()
            p.locator("[name=raw]").fill(raw)
            p.get_by_text("Preview import", exact=True).click()
            p.get_by_text("Confirm schedule", exact=True).click()
            p.get_by_text("Report progress", exact=True).click()
            p.locator("select[name=state]").select_option("Missed")
            p.get_by_text("Save report", exact=True).click()
            expect(p.get_by_role("heading", name="Circuits · Missed")).to_be_visible()
            self.assertLessEqual(
                p.evaluate("document.documentElement.scrollWidth"), 390
            )
            p.get_by_text("Preview study changes", exact=True).click()
            p.get_by_text("Preview study plan", exact=True).click()
            p.get_by_text("Use this plan", exact=True).click()
            expect(p.get_by_text("Rolling roadmap", exact=True)).to_be_visible()
            browser.close()
        self.assertEqual(CoachingActivity.objects.get().progress, "Missed")
        self.assertFalse(u.attempt_set.exists())
