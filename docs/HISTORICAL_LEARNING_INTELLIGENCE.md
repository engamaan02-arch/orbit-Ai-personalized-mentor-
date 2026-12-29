# Historical Evidence-Driven Learning Intelligence (Phase 48.5 Addendum)

**Module:** `intelligence/historical_learning.py`  
**Private Data Stores (Git-ignored):**
- `.audit/historical-papers/analysis/enriched_historical_records.json` (`1,285` records, **confirmed** vs **inferred** strictly separated)
- `.audit/historical-papers/analysis/concept_historical_profiles.json` (`265 / 265` canonical concepts under `nmc-2026-map2`: `169` observed in the 8-session sample, `96` marked `no_observed_sample`)

## 1. Architecture (Zero Duplicate Engines)
`intelligence/historical_learning.py` acts as a single reusable read/decision layer consumed by:
- **Learn (`study/map_views.py` + `study/templates/map/detail.html`):** Displays factual historical appearances, observed formats, solving methods, and stage-aware preparation sequence strictly inside authorized `Preview` (never raw restricted PDF text).
- **Diagnostics (`study/diagnostics.py`):** Embeds `historical_intelligence` context (`sample_size`, `sessions`, `format_pct`, `protect_mock_reserve`, `block_seen_families`, `rights_verified=False`) into `Preview` diagnostic configs.
- **Orbit AI Brain (`intelligence/brain_tools.py`):** Registers two controlled read-only tools:
  - `get_historical_learning_profile` (returns authorized detail or aggregate-only summary when unauthorized)
  - `recommend_historical_study_action` (stage-aware sequence citing exact student + historical evidence)
- **Mistake Recovery (`build_mistake_response`):** Links misses to candidate prerequisites, unverified misconception cues, corrective guided practice, and fresh unseen retest families without asserting unproven causality.
- **Planner Priority (`rank_planner_priority`):** Blends student weakness (`40%`), prerequisite importance (`25%`), retention due (`20%`), remaining syllabus (`15%`), and coaching overlap (`5%`) with a **strictly bounded historical bonus (`max +0.15`)**.
- **Mock Blueprints (`build_mock_blueprint`):** Separates 4 origins (`authorized_historical` [blocked until official keys & `rights_verified=True`], `original_neet_style`, `historical_pattern_informed_original`, `adaptive_weakness_focused`).
- **Content Quality Feedback (`content_quality_feedback`):** Compares live `db.sqlite3` original Pending inventory (`11,396` items) against `N = 1,285` historical format percentages.

## 2. Confirmed vs Inferred Separation
Every enriched historical record splits:
- **`confirmed`**: `exam_id`, `year`, `booklet_code`, `question_number`, `source_page`, `subject_section`, `ocr_confidence`, `uncertain_ocr`, `key_authority`, `explicit_key_present`, `session_status`, `rights_verified=False`.
- **`inferred`**: `primary_concept`, `mapping_status`, `mapping_confidence`, `secondary_concepts`, `required_prerequisites`, `question_family`, `question_formats`, `primary_format`, `cognitive_demand`, `estimated_difficulty`, `reasoning_steps`, `formula_requirements`, `distractor_misconceptions`, `solving_method`, `applicable_syllabus_version`, `answer_key_confidence`, `academic_review_status='unverified_private_reference'`, `empirically_calibrated=False`.

## 3. Core Safety Rules
- Historical appearance frequency is **never** treated as a NEET 2027 probability.
- Unobserved concepts (`96/265`) are explicitly flagged `no_observed_sample`, never assumed unimportant.
- Subjective high self-confidence **without** independent attempt evidence routes to `standard_building` (diagnostic check first), never straight to `mastery_extension`.
- Weak foundational students (`confidence < 40%` or repeated independent misses) route to `foundation_recovery` — challenging items/PYQs are deferred.
- `ORBIT_AI_MODE=off`, `ORBIT_AI_STOP=1`, external AI spend `INR 0`.
