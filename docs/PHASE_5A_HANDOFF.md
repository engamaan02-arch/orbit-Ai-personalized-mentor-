# Phase 5A engineering handoff · awaiting authorization

This is a readiness record only. Phase 5A has not started.

## Verified foundation

The personal SQLite source remains local at study 0011_coaching. Isolated PostgreSQL 17.12 reproduced the current Django schema. Both engines passed the [common and browser suites](TESTING.md). The disposable lab demonstrated synthetic transfer, logical restoration, transaction handling and specific duplicate-write protections. This is limited evidence for one local database version and collation.

## Required before starting

1. The [4C.1 development checkpoint](SUPABASE_SETUP.md) passed. Preserve the private schema, verified Session pooler TLS, restricted runtime role, Django owner checks and disabled Data API. All 29 migrations are present. Do not re-provision the existing project.
2. The 44-row synthetic logical backup restored into an independent local database. Plan around the measured Ireland round trips and four-connection limit per application login. Native archive recovery, production protection and sustained load are open. The hosted vector extension is available but remains uninstalled. No embedding model or dimension has been selected.
3. Require separate authorization for AI engineering and any provider access. The academic pilot remains blocked on specialist approval, content permissions, reviewed syllabus placements and dependencies. Never use Demo as approved academic content.

## Interface and privacy boundary

Follow [AI_INTEGRATION_CONTRACT.md](AI_INTEGRATION_CONTRACT.md). Django resolves the authenticated owner and workspace. Read only necessary structured profiles, diagnostic findings, evidence sufficiency, retention, revision and deterministic planning output. Coaching attendance and external scores remain reported context. Keep grades, evidence and approval decisions outside the AI write path.

Any later retrieval design needs versioned approved source metadata, immutable citations, owner-aware access checks, deletion and revocation, defenses against untrusted instructions, usage limits, failure handling and evaluation. Keep the embedding model, dimensions, index and provider undecided. Treat an available extension as infrastructure capability only.
