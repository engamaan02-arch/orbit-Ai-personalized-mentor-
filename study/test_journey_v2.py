"""Phase 48.7 + Phase 49 end-to-end tests: unified workspace resolver, complete 9-step
onboarding (first-timer & repeater), dynamic previous attempts, confidence states
(explicit 0% vs unanswered vs not_studied), BaselineReportSnapshot, target/timeline
no-x720 guard, 3-8 hr/day capacity scenarios, master roadmap atomic StudyPlan activation,
dashboard integration, AI Brain journey context, and cross-account isolation.
"""

from __future__ import annotations

from datetime import date, timedelta

from django.contrib.auth.models import User
from django.test import Client, TestCase
from django.utils import timezone

from intelligence import brain_tools
from study import auth_service, journey_service, journey_v2, preview
from study.models import (
    AcademicSource,
    BaselineReportSnapshot,
    ChapterConfidence,
    Concept,
    PreviousNeetAttempt,
    Profile,
    Question,
    StudentOnboarding,
    StudyPlan,
    SyllabusNode,
    SyllabusVersion,
)


class CompleteStudentJourneyV2Tests(TestCase):
    def setUp(self):
        self.ver = SyllabusVersion.objects.create(
            code="nmc-2026-map2",
            organization="NMC",
            year=2026,
            state="Draft",
            title="Provisional 2026",
            url="https://example.org",
            expected_units=3,
        )
        self.src = AcademicSource.objects.create(
            code="orbit-j2-src",
            category="AI candidate",
            name="Journey v2 Test Source",
            provider="Orbit",
            reference="internal://j2",
            syllabus="nmc-2026-map2",
            can_import=True,
            can_store=True,
            can_redistribute=False,
            verified=False,
        )
        self.chapters = []
        for idx, (subj, chap, cid) in enumerate(
            [
                ("Physics", "Measurement", "p1-1"),
                ("Chemistry", "Atomic structure", "c2-1"),
                ("Biology", "Cells", "b3-1"),
            ]
        ):
            c = Concept.objects.create(
                code=cid, subject=subj, chapter=chap, name=f"Core {subj}", version="nmc-2026-map2", task="Solve carefully"
            )
            sub = SyllabusNode.objects.create(version=self.ver, code=f"s-{idx}", kind="Subject", name=subj, subject=subj)
            unit = SyllabusNode.objects.create(version=self.ver, code=f"u-{idx}", kind="Unit", name=f"Unit {idx}", subject=subj, parent=sub)
            ch = SyllabusNode.objects.create(version=self.ver, code=f"ch-{idx}", kind="Chapter", name=chap, subject=subj, parent=unit)
            top = SyllabusNode.objects.create(version=self.ver, code=f"t-{idx}", kind="Topic", name=f"Topic {idx}", subject=subj, parent=ch)
            SyllabusNode.objects.create(version=self.ver, code=f"n-{idx}", kind="Concept", name=c.name, subject=subj, parent=top, concept=c)
            self.chapters.append(ch)
            Question.objects.create(
                code=f"j2-{idx}-1", family=f"j2-fam-{idx}-1", version=1, purpose="Diagnostic",
                state="Pending", demo=False, authoring="AI", concept=c, reference=self.src,
                source="internal://j2", syllabus="nmc-2026-map2",
                stem=f"Independent diagnostic question for {subj} chapter {chap}?",
                options=["Choice A", "Choice B", "Choice C", "Choice D"], key=0,
                explanation="Choice A is derived from the core principle.",
                difficulty="Medium", shuffle_safe=True, fingerprint=f"fp-j2-{idx}", shape=f"sh-j2-{idx}",
            )

        self.staff = User.objects.create_user("staff_inv", password="pw-long-enough-123", is_staff=True)
        Profile.objects.create(user=self.staff, name="Staff", minutes=60)

    def _register_and_verify(self, email: str, name: str, *, grant_preview: bool = True) -> User:
        _, raw_code = auth_service.create_invite(created_by=self.staff, allowed_email=email, label="Test")
        user = auth_service.register_student(
            full_name=name, email=email, password="StrongPassword!2027",
            password_confirm="StrongPassword!2027", accept_policies=True, invite_code=raw_code,
        )
        # Mark email verified directly (testing local verification flow)
        user.security.email_verified = True
        user.security.verified_at = timezone.now()
        user.security.save(update_fields=["email_verified", "verified_at"])
        if grant_preview:
            preview.set_preview_access(user, enabled=True, actor=self.staff)
        return user

    def test_full_journey_first_timer_end_to_end(self):
        user = self._register_and_verify("student1@example.org", "Test First Timer")
        c = Client()
        c.force_login(user)

        # Unified resolver defaults authorized user to Preview (never silently Demo!)
        r_home = c.get("/onboarding/")
        self.assertRedirects(r_home, "/onboarding/profile/")

        # Step 1: Personal & academic profile
        r1 = c.post(
            "/onboarding/profile/",
            {
                "name": "Aisha",
                "full_name": "Aisha Pilot",
                "age_band": "17-18",
                "language": "Hinglish",
                "exam_year": "2027",
                "class_status": "Class 12",
                "preparation_mode": "Hybrid",
                "coaching": "Mon-Fri 4-7 PM",
                "resources": "NCERT + modules",
                "difficulties": "Numerical physics",
            },
        )
        self.assertRedirects(r1, "/onboarding/attempts/")
        ob = StudentOnboarding.objects.get(user=user)
        self.assertEqual(ob.preparation_mode, "Hybrid")

        # Step 2: First-time aspirant (0 previous attempts)
        r2 = c.post("/onboarding/attempts/", {"previous_attempts_count": "0"})
        self.assertRedirects(r2, "/onboarding/confidence/")
        hist = journey_v2.compute_attempt_history_analysis(user)
        self.assertFalse(hist["is_repeater"])
        self.assertIsNone(hist["latest_total"])

        # Step 3: Explicit 0% vs not_studied vs unsure (never silent 50%!)
        journey_service.save_chapter_confidence(
            user=user, version=self.ver, node=self.chapters[0], status="rated", confidence=0, study_state="forgotten"
        )
        journey_service.save_chapter_confidence(
            user=user, version=self.ver, node=self.chapters[1], status="not_studied", confidence=None, study_state="not_started"
        )
        journey_service.save_chapter_confidence(
            user=user, version=self.ver, node=self.chapters[2], status="unsure", confidence=None, study_state="revising"
        )
        c0 = ChapterConfidence.objects.get(user=user, node=self.chapters[0])
        c1 = ChapterConfidence.objects.get(user=user, node=self.chapters[1])
        self.assertEqual(c0.confidence, 0)  # Explicit 0% preserved!
        self.assertIsNone(c1.confidence)    # Not studied stays NULL!

        r3 = c.post("/onboarding/confidence/", {"action": "confirm"})
        self.assertRedirects(r3, "/onboarding/diagnostic/")

        # Step 4: Diagnostic preflight uses unified Preview workspace & 50/25/15 v2 policy
        r4_get = c.get("/onboarding/diagnostic/")
        self.assertEqual(r4_get.status_code, 200)
        self.assertContains(r4_get, "Start 180-Q Baseline Diagnostic (720 Marks")

        # Step 5: Save versioned BaselineReportSnapshot -> Step 6 Target
        r5 = c.post("/baseline/")
        self.assertRedirects(r5, "/onboarding/target/")
        snap = BaselineReportSnapshot.objects.get(user=user, workspace="Preview")
        self.assertEqual(snap.version, 1)
        self.assertIn("extracted_questions", snap.historical_context)

        # Step 6: Target score & editable provisional exam date (no x720!)
        ex_date = (date.today() + timedelta(days=150)).isoformat()
        r6 = c.post("/onboarding/target/", {"target": "650", "exam_year": "2027", "provisional_exam_date": ex_date})
        self.assertRedirects(r6, "/onboarding/capacity/")
        user.refresh_from_db()
        user = User.objects.get(pk=user.pk)
        tl = journey_v2.compute_timeline_and_target(user)
        self.assertEqual(tl["target_score"], 650)
        self.assertIsNone(tl["target_gap_marks"])  # No prior NEET score -> no fake gap!
        self.assertIn("NOT multiplied by 720", tl["projection_disclaimer"])

        # Step 7: Capacity scenarios 3-8 hr/day + custom
        r7_get = c.get("/onboarding/capacity/")
        self.assertEqual(r7_get.status_code, 200)
        self.assertContains(r7_get, "3 hr/day")
        self.assertContains(r7_get, "8 hr/day")
        r7 = c.post(
            "/onboarding/capacity/",
            {"weekday_hours": "5.5", "weekend_hours": "7", "preferred_study_period": "Morning", "session_minutes": "45", "break_minutes": "10", "rest_days": "Sun"},
        )
        self.assertRedirects(r7, "/onboarding/roadmap/")

        # Step 8: Master Roadmap activation creates real persisted StudyPlan & unlocks main dashboard!
        r8_get = c.get("/onboarding/roadmap/")
        self.assertEqual(r8_get.status_code, 200)
        self.assertContains(r8_get, "Phase 1")
        r8 = c.post("/onboarding/roadmap/")
        self.assertRedirects(r8, "/")
        self.assertTrue(StudyPlan.objects.filter(user=user, workspace="Preview").exists())

        # Step 9: Dashboard answers "What should I study right now?" in Preview (NOT Demo!)
        r_dash = c.get("/")
        self.assertEqual(r_dash.status_code, 200)
        self.assertContains(r_dash, "Start today's study")
        self.assertContains(r_dash, "Target 650/720")
        self.assertContains(r_dash, "Preview")

        # AI Brain sees complete authorized student journey context!
        ctx = brain_tools._t_get_student_journey_context(user, "Preview")
        self.assertTrue(ctx["onboarding_complete"])
        self.assertEqual(ctx["target_score"], 650)
        self.assertEqual(ctx["daily_capacity_hours"], 5.5)
        self.assertEqual(ctx["latest_baseline_snapshot"]["version"], 1)

        # AI Tutor & Brain now see all 3 canonical Preview concepts (NOT Demo-only!)
        r_brain = c.get("/brain/")
        self.assertEqual(r_brain.status_code, 200)
        self.assertContains(r_brain, "Core Physics")

    def test_repeater_multiple_attempts_and_isolation(self):
        rep = self._register_and_verify("repeater@example.org", "Repeater User")
        other = self._register_and_verify("other@example.org", "Isolated User", grant_preview=False)
        c = Client()
        c.force_login(rep)
        c.post(
            "/onboarding/attempts/",
            {
                "previous_attempts_count": "2",
                "year_1": "2025", "total_1": "480", "physics_1": "90", "chemistry_1": "120", "biology_1": "270",
                "year_2": "2026", "total_2": "565", "physics_2": "", "chemistry_2": "140", "biology_2": "310", "rank_2": "85000",
            },
        )
        self.assertEqual(PreviousNeetAttempt.objects.filter(user=rep).count(), 2)
        an = journey_v2.compute_attempt_history_analysis(rep)
        self.assertEqual(an["trend"], "improving")
        self.assertEqual(an["latest_total"], 565)
        self.assertIsNone(an["subject_latest"]["Physics"])  # Unknown stays None!
        self.assertIn("+85", an["trend_note"])

        # Cross-account isolation & Preview access boundary
        c2 = Client()
        c2.force_login(other)
        self.assertEqual(PreviousNeetAttempt.objects.filter(user=other).count(), 0)
        self.assertEqual(c2.get("/preview/").status_code, 403)
        self.assertEqual(c2.post("/workspace/", {"workspace": "Preview"}).status_code, 403)
