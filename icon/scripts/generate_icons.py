#!/usr/bin/env python3
"""Build original SVG file and URI icons from the supported-types inventory."""

from __future__ import annotations

import csv
import argparse
import html
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from icon_style import DEFAULT_APPEARANCE, DEFAULT_PALETTE, display_label, resolve_icon_style, LABEL_RECT, LABEL_BASELINE
from svg_artwork import svg_artwork, svg_overlay, artwork_document
from artwork_catalog import ARTWORK_DIR, load_artwork_catalog, preferred_sources, normalized_alias
from optimize_icons import optimize_icons


HERE = Path(__file__).resolve().parent
ICON_DIR = HERE.parent
CSV_PATH = ICON_DIR.parent / "supported-types.csv"
ASSIGNMENTS_PATH = ICON_DIR / "base-assignments.csv"
BASE_DIR = ICON_DIR / "bases"
THEME_DIR = ICON_DIR.parent / "default theme"
OUTPUT_DIR = THEME_DIR / "svg"
SVG_NS = "http://www.w3.org/2000/svg"
ET.register_namespace("", SVG_NS)

DIRECTORIES = [
    ('internal-storage', 'INTERNAL STORAGE'),
    ('usb-storage', 'USB STORAGE'),
    ('sd-card', 'SD CARD'),
    ('removable-storage', 'REMOVABLE STORAGE'),
    ('network-storage', 'NETWORK STORAGE'),
    ('application-public', 'APPLICATION PUBLIC'),
    ('directory', 'FOLDER'),
    ('home', 'HOME'),
    ('documents', 'DOCS'),
    ('images', 'IMAGES'),
    ('videos', 'VIDEOS'),
    ('audio', 'AUDIO'),
    ('media', 'MEDIA'),
    ('multimedia', 'MULTIMEDIA'),
    ('ebooks', 'EBOOKS'),
    ('books', 'BOOKS'),
    ('audiobooks', 'AUDIOBOOKS'),
    ('downloads', 'DOWNLOADS'),
    ('archives', 'ARCHIVES'),
    ('apps', 'APPS'),
    ('android', 'ANDROID'),
    ('camera', 'CAMERA'),
    ('screenshots', 'SCREENSHOTS'),
    ('music', 'MUSIC'),
    ('movies', 'MOVIES'),
    ('favorites', 'FAVORITES'),
    ('projects', 'PROJECTS'),
    ('backups', 'BACKUPS'),
    ('trash', 'TRASH'),
    ('desktop', 'DESKTOP'),
    ('pictures', 'PICTURES'),
    ('dcim', 'DCIM'),
    ('podcasts', 'PODCASTS'),
    ('recordings', 'RECORDINGS'),
    ('ringtones', 'RINGTONES'),
    ('notifications', 'NOTIFICATIONS'),
    ('alarms', 'ALARMS'),
    ('wallpapers', 'WALLPAPERS'),
    ('fonts', 'FONTS'),
    ('themes', 'THEMES'),
    ('templates', 'TEMPLATES'),
    ('shared', 'SHARED'),
    ('public', 'PUBLIC'),
    ('cloud', 'CLOUD'),
    ('offline', 'OFFLINE'),
    ('recent', 'RECENT'),
    ('temporary', 'TEMP'),
    ('contacts', 'CONTACTS'),
    ('calendar', 'CALENDAR'),
]


def load_directory_marker(directory: str, sources, style=None) -> str:
    source = sources.get(normalized_alias(directory))
    if source is None:
        return ""
    style = style or resolve_icon_style()
    size = 128.0 * style.overlay_scale
    inset = (128.0 - size) / 2
    return svg_overlay(source["place_data"], source["filename"], inset, inset, size, size, style=style)


def slug(value: str) -> str:
    value = value.lower().strip().lstrip(".")
    value = re.sub(r"[^a-z0-9]+", "-", value).strip("-")
    return value or "type"


