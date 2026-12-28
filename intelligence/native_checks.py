"""Explicit local-only integration tests. Requires pgvector in orbit_vector."""

import json
from statistics import median
from time import perf_counter
from uuid import uuid4

from django.contrib.auth.models import Permission, User
from django.db import DatabaseError, connection, transaction
from django.test import TransactionTestCase, override_settings

from study.models import AcademicSource, Concept
from study.postgres_checks import local_only

from .documents import ingest
from .models import Embedding, Usage
from .rag import answer
from .retrieval import index_document, retrieve


def check(condition):
    if not condition:
        raise AssertionError("Native acceptance mismatch")


def probe_types():
    """Use a transaction-local typed column to exercise server input and operators."""
    check(connection.vendor == "postgresql" and connection.in_atomic_block)
    with connection.cursor() as cursor:
        cursor.execute("""SELECT e.extversion,n.nspname FROM pg_extension e
            JOIN pg_namespace n ON n.oid=e.extnamespace WHERE e.extname='vector'""")
        version, schema = cursor.fetchone()
        check(schema == "orbit_vector")
        cursor.execute("""CREATE TEMP TABLE orbit_probe (
           id integer PRIMARY KEY, value orbit_vector.vector(256) NOT NULL
        ) ON COMMIT DROP""")
        cursor.execute("""SELECT format_type(atttypid,atttypmod) FROM pg_attribute
          WHERE attrelid='pg_temp.orbit_probe'::regclass AND attname='value'""")
        check(cursor.fetchone()[0] == "orbit_vector.vector(256)")

        def vector(x, y):
            return json.dumps([x, y] + [0] * 254)

        cursor.executemany(
            "INSERT INTO pg_temp.orbit_probe VALUES (%s,%s::orbit_vector.vector)",
            [(1, vector(0, 1)), (2, vector(1, 0)), (3, vector(3, 4))],
        )
        for malformed in ("[1,2]", "[NaN," + "0," * 254 + "0]"):
            try:
                with transaction.atomic():
                    cursor.execute(
                        "INSERT INTO pg_temp.orbit_probe VALUES (4,%s::orbit_vector.vector)",
                        [malformed],
                    )
            except DatabaseError as exc:
                check(exc.__cause__.sqlstate in {"22000", "22P02", "22003", "22023"})
            else:
                raise AssertionError("Invalid vector accepted")
        times = []
        for _ in range(3):
            start = perf_counter()
            cursor.execute(
                """SELECT id,1-(value OPERATOR(orbit_vector.<=>) %s::orbit_vector.vector) AS similarity,
               orbit_vector.vector_dims(value),pg_column_size(value) FROM pg_temp.orbit_probe ORDER BY similarity DESC,id""",
                [vector(1, 0)],
            )
            rows = cursor.fetchall()
            times.append((perf_counter() - start) * 1000)
            check([r[0] for r in rows] == [2, 3, 1] and all(r[2] == 256 for r in rows))
            check(
                all(
                    abs(r[1] - want) < 1e-5
                    for r, want in zip(rows, [1, 0.6, 0], strict=True)
                )
            )
        print(
            "pgvector",
            version,
            "typed order 2,3,1 · median ms",
            round(median(times), 2),
            "one query · bytes",
            rows[0][3],
            flush=True,
        )


