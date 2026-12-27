# Academic Source Registry (Updated Phase 5D.2)

Machine-readable copy: `.audit/content-staging/manifests/source-registry.json` & `content-manifest-5d2.json` (ignored, mode `0600`).  
All `9` records are registered in personal `db.sqlite3` (`study.AcademicSource`) with `verified=False` for all unreviewed/external entries.

| DB Code | Source Title | Publisher | Official URL | License / Status | `can_import` | RAG / AI Eligible |
| --- | --- | --- | --- | --- | :---: | :---: |
| `orbit-demo` | Orbit samples | Orbit | internal | `Demo` (unverified samples, 24 Qs) | Yes (Demo) | Demo only |
| `orbit-original-drafts` | Orbit original unreviewed drafts (5D.2) | Orbit Pilot Team | internal | `AI candidate` (starter + 36 expansion, NOT PYQ) | Yes (`Pending` only) | Pending review |
| `pilot-candidates` | Orbit P0 diagnostic drafts (9 items) | Orbit Pilot Team | internal | `AI candidate` (Phase 3C, NOT PYQ) | Yes (`Pending` only) | Pending review |
| `nmc-ugmeb-2026` | Updated syllabus for NEET(UG)-2026 | NMC UGMEB | https://nmc.org.in/whats-new/download/920 | Provisional 2026 (`SHA-256 39dbf788...`) | **No** | Structure only |
| `ncert-class-11-12` | NCERT Class 11 & 12 Textbooks | NCERT | https://ncert.nic.in/textbook.php | **Blocked** (requires written MoA) | **No** | **NO** |
| `nta-neet-pyq` | NTA NEET (UG) Archive & Keys | NTA | https://neet.nta.nic.in/ | Rights pending (link-only) | **No** | **NO** |
| `openstax-physics-2e` | College Physics 2e | OpenStax, Rice Univ. | https://openstax.org/details/books/college-physics-2e | **CC BY-NC-SA 4.0** (verified 2026-12-28; preface snapshot `cc5769e5...`) | **No** | **NO** (AI/LLM clause) |
| `openstax-chemistry-2e` | Chemistry 2e | OpenStax, Rice Univ. | https://openstax.org/details/books/chemistry-2e | **CC BY-NC-SA 4.0** (verified 2026-12-28; preface snapshot `8029ef2b...`) | **No** | **NO** (AI/LLM clause) |
| `openstax-biology-2e` | Biology 2e | OpenStax, Rice Univ. | https://openstax.org/details/books/biology-2e | **CC BY-NC-SA 4.0** (verified 2026-12-28; preface snapshot `67b32148...`) | **No** | **NO** (AI/LLM clause) |

**External human-reference-only snapshots (quarantined in `.audit/content-staging/raw/openstax/reference-only/`):** `§20.2` (Physics, 1,790 words), `§3.1` (Chemistry, 4,630 words), `§4.3` (Biology, 3,532 words). Never ingested into RAG or Mentor.
