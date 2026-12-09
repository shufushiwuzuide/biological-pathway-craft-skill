#!/usr/bin/env python3
"""schematic_lib.py - shared utilities for the biological-pathway-craft skill.

Pure standard library. Provides:
  - symbol library loading (symbols/symbols.json)
  - figure-model loading + validation (entities / relations / containment)
  - deterministic text width estimation (no font files required)
  - id sanitisation and geometry helpers

Used by make_schematic.py, verify_svg.py, model_check.py, edit_svg.py.
"""
from __future__ import annotations

import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SYMBOLS_PATH = os.path.join(HERE, "..", "symbols", "symbols.json")

RELATION_TYPES_RANKED = {
    "activates", "inhibits", "modifies", "phosphorylates", "ubiquitinates",
    "acetylates", "methylates", "recruits", "transports", "indirect", "precedes"
}
BIO_CLASSES = {
    "gene", "protein", "receptor", "complex", "family", "small_molecule",
    "cell_type", "organelle", "process", "other"
}
COMPARTMENT_KINDS = {
    "extracellular", "membrane", "cytoplasm", "nucleus", "organelle",
    "cell", "tissue"
}

# Shared rendering constants: single source of truth for make_schematic.py,
# verify_svg.py and edit_svg.py so they cannot drift apart.
GENERATOR = "biological-pathway make_schematic 1.0"
FONT_STACK = "Helvetica, Arial, 'DejaVu Sans', sans-serif"
C_TEXT = "#1F2933"
C_SUB = "#6B7280"
C_EDGE = "#1F2933"
C_GROUP_LABEL = "#4B5563"
F_TITLE = 19.0
F_LABEL = 15.0
F_SUB = 10.5
F_ELABEL = 11.5
F_LEGEND = 12.5
F_GLABEL = 11.5
PAD_X, PAD_Y = 16.0, 11.0
RANK_VGAP = 112.0
NODE_HGAP = 46.0
MARGIN = 44.0
NODE_MAX_W = 260.0
ARROW_SHORTEN = 11.0


# ---------------------------------------------------------------- utilities

def load_symbols(path: str | None = None) -> dict:
    p = path or SYMBOLS_PATH
    with open(p, "r", encoding="utf-8-sig") as f:
        return json.load(f)


def sanitize_id(raw: str) -> str:
    """Make an arbitrary model id safe for use as an XML id / file-safe token."""
    s = re.sub(r"[^A-Za-z0-9_.-]+", "-", str(raw)).strip("-")
    return s or "x"


def est_char_width(ch: str) -> float:
    """Approximate glyph advance in em units (deterministic, font-free)."""
    o = ord(ch)
    if o >= 0x2E80:            # CJK / fullwidth forms
        return 1.0
    if ch in "iIl.,':;|!()[]/":
        return 0.32
    if ch in "mwMW@":
        return 0.88
    if ch in " \u00a0":
        return 0.30
    if ch.isupper() or ch.isdigit():
        return 0.64
    if ch in "-_+~=*":
        return 0.55
    return 0.53


def est_text_width(text: str, font_size: float, bold: bool = False) -> float:
    """Estimated rendered width of a single-line text in svg user units."""
    w = sum(est_char_width(c) for c in text) * font_size
    return w * (1.06 if bold else 1.0)


def wrap_label(label: str, max_width: float, font_size: float) -> list[str]:
    """Greedy wrap of a label so each line fits max_width; honours explicit
    \\n and breaks a single too-long token (a CJK run or long identifier with
    no spaces) by character so labels always fit their box."""
    out: list[str] = []
    for para in label.split("\n"):
        if not para:
            out.append("")
            continue
        line = ""
        for word in para.split(" "):
            if not word:
                continue
            if est_text_width(word, font_size) > max_width and len(word) > 1:
                # character-level break for a token wider than the box
                for ch in word:
                    cand = ch if not line else line + ch
                    if line and est_text_width(cand, font_size) > max_width:
                        out.append(line)
                        line = ch
                    else:
                        line = cand
                continue
            cand = word if not line else line + " " + word
            if est_text_width(cand, font_size) <= max_width or not line:
                line = cand
            else:
                out.append(line)
                line = word
        out.append(line)
    return out


