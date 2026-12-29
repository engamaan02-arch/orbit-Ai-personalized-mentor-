"""Shared PostgreSQL TLS root CA materialization & validation helper.

Used by BOTH `config/database.py` (all Django commands: collectstatic, checks,
Gunicorn, shell) and `build.sh` / `start.sh` via `python -m config.pg_ca`.

Never weakens TLS verification. Never falls back to sslmode=disable.
Never logs or prints certificate contents or environment secrets.
"""

from __future__ import annotations

import os
import ssl
import sys
import tempfile
from pathlib import Path
from typing import Mapping

from django.core.exceptions import ImproperlyConfigured

DEFAULT_CA_PATH = Path("/tmp/orbit-pg-ca.crt")


def _normalize_pem(raw: str) -> str:
    text = (raw or "").strip()
    # Handle single-line .env importers that wrap PEM in matching quotes.
    if len(text) >= 2 and text[0] == text[-1] and text[0] in ("'", '"'):
        text = text[1:-1].strip()
    text = text.replace("\\r\\n", "\n").replace("\\n", "\n").replace("\r\n", "\n")
    if "-----BEGIN CERTIFICATE-----" not in text or "-----END CERTIFICATE-----" not in text:
        raise ImproperlyConfigured("Invalid ORBIT_PG_CA_PEM format.")
    return text.strip() + "\n"


def _validate_ca_file(path: Path) -> None:
    if not path.is_absolute() or not path.is_file() or not os.access(path, os.R_OK):
        raise ImproperlyConfigured("ORBIT_PG_CA file missing or unreadable.")
    try:
        ctx = ssl.create_default_context()
        ctx.load_verify_locations(cafile=str(path))
    except (OSError, ssl.SSLError) as exc:
        raise ImproperlyConfigured("ORBIT_PG_CA is not a valid PEM CA certificate.") from exc


def ensure_ca_cert(
    env: Mapping[str, str], *, target_path: Path = DEFAULT_CA_PATH
) -> Path:
    """Return a validated absolute CA file path from ORBIT_PG_CA or ORBIT_PG_CA_PEM."""
    explicit = (env.get("ORBIT_PG_CA") or "").strip()
    if explicit:
        path = Path(explicit)
        _validate_ca_file(path)
        return path

    pem_raw = (env.get("ORBIT_PG_CA_PEM") or "").strip()
    if not pem_raw:
        raise ImproperlyConfigured("Missing ORBIT_PG_CA")

    pem = _normalize_pem(pem_raw)
    target_path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(
        prefix=".orbit-ca-", suffix=".crt", dir=str(target_path.parent)
    )
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(pem)
        os.chmod(tmp_path, 0o600)
        _validate_ca_file(tmp_path)
        os.replace(tmp_path, target_path)
        os.chmod(target_path, 0o600)
    except Exception:
        tmp_path.unlink(missing_ok=True)
        raise
    return target_path


def main() -> int:
    try:
        path = ensure_ca_cert(os.environ)
    except ImproperlyConfigured as exc:
        print(str(exc), file=sys.stderr)
        return 1
    print(str(path))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
