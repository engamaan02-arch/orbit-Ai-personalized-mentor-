# Historical Answer-Key Resolution Policy (Phase 5E)

Implemented in [historical_pipeline.py](file:///Users/amaan/Developer/NEET-AI/intelligence/historical_pipeline.py) (`resolve_effective_answer_keys()` + `score_response_with_key()`).

1. **Immutable history:** Every provisional, final, revised, multiple-accepted, and dropped key version is preserved; original keys are never overwritten silently.
2. **Precedence rank:** `pending (0) < provisional (1) < official (2) < revised (3) < multiple_accepted (4) < dropped (5)`, tie-broken by `revision_number` and `effective_date`.
3. **Deterministic scoring:**
   - `dropped` → marked `outcome="dropped"`, `counted=False`, awards `correct_marks` (`+4`) per standard historical practice (flagged transparently).
   - `unattempted` → `0` marks.
   - `selected in accepted_answers` → `+4` (`multiple_accepted` accepts all official options).
   - Otherwise → `−1`.
4. **No AI substitution:** AI-generated answers never replace official answer keys; scientific disputes are flagged separately.