def load_base_assignments(file_rows: list[dict[str, str]]) -> dict[str, dict[str, str]]:
    if not ASSIGNMENTS_PATH.is_file():
        raise FileNotFoundError(f"Base assignment cache not found: {ASSIGNMENTS_PATH}")
    assignments: dict[str, dict[str, str]] = {}
    with ASSIGNMENTS_PATH.open("r", encoding="utf-8-sig", newline="") as source:
        for assignment in csv.DictReader(source):
            identifier = assignment["identifier"]
            if identifier in assignments:
                raise ValueError(f"Duplicate base assignment for {identifier}")
            assignments[identifier] = assignment

    inventory = {row["identifier"]: row for row in file_rows}
    missing = sorted(inventory.keys() - assignments.keys())
    stale = sorted(assignments.keys() - inventory.keys())
    if missing or stale:
        raise ValueError(
            "Base assignment cache must match file_type rows in supported-types.csv. "
            f"Missing: {', '.join(missing[:12]) or 'none'}; "
            f"stale: {', '.join(stale[:12]) or 'none'}."
        )
    for identifier, row in inventory.items():
        assignment = assignments[identifier]
        context_fields = ("extensions", "mime_type", "support_level", "notes", "source_paths")
        if any(assignment.get(field, "") != row.get(field, "") for field in context_fields):
            raise ValueError(
                f"Inventory details changed for {identifier}; review its row in {ASSIGNMENTS_PATH.name}."
            )
    return assignments