def fmt_float(v: float) -> str:
    """Compact float for svg attributes."""
    s = f"{v:.2f}"
    return s.rstrip("0").rstrip(".") if "." in s else s


def _hex_rgb(color: str) -> tuple[int, int, int]:
    c = color.lstrip("#")
    if len(c) != 6:
        raise ValueError(f"expected #rrggbb, got {color!r}")
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))


def scale_color(value, spec: dict) -> str:
    """Map a numeric value to a two/three-stop diverging colour scale.

    Two colours interpolate over the full domain; three colours use the domain
    midpoint as the centre stop. Values outside the domain are clamped. Missing
    values use spec['missing'] so absence is never encoded as zero.
    """
    colors = spec.get("colors") or spec.get("range") or []
    if value is None:
        return spec.get("missing", "#E5E7EB")
    domain = spec["domain"]
    lo, hi = float(domain[0]), float(domain[1])
    if hi <= lo:
        return spec.get("missing", "#E5E7EB")
    v = max(lo, min(hi, float(value)))
    if len(colors) == 2:
        stops = [(lo, colors[0]), (hi, colors[1])]
    else:
        stops = [(lo, colors[0]), ((lo + hi) / 2.0, colors[1]), (hi, colors[2])]
    for (x0, c0), (x1, c1) in zip(stops, stops[1:]):
        if v <= x1 or (x0, c0) == stops[-2]:
            t = 0.0 if x1 == x0 else (v - x0) / (x1 - x0)
            a, b = _hex_rgb(c0), _hex_rgb(c1)
            rgb = tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))
            return "#%02X%02X%02X" % rgb
    return colors[-1]


def scale_number(value, spec: dict) -> float:
    """Linear numeric scale used for edge widths; missing uses 'missing_width'."""
    if value is None:
        return float(spec.get("missing_width", spec.get("range", [1.6])[0]))
    lo, hi = map(float, spec["domain"])
    r0, r1 = map(float, spec.get("range", [1.0, 3.0]))
    v = max(lo, min(hi, float(value)))
    t = 0.0 if hi == lo else (v - lo) / (hi - lo)
    return r0 + (r1 - r0) * t


# ------------------------------------------------------------ model loading

def _norm_evidence(ev) -> dict:
    if ev is None:
        return {}
    if isinstance(ev, dict):
        return {
            "quote": str(ev.get("quote", "") or ""),
            "locator": str(ev.get("locator", "") or ""),
            "source": str(ev.get("source", "") or ""),
        }
    return {"quote": str(ev), "locator": "", "source": ""}


def load_model(path: str) -> dict:
    with open(path, "r", encoding="utf-8-sig") as f:
        model = json.load(f)
    if not isinstance(model, dict):
        raise ValueError("model root must be a JSON object")
    model.setdefault("entities", [])
    model.setdefault("relations", [])
    model.setdefault("groups", [])
    model.setdefault("legend_extra", [])
    model.setdefault("encoding", {})
    model.setdefault("title", "")
    model.setdefault("figure_label", "")
    model.setdefault("canvas_width", 900)
    for e in model["entities"]:
        e["evidence"] = _norm_evidence(e.get("evidence"))
        e["data_evidence"] = _norm_evidence(e.get("data_evidence"))
        e.setdefault("type", "")
        e.setdefault("bio_class", "other")
        e.setdefault("authoritative_id", "")
        e.setdefault("synonyms", [])
        e.setdefault("label", e.get("id", ""))
    for r in model["relations"]:
        r["evidence"] = _norm_evidence(r.get("evidence"))
        r["data_evidence"] = _norm_evidence(r.get("data_evidence"))
        r.setdefault("direction", "A_to_B")
        r.setdefault("label", "")
        r.setdefault("direct", True)
    for g in model["groups"]:
        g["evidence"] = _norm_evidence(g.get("evidence"))
        g.setdefault("label", "")
        g.setdefault("kind", "group")
    return model


