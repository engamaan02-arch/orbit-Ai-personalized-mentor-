"""Strict pure-Python SVG safety validator for scientific diagrams (Phase 5G).

Rejects scripts, event handlers, foreignObject, embedded frames, and external URLs
before any SVG diagram can be rendered through a controlled application path.
"""

from __future__ import annotations

import xml.etree.ElementTree as ET

ALLOWED_TAGS = frozenset(
    {
        "svg",
        "title",
        "desc",
        "g",
        "rect",
        "circle",
        "ellipse",
        "line",
        "polyline",
        "polygon",
        "path",
        "text",
        "tspan",
        "defs",
        "marker",
    }
)
FORBIDDEN_ATTR_SUBSTRINGS = ("javascript:", "data:", "http://", "https://", "//")


def _local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1].casefold()


def validate_safe_svg(svg_text: str) -> tuple[bool, list[str]]:
    """Validate SVG markup strictly. Returns (is_safe, list_of_violations)."""
    if not isinstance(svg_text, str) or not svg_text.strip():
        return False, ["empty_svg"]
    if len(svg_text.encode("utf-8")) > 128_000:
        return False, ["svg_too_large"]
    low = svg_text.casefold()
    if "<!doctype" in low or "<!entity" in low:
        return False, ["dtd_or_entity_forbidden"]
    try:
        root = ET.fromstring(svg_text)
    except ET.ParseError as exc:
        return False, [f"xml_parse_error:{exc}"]

    if _local_name(root.tag) != "svg":
        return False, ["root_not_svg"]

    violations: list[str] = []
    for elem in root.iter():
        tag = _local_name(elem.tag)
        if tag not in ALLOWED_TAGS:
            violations.append(f"forbidden_tag:{tag}")
        for attr_name, attr_val in elem.attrib.items():
            aname = _local_name(attr_name)
            aval = str(attr_val or "").strip().casefold()
            if aname.startswith("on"):
                violations.append(f"event_handler:{aname}")
            if aname in ("href", "src", "xlink:href", "action", "formaction"):
                violations.append(f"forbidden_link_attr:{aname}")
            if any(sub in aval for sub in FORBIDDEN_ATTR_SUBSTRINGS):
                violations.append(f"external_or_script_url:{aname}")
    return len(violations) == 0, list(dict.fromkeys(violations))
