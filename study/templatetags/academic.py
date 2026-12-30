"""Universal, XSS-safe NEET question & explanation renderer.

Formats structured exam patterns deterministically WITHOUT modifying original
question wording, options, answer keys, difficulty, or provenance:
- Pipe-delimited markdown-style tables
- Match-the-Following (List I / List II or Column I / Column II) -> 2-column HTML table
- Assertion (A) / Reason (R) -> distinct labeled sections
- Statement I / II / III -> distinct labeled sections
- Numbered/Roman multiple-statement questions -> lead + structured list + prompt
- Lightweight chemical formula subscripts & caret exponents (Render-Free safe, zero CDN)

Falls back cleanly to the exact original escaped text whenever structure is ambiguous.
"""

from __future__ import annotations

import re

from django import template
from django.utils.html import escape, format_html, format_html_join
from django.utils.safestring import mark_safe

register = template.Library()

# Strict chemical element tokens (avoids mangling L1-L4, Q10, A1, pH, v2, etc.)
_ELEMENTS = (
    r"He|Li|Be|Ne|Na|Mg|Al|Si|Cl|Ar|Ca|Sc|Ti|Cr|Mn|Fe|Co|Ni|Cu|Zn|Ga|Ge|As|Se|Br|Kr|"
    r"Rb|Sr|Ag|Cd|Sn|Sb|Te|Xe|Cs|Ba|Pt|Au|Hg|Pb|Bi|H|B|C|N|O|F|P|S|K|V|I"
)
# Matches unambiguous chemical formulas containing at least one digit subscript (e.g. CH3, H2SO4, SF4, O2)
# Protected from LaTeX math spans and option labels.
_CHEM_TOKEN_RE = re.compile(
    rf"(?<![A-Za-z0-9\\])((?:(?:{_ELEMENTS})|\((?:{_ELEMENTS})+\d*\))+(?:\d+)(?:(?:{_ELEMENTS}|\((?:{_ELEMENTS})+\d*\))\d*)*)(?![A-Za-z0-9])"
)
# Matches simple caret exponents like m^2, s^-1, 10^8, 10^-3, x^2, kg^1 (outside LaTeX)
_CARET_RE = re.compile(r"(?<![\\])([A-Za-z0-9\)])\^(-?\d{1,3})(?![A-Za-z0-9])")
_LATEX_SPLIT_RE = re.compile(
    r"(\\\(.*?\\\)|\\\[.*?\\\]|\$\$.*?\$\$|(?<!\\)\$(?!\s)(?:[^$\n]+?)(?<!\s)(?<!\\)\$)",
    re.S,
)
_COMPACT_MATCH_RE = re.compile(
    r"^(.*?Match\s+([A-F])\s*[–\-]\s*([A-F])\s+with\s+([1-6])\s*[–\-]\s*([1-6])[^.\n]*[.:]?)\s*\n(.+)$",
    re.I | re.S,
)
_BOLD_RE = re.compile(r"\*\*([^*\n]+?)\*\*")
_CODE_RE = re.compile(r"`([^`\n]+?)`")

_MATCH_HEAD_RE = re.compile(
    r"^(.*?Match\s+(List\s*I|Column\s*I)(?:\s*\(([^)]*)\))?\s+with\s+(List\s*II|Column\s*II)(?:\s*\(([^)]*)\))?\s*[:.\-]?)\s*(.+)$",
    re.I | re.S,
)
_MATCH_SPLIT_II_RE = re.compile(r"(?:\bList\s*II\b|\bColumn\s*II\b)\s*:\s*", re.I)
_ALPHA_ITEM_RE = re.compile(
    r"(?:^|\s)\(?([A-F])\)?[.)]\s+(.*?)(?=(?:\s+\(?[A-F]\)?[.)]\s+)|$)", re.S
)
_ROMAN_ITEM_RE = re.compile(
    r"(?:^|\s)\(?((?:IV|VI|V|III|II|I|iv|vi|v|iii|ii|i|[1-6]))\)?[.)]\s+(.*?)(?=(?:\s+\(?(?:IV|VI|V|III|II|I|iv|vi|v|iii|ii|i|[1-6])\)?[.)]\s+)|$)",
    re.S,
)
_CLOSING_Q_RE = re.compile(
    r"\s+((?:Choose|Select|Which|Identify|The\s+correct)\b[^.]*[?:.]?)\s*$", re.I
)

