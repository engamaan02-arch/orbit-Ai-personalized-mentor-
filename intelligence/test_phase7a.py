"""Phase 7A acceptance tests: family diversity, legacy embedding exclusion, healthz, transfer roundtrip."""

from __future__ import annotations

import json
import tempfile
from pathlib import Path

from django.contrib.auth import get_user_model
from django.test import Client, TestCase, override_settings

from intelligence.academic_transfer import (
    EXCLUDED_PII_TABLES,
    export_academic_pack,
    import_academic_pack,
)
from intelligence.documents import digest
from intelligence.models import Chunk, Document, Embedding
from intelligence.providers import local_vector
from intelligence.retrieval import retrieve_detailed
from study.content import inventory
from study.models import AcademicSource, Concept, Profile, Question

User = get_user_model()


class Phase7AAcceptanceTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.student = User.objects.create_user("p7_stu", password="x")
        cls.staff = User.objects.create_user("p7_staff", password="x", is_staff=True)
        Profile.objects.get_or_create(user=cls.student)
        cls.src = AcademicSource.objects.create(
            code="orbit-10k-drafts",
            category="AI candidate",
            name="Orbit 10K drafts",
            provider="Orbit",
            reference="synthetic-p7",
            syllabus="nmc-2026-map2",
            can_import=True,
            can_store=True,
            can_redistribute=False,
            verified=False,
        )
        cls.c = Concept.objects.create(
            code="p7-cell",
            subject="Biology",
            chapter="Cells",
            name="Organelle roles",
            version="demo-v1",
        )
        cls.q = Question.objects.create(
            code="p7-orb10-1",
            family="orb10-b06",
            version=1,
            purpose="Guided",
            state="Pending",
            demo=False,
            authoring="AI",
            source="Synthetic P7",
            reference=cls.src,
            syllabus="nmc-2026-map2",
            concept=cls.c,
            stem="Ribosome carries out which process?",
            options=["Translation", "Transcription", "Replication", "Photosynthesis"],
            key=0,
            explanation="Ribosomes synthesize proteins via translation.",
        )

    def test_healthz_unauthenticated_no_pii(self):
        res = Client().get("/healthz/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {"status": "ok"})

    def test_orbit10k_pending_excluded_from_student_and_independent_pools(self):
        for mode in ("Demo", "Reviewed", "Independent"):
            self.assertFalse(
                inventory(mode, self.student).filter(pk=self.q.pk).exists()
            )

    @override_settings(
        ORBIT_AI_MODE="offline", ORBIT_AI_STOP=False, ORBIT_AI_VECTOR="portable"
    )
    def test_legacy_embedding_version_excluded_from_active_retrieval(self):
        text = "Mitochondrial cristae expand inner membrane area for ATP synthase oxidative phosphorylation."
        d = Document.objects.create(
            workspace="Reviewed",
            code="p7-doc-mito",
            version=1,
            title="Mitochondria",
            subject="Biology",
            topic="Cells",
            concept=self.c,
            source=self.src,
            uploader=self.staff,
            provenance={
                "source": self.src.code,
                "category": "AI candidate",
                "version": 1,
            },
            digest=digest(text.encode()),
            policy="pending",
            state="pending",
            current=True,
        )
        ch = Chunk.objects.create(
            document=d,
            position=0,
            text=text,
            headings=["Mitochondria"],
            digest=digest(text.encode()),
        )
        # Store ONLY a legacy 1/256 vector — active alias2 model must NOT match it!
        Embedding.objects.create(
            chunk=ch,
            model="offline/feature-hash/1/256",
            digest=ch.digest,
            dimensions=256,
            vector=local_vector(text, 256),
        )
        sem = retrieve_detailed(
            self.staff,
            "Reviewed",
            "mitochondrial cristae ATP synthase",
            limit=3,
            method="semantic",
        )
        self.assertEqual(sem, [])

    def test_academic_transfer_pack_is_zero_pii_and_checksummed(self):
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / "academic_pack.json"
            rep = export_academic_pack(out, include_legacy_embeddings=False)
            self.assertTrue(out.is_file())
            self.assertEqual(rep["counts"]["questions"], 1)
            raw = json.loads(out.read_text(encoding="utf-8"))
            self.assertTrue(raw["pii_excluded"])
            self.assertEqual(raw["excluded_tables"], list(EXCLUDED_PII_TABLES))
            self.assertNotIn("p7_stu", out.read_text(encoding="utf-8"))
            # Re-importing into same DB is completely idempotent
            imp = import_academic_pack(out, allow_target=True)
            self.assertTrue(imp["checksum_verified"])
            self.assertEqual(imp["stats"]["questions_inserted"], 0)
            # Refuses without explicit allow_target
            with self.assertRaises(PermissionError):
                import_academic_pack(out, allow_target=False)
