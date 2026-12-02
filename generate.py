"""Generate espanso matches for every glyph in Font Awesome Free.

Reads the official Font Awesome metadata (icons.json), maps each icon name
(and its aliases) to its codepoint, verifies the codepoint exists in the
installed Font Awesome Free fonts, and writes `package.yml` in the espanso
hub package format:

    matches:
      - trigger: ":fa-camera:"
        replace: ""
        force_clipboard: true

Every match sets `force_clipboard: true`: the glyphs live in Font Awesome's
Private Use Area, so they have no keyboard mapping and key injection fails
(especially on Wayland, where the failed injection falls back to a clipboard
paste that can race and insert the previous clipboard content instead).

Usage: uv run generate.py
"""

from __future__ import annotations

import json
import re
import urllib.request
from pathlib import Path

from fontTools.ttLib import TTFont

PROJECT_DIR = Path(__file__).resolve().parent
CACHE_FILE = PROJECT_DIR / ".cache" / "icons.json"
OUTPUT_FILE = PROJECT_DIR / "package.yml"
REPORT_FILE = PROJECT_DIR / ".cache" / "report.json"

METADATA_URL = (
    "https://raw.githubusercontent.com/FortAwesome/Font-Awesome/"
    "7.x/metadata/icons.json"
)

FONT_FILES = {
    "solid": "/usr/share/fonts/WOFF2/fa-solid-900.woff2",
    "regular": "/usr/share/fonts/WOFF2/fa-regular-400.woff2",
    "brands": "/usr/share/fonts/WOFF2/fa-brands-400.woff2",
}

NAME_RE = re.compile(r"^[a-z0-9-]+$")


def load_metadata() -> dict:
    if CACHE_FILE.exists():
        print(f"Using cached metadata: {CACHE_FILE}")
        return json.loads(CACHE_FILE.read_text())
    print(f"Downloading Font Awesome metadata from {METADATA_URL} ...")
    CACHE_FILE.parent.mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen(METADATA_URL, timeout=120) as resp:
        data = resp.read()
    CACHE_FILE.write_bytes(data)
    return json.loads(data)


def load_font_cmaps() -> dict[str, set[int]]:
    cmaps: dict[str, set[int]] = {}
    for style, path in FONT_FILES.items():
        with TTFont(path) as font:
            cmaps[style] = set(font.getBestCmap().keys())
        print(f"{style}: {len(cmaps[style])} codepoints ({path})")
    return cmaps


def main() -> None:
    metadata = load_metadata()
    cmaps = load_font_cmaps()
    union_cmap = set().union(*cmaps.values())

    # trigger -> {"char": str, "icon": str, "kind": "canonical"|"alias"}
    triggers: dict[str, dict] = {}
    skipped_pro: list[str] = []
    bad_names: list[str] = []
    collisions: list[tuple[str, str, str]] = []
    missing_from_fonts: list[tuple[str, str]] = []

    for icon_name, icon in sorted(metadata.items()):
        unicode_hex = icon.get("unicode")
        if not unicode_hex:
            continue
        codepoint = int(unicode_hex, 16)
        free_styles = set(icon.get("free", [])) & {"solid", "regular", "brands"}
        if not free_styles:
            skipped_pro.append(icon_name)
            continue

        char = chr(codepoint)
        covered = sorted(s for s in free_styles if codepoint in cmaps[s])
        if codepoint not in union_cmap:
            missing_from_fonts.append((icon_name, unicode_hex))

        def add_trigger(trigger: str, kind: str) -> None:
            if trigger in triggers:
                existing = triggers[trigger]
                if existing["char"] != char:
                    collisions.append(
                        (
                            trigger,
                            f"{existing['kind']}:{existing['icon']}"
                            f" U+{ord(existing['char']):X}",
                            f"{kind}:{icon_name} U+{codepoint:X}",
                        )
                    )
                return
            triggers[trigger] = {"char": char, "icon": icon_name, "kind": kind}

        if NAME_RE.match(icon_name):
            add_trigger(f":fa-{icon_name}:", "canonical")
        else:
            bad_names.append(icon_name)

        for alias in icon.get("aliases", {}).get("names", []):
            if NAME_RE.match(alias):
                add_trigger(f":fa-{alias}:", "alias")
            else:
                bad_names.append(alias)

    ordered = sorted(triggers.items())
    lines = ["matches:"]
    for trigger, entry in ordered:
        lines.append(f'  - trigger: "{trigger}"')
        lines.append(f'    replace: "{entry["char"]}"')
        lines.append("    force_clipboard: true")
    OUTPUT_FILE.write_text("\n".join(lines) + "\n", encoding="utf-8")

    report = {
        "total_icons_in_metadata": len(metadata),
        "emitted_triggers": len(ordered),
        "canonical": sum(1 for e in triggers.values() if e["kind"] == "canonical"),
        "aliases": sum(1 for e in triggers.values() if e["kind"] == "alias"),
        "skipped_pro_only": sorted(skipped_pro),
        "collisions": [list(c) for c in collisions],
        "missing_from_fonts": missing_from_fonts,
        "bad_names": bad_names,
    }
    REPORT_FILE.write_text(json.dumps(report, indent=2))

    print(
        f"\nWrote {OUTPUT_FILE} with {len(ordered)} triggers "
        f"({report['canonical']} canonical, {report['aliases']} aliases) "
        f"from {len(metadata) - len(skipped_pro)} free icons."
    )
    print(f"Skipped {len(skipped_pro)} Pro-only icons: {skipped_pro}")
    if collisions:
        print(f"{len(collisions)} collisions (first trigger kept):")
        for c in collisions[:20]:
            print(f"  {c[0]}: kept {c[1]}, dropped {c[2]}")
    if missing_from_fonts:
        print(f"{len(missing_from_fonts)} codepoints not in installed fonts:")
        for n, h in missing_from_fonts[:20]:
            print(f"  {n}: U+{h.upper()}")
    if bad_names:
        print(f"{len(bad_names)} names outside [a-z0-9-]: {bad_names[:20]}")
    print(f"Full report: {REPORT_FILE}")


if __name__ == "__main__":
    main()
