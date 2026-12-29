"""Portable lookup for non-infringing structured JSON data assets.

Checks `intelligence/data/<filename>` first (deployed cleanly without `.audit/`),
then falls back to the private local `.audit/` path when present. Never reads raw
PDFs or copyrighted excerpts. Returns the preferred Path even if absent so callers
handle missing files gracefully.
"""

from __future__ import annotations

from pathlib import Path

from django.conf import settings


def resolve_data_file(filename: str, legacy_relpath: str) -> Path:
    base = Path(settings.BASE_DIR)
    portable = base / "intelligence" / "data" / filename
    if portable.is_file():
        return portable
    return base / legacy_relpath