def svg_for(row: dict[str, str], base_svg: str, label: str, marker: str = "", style=None) -> str:
    style = style or resolve_icon_style()
    art = svg_artwork(base_svg, "base.svg", 0, 0, 128, 128, 1.0, style)
    visible_label = display_label(label)
    safe_label = html.escape(visible_label, quote=True)
    color = style.label_color(visible_label)
    safe_title = html.escape(row["identifier"])
    # Callers supply directory markers from preprocessed appearance overlays.
    marker_art = marker
    label_x, label_y, label_width, label_height = LABEL_RECT
    # Folder variants are identified by their pictogram stamp. Keep the bottom
    # description plaque for file extensions and URI schemes only.
    badge = "" if row["category"] == "directory_type" else f'''  <rect x="{label_x:g}" y="{label_y:g}" width="{label_width:g}" height="{label_height:g}" rx="8" fill="{color}" stroke="{style.label_outline}" stroke-width="1.5" stroke-opacity="{style.overlay_outline_opacity:g}"/>
  <text x="64" y="{LABEL_BASELINE:g}" text-anchor="middle" fill="{style.label_foreground}" font-family="DejaVu Sans,Arial,sans-serif" font-size="16" font-weight="700">{safe_label}</text>
'''
    return f'''<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="{SVG_NS}" width="128" height="128" viewBox="0 0 128 128" role="img" aria-labelledby="title">
  <title id="title">{safe_title}</title>
  <defs>
    <linearGradient id="directory-light" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop stop-color="#ffffff" stop-opacity="{style.folder_highlight_start:.4g}"/>
      <stop offset="1" stop-color="#ffffff" stop-opacity="{style.folder_highlight_end:.4g}"/>
    </linearGradient>
  </defs>
  {art}
{marker_art}
{badge}</svg>
'''


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--from-inventory", action="store_true", help="Use a reviewed legacy type inventory")
    mode.add_argument("--from-metadata", action="store_true",
                        help="Recompose all reviewed icons without changing type assignments")
    mode.add_argument("--directories-only", action="store_true",
                        help="Regenerate directory stamps, preserving existing file/URI artwork and assignments")
    parser.add_argument("--theme-dir", type=Path, default=THEME_DIR,
                        help="Theme source/output directory (defaults to the canonical theme)")
    parser.add_argument("--theme-id", default="infinifolder-default",
                        help="Freedesktop theme ID used for package output")
    parser.add_argument("--theme-name", default="InfiniFolder Default",
                        help="Human-readable theme name used for package output")
    parser.add_argument("--base-dir", type=Path, default=BASE_DIR,
                        help="SVG pictogram base directory")
    parser.add_argument("--appearance", default=DEFAULT_APPEARANCE,
                        help="Registered appearance profile (currently: default)")
    parser.add_argument("--palette", default=DEFAULT_PALETTE,
                        help="Registered label palette (currently: default)")
    parser.add_argument("--artwork-dir", type=Path, default=ARTWORK_DIR,
                        help="Unified place/category source directory containing the alias CSV")
    args = parser.parse_args()
    style = resolve_icon_style(args.appearance, args.palette)
    sources = preferred_sources(load_artwork_catalog(args.artwork_dir))
    theme_dir = args.theme_dir
    output_dir = theme_dir / "svg"
    base_dir = args.base_dir
    icons = {}
    if not args.directories_only and not args.from_inventory:
        metadata_path = theme_dir / "metadata.csv"
        with metadata_path.open(encoding="utf-8-sig", newline="") as source:
            metadata = list(csv.DictReader(source))
        for row in metadata:
            base_path = base_dir / Path(row["base_artwork"]).name
            base = base_path.read_text(encoding="utf-8")
            role = row["identifier"].removeprefix("directory:")
            if row["category"] == "base_fallback" or (row["category"] == "directory_type" and role == "directory"):
                art = artwork_document(base, base_path.name, style=style)
            else:
                marker = ""
                if row["category"] == "directory_type":
                    marker = load_directory_marker(role, sources, style=style)
                art = svg_for(row, base, row["display_label"], marker, style).encode("utf-8")
            icons[row["filename"]] = art
        optimize_icons(icons)
        output_dir.mkdir(parents=True, exist_ok=True)
        for filename, data in icons.items():
            (output_dir / filename).write_bytes(data)
        from build_icon_theme import main as package_theme
        package_theme(["--no-layout", "--theme-source", str(theme_dir), "--base-source", str(base_dir), "--artwork-dir", str(args.artwork_dir),
                       "--theme-id", args.theme_id, "--theme-name", args.theme_name,
                       "--appearance", args.appearance, "--palette", args.palette])
        print(f"Recomposed {len(metadata)} reviewed icons without changing metadata")
        return 0

    rows = []
    file_rows = []
    # Directory-only regeneration keeps the reviewed file/URI metadata in place
    # and must not depend on the independently evolving runtime inventory CSV.
    if not args.directories_only:
        if not CSV_PATH.is_file():
            print(f"Supported type CSV not found: {CSV_PATH}", file=sys.stderr)
            return 2
        with CSV_PATH.open("r", encoding="utf-8-sig", newline="") as source:
            rows = [row for row in csv.DictReader(source) if row["category"] in {"file_type", "uri_type"}]
        file_rows = [row for row in rows if row["category"] == "file_type"]
        if not file_rows:
            print("No file_type or uri_type rows found.", file=sys.stderr)
            return 2
    assignments = {} if args.directories_only else load_base_assignments(file_rows)

    output_dir.mkdir(parents=True, exist_ok=True)
    metadata_path = theme_dir / "metadata.csv"
    if args.directories_only and not metadata_path.is_file():
        parser.error("--directories-only requires an existing theme metadata.csv")
    previous_metadata = []
    if metadata_path.is_file():
        with metadata_path.open("r", encoding="utf-8-sig", newline="") as previous:
            previous_metadata = list(csv.DictReader(previous))
    bases: dict[str, str] = {}
    metadata: list[dict[str, str]] = []
    used_names: set[str] = set()
    jobs = [] if args.directories_only else [(row, row["extensions"] or row["identifier"], None) for row in rows]
    for directory, label in DIRECTORIES:
        marker = load_directory_marker(directory, sources, style=style)
        jobs.append(({
            "category": "directory_type",
            "identifier": f"directory:{directory}",
            "extensions": "",
            "mime_type": "",
            "capabilities": "",
            "support_level": "directory icon",
            "module": "Infinifolder icon set",
        }, label, marker))

    for row, label, marker in jobs:
        if row["category"] == "file_type":
            assignment = assignments[row["identifier"]]
            base_name = assignment["base_icon"]
            assignment_basis = assignment["assignment_basis"]
            assignment_reason = assignment["assignment_reason"]
        elif row["category"] == "uri_type":
            base_name = "link"
            assignment_basis = "uri_scheme"
            assignment_reason = "URI schemes use the link pictogram."
        else:
            base_name = "folder"
            assignment_basis = "directory_type"
            assignment_reason = "Directory pictogram layered on the shared folder base."
        if base_name not in bases:
            base_path = base_dir / f"{base_name}.svg"
            if not base_path.is_file():
                raise FileNotFoundError(f"Missing base artwork: {base_path}")
            bases[base_name] = base_path.read_text(encoding="utf-8")
        identity = row["identifier"].rstrip(":") if row["category"] == "uri_type" else row["identifier"]
        prefix = {"uri_type": "uri", "directory_type": "directory"}.get(row["category"], "file")
        stem = f"{prefix}-{slug(identity.removeprefix('directory:'))}"
        if stem in used_names:
            raise ValueError(f"Output filename collision: {stem}")
        used_names.add(stem)
        filename = f"{stem}.svg"
        art = bases[base_name] if row["identifier"] == "directory:directory" else svg_for(row, bases[base_name], label, marker or "", style=style)
        icons[filename] = art.encode("utf-8")
        metadata.append({
            "filename": filename,
            "base_artwork": f"bases/{base_name}.svg",
            "category": row["category"],
            "identifier": row["identifier"],
            "display_label": label,
            "extensions": row["extensions"],
            "mime_type": row["mime_type"],
            "capabilities": row["capabilities"],
            "support_level": row["support_level"],
            "module": row["module"],
            "assignment_basis": assignment_basis,
            "assignment_reason": assignment_reason,
        })
    for base_path in ([] if args.directories_only else sorted(base_dir.glob("*.svg"))):
        filename = f"base-fallback-{base_path.stem}.svg"
        icons[filename] = base_path.read_bytes()
        metadata.append(dict.fromkeys(metadata[0], "") | {
            "filename": filename, "base_artwork": f"bases/{base_path.name}",
            "category": "base_fallback", "identifier": f"base:{base_path.stem}",
            "display_label": f"{base_path.stem.title()} base fallback",
            "support_level": "base icon fallback", "module": "Infinifolder icon set",
        })
    optimize_icons(icons)
    if args.directories_only:
        # Replace the generated roles in place; retain custom roles and all file/URI aliases.
        merged = {row["filename"]: row for row in previous_metadata}
        merged.update({row["filename"]: row for row in metadata})
        metadata = list(merged.values())
    else:
        for old_row in previous_metadata:
            old_icon = output_dir / old_row.get("filename", "")
            if old_icon.parent == output_dir and old_icon.suffix == ".svg":
                old_icon.unlink(missing_ok=True)
    for filename, data in icons.items():
        (output_dir / filename).write_bytes(data)
    with metadata_path.open("w", encoding="utf-8-sig", newline="") as target:
        fields = list(metadata[0])
        writer = csv.DictWriter(target, fieldnames=fields)
        writer.writeheader()
        writer.writerows(metadata)
    print(f"Generated {len(metadata)} SVG icons in {output_dir}")
    from build_icon_theme import main as package_theme
    package_theme([*(["--no-layout"] if args.directories_only else []),
                   "--theme-source", str(theme_dir), "--base-source", str(base_dir), "--artwork-dir", str(args.artwork_dir),
                   "--theme-id", args.theme_id, "--theme-name", args.theme_name,
                   "--appearance", args.appearance, "--palette", args.palette])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
