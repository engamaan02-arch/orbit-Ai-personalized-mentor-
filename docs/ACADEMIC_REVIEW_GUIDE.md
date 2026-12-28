# Orbit NEET 2027 — Academic Review Guide (Uploader & Reviewer)

**Golden Rule:** **`uploader != reviewer`**, zero self-approval, zero auto-approval. Every imported item stays `Pending` until a qualified independent human specialist signs off.

## Recommended Review Order

1. **Pilot Slice (P0):** Review `ohm`, `mole`, and `cell` first using `.audit/phase5e4/reviewer_packets/{ohm,mole,cell}.json` (concepts, prerequisite edges, docs, Diagnostic/Guided/Retest questions).
2. **Original High-Rigour Packs (P1 — `1,995` Q · `1,993` families):** Prioritize `orbit-master-2026-drafts` (`1,204` Q), `orbit-original-drafts` (`710` Q), `orbit-5e2`/`5e3` (`72` Q), and `pilot-candidates` (`9` Q) inside `/qi/` and Django Admin (`study.review_question` permission).
3. **Recovered Orbit 10K Variants (P2 — `9,172` Q · `106` families):** Locked to **`Guided` practice only**. Audit representative samples + verify the `33` `supported_with_qualification` claims in [BIOLOGY_CLAIM_VERIFICATION_REPORT.md](BIOLOGY_CLAIM_VERIFICATION_REPORT.md).
4. **Quarantined Items (P3 — `828` Q):** Leave quarantined until:
   - `orb10-b01.9` (*Gonyaulax* → *Lingulodinium polyedra*, `60` Q) is corrected;
   - `58` unmapped Biology Qs receive valid concept IDs;
   - Owner optionally authorizes the `7` clean KG gap nodes (`p2-5`, `p3-5`, `p5-6`, `p7-9`, `c2-7`, `c7-7`, `c18-4`) for remaining P/C items.

## Role Setup Reminder

- Create separate least-privilege `orbit_uploader` and `orbit_reviewer` staff accounts interactively (never print passwords, never elevate student accounts).
- Record exact reviewer identity, supporting citation/edition, correction notes, and timestamp inside `ReviewEvent` / `CandidateReviewEvent`.
