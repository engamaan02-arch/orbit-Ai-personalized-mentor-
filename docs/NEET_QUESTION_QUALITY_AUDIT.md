# Phase 48.2 — Master NEET Question Quality Audit

**Date:** 29 December 2026  
**Source:** Personal `db.sqlite3` (read-only audit; `11,247` total rows, `11,167` substantive Pending, `2,092` distinct families, `56` stubs, `24` Demo, **`0` Approved**).

## Before vs After Heuristic Flag Reconciliation
Earlier simplistic word lists produced false positives on valid PCB items (e.g., *"Fluid mosaic model of the plasma membrane"*, *"Ethylenediamine (en)"*, *"80 mA"*). Refining PCB NCERT terminology and SI unit coverage (`mA`, `kV`, `µF`, `Ω`, etc.) **without weakening structural or explanation checks** produced:

| Flag | Before | After | Classification |
|---|---:|---:|---|
| `bio_low_domain_signal` | `2,500` | `396` | `2,104` false-positive heuristics resolved; `396` remain for review |
| `chem_low_domain_signal` | `1,209` | `273` | `936` false-positive heuristics resolved; `273` remain for review |
| `phy_missing_units` | `91` | `2` | `89` false-positives (non-calc / `mA`); `2` genuine items to inspect |
| `thin_explanation` | `30` | `30` | Preserved strictly (`< 20` chars formula-only explanations) |
| `stem_too_short` | `1` | `1` | Preserved strictly (`bio2-rsbe-114`: *"What is biopiracy?"*) |
| `non_four_options` | `0` | `0` | Zero structural defects |
| `duplicate_options` | `0` | `0` | Zero structural defects |
| `blank_option` | `0` | `0` | Zero structural defects |
| **Total flagged questions** | **`3,814`** | **`691`** | **`-3,123` false positives** |

## High-Variant Family Transparency
Out of `5,870` substantive Biology Pending questions, **`4,882`** belong to **`25` `orb10` archive families** (~`195`–`200` variants per family). Adaptive engines treat each family as **1** independent unit — never inflating mastery evidence.