_AR_RE = re.compile(
    r"^(?:(.*?)\s+)?Assertion\s*\(A\)\s*:\s*(.+?)\s+Reason\s*\(R\)\s*:\s*(.+)$",
    re.I | re.S,
)
_STMT_SPLIT_RE = re.compile(
    r"(Statement\s*(?:III|II|I|1|2|3)\s*:)",
    re.I,
)
_MULTI_STMT_RE = re.compile(
    r"^(.*?Consider\s+the\s+following\s+statements?\s*:?)\s*(.+)$",
    re.I | re.S,
)
_PAREN_ROMAN_RE = re.compile(
    r"\(\s*(IV|III|II|I|V|iv|iii|ii|i|[1-5])\s*\)\s+(.*?)(?=(?:\s*\(\s*(?:IV|III|II|I|V|iv|iii|ii|i|[1-5])\s*\)\s+)|$)",
    re.S,
)
_SKIP_CHEM_TOKENS = {"NO", "IN", "AS", "AT", "BE", "OF", "ON", "OR", "TO", "UP"}


def _format_chem_piece(escaped_piece: str) -> str:
    def _sub_chem(match: re.Match[str]) -> str:
        tok = match.group(1)
        # Skip single-letter + digit tokens like C1, P2, I1, V2, B1, H2?
        # Keep real diatomics (H2, O2, N2, F2, P4, S8, Cl2, Br2, I2) and multi-element formulas.
        if re.fullmatch(r"[A-Z]\d", tok):
            if tok not in {"H2", "O2", "N2", "F2", "P4", "S8"}:
                return tok
        if re.fullmatch(r"[A-Za-z]{1,2}", tok) or tok.upper() in _SKIP_CHEM_TOKENS:
            return tok
        return re.sub(r"(\d+)", r"<sub>\1</sub>", tok)

    out = _CHEM_TOKEN_RE.sub(_sub_chem, escaped_piece)
    out = _CARET_RE.sub(r"\1<sup>\2</sup>", out)
    return out


def _render_inline(text: str):
    """Escape text strictly and apply lightweight chem/math notation outside LaTeX spans."""
    raw = str(text)
    parts = _LATEX_SPLIT_RE.split(raw)
    out = []
    for idx, part in enumerate(parts):
        if not part:
            continue
        if idx % 2 == 1:
            # Preserve LaTeX math delimiters escaped cleanly for KaTeX/math.js
            out.append(escape(part))
        else:
            out.append(_format_chem_piece(escape(part)))
    return mark_safe("".join(out))


def _render_pipe_table(lines: list[str]):
    output = []
    for line in lines:
        if line.startswith("|") and line.endswith("|"):
            cells = format_html_join(
                "",
                "<td>{}</td>",
                ((_render_inline(x.strip()),) for x in line[1:-1].split("|")),
            )
            output.append(format_html("<tr>{}</tr>", cells))
        else:
            output.append(
                format_html('<tr><td colspan="100">{}</td></tr>', _render_inline(line))
            )
    return format_html(
        '<div class="orbit-table"><table>{}</table></div>',
        format_html_join("", "{}", ((x,) for x in output)),
    )


def _split_closing(text: str) -> tuple[str, str]:
    m = _CLOSING_Q_RE.search(text)
    if m and len(m.group(1)) <= 160 and m.start() > 12:
        return text[: m.start()].strip(), m.group(1).strip()
    return text.strip(), ""