def check_model(model: dict, symbols: dict) -> list[dict]:
    """Static validation of a figure model. Returns a list of findings.

    Finding: {severity: 'error'|'warn', code, detail}
    An 'error' blocks drawing (make_schematic refuses to run); 'warn' is
    carried into the verification report and result.json.
    """
    findings: list[dict] = []
    ent_ids = set()
    for e in model["entities"]:
        eid = e.get("id")
        if not eid:
            findings.append({"severity": "error", "code": "entity_missing_id",
                             "detail": f"entity without id: {e!r}"})
            continue
        if eid in ent_ids:
            findings.append({"severity": "error", "code": "duplicate_entity_id",
                             "detail": f"duplicate entity id: {eid}"})
        ent_ids.add(eid)
        if e.get("bio_class") not in BIO_CLASSES:
            findings.append({"severity": "error", "code": "invalid_bio_class",
                             "detail": f"entity '{eid}' has bio_class {e.get('bio_class')!r}; "
                                       f"choose one of {sorted(BIO_CLASSES)}"})
        if "rank" in e and (isinstance(e["rank"], bool) or
                            not isinstance(e["rank"], (int, float))):
            findings.append({"severity": "error", "code": "invalid_entity_rank",
                             "detail": f"entity '{eid}' rank must be a non-negative number"})
        if "value" in e and e["value"] is not None:
            if isinstance(e["value"], bool) or not isinstance(e["value"], (int, float)):
                findings.append({"severity": "error", "code": "invalid_data_value",
                                 "detail": f"entity '{eid}' value must be numeric or null"})
            if not e.get("data_evidence", {}).get("quote"):
                findings.append({"severity": "error", "code": "data_value_no_evidence",
                                 "detail": f"entity '{eid}' has an encoded value but no "
                                           "data_evidence.quote; the number cannot be drawn"})
        if not e.get("evidence", {}).get("quote"):
            findings.append({"severity": "warn", "code": "entity_no_evidence",
                             "detail": f"entity '{eid}' has no verbatim evidence quote"})
        if sanitize_id(eid) != eid:
            findings.append({"severity": "warn", "code": "id_needs_sanitising",
                             "detail": f"entity id '{eid}' contains characters that will be sanitised"})

    group_ids = set()
    for g in model["groups"]:
        gid = g.get("id")
        if not gid:
            findings.append({"severity": "error", "code": "group_missing_id",
                             "detail": f"group without id: {g!r}"})
            continue
        if gid in group_ids or gid in ent_ids:
            findings.append({"severity": "error", "code": "duplicate_group_id",
                             "detail": f"duplicate group id: {gid}"})
        group_ids.add(gid)
        kind = g.get("kind", "group")
        if kind != "group" and kind not in COMPARTMENT_KINDS and kind != "complex":
            findings.append({"severity": "error", "code": "invalid_group_kind",
                             "detail": f"group '{gid}' kind {kind!r} must be 'group', "
                                       "'complex', or a compartment kind"})
        members = g.get("members", [])
        if not members:
            findings.append({"severity": "warn", "code": "empty_group",
                             "detail": f"group '{gid}' has no members"})
        for m in members:
            if m not in ent_ids and m not in group_ids:
                findings.append({"severity": "error", "code": "dangling_group_member",
                                 "detail": f"group '{gid}' references unknown member '{m}'"})
        # containment cycles
        if gid in members:
            findings.append({"severity": "error", "code": "group_self_containment",
                             "detail": f"group '{gid}' contains itself"})

    group_by_id = {g.get("id"): g for g in model["groups"]}
    for e in model["entities"]:
        eid = e.get("id")
        compartment = e.get("compartment")
        if compartment:
            g = group_by_id.get(compartment)
            if not g:
                findings.append({"severity": "error", "code": "unknown_compartment",
                                 "detail": f"entity '{eid}' references unknown compartment "
                                           f"'{compartment}'"})
            else:
                if g.get("kind") not in COMPARTMENT_KINDS:
                    findings.append({"severity": "error", "code": "not_a_compartment",
                                     "detail": f"entity '{eid}' compartment '{compartment}' "
                                               f"has kind {g.get('kind')!r}"})
                if eid not in g.get("members", []):
                    findings.append({"severity": "error", "code": "compartment_membership_mismatch",
                                     "detail": f"entity '{eid}' declares compartment "
                                               f"'{compartment}' but is absent from its members"})
        if e.get("membrane_spanning"):
            g = group_by_id.get(compartment)
            if not g or g.get("kind") != "membrane":
                findings.append({"severity": "error", "code": "membrane_spanning_without_membrane",
                                 "detail": f"entity '{eid}' is membrane_spanning but is not assigned "
                                           "to a group of kind 'membrane'"})

    valid_types = set(symbols["relation_types"])
    valid_dirs = set(symbols["direction_values"])
    rel_ids = set()
    graph: dict[str, list[str]] = {e: [] for e in ent_ids}
    for r in model["relations"]:
        rid = r.get("id")
        if not rid:
            findings.append({"severity": "error", "code": "relation_missing_id",
                             "detail": f"relation without id: {r!r}"})
            continue
        if rid in rel_ids:
            findings.append({"severity": "error", "code": "duplicate_relation_id",
                             "detail": f"duplicate relation id: {rid}"})
        rel_ids.add(rid)
        src, dst = r.get("from"), r.get("to")
        for end in (src, dst):
            if end not in ent_ids and end not in group_ids:
                findings.append({"severity": "error", "code": "dangling_relation_endpoint",
                                 "detail": f"relation '{rid}' references unknown endpoint '{end}'"})
        if r.get("type") not in valid_types:
            findings.append({"severity": "error", "code": "unknown_relation_type",
                             "detail": f"relation '{rid}' has type '{r.get('type')}' not in {sorted(valid_types)}"})
        if r.get("direction") not in valid_dirs:
            findings.append({"severity": "error", "code": "invalid_direction",
                             "detail": f"relation '{rid}' has direction '{r.get('direction')}' not in {sorted(valid_dirs)}"})
        if r.get("direction") == "unknown":
            findings.append({"severity": "warn", "code": "direction_uncertain",
                             "detail": f"relation '{rid}' ({src}->{dst}) has unknown direction; "
                                       "it will be drawn dashed with a '?' label and flagged in result.json"})
        if not r.get("evidence", {}).get("quote"):
            findings.append({"severity": "error", "code": "relation_no_evidence",
                             "detail": f"relation '{rid}' has no verbatim evidence quote - a relation "
                                       "without source text cannot be verified and must not be drawn"})
        if "value" in r and r["value"] is not None:
            if isinstance(r["value"], bool) or not isinstance(r["value"], (int, float)):
                findings.append({"severity": "error", "code": "invalid_edge_data_value",
                                 "detail": f"relation '{rid}' value must be numeric or null"})
            if not r.get("data_evidence", {}).get("quote"):
                findings.append({"severity": "error", "code": "edge_data_value_no_evidence",
                                 "detail": f"relation '{rid}' has an encoded value but no "
                                           "data_evidence.quote"})
        if src and dst and src == dst:
            findings.append({"severity": "warn", "code": "self_loop",
                             "detail": f"relation '{rid}' is a self-loop on '{src}'"})
        # rank graph for cycle detection
        if src in ent_ids and dst in ent_ids and r.get("direction") == "A_to_B" \
                and r.get("type") in RELATION_TYPES_RANKED:
            graph[src].append(dst)

    # Explicit visual encodings: shared scale definitions are mandatory, values
    # alone are never silently interpreted as colours or widths.
    encoding = model.get("encoding") or {}
    for channel, spec in encoding.items():
        if channel not in ("node_fill", "edge_width"):
            findings.append({"severity": "error", "code": "unknown_encoding_channel",
                             "detail": f"encoding channel {channel!r} is not supported"})
            continue
        domain = spec.get("domain")
        if (not isinstance(domain, list) or len(domain) != 2 or
                any(isinstance(x, bool) or not isinstance(x, (int, float)) for x in domain)
                or float(domain[0]) >= float(domain[1])):
            findings.append({"severity": "error", "code": "invalid_encoding_domain",
                             "detail": f"{channel}.domain must contain two increasing numbers"})
        if not spec.get("label"):
            findings.append({"severity": "error", "code": "encoding_without_legend",
                             "detail": f"{channel} has no legend label"})
        if channel == "node_fill":
            colors = spec.get("colors") or spec.get("range") or []
            if len(colors) not in (2, 3) or any(
                    not isinstance(c, str) or not re.fullmatch(r"#[0-9A-Fa-f]{6}", c)
                    for c in colors):
                findings.append({"severity": "error", "code": "invalid_color_scale",
                                 "detail": "node_fill requires two or three #rrggbb colours"})
        else:
            widths = spec.get("range")
            if (not isinstance(widths, list) or len(widths) != 2 or
                    any(isinstance(x, bool) or not isinstance(x, (int, float)) or x <= 0
                        for x in widths)):
                findings.append({"severity": "error", "code": "invalid_width_scale",
                                 "detail": "edge_width.range requires two positive numbers"})
        if isinstance(domain, list) and len(domain) == 2 and all(
                isinstance(x, (int, float)) and not isinstance(x, bool) for x in domain):
            source_items = model["entities"] if channel == "node_fill" else model["relations"]
            for item in source_items:
                value = item.get("value")
                if isinstance(value, (int, float)) and not isinstance(value, bool) and \
                        not (domain[0] <= value <= domain[1]):
                    findings.append({"severity": "warn", "code": "value_outside_domain",
                                     "detail": f"{item.get('id')} value {value} outside "
                                               f"{channel} domain {domain}; clamped at the nearest stop"})
    for e in model["entities"]:
        if e.get("value") is not None and "node_fill" not in encoding:
            findings.append({"severity": "warn", "code": "data_value_not_encoded",
                             "detail": f"entity '{e.get('id')}' has value but no node_fill encoding"})
    for r in model["relations"]:
        if r.get("value") is not None and "edge_width" not in encoding:
            findings.append({"severity": "warn", "code": "edge_data_value_not_encoded",
                             "detail": f"relation '{r.get('id')}' has value but no edge_width encoding"})

    # cycle detection (DFS)
    WHITE, GRAY, BLACK = 0, 1, 2
    color = {n: WHITE for n in graph}
    cycle_edges: list[str] = []

    def dfs(u: str) -> None:
        color[u] = GRAY
        for v in graph[u]:
            if color[v] == GRAY:
                cycle_edges.append(f"{u}->{v}")
            elif color[v] == WHITE:
                dfs(v)
        color[u] = BLACK

    for n in list(graph):
        if color[n] == WHITE:
            dfs(n)
    for ce in cycle_edges:
        findings.append({"severity": "warn", "code": "cycle_in_rank_graph",
                         "detail": f"edge {ce} participates in a directed cycle; layout will break the "
                                   f"cycle by ignoring it for layering (edge is still drawn)"})
    return findings


def findings_report(findings: list[dict]) -> dict:
    return {
        "error_count": sum(1 for f in findings if f["severity"] == "error"),
        "warn_count": sum(1 for f in findings if f["severity"] == "warn"),
        "findings": findings,
    }


if __name__ == "__main__":
    # quick CLI: python schematic_lib.py <model.json>
    if len(sys.argv) != 2:
        print("usage: schematic_lib.py <model.json>   (validation only; see model_check.py)")
        sys.exit(2)
    sym = load_symbols()
    m = load_model(sys.argv[1])
    rep = findings_report(check_model(m, sym))
    print(json.dumps(rep, ensure_ascii=False, indent=2))
    sys.exit(1 if rep["error_count"] else 0)
