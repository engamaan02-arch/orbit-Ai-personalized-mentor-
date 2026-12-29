"""Comprehensive Tests for Phase 51F.1 Persistent Mock Examination System."""

from __future__ import annotations

from datetime import timedelta

from django.contrib.auth.models import User
from django.db import IntegrityError, transaction
from django.test import Client, TestCase

from study.mock_service import (
    InsufficientSupplyError,
    audit_consecutive_mock_supply,
    create_mock_session,
    finalize_mock_session,
    save_mock_response,
)
from study.models import (
    AcademicSource,
    AccountSecurity,
    Attempt,
    Concept,
    LearningEvent,
    Mistake,
    MockExamItem,
    Profile,
    Question,
)


def _seed_pool(count_p=45, count_c=45, count_b=90):
    src = AcademicSource.objects.create(
        code="m51f1-src",
        category="Original",
        name="Synthetic 51F1",
        provider="Orbit",
        reference="m51f1",
        syllabus="nmc-2026-map2",
    )
    concepts = {
        "Physics": Concept.objects.create(code="mp-f1", subject="Physics", chapter="Kinematics", name="P F1", task="T"),
        "Chemistry": Concept.objects.create(code="mc-f1", subject="Chemistry", chapter="Stoichiometry", name="C F1", task="T"),
        "Biology": Concept.objects.create(code="mb-f1", subject="Biology", chapter="Cell Biology", name="B F1", task="T"),
    }
    objs = []
    for subj, n in (("Physics", count_p), ("Chemistry", count_c), ("Biology", count_b)):
        c = concepts[subj]
        for i in range(n):
            objs.append(
                Question(
                    code=f"m51f1-{subj[0]}-{i}",
                    family=f"fam-{subj[0]}-{i}",
                    concept=c,
                    purpose="Practice",
                    state="Pending",
                    demo=False,
                    difficulty="Easy" if i % 3 == 0 else ("Medium" if i % 3 == 1 else "Hard"),
                    kind="Single MCQ",
                    stem=f"Mock question {subj} #{i}: calculate x.",
                    options=[f"{subj} opt 0", f"{subj} opt 1", f"{subj} opt 2", f"{subj} opt 3"],
                    key=i % 4,
                    explanation=f"SECRET_EXP_{subj}_{i} step-by-step derivation.",
                    source="m51f1",
                    reference=src,
                    syllabus="nmc-2026-map2",
                )
            )
    Question.objects.bulk_create(objs)
    return src, concepts


class PersistentMockSystemTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("mock_u1", password="strong-password-1")
        self.other = User.objects.create_user("mock_u2", password="strong-password-2")
        Profile.objects.create(user=self.user, name="Student 1", minutes=180)
        Profile.objects.create(user=self.other, name="Student 2", minutes=180)
        AccountSecurity.objects.create(user=self.user, preview_enabled=True)
        AccountSecurity.objects.create(user=self.other, preview_enabled=True)
        self.src, self.concepts = _seed_pool(45, 45, 90)

    def test_01_full_180_mock_lifecycle_snapshot_immutability_and_zero_leakage(self):
        session = create_mock_session(self.user, "Preview", mode_kind="full")
        items = list(session.items.order_by("position"))
        self.assertEqual(len(items), 180)
        self.assertEqual(len({it.family_snapshot for it in items}), 180)
        self.assertEqual(sum(1 for it in items if it.subject_snapshot == "Physics"), 45)
        self.assertEqual(sum(1 for it in items if it.subject_snapshot == "Chemistry"), 45)
        self.assertEqual(sum(1 for it in items if it.subject_snapshot == "Biology"), 90)

        # DB-level unique family constraint prevents duplicate family inside one mock!
        with self.assertRaises(IntegrityError), transaction.atomic():
            MockExamItem.objects.create(
                session=session,
                position=181,
                question=items[0].question,
                family_snapshot=items[0].family_snapshot,
                subject_snapshot="Physics",
                chapter_snapshot="Kinematics",
                concept_code_snapshot="mp-f1",
                stem_snapshot="dup",
                options_snapshot=["a", "b", "c", "d"],
                option_order=[0, 1, 2, 3],
                key_snapshot=0,
            )

        # Verify ZERO answer/explanation leakage on active exam page & autosave JSON
        c = Client()
        c.force_login(self.user)
        resp_take = c.get(f"/mocks/{session.public_id}/?q=1")
        self.assertEqual(resp_take.status_code, 200)
        body = resp_take.content.decode("utf-8")
        self.assertNotIn("SECRET_EXP_", body)
        self.assertNotIn("key_snapshot", body)

        # Cannot view result while exam is Running
        resp_res_early = c.get(f"/mocks/{session.public_id}/result/")
        self.assertEqual(resp_res_early.status_code, 302)

        # Pick 10 correct, 5 wrong (3 high-confidence), 2 mark-for-review, rest blank
        for idx, it in enumerate(items[:10]):
            correct_disp = it.option_order.index(it.key_snapshot)
            save_res = save_mock_response(
                self.user,
                session.public_id,
                it.position,
                selected_display=correct_disp,
                confidence="Mostly sure",
                delta_seconds=12,
            )
            self.assertTrue(save_res["accepted"])
            self.assertFalse(save_res["solution_revealed"])

        for idx, it in enumerate(items[10:15]):
            wrong_canon = (it.key_snapshot + 1) % 4
            wrong_disp = it.option_order.index(wrong_canon)
            conf = "Fully confident" if idx < 3 else "Not sure"
            save_mock_response(
                self.user,
                session.public_id,
                it.position,
                selected_display=wrong_disp,
                mark_for_review=(idx < 2),
                confidence=conf,
                delta_seconds=20,
            )

        # Refreshing /mocks/<uuid>/ preserves timer & saved response
        orig_exp = session.expires_at
        resp_reload = c.get(f"/mocks/{session.public_id}/?q=11")
        self.assertEqual(resp_reload.status_code, 200)
        session.refresh_from_db()
        self.assertEqual(session.expires_at, orig_exp)
        self.assertContains(resp_reload, "Unmark Review")

        # Mutating underlying Question AFTER mock start MUST NOT affect frozen evaluation!
        q0 = items[0].question
        q0.stem = "MUTATED_STEM"
        q0.key = (q0.key + 2) % 4
        q0.explanation = "MUTATED_EXP"
        q0.save(update_fields=["stem", "key", "explanation"])

        # Idempotent submit: twice yields identical snapshot & zero duplicate Mistakes/Attempts!
        snap1 = finalize_mock_session(self.user, session.public_id, reason="manual")
        snap2 = finalize_mock_session(self.user, session.public_id, reason="manual")
        self.assertEqual(snap1["total_score"], 35)  # 10*4 - 5*1 = 35
        self.assertEqual(snap1["negative_marks"], -5)
        self.assertEqual(snap1["correct"], 10)
        self.assertEqual(snap1["wrong"], 5)
        self.assertEqual(snap1["blank"], 165)
        self.assertEqual(len(snap1["high_confidence_wrong"]), 3)
        self.assertEqual(snap1["total_score"], snap2["total_score"])
        self.assertEqual(Attempt.objects.filter(user=self.user).count(), 15)
        self.assertEqual(Mistake.objects.filter(origin__user=self.user).count(), 5)
        self.assertEqual(LearningEvent.objects.filter(attempt__user=self.user).count(), 15)
        self.assertNotEqual(snap1["review_items"][0]["stem"], "MUTATED_STEM")
        self.assertIn("SECRET_EXP_", snap1["review_items"][0]["explanation"])

        # Post-submission edit MUST be rejected
        late = save_mock_response(self.user, session.public_id, 20, selected_display=0)
        self.assertFalse(late["accepted"])
        self.assertEqual(late["reason"], "mock_already_submitted")

        # Result view loads cleanly after submission
        r_res = c.get(f"/mocks/{session.public_id}/result/")
        self.assertEqual(r_res.status_code, 200)
        self.assertContains(r_res, "35 / 720")
        self.assertContains(r_res, "Post-Mock Learning Actions")

        # Exhausted families MUST NOT be silently reused for a second full mock!
        with self.assertRaises(InsufficientSupplyError):
            create_mock_session(self.user, "Preview", mode_kind="full")

    def test_02_owner_isolation_forced_expiry_and_historical_quarantine(self):
        session = create_mock_session(
            self.user, "Preview", mode_kind="subject", subject_filter="Physics", question_count=5, duration_minutes=10
        )
        c_other = Client()
        c_other.force_login(self.other)
        self.assertEqual(c_other.get(f"/mocks/{session.public_id}/").status_code, 403)
        self.assertEqual(c_other.post(f"/mocks/{session.public_id}/submit/").status_code, 403)
        self.assertEqual(c_other.get(f"/mocks/{session.public_id}/result/").status_code, 403)

        # Forced expiry blocks save and auto-submits cleanly
        expired_res = save_mock_response(
            self.user,
            session.public_id,
            1,
            selected_display=0,
            at=session.expires_at + timedelta(seconds=5),
        )
        self.assertFalse(expired_res["accepted"])
        self.assertEqual(expired_res["reason"], "timer_expired_auto_submitted")
        session.refresh_from_db()
        self.assertEqual(session.state, "Expired")

        # Historical quarantine: unverified/empty session MUST fail closed!
        with self.assertRaises(InsufficientSupplyError):
            create_mock_session(
                self.user, "Preview", mode_kind="historical", historical_session_id="neet-2024"
            )

    def test_03_supply_intelligence_and_hub_view(self):
        audit = audit_consecutive_mock_supply("Preview")
        self.assertEqual(audit["max_full_mocks"], 1)
        self.assertFalse(audit["milestones"]["3"]["feasible"])
        self.assertEqual(audit["milestones"]["3"]["shortfalls"]["Biology"], 180)

        c = Client()
        c.force_login(self.user)
        r = c.get("/mocks/")
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "Provisional")
        self.assertContains(r, "Max consecutive fresh full mocks")
        self.assertContains(r, "0 eligible verified papers")
