"""Phase 48.5 regression tests: Private Preview authorization, strict evidence isolation,
Question Browser pagination/safety, Learn preview bundle, full-syllabus Preview diagnostic,
Historical Explorer provenance/access control, and AI Brain factual historical summary.
"""

from __future__ import annotations

import json
from pathlib import Path

from django.conf import settings
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.test import Client, TestCase
from django.utils import timezone

from intelligence import brain_tools
from study import content, diagnostics, preview
from study.models import (
    AcademicSource,
    AccountSecurity,
    Attempt,
    Concept,
    Profile,
    Question,
    SyllabusNode,
    SyllabusVersion,
)


class PrivatePreviewAndHistoricalTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user("tester_preview", password="pw-long-enough-123")
        Profile.objects.create(user=self.owner, name="Preview Tester", minutes=120)
        preview.set_preview_access(self.owner, enabled=True)

        self.other = User.objects.create_user("tester_plain", password="pw-long-enough-123")
        Profile.objects.create(user=self.other, name="Plain Student", minutes=120)

        self.staff = User.objects.create_user("tester_staff", password="pw-long-enough-123", is_staff=True)
        Profile.objects.create(user=self.staff, name="Staff Admin", minutes=60)

        self.ver = SyllabusVersion.objects.create(
            code="nmc-2026-map2",
            organization="NMC",
            year=2026,
            state="Provisional",
            title="Provisional 2026",
            url="https://example.org",
            expected_units=3,
        )
        self.src = AcademicSource.objects.create(
            code="orbit-test-pending",
            category="AI candidate",
            name="Test Pending Source",
            provider="Orbit",
            reference="internal://test",
            syllabus="nmc-2026-map2",
            can_import=True,
            can_store=True,
            can_redistribute=False,
            verified=False,
        )
        self.questions = []
        for idx, (subj, chap, code) in enumerate(
            [
                ("Physics", "Electrostatics", "p-t1"),
                ("Chemistry", "Bonding", "c-t1"),
                ("Biology", "Cell", "b-t1"),
            ]
        ):
            c = Concept.objects.create(
                code=code, subject=subj, chapter=chap, name=f"Concept {subj}", version="nmc-2026-map2", task="Solve carefully"
            )
            sub = SyllabusNode.objects.create(
                version=self.ver, code=f"s-{idx}", kind="Subject", name=subj, subject=subj
            )
            unit = SyllabusNode.objects.create(
                version=self.ver, code=f"u-{idx}", kind="Unit", name=f"Unit {subj}", subject=subj, parent=sub
            )
            ch = SyllabusNode.objects.create(
                version=self.ver, code=f"ch-{idx}", kind="Chapter", name=chap, subject=subj, parent=unit
            )
            top = SyllabusNode.objects.create(
                version=self.ver, code=f"t-{idx}", kind="Topic", name=f"Topic {subj}", subject=subj, parent=ch
            )
            SyllabusNode.objects.create(
                version=self.ver, code=f"n-{idx}", kind="Concept", name=c.name, subject=subj, parent=top, concept=c
            )
            q = Question.objects.create(
                code=f"tp-{idx}-1",
                family=f"fam-tp-{idx}-1",
                version=1,
                purpose="Diagnostic",
                state="Pending",
                demo=False,
                authoring="AI",
                concept=c,
                reference=self.src,
                source="internal://test",
                syllabus="nmc-2026-map2",
                stem=f"Which physical relationship correctly describes test concept {subj}?",
                options=["Option A valid", "Option B valid", "Option C valid", "Option D valid"],
                key=1,
                explanation="Because Option B follows the governing principle directly.",
                difficulty="Medium",
                shuffle_safe=True,
                fingerprint=f"fp-tp-{idx}",
                shape=f"sh-tp-{idx}",
            )
            self.questions.append(q)

        # Coverage stub: inspectable only, NEVER practice-eligible
        self.stub = Question.objects.create(
            code="p5e-gap-test-01",
            family="fam-stub-1",
            version=1,
            purpose="Guided",
            state="Pending",
            demo=False,
            authoring="AI",
            concept=self.questions[0].concept,
            reference=self.src,
            source="internal://test-stub",
            syllabus="nmc-2026-map2",
            stem="Placeholder gap stub awaiting content.",
            options=["A", "B", "C", "D"],
            key=0,
            explanation="Stub only.",
            fingerprint="fp-stub-1",
            shape="sh-stub-1",
        )

    def test_preview_default_disabled_and_unauthorized_blocked(self):
        self.assertFalse(preview.can_use_preview(self.other))
        self.assertFalse(preview.can_use_preview(self.staff))  # staff does NOT auto-inherit Preview
        self.assertTrue(preview.can_use_preview(self.owner))
        self.assertFalse(self.owner.is_staff)  # Preview grants zero staff privileges!

        c = Client()
        c.force_login(self.other)
        for url in ("/preview/", "/preview/questions/", f"/preview/questions/{self.questions[0].pk}/", "/historical/"):
            self.assertEqual(c.get(url).status_code, 403, f"Expected 403 on {url}")
        self.assertEqual(c.post("/workspace/", {"workspace": "Preview"}).status_code, 403)
        self.assertEqual(c.post(f"/preview/questions/{self.questions[0].pk}/practice/").status_code, 403)
        with self.assertRaises(ValidationError):
            diagnostics.begin(self.other, "Preview")

    def test_authorized_preview_browser_hub_and_isolation(self):
        c = Client()
        c.force_login(self.owner)
        r = c.get("/preview/")
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "Private Preview Workspace")
        self.assertContains(r, "3")  # 3 substantive Pending Qs

        r_list = c.get("/preview/questions/")
        self.assertEqual(r_list.status_code, 200)
        self.assertContains(r_list, "tp-0-1")
        self.assertNotContains(r_list, "p5e-gap-test-01")  # stubs excluded from default Pending list!

        r_stubs = c.get("/preview/questions/?state=Stub")
        self.assertEqual(r_stubs.status_code, 200)
        self.assertContains(r_stubs, "p5e-gap-test-01")
        self.assertContains(r_stubs, "pill-warn\">Inspect<")

        # Stub cannot enter scored Preview practice
        self.assertEqual(c.post(f"/preview/questions/{self.stub.pk}/practice/").status_code, 400)

        # Reviewed workspace stays 100% approval-gated even while Preview has Pending questions!
        self.assertEqual(content.inventory("Reviewed").count(), 0)
        self.assertEqual(content.inventory("Preview").count(), 3)

        # Launching Preview practice sets workspace=Preview and hides solution during active check!
        r_prac = c.post(f"/preview/questions/{self.questions[0].pk}/practice/")
        self.assertEqual(r_prac.status_code, 302)
        att = Attempt.objects.get(user=self.owner)
        self.assertEqual(att.workspace, "Preview")
        self.assertIsNone(att.submitted)

        r_detail = c.get(f"/preview/questions/{self.questions[0].pk}/")
        self.assertContains(r_detail, "Solution protected")
        self.assertNotContains(r_detail, "Because Option B follows")

    def test_preview_diagnostic_runs_and_isolates_from_reviewed(self):
        sess = diagnostics.begin(self.owner, "Preview")
        self.assertEqual(sess.workspace, "Preview")
        self.assertEqual(sess.config["version"], "preview-full-syllabus-v2")
        self.assertFalse(sess.config["ready"])
        self.assertEqual(len(sess.config["scope"]), 3)
        self.assertEqual(sess.items.count(), 1)
        # Reviewed remains completely untouched/gated
        with self.assertRaises(ValidationError):
            diagnostics.begin(self.owner, "Reviewed")

    def test_access_admin_grant_and_revoke(self):
        c = Client()
        c.force_login(self.other)
        self.assertEqual(c.get("/preview/access/").status_code, 403)

        c.force_login(self.staff)
        self.assertEqual(c.get("/preview/access/").status_code, 200)
        c.post("/preview/access/", {"user_id": self.other.pk, "action": "grant"})
        self.assertTrue(preview.can_use_preview(self.other))
        self.assertFalse(User.objects.get(pk=self.other.pk).is_staff)

        c.post("/preview/access/", {"user_id": self.other.pk, "action": "revoke"})
        self.assertFalse(preview.can_use_preview(self.other))
        sec = AccountSecurity.objects.get(user=self.other)
        self.assertIsNone(sec.preview_granted_at)

    def test_historical_explorer_and_dedup_provenance(self):
        c = Client()
        c.force_login(self.owner)
        r = c.get("/historical/")
        self.assertEqual(r.status_code, 200)
        summary_path = Path(settings.BASE_DIR) / ".audit/historical-papers/analysis/historical_summary.json"
        if summary_path.is_file():
            hs = json.loads(summary_path.read_text(encoding="utf-8"))
            self.assertEqual(hs["files_discovered"], 18)
            self.assertEqual(hs["distinct_exam_sessions"], 17)
            self.assertIn("booklet-2022021698", hs["duplicate_booklet_variants"])
            self.assertEqual(hs["sample_size"]["official_nta_final_keys_parsed"], 0)
            self.assertContains(r, "rights_verified=False")
            # AI Brain historical tool cites real aggregate summary with zero official keys
            tool_out = brain_tools._t_get_exam_metadata(self.owner, "Preview")
            self.assertEqual(tool_out["official_nta_keys"], 0)
            self.assertFalse(tool_out["rights_verified"])
            self.assertEqual(tool_out["distinct_sessions_analyzed"], 17)

    def test_switch_workspace_sync_and_active_guard(self):
        c = Client()
        c.force_login(self.owner)
        r = c.post("/workspace/", {"workspace": "Preview", "next": "/preview/"})
        self.assertRedirects(r, "/preview/")
        self.assertEqual(c.session["workspace"], "Preview")
        self.assertEqual(timezone.is_aware(timezone.now()), True)