def _try_match_table(text: str):
    m = _MATCH_HEAD_RE.match(text.strip())
    if not m:
        return None
    lead = m.group(1).strip()
    h1_base, h1_sub, h2_base, h2_sub = m.group(2), m.group(3), m.group(4), m.group(5)
    body = m.group(6).strip()
    split_parts = _MATCH_SPLIT_II_RE.split(body, maxsplit=1)
    if len(split_parts) != 2:
        return None
    left_raw = split_parts[0].strip().rstrip(".;, ")
    right_raw, closing = _split_closing(split_parts[1].strip())

    # Strip optional redundant "List I:" prefix inside left_raw
    left_raw = re.sub(r"^(?:List\s*I|Column\s*I)\s*:\s*", "", left_raw, flags=re.I)

    left_items = [(k.strip(), v.strip().rstrip(".,;")) for k, v in _ALPHA_ITEM_RE.findall(left_raw)]
    right_items = [(k.strip(), v.strip().rstrip(".,;")) for k, v in _ROMAN_ITEM_RE.findall(right_raw)]

    if len(left_items) < 2 or len(right_items) < 2:
        return None

    h1 = f"{h1_base} ({h1_sub})" if h1_sub else h1_base
    h2 = f"{h2_base} ({h2_sub})" if h2_sub else h2_base
    row_count = max(len(left_items), len(right_items))
    rows_html = []
    for i in range(row_count):
        lk, lv = left_items[i] if i < len(left_items) else ("", "")
        rk, rv = right_items[i] if i < len(right_items) else ("", "")
        left_cell = (
            format_html('<span class="orbit-item-key">{}.</span> {}', lk, _render_inline(lv))
            if lk
            else ""
        )
        right_cell = (
            format_html('<span class="orbit-item-key">{}.</span> {}', rk, _render_inline(rv))
            if rk
            else ""
        )
        rows_html.append(format_html("<tr><td>{}</td><td>{}</td></tr>", left_cell, right_cell))

    parts = [format_html('<span class="orbit-q-lead">{}</span>', _render_inline(lead))]
    parts.append(
        format_html(
            '<div class="orbit-table orbit-match-table"><table>'
            "<thead><tr><th>{}</th><th>{}</th></tr></thead>"
            "<tbody>{}</tbody></table></div>",
            h1,
            h2,
            format_html_join("", "{}", ((r,) for r in rows_html)),
        )
    )
    if closing:
        parts.append(format_html('<span class="orbit-q-prompt">{}</span>', _render_inline(closing)))
    return format_html(
        '<div class="orbit-q-structured">{}</div>',
        format_html_join("", "{}", ((p,) for p in parts)),
    )


def _try_assertion_reason(text: str):
    m = _AR_RE.match(text.strip())
    if not m:
        return None
    lead = (m.group(1) or "").strip()
    assertion = m.group(2).strip()
    reason_raw = m.group(3).strip()
    reason, closing = _split_closing(reason_raw)
    parts = []
    if lead:
        parts.append(format_html('<span class="orbit-q-lead">{}</span>', _render_inline(lead)))
    parts.append(
        format_html(
            '<div class="orbit-stmt-item"><span class="orbit-stmt-badge">Assertion (A)</span>'
            '<span class="orbit-stmt-body">{}</span></div>',
            _render_inline(assertion),
        )
    )
    parts.append(
        format_html(
            '<div class="orbit-stmt-item"><span class="orbit-stmt-badge">Reason (R)</span>'
            '<span class="orbit-stmt-body">{}</span></div>',
            _render_inline(reason),
        )
    )
    if closing:
        parts.append(format_html('<span class="orbit-q-prompt">{}</span>', _render_inline(closing)))
    return format_html(
        '<div class="orbit-q-structured orbit-stmt-group">{}</div>',
        format_html_join("", "{}", ((p,) for p in parts)),
    )


