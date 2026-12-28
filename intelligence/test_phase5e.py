"""Phase 5E regression tests: historical answer-key resolution, scoring,
cross-language/paper deduplication, difficulty heuristic, chronological backtesting,
metadata-only analytics, and staff-only /historical/ dashboard.
"""

from django.contrib.auth.models import User
from django.test import Client, TestCase

from intelligence import exam_analytics
from intelligence import historical_pipeline as hp


class Phase5ETests(TestCase):
    def setUp(self):
        self.student = User.objects.create_user("s_5e", password="TestPassword!99")
        self.staff = User.objects.create_user(
            "st_5e", password="TestPassword!99", is_staff=True
        )

    def test_answer_key_version_resolution_and_scoring(self):
        keys = [
            {
                "exam_id": "SYN-2026",
                "question_number": 1,
                "status": "provisional",
                "revision_number": 0,
                "accepted_answers": ["A"],
            },
            {
                "exam_id": "SYN-2026",
                "question_number": 1,
                "status": "official",
                "revision_number": 1,
                "accepted_answers": ["B"],
            },
            {
                "exam_id": "SYN-2026",
                "question_number": 1,
                "status": "multiple_accepted",
                "revision_number": 2,
                "accepted_answers": ["B", "C"],
            },
            {
                "exam_id": "SYN-2026",
                "question_number": 2,
                "status": "dropped",
                "revision_number": 1,
                "accepted_answers": [],
            },
        ]
        eff = hp.resolve_effective_answer_keys(keys)
        self.assertEqual(eff[("SYN-2026", 1)]["status"], "multiple_accepted")
        self.assertEqual(eff[("SYN-2026", 1)]["history_count"], 3)
        self.assertTrue(eff[("SYN-2026", 1)]["was_revised"])
        self.assertEqual(
            hp.score_response_with_key("C", eff[("SYN-2026", 1)])["marks"], 4
        )
        self.assertEqual(
            hp.score_response_with_key("A", eff[("SYN-2026", 1)])["marks"], -1
        )
        self.assertEqual(
            hp.score_response_with_key(None, eff[("SYN-2026", 1)])["marks"], 0
        )
        dropped = hp.score_response_with_key("D", eff[("SYN-2026", 2)])
        self.assertEqual(dropped["outcome"], "dropped")
        self.assertFalse(dropped["counted"])

    def test_cross_language_and_paper_code_deduplication(self):
        qs = [
            {
                "historical_question_id": "Q1-EN-A",
                "exam_id": "E2025",
                "year": 2025,
                "paper_code": "A",
                "language": "English",
                "concept_id": "ohm",
                "family_id": "fam-ohm",
                "stem": "Find current for 10 V across 5 ohm.",
                "options": ["2 A", "1 A", "5 A", "50 A"],
            },
            {
                "historical_question_id": "Q1-HI-B",
                "exam_id": "E2025",
                "year": 2025,
                "paper_code": "B",
                "language": "Hindi",
                "concept_id": "ohm",
                "family_id": "fam-ohm",
                "stem": "Find current for 10 V across 5 ohm.",
                "options": ["50 A", "2 A", "5 A", "1 A"],
            },
            {
                "historical_question_id": "Q2-EN-A",
                "exam_id": "E2026",
                "year": 2026,
                "paper_code": "A",
                "language": "English",
                "concept_id": "mole",
                "family_id": "fam-mole",
                "stem": "How many moles in 18 g water?",
                "options": ["1", "2", "3", "4"],
            },
        ]
        res = hp.deduplicate_historical_questions(qs)
        self.assertEqual(res["total_occurrences"], 3)
        self.assertEqual(res["unique_questions"], 2)
        self.assertEqual(res["deduplicated_variants"], 1)
        self.assertEqual(res["unique_families"], 2)

    def test_difficulty_heuristic_and_backtesting(self):
        diff = hp.estimate_difficulty(
            reasoning_steps=3, concepts_involved=2, calculation_complexity=2
        )
        self.assertEqual(diff["estimated_band"], "Hard")
        self.assertFalse(diff["empirically_calibrated"])

        empty_bt = hp.backtest_concept_priority(
            [], train_until_year=2024, test_years=[2025]
        )
        self.assertEqual(empty_bt["status"], "insufficient_data")

        syn_recs = [
            {"year": 2023, "concept_id": "ohm", "data_origin": "synthetic"},
            {"year": 2024, "concept_id": "ohm", "data_origin": "synthetic"},
            {"year": 2024, "concept_id": "mole", "data_origin": "synthetic"},
            {"year": 2025, "concept_id": "ohm", "data_origin": "synthetic"},
            {"year": 2025, "concept_id": "cell", "data_origin": "synthetic"},
        ]
        bt = hp.backtest_concept_priority(
            syn_recs, train_until_year=2024, test_years=[2025], top_k=1
        )
        self.assertTrue(bt["synthetic_warning"])
        self.assertEqual(bt["top_predicted_concepts"], ["ohm"])
        self.assertEqual(bt["historical_priority_recall"], 0.5)

    def test_metadata_only_analytics_no_fabrication(self):
        res = exam_analytics.analyse_exam_metadata(
            [
                {
                    "exam_id": "NEET-2025",
                    "exam": "NEET UG",
                    "year": 2025,
                    "session": "Single",
                    "paper_code": "unknown",
                    "language": "13 languages",
                    "rights_status": "permission_required_prior_to_ingestion",
                    "data_origin": "official_reference",
                    "question_count": 180,
                }
            ]
        )
        self.assertEqual(res["status"], "metadata_only")
        self.assertEqual(res["acquired_question_records"], 0)

    def test_historical_dashboard_staff_only(self):
        c = Client()
        c.force_login(self.student)
        resp_s = c.get("/historical/", HTTP_HOST="127.0.0.1")
        self.assertEqual(resp_s.status_code, 403)

        c.force_login(self.staff)
        resp_st = c.get("/historical/", HTTP_HOST="127.0.0.1")
        self.assertEqual(resp_st.status_code, 200)
        self.assertContains(resp_st, "Historical NEET")
        self.assertContains(resp_st, "no_data")