@override_settings(
    ORBIT_AI_MODE="offline",
    ORBIT_AI_STOP=False,
    ORBIT_AI_VECTOR="pgvector",
    ORBIT_AI_EMBEDDING="1",
)
def synthetic_pipeline():
    check(connection.in_atomic_block and connection.vendor == "postgresql")
    marker = "synthetic-" + uuid4().hex
    actor = User.objects.create_user(marker, is_staff=True)
    actor.user_permissions.add(
        *Permission.objects.filter(
            content_type__app_label="intelligence",
            codename__in=["add_document", "add_embedding"],
        )
    )
    student = User.objects.create_user(marker + "-first")
    other = User.objects.create_user(marker + "-other")
    source = AcademicSource.objects.get(pk="orbit-demo")
    concept = Concept.objects.get(pk="ohm")

    def make(data):
        return ingest(
            actor,
            source,
            concept,
            code=marker,
            title="Synthetic pgvector probe",
            filename="probe.md",
            data=data,
        )

    doc = make(b"# Synthetic\nVoltage current resistance\n\nVoltage\n\nVoltage current")
    check(index_document(actor, doc) == 3)

    def lookup():
        return retrieve(
            student, "Demo", "voltage", method="semantic", code=marker, version=1
        )

    native = lookup()
    check([c.position for c in native] == [2, 3, 1])
    with override_settings(ORBIT_AI_VECTOR="portable"):
        check(lookup() == native)
    times = []
    counts = []
    for _ in range(3):

        def count(execute, sql, params, many, context):
            counts[-1] += 1
            return execute(sql, params, many, context)

        counts.append(0)
        with connection.execute_wrapper(count):
            start = perf_counter()
            check(lookup() == native)
            times.append(1000 * (perf_counter() - start))
    with connection.cursor() as c:
        c.execute(
            """SELECT round(avg(pg_column_size(vector))),round(avg(pg_column_size(vector::text::orbit_vector.vector)))
            FROM intelligence_embedding WHERE chunk_id IN (SELECT id FROM intelligence_chunk WHERE document_id=%s)""",
            [doc.pk],
        )
        sizes = c.fetchone()
    print(
        "native 3 chunks order 2,3,1 · median ms",
        round(median(times), 2),
        "SQL",
        counts,
        "JSONB and cast bytes",
        *[int(n) for n in sizes],
        flush=True,
    )

    def ask(owner, workspace="Demo"):
        return answer(owner, workspace, "voltage", method="semantic", code=marker)

    first = ask(student)
    check(first["evidence"] and first["citations"][0]["id"] == str(native[0].pk))
    check(
        ask(student) == first
        and Usage.objects.filter(owner=student, cached=True, purpose="explain").exists()
    )
    check(
        ask(other) == first
        and not Usage.objects.filter(owner=other, cached=True).exists()
    )
    check(ask(student, "Reviewed")["status"] == "insufficient")
    check(not retrieve(student, "Demo", "voltage", code=marker, version=2))
    with override_settings(ORBIT_AI_EMBEDDING="2"):
        check(not lookup())
        index_document(actor, doc)
        check(len(lookup()) == 3)
    with override_settings(ORBIT_AI_STOP=True):
        check(ask(student)["status"] == "disabled")
    replacement = make(b"Voltage revised synthetic example")
    check(not Embedding.objects.filter(chunk__document=doc).exists() and not lookup())
    index_document(actor, replacement)
    check(ask(student)["citations"][0]["version"] == 2)
    print("Native RAG and isolation checks passed", flush=True)


def enable_lab_extension():
    """Provision only the disposable test DB, never the parent or hosted DB."""
    import os
    from pathlib import Path

    import psycopg

    local_only()
    check(os.getenv("ORBIT_NATIVE_TEST") == "1")
    root = Path(__file__).resolve().parents[1] / ".audit" / "pg4c"
    key = root / "admin.key"
    check(not key.is_symlink() and not key.stat().st_mode & 0o077)
    with psycopg.connect(
        host="127.0.0.1",
        hostaddr="127.0.0.1",
        port=55432,
        user="orbit_admin",
        dbname="test_orbit_lab",
        password=key.read_text().strip(),
        connect_timeout=5,
    ) as db:
        check(
            Path(db.execute("SHOW data_directory").fetchone()[0]).samefile(
                root / "data"
            )
        )
        check(db.execute("SELECT current_database()").fetchone() == ("test_orbit_lab",))
        db.execute("CREATE SCHEMA orbit_vector")
        db.execute("REVOKE ALL ON SCHEMA orbit_vector FROM PUBLIC")
        db.execute("CREATE EXTENSION vector WITH SCHEMA orbit_vector VERSION '0.8.2'")
        db.execute("GRANT USAGE ON SCHEMA orbit_vector TO orbit_lab")


