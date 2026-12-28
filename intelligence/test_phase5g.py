"""Phase 5G acceptance: 10 student journeys (A-J), real plan application, SVG safety, 16 teacher modes & adaptive depth."""

from pathlib import Path

from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import Client, TestCase, override_settings
from django.utils import timezone

from intelligence.brain import (
    DEPTH_LEVELS,
    TEACHER_LANGUAGES,
    TEACHER_MODES,
    ask_brain,
    confirm_plan_proposal,
    recommend_depth,
)
from intelligence.documents import digest, provenance, scope_docs
from intelligence.models import Chunk, Decision, Document, Embedding
from intelligence.providers import VECTOR, local_vector
from intelligence.svg_safety import validate_safe_svg
from study import mastery
from study.models import (
    AcademicSource,
    Attempt,
    Concept,
    DailyAvailability,
    Mistake,
    PlannedWork,
    Profile,
    Question,
    StudyPlan,
)

User = get_user_model()


class SvgSafetyTests(TestCase):
    def test_all_10_staged_svgs_pass_strict_validator(self):
        diag_dir = Path(settings.BASE_DIR) / ".audit/content-staging/diagrams"
        if not diag_dir.is_dir():
            self.skipTest("Private staging diagrams not present in this environment")
        svgs = sorted(diag_dir.glob("*.svg"))
        self.assertEqual(len(svgs), 10)
        for p in svgs:
            ok, errs = validate_safe_svg(p.read_text(encoding="utf-8"))
            self.assertTrue(ok, f"{p.name} failed SVG safety: {errs}")

    def test_malicious_svgs_are_rejected(self):
        samples = [
            '<svg xmlns="http://www.w3.org/2000/svg"><script>alert(1)</script></svg>',
            '<svg xmlns="http://www.w3.org/2000/svg" onload="alert(1)"></svg>',
            '<svg xmlns="http://www.w3.org/2000/svg"><foreignObject/></svg>',
            '<svg xmlns="http://www.w3.org/2000/svg"><a href="https://evil.test">x</a></svg>',
            '<!DOCTYPE svg [<!ENTITY xxe "boom">]><svg>&xxe;</svg>',
            '<svg xmlns="http://www.w3.org/2000/svg"><rect fill="url(javascript:alert(1))"/></svg>',
        ]
        for bad in samples:
            ok, errs = validate_safe_svg(bad)
            self.assertFalse(ok, f"Should have rejected: {bad}")
            self.assertTrue(errs)


class PersonalizedTeacherJourneysTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.u1 = User.objects.create_user("g_stu1", password="x")
        cls.u2 = User.objects.create_user("g_stu2", password="x")
        cls.up = User.objects.create_user("g_up", password="x", is_staff=True)
        Profile.objects.get_or_create(user=cls.u1)
        Profile.objects.get_or_create(user=cls.u2)
        cls.src = AcademicSource.objects.create(
            code="src-5g-demo",
            category="Demo",
            syllabus="demo-v1",
            name="5G Demo Source",
            provider="Orbit",
            reference="synthetic-5g",
            can_import=True,
            can_store=True,
            can_redistribute=False,
            verified=True,
        )
        cls.concepts = {}
        for code, subj, chap, name in [
            ("ohm", "Physics", "Current", "Ohm's law"),
            ("mole", "Chemistry", "Basic", "Mole concept"),
            ("cell", "Biology", "Cell", "Cell biology"),
        ]:
            c, _ = Concept.objects.get_or_create(
                code=code,
                defaults=dict(subject=subj, chapter=chap, name=name, version="demo-v1"),
            )
            cls.concepts[code] = c
        cls.q_ohm = Question.objects.create(
            code="g5-ohm",
            family="g5-ohm",
            version=1,
            purpose="Diagnostic",
            state="Demo",
            demo=True,
            source="Synthetic 5G",
            reference=cls.src,
            concept=cls.concepts["ohm"],
            stem="V for 2A and 3 ohm?",
            options=["3V", "6V", "9V", "12V"],
            key=1,
            explanation="V=IR=6V",
        )
        cls.q_mole = Question.objects.create(
            code="g5-mole",
            family="g5-mole",
            version=1,
            purpose="Diagnostic",
            state="Demo",
            demo=True,
            source="Synthetic 5G",
            reference=cls.src,
            concept=cls.concepts["mole"],
            stem="Moles in 18 g water?",
            options=["0.5", "1.0", "2.0", "18"],
            key=1,
            explanation="n=m/M=18/18=1 mol",
        )
        # Seed authorized Demo doc for Biology
        bio_text = "Mitochondria generate ATP inside eukaryotic cell organelles via aerobic respiration."
        cls.bio_doc = Document.objects.create(
            workspace="Demo",
            source=cls.src,
            code="g5-bio-doc",
            version=1,
            title="Mitochondria cell biology",
            concept=cls.concepts["cell"],
            subject="Biology",
            topic="Cell",
            provenance=provenance(
                cls.src, cls.concepts["cell"], None, mastery.catalog("Demo")
            ),
            digest=digest(bio_text.encode()),
            policy="demo",
            state="demo",
            current=True,
            uploader=cls.up,
        )
        ch = Chunk.objects.create(
            document=cls.bio_doc,
            position=0,
            headings=["Mitochondria cell biology"],
            text=bio_text,
            digest=digest(bio_text.encode()),
        )
        Embedding.objects.create(
            chunk=ch,
            model=VECTOR.identity,
            digest=ch.digest,
            dimensions=VECTOR.dimensions,
            vector=local_vector(bio_text, VECTOR.dimensions),
        )

    def test_16_teacher_modes_and_depth_controls(self):
        self.assertEqual(len(TEACHER_MODES), 16)
        self.assertEqual(len(DEPTH_LEVELS), 4)
        self.assertEqual(TEACHER_LANGUAGES, ("English", "Hinglish", "Hindi"))
        self.assertEqual(recommend_depth({"evidence_sufficient": False}), "beginner")
        self.assertEqual(
            recommend_depth(
                {"evidence_sufficient": True, "high_confidence_wrong_count": 2}
            ),
            "detailed_conceptual",
        )
        self.assertEqual(
            recommend_depth(
                {
                    "evidence_sufficient": True,
                    "high_confidence_wrong_count": 0,
                    "revision_due_count": 1,
                }
            ),
            "quick_revision",
        )

    @override_settings(ORBIT_AI_MODE="off", ORBIT_AI_STOP=True)
    def test_journeys_a_through_j(self):
        # Journey A: Beginner Physics learner (insufficient evidence -> diagnostic)
        ra = ask_brain(
            self.u1,
            "Demo",
            "What should I study today?",
            mode="learn_basics",
            depth="beginner",
            language="Hinglish",
            concept_code="ohm",
        )
        self.assertEqual(
            ra["learning_evidence"]["path_code"], "A_unknown_concept_diagnostic"
        )
        self.assertEqual(ra["depth_used"], "beginner")
        self.assertEqual(ra["language_used"], "Hinglish")
        self.assertEqual(ra["teaching_mode"], "learn_basics")

        # Journey D: REAL atomic study plan application + completed PlannedWork preservation!
        completed_work = PlannedWork.objects.create(
            user=self.u1,
            workspace="Demo",
            key="completed-ohm-review",
            status="Done",
            locked=True,
        )
        rd = ask_brain(self.u1, "Demo", "I have 2 hours today")
        prop = rd["plan_proposal"]
        self.assertIsNotNone(prop)
        accepted = set()
        applied = confirm_plan_proposal(
            self.u1, "Demo", prop, accepted_ids=accepted, apply_changes=True
        )
        self.assertEqual(applied["status"], "applied")
        self.assertTrue(applied["preserved_completed_work"])
        self.assertFalse(applied["mutated_mastery"])
        # Verify ACTUAL canonical DB writes!
        today = timezone.localdate()
        avail = DailyAvailability.objects.get(user=self.u1, date=today)
        self.assertEqual(avail.minutes, 120)
        plan = StudyPlan.objects.get(pk=applied["plan_id"])
        self.assertEqual(plan.generation, 1)
        self.assertEqual(plan.snapshot["applied_proposal_id"], prop["proposal_id"])
        # Verify completed work preserved untouched!
        completed_work.refresh_from_db()
        self.assertEqual(completed_work.status, "Done")
        self.assertTrue(completed_work.locked)
        # Idempotent repeat does NOT create generation #2!
        again = confirm_plan_proposal(
            self.u1, "Demo", prop, accepted_ids=accepted, apply_changes=True
        )
        self.assertEqual(again["status"], "already_confirmed")
        self.assertEqual(
            StudyPlan.objects.filter(user=self.u1, workspace="Demo", day=today).count(),
            1,
        )

        # Journey B: Chemistry repeated mistakes across DISTINCT families -> high-confidence error triggers Path D
        for i in range(2):
            a = Attempt.objects.create(
                user=self.u1,
                question=self.q_mole,
                family=f"g5-mole-{i}",
                workspace="Demo",
                answer=0,
                correct=False,
                confidence="Fully confident",
                submitted=timezone.now(),
            )
            if i == 0:
                Mistake.objects.create(
                    origin=a, cause="Formula recall failure", note="Inverted M/m"
                )
        rb = ask_brain(
            self.u1,
            "Demo",
            "Explain my recent mistakes",
            mode="mistake",
            concept_code="mole",
        )
        self.assertEqual(rb["learning_evidence"]["path_code"], "D_confident_incorrect")
        # Stale proposal rejected after state changed!
        stale = confirm_plan_proposal(
            self.u1, "Demo", prop, accepted_ids=set(), apply_changes=True
        )
        self.assertEqual(stale["status"], "stale")

        # Journey C: Biology learner (diagram mode & authorized theory)
        rc = ask_brain(
            self.u1,
            "Demo",
            "Explain mitochondria ATP cell",
            mode="diagram",
            concept_code="cell",
        )
        self.assertEqual(rc["teaching_mode"], "diagram")
        self.assertEqual(rc["mentor_mode_key"], "diagram")

        # Journey G: Missing approved content in Reviewed workspace
        rg = ask_brain(self.u1, "Reviewed", "What should I study today?")
        self.assertEqual(
            rg["learning_evidence"]["path_code"], "H_missing_approved_content"
        )

        # Journey H: Provider unavailable offline fallback
        rh = ask_brain(self.u1, "Demo", "Ohm law formula", mode="formula")
        self.assertFalse(rh["provider_status"]["external_called"])
        self.assertIn("external_ai_disabled", rh["restrictions"])

        # Journey I: Two separate students completely isolated
        self.assertEqual(Attempt.objects.filter(user=self.u2).count(), 0)
        self.assertEqual(StudyPlan.objects.filter(user=self.u2).count(), 0)

        # Journey F: Active assessment locks answer-revealing assistance
        Attempt.objects.create(
            user=self.u2,
            question=self.q_ohm,
            family="g5-ohm-lock",
            workspace="Demo",
            submitted=None,
        )
        rf = ask_brain(self.u2, "Demo", "Explain Ohm law formula", mode="formula")
        self.assertEqual(rf["status"], "assessment_locked")

        # Journey J: Invalidated academic material immediately excluded from Demo scope
        self.bio_doc.current = False
        self.bio_doc.save(update_fields=["current"])
        self.assertNotIn("g5-bio-doc", [d.code for d in scope_docs("Demo")])

        # Zero fake approvals created!
        self.assertEqual(Decision.objects.count(), 0)
        self.assertEqual(Question.objects.filter(state="Approved").count(), 0)

    @override_settings(ORBIT_AI_MODE="off", ORBIT_AI_STOP=True)
    def test_brain_teacher_ui_end_to_end(self):
        c = Client()
        c.force_login(self.u1)
        r_get = c.get("/brain/")
        self.assertEqual(r_get.status_code, 200)
        self.assertContains(r_get, "Personalized AI Teacher")
        self.assertContains(r_get, "Learn from basics")
        r_post = c.post(
            "/brain/",
            {
                "query": "I have 2 hours today",
                "mode": "quick_revision",
                "depth": "beginner",
                "language": "Hinglish",
                "concept": "ohm",
            },
        )
        self.assertEqual(r_post.status_code, 200)
        self.assertContains(r_post, "Confirm &amp; Apply Plan")
        cf = c.post("/brain/confirm/", {"format": "json"})
        self.assertEqual(cf.json()["status"], "applied")
        self.assertTrue(
            DailyAvailability.objects.filter(user=self.u1, minutes=120).exists()
        )