def _try_statements(text: str):
    tokens = _STMT_SPLIT_RE.split(text.strip())
    if len(tokens) < 5:  # Need at least 2 statements (prefix + label1 + body1 + label2 + body2)
        return None
    lead = tokens[0].strip()
    items = []
    closing = ""
    pairs = [(tokens[i].strip().rstrip(":"), tokens[i + 1].strip()) for i in range(1, len(tokens) - 1, 2)]
    for idx, (label, body) in enumerate(pairs):
        if idx == len(pairs) - 1:
            body, closing = _split_closing(body)
        items.append((label, body))
    parts = []
    if lead:
        parts.append(format_html('<span class="orbit-q-lead">{}</span>', _render_inline(lead)))
    for label, body in items:
        parts.append(
            format_html(
                '<div class="orbit-stmt-item"><span class="orbit-stmt-badge">{}</span>'
                '<span class="orbit-stmt-body">{}</span></div>',
                label,
                _render_inline(body),
            )
        )
    if closing:
        parts.append(format_html('<span class="orbit-q-prompt">{}</span>', _render_inline(closing)))
    return format_html(
        '<div class="orbit-q-structured orbit-stmt-group">{}</div>',
        format_html_join("", "{}", ((p,) for p in parts)),
    )


def _try_multi_statement(text: str):
    m = _MULTI_STMT_RE.match(text.strip())
    if not m:
        return None
    lead = m.group(1).strip()
    body, closing = _split_closing(m.group(2).strip())
    items = [(k.strip(), v.strip().rstrip(";,")) for k, v in _PAREN_ROMAN_RE.findall(body)]
    if len(items) < 2:
        return None
    parts = [format_html('<span class="orbit-q-lead">{}</span>', _render_inline(lead))]
    for key, val in items:
        parts.append(
            format_html(
                '<div class="orbit-stmt-item"><span class="orbit-stmt-badge">({})</span>'
                '<span class="orbit-stmt-body">{}</span></div>',
                key,
                _render_inline(val),
            )
        )
    if closing:
        parts.append(format_html('<span class="orbit-q-prompt">{}</span>', _render_inline(closing)))
    return format_html(
        '<div class="orbit-q-structured orbit-stmt-group">{}</div>',
        format_html_join("", "{}", ((p,) for p in parts)),
    )


def _try_compact_match_table(text: str):
    """Render Orbit's compact 'Match A–C with 1–3.' newline list format as a 2-column table."""
    m = _COMPACT_MATCH_RE.match(text.strip())
    if not m:
        return None
    lead = m.group(1).strip()
    body_lines = [ln.strip() for ln in m.group(6).splitlines() if ln.strip()]
    left_items = []
    right_items = []
    closing_lines = []
    for ln in body_lines:
        lm = re.match(r"^([A-F])[.)]\s+(.+)$", ln)
        rm = re.match(r"^([1-6])[.)]\s+(.+)$", ln)
        if lm and not right_items:
            left_items.append((lm.group(1), lm.group(2).strip()))
        elif rm:
            right_items.append((rm.group(1), rm.group(2).strip()))
        elif left_items and right_items:
            closing_lines.append(ln)
        else:
            return None
    if len(left_items) < 2 or len(right_items) < 2:
        return None
    row_count = max(len(left_items), len(right_items))
    rows_html = []
    for i in range(row_count):
        lk, lv = left_items[i] if i < len(left_items) else ("", "")
        rk, rv = right_items[i] if i < len(right_items) else ("", "")
        left_cell = (
            format_html('<span class="orbit-item-key">{}.</span> {}', lk, _render_inline(lv))
            if lk
            else ""
        )
        right_cell = (
            format_html('<span class="orbit-item-key">{}.</span> {}', rk, _render_inline(rv))
            if rk
            else ""
        )
        rows_html.append(format_html("<tr><td>{}</td><td>{}</td></tr>", left_cell, right_cell))
    parts = [format_html('<span class="orbit-q-lead">{}</span>', _render_inline(lead))]
    parts.append(
        format_html(
            '<div class="orbit-table orbit-match-table"><table>'
            "<thead><tr><th>Column I</th><th>Column II</th></tr></thead>"
            "<tbody>{}</tbody></table></div>",
            format_html_join("", "{}", ((r,) for r in rows_html)),
        )
    )
    if closing_lines:
        parts.append(
            format_html(
                '<span class="orbit-q-prompt">{}</span>',
                _render_inline(" ".join(closing_lines)),
            )
        )
    return format_html(
        '<div class="orbit-q-structured">{}</div>',
        format_html_join("", "{}", ((p,) for p in parts)),
    )


