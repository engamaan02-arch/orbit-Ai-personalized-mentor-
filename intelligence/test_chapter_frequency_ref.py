"""Tests for Phase 48.5 Longitudinal Chapter & Topic Frequency Reference (80 entries, 8,211 counts)."""

from __future__ import annotations

from django.contrib.auth.models import User
from django.test import TestCase

from intelligence import brain_tools
from intelligence import historical_learning as hl
from study.models import Concept, Profile, Question


class ChapterFrequencyReferenceTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("freq_tester", password="pw-long-enough-123")
        Profile.objects.create(user=self.user, name="Freq Tester", minutes=60)

    def test_exact_80_entries_and_reconciliation(self):
        ref = hl.get_chapter_frequency_reference()
        self.assertEqual(ref["status"], "ok")
        self.assertEqual(ref["verification_status"], "owner_supplied_external_aggregate_unverified")
        self.assertEqual(ref["counting_methodology_status"], "unverified_external_publisher")
        self.assertEqual(len(ref["records"]), 80)

        rec = ref["reconciliation"]
        self.assertEqual(rec["total_entries"], 80)
        self.assertEqual(rec["total_reported_count"], 8211)
        self.assertEqual(rec["by_subject"]["Biology"], {"entries": 32, "reported_count": 3917})
        self.assertEqual(rec["by_subject"]["Chemistry"], {"entries": 21, "reported_count": 2017})
        self.assertEqual(rec["by_subject"]["Physics"], {"entries": 27, "reported_count": 2277})
        self.assertEqual(rec["canonical_chapters_total"], 50)

    def test_missing_ray_optics_is_not_zero(self):
        ref = hl.get_chapter_frequency_reference()
        missing = ref["missing_entries"]
        self.assertTrue(any("Ray Optics" in m["chapter"] and m["status"] == "missing_not_zero" for m in missing))

        # Missing chapter in priority engine returns external_missing_not_zero=True (NOT zero importance!)
        pr = hl.compute_chapter_priority_v2(
            chapter_code="p20-ch",
            knowledge_gap_score=0.9,
            retention_due_score=0.5,
            prerequisite_score=0.6,
            remaining_syllabus_score=1.0,
            confidence_mismatch_score=0.2,
            direct_observed_sessions=0,
        )
        self.assertTrue(pr["external_missing_not_zero"])
        self.assertEqual(pr["historical_source"], "missing_not_zero")
        self.assertTrue(pr["mandatory_syllabus_retained"])

    def test_priority_cap_and_foundations_override_frequency(self):
        # High external frequency + ZERO student gap must score LOWER than low/missing frequency + HIGH gap!
        high_freq_strong = hl.compute_chapter_priority_v2(
            chapter_code="b7-ch",  # 201+198+136 = 535 reported
            knowledge_gap_score=0.0,
            retention_due_score=0.0,
            prerequisite_score=0.0,
            remaining_syllabus_score=0.0,
            confidence_mismatch_score=0.0,
            direct_observed_sessions=0,
        )
        low_freq_weak = hl.compute_chapter_priority_v2(
            chapter_code="c20-ch",  # 7 reported
            knowledge_gap_score=1.0,
            retention_due_score=1.0,
            prerequisite_score=0.8,
            remaining_syllabus_score=0.8,
            confidence_mismatch_score=0.5,
            direct_observed_sessions=0,
        )
        self.assertLessEqual(high_freq_strong["historical_component"], hl.UNVERIFIED_EXTERNAL_AGGREGATE_CAP)
        self.assertGreater(low_freq_weak["priority_score"], high_freq_strong["priority_score"])
        self.assertTrue(low_freq_weak["mandatory_syllabus_retained"])

        # Direct extracted evidence preferred over unverified external aggregate
        direct = hl.compute_chapter_priority_v2(
            chapter_code="b7-ch",
            knowledge_gap_score=0.5,
            retention_due_score=0.2,
            prerequisite_score=0.4,
            remaining_syllabus_score=0.3,
            confidence_mismatch_score=0.1,
            direct_observed_sessions=6,
            direct_total_sessions=8,
        )
        self.assertEqual(direct["historical_source"], "direct_extracted_8_session_sample")

    def test_no_pyq_duplication_and_brain_tool_separation(self):
        # Confirm reference dataset never inserted fake historical questions or duplicate concepts
        self.assertEqual(Question.objects.count(), 0)
        self.assertEqual(Concept.objects.count(), 0)

        out = brain_tools._t_get_chapter_frequency_reference(
            self.user, "Preview", chapter_code="b7-ch"
        )
        self.assertEqual(out["status"], "ok")
        self.assertEqual(out["verification_status"], "owner_supplied_external_aggregate_unverified")
        self.assertIn("NOT official NEET 2027", out["disclaimer"])
        self.assertIn("cross_validation", out)
        self.assertIn("NEVER added together", out["cross_validation"]["warning"])
