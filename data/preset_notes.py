# -*- coding: utf-8 -*-
"""Translate stored preset Notes metadata into the current Note Studio model.

Old presets name baked Assets/Notes schemes.  The mapping below is deliberately
small and explicit: only visually corresponding built-in shapes/palettes are
migrated.  Unknown legacy schemes (including the O2jam bitmap pack) keep the
old apply/preview path instead of being guessed.
"""
from data import note_studio as ns

_LEGACY_PALETTES = {
    "Pastel Palette": "pastel",
    "Monochrome Palette": "monochrome",
    "Vivid Palette": "vivid",
}
_LEGACY_TAP = {
    "Tap- bold": "Tap- bold",
    "Tap- bold (Mono)": "Tap- bold (Separated)",
    "Tap- bold (Separated)": "Tap- bold (Separated)",
    "Tap- light": "Tap- light",
    "Tap- light (Mono)": "Tap- light (Separated)",
    "Tap- light (Separated)": "Tap- light (Separated)",
    "Tap- round": "Tap- round",
    "LN&Tap- circle": "Tap- circle",
    "Tap- circle": "Tap- circle",
}
_LEGACY_LN = {
    "LN- square": "LN- square",
    "LN- gradient": "LN- gradient",
    "LN- nail": "LN- nail",
    "LN- percy": "LN- percy",
    "LN- circle": "LN- circle",
    "LN&Tap- circle": "LN- circle",
    "LN- classic": "LN- classic",
    "LN- line": "LN- line",
    "LN- dash": "LN- dash",
}


def legacy_studio_draft(notes):
    """Return a canonical studio_draft for a mappable old Notes record, else None."""
    if not isinstance(notes, dict) or notes.get("studio") or notes.get("studio_draft"):
        return None
    old_pal = str(notes.get("palette") or "").strip()
    palette = _LEGACY_PALETTES.get(old_pal)
    if not palette:
        return None
    old_tap = str(notes.get("tap") or "").strip()
    old_ln = str(notes.get("ln") or "").strip()
    # A combined LN&Tap scheme supplies both halves even when tap is omitted.
    if not old_tap and not old_ln:
        return None
    tap_name = _LEGACY_TAP.get(old_tap or old_ln)
    ln_name = _LEGACY_LN.get(old_ln or old_tap)
    if not tap_name or not ln_name:
        return None
    return {"tap_shape": tap_name, "ln_shape": ln_name, "palette": palette}


def resolve_preview(state, notes):
    """Build in-memory Note Studio preview inputs; never writes skin files."""
    if not isinstance(notes, dict):
        return None
    draft = notes.get("studio_draft") or legacy_studio_draft(notes)
    if isinstance(draft, dict):
        pal = draft.get("palette")
        if isinstance(pal, str):
            pal = ns.palette_by_id(state, pal) or ns.palette_by_name(state, pal)
        if not isinstance(pal, dict):
            return None
        out = {"tap": None, "ln": None, "palette": pal}
        for side in ("tap", "ln"):
            raw = draft.get(side + "_shape")
            shape = ns.shape_by_name(state, raw, side) if isinstance(raw, str) else raw
            if isinstance(shape, dict) and shape.get("kind") == side:
                out[side] = {"shape": shape, "palette": pal}
        return out if (out["tap"] or out["ln"]) else None
    studio = notes.get("studio")
    if isinstance(studio, dict):
        out = {"tap": None, "ln": None, "palette": None}
        for side in ("tap", "ln"):
            sid = studio.get(side)
            if not sid:
                continue
            scheme = ns.scheme_by_id(state, sid)
            if scheme:
                out[side] = {"shape": scheme.get("shape"), "palette": scheme.get("palette")}
                out["palette"] = out["palette"] or scheme.get("palette")
                continue
            fixed = next((f for f in ns.all_fixed_schemes(state) if f.get("id") == sid), None)
            if fixed:
                return {"fixed": fixed}
        return out if (out["tap"] or out["ln"]) else None
    # The O2jam style remains a read-only full-colour bitmap pack, but its
    # existing source art can be previewed through Note Studio's fixed branch.
    names = {str(notes.get("tap") or ""), str(notes.get("ln") or "")}
    if names & {"O2jam style", "Tap- o2jam", "LN- o2jam"}:
        fixed = next((f for f in ns.all_fixed_schemes(state) if f.get("id") == "fx_o2jam"), None)
        if fixed:
            return {"fixed": fixed}
    return None