@register.filter
def academic(text):
    """Render NEET tables, Match, Assertion-Reason, Statements & notation safely."""
    raw = str(text or "")
    if not raw.strip():
        return ""
    lines = raw.splitlines()
    if any(line.startswith("|") and line.endswith("|") for line in lines):
        return _render_pipe_table(lines)

    for parser in (
        _try_match_table,
        _try_compact_match_table,
        _try_assertion_reason,
        _try_statements,
        _try_multi_statement,
    ):
        rendered = parser(raw)
        if rendered is not None:
            return rendered

    # Plain or multi-line fallback with safe chemical/math notation & real HTML line breaks
    if len(lines) > 1:
        return format_html_join(
            mark_safe("<br>"), "{}", ((_render_inline(line),) for line in lines)
        )
    return _render_inline(raw)


@register.filter
def tutor_md(text):
    """XSS-safe minimal markdown + math/chemistry renderer for AI Tutor responses."""
    raw = str(text or "")
    if not raw.strip():
        return ""
    paragraphs = re.split(r"\n{2,}", raw.strip())
    html_blocks = []
    for para in paragraphs:
        p_lines = [ln.rstrip() for ln in para.splitlines()]
        rendered_lines = []
        for ln in p_lines:
            # Render inline LaTeX/chem first via safe escape, then apply **bold** and `code`
            safe = str(_render_inline(ln))
            safe = _CODE_RE.sub(r"<code>\1</code>", safe)
            safe = _BOLD_RE.sub(r"<strong>\1</strong>", safe)
            rendered_lines.append(mark_safe(safe))
        html_blocks.append(
            format_html(
                '<p class="tutor-p">{}</p>',
                format_html_join(mark_safe("<br>"), "{}", ((x,) for x in rendered_lines)),
            )
        )
    return format_html_join("", "{}", ((b,) for b in html_blocks))


_FRIENDLY_LABELS = {
    "low_sample": "Early sample — more checks needed",
    "moderate_sample": "Moderate sample",
    "sufficient_sample": "Solid sample",
    "suspected_misconception": "Possible concept confusion",
    "confirmed_recurring_gap": "Repeated gap",
    "suspected_concept_gap": "Needs focused practice",
    "insufficient_evidence": "Single miss — verify with a recheck",
    "auto_expired": "Auto-submitted on timer expiry",
    "manual": "Submitted by student",
    "concept_explanation": "Concept lesson first",
    "foundational_original": "Basic practice",
    "guided_practice": "Guided practice",
    "independent_original": "Independent check",
    "eligible_historical_pyq": "Historical PYQ step",
    "misconception_analysis": "Review mistake pattern",
    "fresh_independent_retest": "Fresh retest due",
    "delayed_retention": "Delayed recall check",
    "mixed_concept_application": "Mixed application",
    "mock_examination": "Full mock ready",
    "Correction assigned": "Needs correction",
    "Linked miss": "Repeat miss",
    "Reopened": "Reopened",
    "Provisionally resolved": "Awaiting delayed check",
    "Resolved": "Resolved",
    "Withdrawn": "Withdrawn",
    "Running": "In progress",
    "Submitted": "Completed",
    "Expired": "Time ended",
}


@register.filter
def human_duration(minutes):
    """Format minute integers cleanly for students (e.g. 214 -> '3h 34m', 45 -> '45m')."""
    try:
        total = max(0, int(round(float(minutes))))
    except (TypeError, ValueError):
        return "0m"
    hours, mins = divmod(total, 60)
    if hours and mins:
        return f"{hours}h {mins}m"
    if hours:
        return f"{hours}h"
    return f"{mins}m"


@register.filter
def friendly_label(value):
    """Translate internal engine identifiers into clear, student-friendly labels."""
    raw = str(value or "").strip()
    if not raw:
        return ""
    if raw in _FRIENDLY_LABELS:
        return _FRIENDLY_LABELS[raw]
    return raw.replace("_", " ").capitalize()
