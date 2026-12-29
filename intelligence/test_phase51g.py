"""Phase 51G Acceptance Tests — All 10 Historical PYQ Integration & Safety Checks."""

from __future__ import annotations

import json
from datetime import timedelta

from django.contrib.auth.models import User
from django.test import TestCase
from django.utils import timezone

from intelligence.pyq_engine import (
    MAX_HISTORICAL_PLANNER_WEIGHT,
    bounded_planner_historical_weight,
    check_pyq_eligibility,
    evaluate_full_paper_eligibility,
    next_progression_stage,
    score_historical_attempt,
    select_pyq_practice,
)
from study.models import AcademicSource, Attempt, Concept, Mistake, Profile, Question


class Phase51GPYQAcceptanceTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="pyq51g_u", password="Strong!Password1")
        Profile.objects.create(user=self.user, name="PYQ", language="Hinglish", minutes=180)
        self.c_ohm = Concept.objects.create(
            code="ohm", subject="Physics", chapter="Current", name="Ohm law", task="Apply V=IR."
        )
        self.c_bio = Concept.objects.create(
            code="cell", subject="Biology", chapter="Cell", name="Cell unit", task="Cell basics."
        )
        self.src_verified = AcademicSource.objects.create(
            code="pyq-auth-verified",
            category="Official paper",
            name="Synthetic Authorized Paper",
            provider="SyntheticNTA",
            reference="auth-2024",
            syllabus="nmc-2026-map2",
            verified=True,
            checked=timezone.localdate(),
            can_import=True,
            can_store=True,
            can_redistribute=True,
        )
        self.src_unverified = AcademicSource.objects.create(
            code="pyq-unverified-pdf",
            category="Historical",
            name="Owner Unverified PDF",
            provider="Coaching",
            reference="unv-2025",
            syllabus="nmc-2026-map2",
            verified=False,
            can_import=False,
            can_store=True,
            can_redistribute=False,
        )
        self.src_orig = AcademicSource.objects.create(
            code="orig-src",
            category="Original",
            name="Orbit Original",
            provider="Orbit",
            reference="orig",
            syllabus="nmc-2026-map2",
        )

    def _mk_q(self, code, fam, concept, src, *, key_auth="official_final", session="neet-2024", year=2024, booklet="A", bgroup=None, dup_of=None, qno=1, key=0, purpose="Practice"):
        return Question.objects.create(
            code=code,
            family=fam,
            concept=concept,
            purpose=purpose,
            state="Pending",
            demo=False,
            stem=f"Synthetic question {code} for V=IR or cell.",
            options=["Opt A", "Opt B", "Opt C", "Opt D"],
            key=key,
            explanation="Step-by-step verified synthetic explanation.",
            source="synthetic-51g",
            reference=src,
            syllabus="nmc-2026-map2",
            notes=json.dumps(
                {
                    "exam_year": year,
                    "session_id": session,
                    "booklet_code": booklet,
                    "booklet_group": bgroup or fam,
                    "duplicate_of": dup_of,
                    "original_q_no": qno,
                    "key_authority": key_auth,
                }
            ),
        )

    def test_1_2_3_4_weakness_pyq_provenance_error_updates_and_fresh_retest(self):
        q_orig = self._mk_q("o-1", "fo-1", self.c_ohm, self.src_orig, key_auth="missing", session="")
        q_pyq = self._mk_q("p-2024-1", "fp-1", self.c_ohm, self.src_verified, qno=42)

        # Student answers original independently (no error yet) -> recommends eligible PYQ
        Attempt.objects.create(
            user=self.user, workspace="Preview", question=q_orig, family=q_orig.family,
            answer=0, correct=True, independent=True, confidence="Sure", submitted=timezone.now() - timedelta(hours=1),
        )
        prog_before = next_progression_stage(self.user, "ohm", "Preview")
        self.assertEqual(prog_before["stage"], "eligible_historical_pyq")

        # 2. Eligible PYQ returned with accurate year/session provenance
        res = select_pyq_practice(self.user, "Preview", concept_id="ohm")
        self.assertEqual(res["count"], 1)
        self.assertEqual(res["items"][0]["year"], 2024)
        self.assertEqual(res["items"][0]["session_id"], "neet-2024")
        self.assertEqual(res["items"][0]["original_q_no"], 42)
        self.assertEqual(res["items"][0]["key_authority"], "official_final")

        # 3 & 4. Error on PYQ updates concept evidence -> schedules fresh independent retest!
        a_err = Attempt.objects.create(
            user=self.user, workspace="Preview", question=q_pyq, family=q_pyq.family,
            answer=1, correct=False, independent=True, confidence="Fully confident", submitted=timezone.now(),
        )
        Mistake.objects.create(origin=a_err, status="Correction assigned")
        prog_after = next_progression_stage(self.user, "ohm", "Preview")
        self.assertEqual(prog_after["stage"], "fresh_independent_retest")
        self.assertTrue(prog_after["distinction"]["pyq_memorization_guard"])

    def test_5_6_complete_vs_incomplete_historical_exam_gate(self):
        q1 = self._mk_q("e1", "fe1", self.c_ohm, self.src_verified, key=0)
        q2 = self._mk_q("e2", "fe2", self.c_bio, self.src_verified, key=1)
        # 5. Complete authorized & keyed paper passes
        ok = evaluate_full_paper_eligibility(session_id="neet-2024", expected_slots=2, records=[q1, q2])
        self.assertTrue(ok["can_run_full_exam"])
        scored = score_historical_attempt([q1, q2], {q1.pk: 0, q2.pk: 2})
        self.assertEqual(scored["total_score"], 3)  # +4 - 1
        self.assertEqual(scored["weak_concepts"], ["cell"])

        # 6. Incomplete OR unverified paper MUST be blocked from full exam mode
        inc = evaluate_full_paper_eligibility(session_id="neet-2024", expected_slots=10, records=[q1, q2])
        self.assertFalse(inc["can_run_full_exam"])
        self.assertTrue(any("incomplete_extraction" in b for b in inc["blockers"]))

        q_coach = self._mk_q("c1", "fc1", self.c_ohm, self.src_unverified, key_auth="coaching_unverified", session="neet-2025", year=2025)
        unv = evaluate_full_paper_eligibility(session_id="neet-2025", expected_slots=1, records=[q_coach])
        self.assertFalse(unv["can_run_full_exam"])
        self.assertEqual(check_pyq_eligibility(q_coach).status, "analytics_only")

    def test_7_duplicate_booklet_variants_deduped(self):
        self._mk_q("b-e1", "fg-1", self.c_ohm, self.src_verified, session="neet-2020", year=2020, booklet="E1", bgroup="same-2020-q1")
        self._mk_q("b-g1", "fg-2", self.c_ohm, self.src_verified, session="neet-2020", year=2020, booklet="G1", bgroup="same-2020-q1", dup_of="b-e1")
        res = select_pyq_practice(self.user, "Preview", session_id="neet-2020")
        self.assertEqual(res["count"], 1)
        self.assertEqual(res["items"][0]["booklet_code"], "E1")

    def test_8_bounded_historical_planner_weight(self):
        w_ohm = bounded_planner_historical_weight("ohm")
        w_rare = bounded_planner_historical_weight("unknown-rare-concept")
        self.assertLessEqual(w_ohm["historical_weight"], MAX_HISTORICAL_PLANNER_WEIGHT)
        self.assertGreater(w_rare["historical_weight"], 0.0)
        self.assertFalse(w_rare["zeroed_out"])

    def test_9_held_out_session_never_leaks_into_practice(self):
        self._mk_q("h-1", "fh-1", self.c_ohm, self.src_verified, session="neet-2026-holdout", year=2026)
        self._mk_q("p-1", "fp-2", self.c_ohm, self.src_verified, session="neet-2023", year=2023)
        res = select_pyq_practice(
            self.user, "Preview", concept_id="ohm", held_out_sessions=frozenset({"neet-2026-holdout"})
        )
        self.assertEqual(res["count"], 1)
        self.assertEqual(res["items"][0]["session_id"], "neet-2023")
        self.assertEqual(res["blocked_reasons"].get("held_out_session_protected"), 1)

    def test_10_unverified_real_records_quarantined_and_zero_staff_escalation(self):
        q_unv = self._mk_q("u-1", "fu-1", self.c_ohm, self.src_unverified, key_auth="compilation_unverified")
        res = select_pyq_practice(self.user, "Preview", concept_id="ohm")
        self.assertEqual(res["count"], 0)
        self.assertGreaterEqual(res["blocked_reasons"].get("rights_unverified_analytics_only", 0), 1)
        self.assertEqual(check_pyq_eligibility(q_unv).status, "analytics_only")
        self.assertFalse(self.user.is_staff or self.user.is_superuser)

    def test_11_strict_100pct_gate_dropped_and_multiple_correct_and_real_views(self):
        from django.test import Client

        from study.models import AccountSecurity

        # Strict 100% gate: 19/20 (95%) MUST be rejected from authentic complete exam mode!
        qs_19 = [self._mk_q(f"s-{i}", f"fs-{i}", self.c_ohm, self.src_verified, qno=i + 1) for i in range(19)]
        partial = evaluate_full_paper_eligibility(session_id="neet-2024", expected_slots=20, records=qs_19)
        self.assertFalse(partial["can_run_full_exam"])
        self.assertIn("Partial historical practice", partial["mode_label"])

        # Missing diagram rejected
        q_diag = self._mk_q("d-miss", "fd-1", self.c_ohm, self.src_verified, qno=20)
        n = json.loads(q_diag.notes)
        n["diagram_dependent"] = True
        q_diag.notes = json.dumps(n)
        q_diag.save(update_fields=["notes"])
        miss_d = evaluate_full_paper_eligibility(session_id="neet-2024", expected_slots=20, records=qs_19 + [q_diag])
        self.assertFalse(miss_d["can_run_full_exam"])
        self.assertEqual(miss_d["missing_diagrams"], 1)

        # Dropped (+4 bonus) & multiple-correct official key scoring
        q_drop = self._mk_q("drp-1", "fdrp", self.c_ohm, self.src_verified, key=0)
        nd = json.loads(q_drop.notes)
        nd["dropped"] = True
        q_drop.notes = json.dumps(nd)
        q_drop.save(update_fields=["notes"])

        q_multi = self._mk_q("mul-1", "fmul", self.c_bio, self.src_verified, key=0)
        nm = json.loads(q_multi.notes)
        nm["accepted_keys"] = [0, 2]
        q_multi.notes = json.dumps(nm)
        q_multi.save(update_fields=["notes"])

        sc = score_historical_attempt([q_drop, q_multi], {q_drop.pk: None, q_multi.pk: 2})
        self.assertEqual(sc["total_score"], 8)  # 4 bonus (dropped) + 4 (accepted multi-key)
        self.assertEqual(sc["dropped"], 1)

        # Real /pyq/ view authorization: unauthorized 403, authorized Preview 200 showing verified provenance!
        c = Client()
        c.force_login(self.user)
        self.assertEqual(c.get("/pyq/").status_code, 403)
        AccountSecurity.objects.create(user=self.user, preview_enabled=True, email_verified=False)
        r = c.get("/pyq/", {"concept": "ohm"})
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "official_final")
        self.assertContains(r, "10-Step Learning Progression")

        # Decision sensitivity: weight changes measurably with historical observation count (within cap <= 0.15)
        from unittest.mock import patch

        with patch("intelligence.pyq_engine.hl.get_concept_historical_profile", return_value={"observed_appearance_count": 0}):
            w0 = bounded_planner_historical_weight("ohm")["historical_weight"]
        with patch("intelligence.pyq_engine.hl.get_concept_historical_profile", return_value={"observed_appearance_count": 10}):
            w10 = bounded_planner_historical_weight("ohm")["historical_weight"]
        self.assertGreater(w10, w0)
        self.assertLessEqual(w10, MAX_HISTORICAL_PLANNER_WEIGHT)
