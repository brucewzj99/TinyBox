"""Validate named layouts and encode them in the existing five-packet BLE envelope."""
from settings import DEFAULT_SCREENS, OPTIONAL_SCREENS

CODES = {"clock": "CL", "weather": "WE", "spotify": "SP", "host": "HO",
         "cpu": "CP", "ram": "RA", "codex": "CX", "claude": "CA",
         "agents": "AG", "status": "ST", "rain": "RN"}
WIDGETS = frozenset(CODES) | {"gif"}
PRESETS = frozenset(DEFAULT_SCREENS + OPTIONAL_SCREENS)
LAYOUT_TYPES = {"full": 1, "horizontal": 2, "vertical": 2}


def configured_layouts(settings):
    raw = settings.get("layouts", {})
    if not isinstance(raw, dict):
        return {}
    result = {}
    for name, spec in raw.items():
        if not isinstance(name, str) or not name.strip() or name in PRESETS or not isinstance(spec, dict):
            continue
        layout = spec.get("layout")
        widgets = spec.get("widgets")
        if not isinstance(layout, str) or layout not in LAYOUT_TYPES or not isinstance(widgets, list):
            continue
        if len(widgets) != LAYOUT_TYPES[layout] or any(not isinstance(w, str) or w not in WIDGETS for w in widgets):
            continue
        if layout != "full" and ("gif" in widgets or widgets.count("spotify") > 1):
            continue
        result[name] = (layout, tuple(widgets), spec.get("show_battery", True) is not False)
    return result


def selected_pages(settings):
    layouts = configured_layouts(settings)
    names = settings.get("screens", DEFAULT_SCREENS)
    if not isinstance(names, (list, tuple)):
        names = DEFAULT_SCREENS
    return [name for name in names if isinstance(name, str) and (name in PRESETS or name in layouts)]


def enabled_widgets(settings):
    layouts = configured_layouts(settings)
    return {w for name in selected_pages(settings)
            for w in (layouts[name][1] if name in layouts else (name,))}


def compact_frame(layout, widgets, first, second, show_battery, clip):
    """Two compact values + auxiliary lines; preserve ASCII packet bounds.

    Metadata is separated by |; sanitize embedded delimiters from user text.
    Only one Spotify widget is allowed, so the legacy P field is sufficient.
    """
    def safe(value, width):
        value = clip(value.replace("|", " "), width)
        return value
    mode = "H" if layout == "horizontal" else "V"
    header = f"W2{mode}{int(show_battery)}{CODES[widgets[0]]}{CODES[widgets[1]]}"
    aux = [safe(first[1], 8), safe(second[1], 8)]
    progress = first[2] if widgets[0] == "spotify" else second[2] if widgets[1] == "spotify" else "0000"
    return ["H:" + header, "T:" + safe(first[0], 18), "U:" + safe(second[0], 18),
            "A:" + "|".join(aux), "P:" + progress]
