"""Comprehensive tests for universal NEET question rendering & planner focus blocks."""

from __future__ import annotations

from django.test import SimpleTestCase, TestCase

from study.templatetags.academic import academic


class UniversalQuestionRendererTests(SimpleTestCase):
    def test_match_the_following_two_column_table(self):
        stem = (
            "Match List I (Physical Quantity) with List II (SI Unit / Dimension): "
            "A. Impulse  B. Surface Tension  C. Angular Momentum  D. Thermal Conductivity.  "
            "List II: I. N·m⁻¹  II. kg·m·s⁻¹  III. W·m⁻¹·K⁻¹  IV. kg·m²·s⁻¹"
        )
        html = str(academic(stem))
        self.assertIn("orbit-match-table", html)
        self.assertIn("<th>List I (Physical Quantity)</th>", html)
        self.assertIn("<th>List II (SI Unit / Dimension)</th>", html)
        self.assertIn("Impulse", html)
        self.assertIn("Thermal Conductivity", html)
        self.assertIn("N·m⁻¹", html)
        self.assertIn("kg·m²·s⁻¹", html)
        self.assertEqual(html.count("<tr>"), 5)  # 1 header + 4 rows

    def test_match_with_chemical_subscripts(self):
        stem = (
            "Match List I (Molecule/Ion) with List II (VSEPR Geometry): "
            "A. SF4  B. BrF5  C. ICl2  D. BF3.  "
            "List II: I. Square pyramidal  II. Linear  III. See-saw  IV. Trigonal planar"
        )
        html = str(academic(stem))
        self.assertIn("orbit-match-table", html)
        self.assertIn("SF<sub>4</sub>", html)
        self.assertIn("BrF<sub>5</sub>", html)
        self.assertIn("BF<sub>3</sub>", html)

    def test_assertion_reason_sections(self):
        stem = (
            "Assertion (A): In YDSE, decreasing the slit separation d increases the fringe width β.\n"
            "Reason (R): Fringe width is given by β = λD/d, so β is inversely proportional to d."
        )
        html = str(academic(stem))
        self.assertIn("orbit-stmt-group", html)
        self.assertIn(">Assertion (A)<", html)
        self.assertIn(">Reason (R)<", html)
        self.assertIn("YDSE", html)
        self.assertIn("β = λD/d", html)

    def test_statement_one_and_two_sections(self):
        stem = (
            "Statement I: Dimensional homogeneity guarantees a formula has the correct numerical constant. "
            "Statement II: Dimensionless numbers like 2π cannot be found by dimensional analysis."
        )
        html = str(academic(stem))
        self.assertIn("orbit-stmt-group", html)
        self.assertIn(">Statement I<", html)
        self.assertIn(">Statement II<", html)
        self.assertIn("2π", html)

    def test_numbered_multiple_statement_question(self):
        stem = (
            "Consider the following statements: "
            "(I) In binomial nomenclature, the genus name starts with a capital letter. "
            "(II) Both names are italicized in print. "
            "Which option is correct?"
        )
        html = str(academic(stem))
        self.assertIn("orbit-stmt-group", html)
        self.assertIn(">(I)<", html)
        self.assertIn(">(II)<", html)
        self.assertIn("orbit-q-prompt", html)
        self.assertIn("Which option is correct?", html)

    def test_chemical_and_math_notation_without_mangling_labels(self):
        self.assertEqual(str(academic("CH3–CH2–OH")), "CH<sub>3</sub>–CH<sub>2</sub>–OH")
        self.assertEqual(str(academic("H2SO4")), "H<sub>2</sub>SO<sub>4</sub>")
        self.assertEqual(str(academic("m^2 s^-1")), "m<sup>2</sup> s<sup>-1</sup>")
        # Must NOT mangle difficulty/code labels or pH
        for keep in ("L1", "L2", "L3", "L4", "Q10", "pH", "A1"):
            self.assertEqual(str(academic(keep)), keep)
        # Preserve LaTeX math spans verbatim (escaped only)
        latex = r"Energy is \(E = mc^2\) and CH3 is methane."
        out = str(academic(latex))
        self.assertIn(r"\(E = mc^2\)", out)
        self.assertIn("CH<sub>3</sub>", out)

    def test_xss_strictly_escaped_in_all_formats(self):
        bad = (
            "Match List I (A) with List II (B): "
            "A. <script>alert(1)</script>  B. ok. "
            "List II: I. <b>x</b>  II. y"
        )
        html = str(academic(bad))
        self.assertNotIn("<script>", html)
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", html)
        self.assertNotIn("<b>x</b>", html)

    def test_legacy_unstructured_fallback_preserves_exact_text(self):
        raw = "Match the following items carefully without standard markers."
        self.assertEqual(str(academic(raw)), raw)
        self.assertEqual(str(academic("")), "")


class PlannerStudyBlocksUITests(TestCase):
    def test_planner_template_renders_focus_blocks_with_individual_controls(self):
        from django.contrib.auth.models import User
        from django.test import Client
        from django.utils import timezone

        from study.models import PlanningPreferences, Profile, StudyPlan

        u = User.objects.create_user(username="blk_ui", password="Strong!Password1")
        Profile.objects.create(user=u, name="Blk", language="Hinglish", minutes=120)
        PlanningPreferences.objects.create(user=u)
        today = timezone.localdate().isoformat()
        rows = [
            {
                "key": f"q{i}/Practice/0/{i}",
                "code": "ohm",
                "name": f"Ohm Q{i}",
                "subject": "Physics",
                "kind": "Practice",
                "group": "Practice",
                "start": f"17:0{i*2}",
                "end": f"17:0{i*2+2}",
                "minutes": 2,
                "explanation": "Short check",
                "allocation": "Independent",
                "criteria": "Fresh",
                "carried": False,
            }
            for i in range(4)
        ]
        StudyPlan.objects.create(
            user=u,
            workspace="Demo",
            day=timezone.localdate(),
            generation=1,
            policy="planning-v1",
            reason="Test",
            snapshot={
                "inputs": "sig",
                "spent": 0,
                "workload": 8,
                "capacity": 120,
                "study_days": 1,
                "horizon_end": today,
                "shortfall": 0,
                "coverage": 1,
                "objectives": 3,
                "deferred": [],
                "blocked": [],
                "lock_conflicts": [],
                "days": [
                    {
                        "date": today,
                        "study": 8,
                        "capacity": 120,
                        "total": 120,
                        "fixed": 0,
                        "flexible": 0,
                        "independent_capacity": 120,
                        "breaks": 0,
                        "windows": ["17:00–22:30"],
                        "classes": [],
                        "conflicts": [],
                        "rows": rows,
                    }
                ],
            },
        )
        c = Client()
        c.force_login(u)
        r = c.get("/planner/")
        self.assertEqual(r.status_code, 200)
        html = r.content.decode()
        self.assertIn("orbit-focus-blocks", html)
        self.assertIn("4 tasks", html)
        self.assertIn("8 min", html)
        # Individual Start buttons preserved for completion/evidence tracking!
        self.assertEqual(html.count('value="start"'), 4)