class Native(TransactionTestCase):
    def test_native(self):
        from django.core.management import call_command

        local_only()
        enable_lab_extension()
        call_command("seed_demo")
        with transaction.atomic():
            probe_types()
            synthetic_pipeline()
            transaction.set_rollback(True)

    @override_settings(
        ORBIT_AI_MODE="offline",
        ORBIT_AI_STOP=False,
        ORBIT_AI_VECTOR="pgvector",
        ORBIT_AI_EMBEDDING="1",
    )
    def test_smoke_contract(self):
        from tempfile import TemporaryFile
        from unittest.mock import Mock

        from django.core.management import call_command

        from .groq import PASSAGE, Groq
        from .groq_smoke import exercise
        from .test_groq import fixture
        from .tests import sample

        local_only()
        with connection.cursor() as cur:
            cur.execute(
                "SELECT EXISTS(SELECT FROM pg_extension WHERE extname='vector')"
            )
            if not cur.fetchone()[0]:
                enable_lab_extension()
        call_command("seed_demo")
        staff = User.objects.create_superuser("synthetic-author")
        reader = User.objects.create_user("synthetic-reader")
        doc = sample(
            staff, ("# Fixture\n" + PASSAGE + "\n\nAn unrelated topic.").encode()
        )
        index_document(staff, doc)
        client = Mock(
            side_effect=[
                fixture(s)
                for s in [
                    "ORBIT",
                    '{"answer":"blue"}',
                    "I = 6 V / 3 ohm = 2 A",
                    json.dumps({"answer": PASSAGE, "citations": ["C1"]}),
                    json.dumps(
                        {
                            "answer": PASSAGE,
                            "citations": ["C1"],
                            "explanation": "Voltage 6 V hai.",
                        }
                    ),
                ]
            ]
        )
        with TemporaryFile("w+") as journal:
            exercise(Groq(client, journal), reader, doc)
        self.assertEqual(client.call_count, 5)

    @override_settings(
        ORBIT_AI_MODE="offline",
        ORBIT_AI_STOP=False,
        ORBIT_AI_VECTOR="pgvector",
        ORBIT_AI_EMBEDDING="1",
    )
    def test_z_gemini_grounded(self):
        from tempfile import TemporaryFile
        from unittest.mock import Mock

        from django.core.management import call_command

        from .gemini import Gemini
        from .groq import PASSAGE, QUERY
        from .providers import GEMINI, DataClass, smoke_provider
        from .rag import answer
        from .test_gemini import fixture
        from .tests import sample

        local_only()
        with connection.cursor() as cur:
            cur.execute(
                "SELECT EXISTS(SELECT FROM pg_extension WHERE extname='vector')"
            )
            if not cur.fetchone()[0]:
                enable_lab_extension()
        call_command("seed_demo")
        staff = User.objects.create_superuser("gemini-fixture-author")
        reader = User.objects.create_user("gemini-fixture-reader")
        doc = sample(staff, ("# Fixture\n" + PASSAGE + "\n\nUnrelated.").encode())
        self.assertEqual(index_document(staff, doc), 2)
        transport = Mock(
            return_value=fixture(json.dumps({"answer": PASSAGE, "citations": ["C1"]}))
        )
        with TemporaryFile("w+") as journal:
            token = smoke_provider.set(Gemini(transport, journal, steps=("rag",)))
            try:
                result = answer(
                    reader,
                    "Demo",
                    QUERY,
                    language="English",
                    method="semantic",
                    code=doc.code,
                    limit=1,
                    data_class=DataClass.SYNTHETIC,
                )
                self.assertEqual(result["model"], GEMINI.identity)
                self.assertEqual(result["answer"], PASSAGE)
                self.assertEqual(
                    result["citations"][0]["id"], str(doc.chunks.get(text=PASSAGE).pk)
                )
            finally:
                smoke_provider.reset(token)
        transport.assert_called_once()
