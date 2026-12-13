#!/usr/bin/env python3
"""Package canonical theme artwork and CSV-driven place/category icon assets.

Does not replace source art. Directory compositions use the current CSV artwork,
not cached directory SVGs. Gradle requests assets and Kotlin under build/.
"""
from pathlib import Path
import csv
import argparse
import hashlib
import re
import shutil
import zipfile
import json
import html
from collections import Counter
import xml.etree.ElementTree as ET
from icon_style import DEFAULT_APPEARANCE, DEFAULT_PALETTE, resolve_icon_style, LABEL_RECT, LABEL_BASELINE
from svg_artwork import svg_overlay, artwork_document
from generate_icons import load_directory_marker, svg_for
from artwork_catalog import load_artwork_catalog, preferred_sources, normalized_alias
from optimize_icons import optimize_icons

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "default theme"
THEME_ID = "infinifolder-default"
ICON_SOURCE = ROOT / "icon" / "place-category-artwork"
ICON_ALIAS_CSV = ICON_SOURCE / "icon_directory_aliases_regional.csv"
BASE_SOURCE = ROOT / "icon" / "bases"
BASE_ASSIGNMENTS = ROOT / "icon" / "base-assignments.csv"
FILE_ICON_OVERRIDES = ROOT / "icon" / "file-icon-overrides.csv"
SVG_NS = "http://www.w3.org/2000/svg"
ET.register_namespace("", SVG_NS)


def load_file_icon_overrides(base_source: Path = BASE_SOURCE, artwork_source: Path = ICON_SOURCE):
    """Load explicit base/overlay associations for MIME types and extensions."""
    if not FILE_ICON_OVERRIDES.is_file():
        print(f"WARNING: file icon overrides are missing: {FILE_ICON_OVERRIDES}; using normal theme assignments.", flush=True)
        return []
    required = {"match_type", "match_value", "base_icon", "overlay_image", "label", "description"}
    overrides = []
    seen = set()
    reported_missing_art = set()
    with FILE_ICON_OVERRIDES.open(encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source)
        if not required.issubset(reader.fieldnames or ()):
            print(f"WARNING: file icon override CSV must include {', '.join(sorted(required))}: {FILE_ICON_OVERRIDES}; overrides will be skipped.", flush=True)
            return []
        for line, row in enumerate(reader, 2):
            match_type = (row.get("match_type") or "").strip().lower()
            raw_value = (row.get("match_value") or "").strip().lower()
            value = raw_value.lstrip(".") if match_type == "extension" else raw_value
            base_name = (row.get("base_icon") or "").strip().lower()
            if match_type not in {"extension", "mime"}:
                print(f"WARNING: invalid match_type at {FILE_ICON_OVERRIDES}:{line}: {match_type!r}; skipping.", flush=True)
                continue
            valid_value = (re.fullmatch(r"[a-z0-9][a-z0-9+_.-]*", value) if match_type == "extension"
                           else re.fullmatch(r"[a-z0-9][a-z0-9!#$&^_.+-]*/[a-z0-9][a-z0-9!#$&^_.+-]*", value))
            if not valid_value:
                print(f"WARNING: invalid {match_type} match value at {FILE_ICON_OVERRIDES}:{line}: {raw_value!r}; skipping.", flush=True)
                continue
            if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", base_name):
                print(f"WARNING: invalid base icon at {FILE_ICON_OVERRIDES}:{line}: {base_name!r}; skipping.", flush=True)
                continue
            key = (match_type, value)
            if key in seen:
                print(f"WARNING: duplicate file icon override at {FILE_ICON_OVERRIDES}:{line}: {match_type} {value}; keeping the first row.", flush=True)
                continue
            seen.add(key)
            base_path = base_source / f"{base_name}.svg"
            if not base_path.is_file():
                print(f"WARNING: missing base icon {base_path}; skipping {match_type} {value} override.", flush=True)
                continue
            try:
                base_data = base_path.read_bytes()
                ET.fromstring(base_data)
            except Exception as error:
                print(f"WARNING: unusable base icon {base_path} ({error}); skipping {match_type} {value} override.", flush=True)
                continue

            overlay_path = None
            overlay_data = None
            overlay_value = (row.get("overlay_image") or "").strip()
            if overlay_value:
                relative = Path(overlay_value)
                if relative.is_absolute() or ".." in relative.parts:
                    print(f"WARNING: invalid overlay path at {FILE_ICON_OVERRIDES}:{line}: {overlay_value!r}; using base only.", flush=True)
                else:
                    candidate = artwork_source / relative
                    if not candidate.is_file():
                        if overlay_value not in reported_missing_art:
                            print(f"WARNING: missing file icon overlay {candidate}; using the base icon and continuing.", flush=True)
                            reported_missing_art.add(overlay_value)
                    else:
                        try:
                            overlay_data = candidate.read_bytes()
                            ET.fromstring(overlay_data)
                            overlay_path = candidate
                        except Exception as error:
                            print(f"WARNING: unusable file icon overlay {candidate} ({error}); using the base icon and continuing.", flush=True)
                            overlay_data = None
            overrides.append({
                "match_type": match_type,
                "match_value": value,
                "base_icon": base_name,
                "base_data": base_data,
                "overlay_path": overlay_path,
                "overlay_data": overlay_data,
                "label": (row.get("label") or "").strip() or value.rsplit("/", 1)[-1],
                "description": (row.get("description") or "").strip(),
            })
    return overrides

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assets-dir", type=Path, help="Build asset output directory")
    parser.add_argument("--kotlin-dir", type=Path, help="Build Kotlin source output directory")
    parser.add_argument("--overlays-dir", type=Path, help="Generated overlay SVG output directory")
    parser.add_argument("--theme-source", type=Path, default=SOURCE,
                        help="Theme metadata and SVG source directory")
    parser.add_argument("--base-source", type=Path, default=BASE_SOURCE,
                        help="SVG pictogram base directory")
    parser.add_argument("--artwork-dir", type=Path, default=ICON_SOURCE,
                        help="Unified place/category source directory containing the alias CSV")
    parser.add_argument("--theme-id", default=THEME_ID,
                        help="Freedesktop theme ID for this package")
    parser.add_argument("--theme-name", default="InfiniFolder Default",
                        help="Human-readable theme name")
    parser.add_argument("--appearance", default=DEFAULT_APPEARANCE,
                        help="Registered appearance profile (currently: default)")
    parser.add_argument("--palette", default=DEFAULT_PALETTE,
                        help="Registered label palette (currently: default)")
    parser.add_argument("--compact-aliases", action="store_true",
                        help="Store each SVG once and use relative ZIP symlinks for logical icon names")
    parser.add_argument("--no-layout", action="store_true", help="Package without writing the importable source layout")
    args = parser.parse_args(argv)
    if not re.fullmatch(r"[A-Za-z0-9._-]+", args.theme_id):
        parser.error("--theme-id may contain only letters, digits, dot, underscore and hyphen")
    theme_source = args.theme_source
    base_source = args.base_source
    theme_id = args.theme_id
    theme_name = " ".join(args.theme_name.split())
    if not theme_name:
        parser.error("--theme-name must not be empty")
    style = resolve_icon_style(args.appearance, args.palette)
    asset = (args.assets_dir / "icon-themes" / f"{theme_id}.zip" if args.assets_dir
             else ROOT / "exports" / f"{theme_id}.zip")
    overlay_output_dir = (args.overlays_dir if args.overlays_dir else
                          args.assets_dir.parent / "generated-overlays" if args.assets_dir else
                          ROOT / "exports" / "generated-overlays")
    base_output_dir = overlay_output_dir.parent / "generated-bases"
    category_output_dir = overlay_output_dir.parent / "generated-categories"
    bases = {path.name: artwork_document(path.read_bytes(), path.name, style=style)
             for path in sorted(base_source.glob("*.svg"))}
    overlays = {}

    def write_overlay_source(filename, fragment, include_directory_gradient=False):
        title = html.escape(Path(filename).stem, quote=True)
        definitions = (f'<defs><linearGradient id="directory-light" x1="0%" y1="0%" x2="0%" y2="100%"><stop stop-color="#ffffff" stop-opacity="{style.folder_highlight_start:.4g}"/><stop offset="1" stop-color="#ffffff" stop-opacity="{style.folder_highlight_end:.4g}"/></linearGradient></defs>'
                       if include_directory_gradient else "")
        document = (f'<?xml version="1.0" encoding="UTF-8"?>\n'
                    f'<svg xmlns="{SVG_NS}" width="128" height="128" viewBox="0 0 128 128" '
                    f'role="img" aria-labelledby="title"><title id="title">{title}</title>{definitions}{fragment}</svg>\n')
        overlays[filename] = document.encode("utf-8")
    with (theme_source / "metadata.csv").open(encoding="utf-8-sig", newline="") as source:
        rows = list(csv.DictReader(source))
    extension_mimes = {}
    mime_extensions = {}
    extension_mime_values = {}
    for row in rows:
        if row["category"] != "file_type":
            continue
        raw_extensions = (row.get("extensions") or row["identifier"]).strip().lower()
        type_key = (row["mime_type"] or row["identifier"]).strip().lower()
        for raw_extension in re.split(r"[,;\s]+", raw_extensions):
            extension = raw_extension.lstrip(".")
            if not extension:
                continue
            extension_mimes.setdefault(extension, set()).add(type_key)
            mime = row["mime_type"].strip().lower()
            if mime:
                mime_extensions.setdefault(mime, set()).add(extension)
                extension_mime_values.setdefault(extension, set()).add(mime)
    conflicting_extensions = {
        extension for extension, types in extension_mimes.items() if len(types) > 1
    }
    artwork = {}
    aliases = {}

    def alias(name, filename, replace=False):
        if not re.fullmatch(r"[a-zA-Z0-9+_.-]+", name):
            raise ValueError(f"Invalid logical icon name: {name}")
        if filename not in artwork:
            raise ValueError(f"Missing source icon: {filename}")
        if replace or name not in aliases:
            aliases[name] = filename

    custom_rows = load_artwork_catalog(args.artwork_dir)
    directory_sources = preferred_sources(custom_rows)
    directory_provenance = {}
    for row in rows:
        name = row["filename"]
        if Path(name).name != name or not name.endswith(".svg"):
            raise ValueError(f"Invalid artwork filename: {name}")
        role = row["identifier"].removeprefix("directory:")
        source = directory_sources.get(normalized_alias(role))
        if row["category"] == "directory_type" and (source is not None or role == "directory"):
            # Legacy names such as directory-music are public aliases too.
            # Compose them here so Gradle never depends on a prior manual
            # generate_icons.py run to replace an old outline overlay.
            base_name = Path(row["base_artwork"]).name
            base_data = (base_source / base_name).read_bytes()
            if role == "directory":
                artwork[name] = artwork_document(base_data, base_name, style=style)
            else:
                marker = load_directory_marker(role, directory_sources, style=style)
                artwork[name] = svg_for(row, base_data.decode("utf-8-sig"),
                                        row["display_label"], marker, style=style).encode("utf-8")
                directory_provenance[row["identifier"]] = {
                    "filename": name,
                    "source": source["filename"],
                    "source_sha256": hashlib.sha256(source["place_data"]).hexdigest(),
                    "base": base_name,
                    "base_sha256": hashlib.sha256(base_data).hexdigest(),
                }
        else:
            # Preserve reviewed file/URI artwork and custom directory artwork
            # without an available CSV replacement, including missing-source
            # fallbacks. This does not change type detection or assignments.
            artwork[name] = (theme_source / "svg" / name).read_bytes()
        if not artwork[name]:
            raise ValueError(f"Empty artwork: {name}")

    file_overrides = load_file_icon_overrides(base_source, args.artwork_dir)
    cdrom_base_path = base_source / "cdrom.svg"
    if cdrom_base_path.is_file():
        artwork["base-fallback-cdrom.svg"] = cdrom_base_path.read_bytes()
        ET.fromstring(artwork["base-fallback-cdrom.svg"])
        alias("base-fallback-cdrom", "base-fallback-cdrom.svg")
    custom_directory_icons = {}
    custom_category_icons = {}
    folder_base = (base_source / "folder.svg").read_text(encoding="utf-8")
    overlay_size = 128.0 * style.overlay_scale
    overlay_inset = (128.0 - overlay_size) / 2
    for custom in custom_rows:
        stem = normalized_alias(Path(custom["filename"]).stem) or "icon"
        if custom["place_data"] is not None:
            place_name = f"generated-place-{stem}.svg"
            overlay_name = f"place-{stem}.svg"
            marker = svg_overlay(custom["place_data"], custom["filename"], overlay_inset, overlay_inset, overlay_size, overlay_size, style=style)
            write_overlay_source(overlay_name, marker)
            artwork[place_name] = svg_for({"category": "directory_type", "identifier": f"directory:{stem}"},
                                          folder_base, stem.upper(), marker, style=style).encode("utf-8")
            custom["place_artwork"] = place_name
        else:
            custom["place_artwork"] = None
        if custom["category_data"] is not None:
            category_name = f"generated-category-{stem}.svg"
            artwork[category_name] = artwork_document(custom["category_data"], custom["filename"], category=True, style=style)
            custom["category_artwork"] = category_name
            if custom["category_data"] != custom["place_data"]:
                category_marker = svg_overlay(
                    custom["category_data"], f"category-{custom['filename']}",
                    overlay_inset, overlay_inset, overlay_size, overlay_size, style=style,
                )
                write_overlay_source(f"category-{stem}.svg", category_marker)
        else:
            custom["category_artwork"] = None

    for row in sorted(rows, key=lambda row: row["filename"]):
        filename = row["filename"]
        alias(Path(filename).stem, filename)
        category = row["category"]
        if category == "file_type":
            ext = row["identifier"].lstrip(".")
            for prefix in ("application-x-extension-", "application-x-", "text-x-"):
                alias(prefix + ext, filename)
            mime = row["mime_type"]
            if mime:
                alias(mime.replace("/", "-"), filename)
                if mime.startswith("audio/") or mime in ("application/vnd.smaf", "application/x-smaf", "application/x-guitar-pro", "application/x-gtp"):
                    alias("audio-" + ext, filename)
                    alias("audio-x-" + ext, filename)
        elif category == "directory_type":
            alias("folder-" + row["identifier"].split(":", 1)[1], filename)
        elif category == "uri_type":
            alias("x-scheme-handler-" + row["identifier"].rstrip(":"), filename)

    # Shared MIME records retain distinct extension aliases. Pick familiar art
    # deterministically where a MIME family has multiple source extensions.
    # Prefer the subtype's own extension instead of whichever alias sorts first.
    for row in rows:
        mime = row["mime_type"]
        if row["category"] == "file_type" and mime:
            subtype = mime.split("/", 1)[1].split("+", 1)[0].removeprefix("x-").removesuffix("-compressed")
            filename = "file-" + subtype.rsplit(".", 1)[-1] + ".svg"
            if filename in artwork:
                alias(mime.replace("/", "-"), filename, replace=True)
    preferred = {"audio/mpeg": "file-mp3.svg", "image/jpeg": "file-jpeg.svg",
                 "text/plain": "file-txt.svg", "application/octet-stream": "base-fallback-binary.svg",
                 "application/java-archive": "file-jar.svg", "application/gzip": "file-gz.svg",
                 "application/x-bzip2": "file-bz2.svg", "application/x-compress": "file-z.svg",
                 "application/x-raw-disk-image": "file-img.svg", "application/x-iso9660-image": "file-iso.svg",
                 "application/zstd": "file-zst.svg", "audio/basic": "file-au.svg", "audio/midi": "file-mid.svg",
                 "audio/mp4": "file-m4a.svg", "audio/x-aiff": "file-aiff.svg", "audio/x-mpegurl": "file-m3u.svg",
                 "image/vnd.adobe.photoshop": "file-psd.svg", "image/x-degas": "file-pi1.svg",
                 "image/x-cmu-raster": "file-ras.svg", "image/x-koala": "file-koa.svg",
                 "image/x-macpaint": "file-mac.svg", "text/markdown": "file-md.svg", "text/x-kotlin": "file-kt.svg"}
    for mime, filename in preferred.items():
        if filename in artwork:
            alias(mime.replace("/", "-"), filename, replace=True)

    groups = {
        "base-fallback-folder.svg": ["folder", "inode-directory", "folder-directory"],
        "directory-home.svg": ["user-home", "folder-home"],
        "directory-desktop.svg": ["user-desktop"],
        "directory-downloads.svg": ["folder-download", "folder-downloads"],
        "directory-images.svg": ["folder-images"],
        "directory-pictures.svg": ["folder-pictures"],
        "directory-videos.svg": ["folder-videos"],
        "directory-movies.svg": ["folder-movies"],
        "directory-audio.svg": ["folder-audio"],
        "directory-music.svg": ["folder-music"],
        "directory-public.svg": ["folder-publicshare"],
        "base-fallback-archive.svg": ["folder-archive", "package-x-generic"],
        "directory-apps.svg": ["start-here-android", "view-app-grid", "applications-all", "applications-other"],
        "directory-trash.svg": ["user-trash", "user-trash-full"],
        "base-fallback-document.svg": ["text-x-generic", "x-office-document"],
        "base-fallback-binary.svg": ["unknown", "application-x-generic"],
        "base-fallback-image.svg": ["image-x-generic"],
        "base-fallback-audio.svg": ["audio-x-generic"],
        "base-fallback-video.svg": ["video-x-generic"],
        "directory-internal-storage.svg": ["drive-harddisk", "drive-harddisk-system"],
        "directory-usb-storage.svg": ["drive-removable-media-usb", "drive-removable-media-usb-pendrive"],
        "directory-sd-card.svg": ["media-flash-sd-mmc", "media-flash-sd", "drive-removable-media-sd"],
        "directory-removable-storage.svg": ["drive-removable-media"],
        "directory-network-storage.svg": ["network-server", "drive-network"],
        "directory-cloud.svg": ["folder-cloud", "cloud-storage"],
        "directory-application-public.svg": ["folder-application-public"],
        "base-fallback-cdrom.svg": ["media-optical"],
        "base-fallback-link.svg": ["emblem-symbolic-link"],
        "uri-https.svg": ["web-browser", "applications-internet"],
        "uri-ftp.svg": ["folder-remote"],
        "uri-sftp.svg": ["utilities-terminal"],
        "uri-smb.svg": ["folder-network", "network-workgroup"],
        "uri-mailto.svg": ["internet-mail", "mail-message-new"],
        "uri-tel.svg": ["phone", "call-start"],
        "uri-irc.svg": ["internet-group-chat", "im-message-new"],
        "uri-magnet.svg": ["magnet"],
    }
    for filename, names in groups.items():
        for name in names:
            alias(name, filename, replace=True)

    # All sources share this pass. Missing preferred art falls through to a
    # later available CSV row; ordinary and outline artwork have no special path.
    role_names = {
        normalized_alias(row["identifier"].removeprefix("directory:")):
            row["identifier"].removeprefix("directory:")
        for row in rows if row["category"] == "directory_type"
    }
    for kind, field, prefix, registry in (
        ("place_data", "place_artwork", "folder-", custom_directory_icons),
        ("category_data", "category_artwork", "category-", custom_category_icons),
    ):
        for name, custom in preferred_sources(custom_rows, kind).items():
            logical = prefix + role_names.get(name, name)
            alias(logical, custom[field], replace=True)
            registry[name] = logical
            # Replace freedesktop names such as user-home with the same source.
            if kind == "place_data" and name in role_names:
                for legacy_name in groups.get(f"directory-{role_names[name]}.svg", []):
                    alias(legacy_name, custom[field], replace=True)
            if kind == "category_data" and custom["special"]:
                alias("release-" + name, custom[field], replace=True)
    # Explicit artwork aliases keep every source addressable, including alternates.
    for custom in custom_rows:
        stem = normalized_alias(Path(custom["filename"]).stem)
        for field, prefix, registry in (
            ("place_artwork", "folder-", custom_directory_icons),
            ("category_artwork", "category-", custom_category_icons),
        ):
            if custom[field] is not None:
                logical = prefix + "artwork-" + stem
                alias(logical, custom[field], replace=True)
                registry["artwork" + stem] = logical

    # Explicit CSV overrides compose a base icon with an optional architecture
    # badge. Ambiguous extensions defer to detector-resolved MIME artwork.
    # Keep overlay SVGs in generated Kotlin too, so immediate and fallback icons
    # use the stamped artwork even before theme extraction completes.
    file_override_overlay_sources = {"extension": {}, "mime": {}}
    explicit_mime_overrides = {
        override["match_value"] for override in file_overrides
        if override["match_type"] == "mime"
    }
    for override in file_overrides:
        match_type = override["match_type"]
        match_value = override["match_value"]
        if match_type == "extension" and match_value in conflicting_extensions:
            print(
                f"INFO: extension {match_value} maps to multiple theme MIME records; "
                "deferring its icon to the detector-resolved MIME.",
                flush=True,
            )
            continue
        marker = ""
        if override["overlay_data"] is not None:
            overlay_size = 128.0 * style.file_overlay_scale
            overlay_x = (128.0 - overlay_size) / 2
            overlay_y = (128.0 - overlay_size) / 2
            marker = svg_overlay(
                override["overlay_data"],
                override["overlay_path"].name,
                overlay_x, overlay_y, overlay_size, overlay_size,
                style=style,
            )
            overlay_key = normalized_alias(match_value.replace("/", "-"))
            overlay_filename = f"file-{match_type}-{overlay_key}.svg"
            write_overlay_source(overlay_filename, marker)
            file_override_overlay_sources[match_type][match_value] = overlay_filename
        suffix = normalized_alias(match_value.replace("/", "-")) or "unknown"
        file_name = f"generated-file-override-{match_type}-{suffix}.svg"
        identity = f".{match_value}" if match_type == "extension" else match_value
        artwork[file_name] = svg_for(
            {"category": "file_type", "identifier": identity},
            override["base_data"].decode("utf-8-sig"),
            override["label"],
            marker,
            style=style,
        ).encode("utf-8")
        if match_type == "extension":
            for logical in (
                f"application-x-extension-{match_value}",
                f"application-x-{match_value}",
                f"text-x-{match_value}",
                f"file-{match_value}",
                f"audio-{match_value}",
                f"audio-x-{match_value}",
            ):
                alias(logical, file_name, replace=True)
            if override["overlay_data"] is not None:
                for mime in sorted(extension_mime_values.get(match_value, ())):
                    if mime not in explicit_mime_overrides and mime_extensions.get(mime) == {match_value}:
                        alias(mime.replace("/", "-"), file_name, replace=True)
        else:
            alias(match_value.replace("/", "-"), file_name, replace=True)

    optimize_icons(artwork, bases, overlays)
    categories = {filename: data for filename, data in artwork.items()
                  if filename.startswith(("generated-category-", "generated-folder-category-"))}
    for output, icons in ((base_output_dir, bases), (overlay_output_dir, overlays),
                          (category_output_dir, categories)):
        output.mkdir(parents=True, exist_ok=True)
        for previous in output.glob("*.svg"):
            previous.unlink()
        for filename, data in icons.items():
            (output / filename).write_bytes(data)

    index = f"""[Icon Theme]
Name={theme_name}
Comment=File, directory and URI artwork supplied with InfiniFolder
Inherits=hicolor
Directories=scalable
Example=folder

[scalable]
Size=128
Type=Scalable
MinSize=16
MaxSize=1024
"""
    files = {"index.theme": index.encode(), "metadata.csv": (theme_source / "metadata.csv").read_bytes()}
    # Included in the content revision below: updated builds install into a new
    # bundled-theme directory rather than reusing an earlier extracted package.
    files["directory-artwork.json"] = (json.dumps(
        {"version": 1, "directories": directory_provenance},
        sort_keys=True, indent=2,
    ) + "\n").encode("utf-8")
    symlink_entries = set()
    alias_csv = args.artwork_dir / ICON_ALIAS_CSV.name
    if alias_csv.is_file():
        files["icon/place-category-artwork/icon_directory_aliases_regional.csv"] = alias_csv.read_bytes()
    if FILE_ICON_OVERRIDES.is_file():
        files["icon/file-icon-overrides.csv"] = FILE_ICON_OVERRIDES.read_bytes()
    if args.compact_aliases:
        used_artwork = sorted(set(aliases.values()))
        files.update({f"artwork/{filename}": artwork[filename] for filename in used_artwork})
        for name, filename in aliases.items():
            link_name = f"scalable/{name}.svg"
            files[link_name] = f"../artwork/{filename}".encode("utf-8")
            symlink_entries.add(link_name)
    else:
        files.update({f"scalable/{name}.svg": artwork[filename] for name, filename in aliases.items()})
    revision = hashlib.sha256()
    for name, data in sorted(files.items()):
        revision.update(name.encode() + b"\0" + hashlib.sha256(data).digest())
    version = revision.hexdigest()
    extensions = {row["identifier"].lstrip("."): row["mime_type"] for row in rows
                  if row["category"] == "file_type" and row["mime_type"]}
    extension_source = ",\n".join(f'        "{ext}" to "{mime}"' for ext, mime in sorted(extensions.items()))
    extension_icon_overrides = {
        override["match_value"]: f'application-x-extension-{override["match_value"]}'
        for override in file_overrides if override["match_type"] == "extension"
    }
    extension_icon_source = ",\n".join(
        f'        {json.dumps(ext)} to {json.dumps(icon)}'
        for ext, icon in sorted(extension_icon_overrides.items())
    )
    mime_icon_overrides = {
        override["match_value"]: override["match_value"].replace("/", "-")
        for override in file_overrides if override["match_type"] == "mime"
    }
    mime_icon_source = ",\n".join(
        f'        {json.dumps(mime)} to {json.dumps(icon)}'
        for mime, icon in sorted(mime_icon_overrides.items())
    )
    # Use the canonical directory metadata for runtime name recognition as well
    # as artwork aliases, so new roles cannot be packaged but unreachable.
    directory_icons = {}
    for row in rows:
        if row["category"] != "directory_type":
            continue
        role = row["identifier"].removeprefix("directory:")
        if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", role) or role in directory_icons:
            raise ValueError(f"Invalid or duplicate directory role: {role}")
        directory_icons[role] = "folder-" + role
    directory_icons.update(custom_directory_icons)
    directory_source = ",\n".join(f'        "{role}" to "{icon}"' for role, icon in sorted(directory_icons.items()))
    category_source = ",\n".join(f'        {json.dumps(name)} to {json.dumps(icon)}'
                                     for name, icon in sorted(custom_category_icons.items()))
    custom_place_source = ",\n".join(f'        {json.dumps(name)} to {json.dumps(icon)}'
                                           for name, icon in sorted(custom_directory_icons.items()))
    if not args.no_layout:
        layout_root = asset.parent / theme_id
        if layout_root.is_symlink():
            raise ValueError("Generated theme directory must not be a symlink")
        if layout_root.exists():
            shutil.rmtree(layout_root)
        layout_root.mkdir(parents=True)
        for name, data in sorted(files.items()):
            target = layout_root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            if name in symlink_entries:
                target.symlink_to(data.decode("utf-8"))
            else:
                target.write_bytes(data)
    asset.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(asset, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for name, data in sorted(files.items(), key=lambda item: (item[0] != "index.theme", item[0])):
            entry = zipfile.ZipInfo(f"{theme_id}/{name}", (1980, 1, 1, 0, 0, 0))
            entry.compress_type = zipfile.ZIP_DEFLATED
            entry.create_system = 3
            entry.external_attr = (0o120777 if name in symlink_entries else 0o100644) << 16
            archive.writestr(entry, data)
    if args.kotlin_dir:
        info = args.kotlin_dir / "com/infinifolder/theme/BundledDefaultThemeInfo.kt"
        info.parent.mkdir(parents=True, exist_ok=True)
        kotlin_theme_id = json.dumps(theme_id).replace("$", "\\$")
        kotlin_theme_name = json.dumps(theme_name).replace("$", "\\$")
        info.write_text(f'''package com.infinifolder.theme

// Generated by icon/scripts/build_icon_theme.py from the selected theme source.
internal object BundledDefaultThemeInfo {{
    const val ID = {kotlin_theme_id}
    const val PREFERENCE_ID = "builtin:{theme_id}"
    const val NAME = {kotlin_theme_name}
    // Read through a getter: inlined constants can leave incremental consumers
    // using an old extraction/cache key after only generated artwork changes.
    val CONTENT_REVISION: String get() = "{version}"
    val EXTENSION_MIME_TYPES = mapOf(
{extension_source}
    )
    // Explicit CSV icon assignments are visual overrides. Extension entries
    // intentionally do not depend on MIME detection at runtime.
    val FILE_ICON_EXTENSION_OVERRIDES = mapOf(
{extension_icon_source}
    )
    val FILE_ICON_MIME_OVERRIDES = mapOf(
{mime_icon_source}
    )
    val DIRECTORY_ICONS = mapOf(
{directory_source}
    )
    val CATEGORY_ICONS = mapOf(
{category_source}
    )
    val CUSTOM_PLACE_ICONS = mapOf(
{custom_place_source}
    )
}}
''')
        def kotlin_string(value):
            return json.dumps(value, ensure_ascii=True).replace("$", "\\$")
        def overlay_sources_source(match_type):
            return ",\n".join(
                f'        {kotlin_string(value)} to {kotlin_string((overlay_output_dir / filename).read_text(encoding="utf-8"))}'
                for value, filename in sorted(file_override_overlay_sources[match_type].items())
            )
        extension_overlay_source = overlay_sources_source("extension")
        mime_overlay_source = overlay_sources_source("mime")
        base_names = {Path(row["filename"]).stem.removeprefix("base-fallback-")
                      for row in rows if row["category"] == "base_fallback"}
        base_names.update(override["base_icon"] for override in file_overrides)
        base_content = {}
        for name in sorted(base_names):
            base_path = base_source / f"{name}.svg"
            if not base_path.is_file():
                raise ValueError(f"Missing base artwork for generated fallback: {base_path}")
            base_content[name] = (base_output_dir / f"{name}.svg").read_text(encoding="utf-8-sig")
        base_source = ",\n".join(
            f'        {kotlin_string(name)} to {kotlin_string(source)}'
            for name, source in sorted(base_content.items())
        )
        extension_bases = {row["identifier"].lstrip("."): Path(row["base_artwork"]).stem
                           for row in rows if row["category"] == "file_type"}
        mime_votes = {}
        for row in rows:
            if row["category"] == "file_type" and row["mime_type"]:
                mime_votes.setdefault(row["mime_type"], Counter())[Path(row["base_artwork"]).stem] += 1
        mime_bases = {
            mime: sorted(votes, key=lambda base: (-votes[base], base))[0]
            for mime, votes in mime_votes.items()
        }
        for override in file_overrides:
            if override["match_type"] == "extension":
                extension_bases[override["match_value"]] = override["base_icon"]
            else:
                mime_bases[override["match_value"]] = override["base_icon"]
        unknown_bases = sorted((set(extension_bases.values()) | set(mime_bases.values())) - base_content.keys())
        if unknown_bases:
            raise ValueError(f"Missing base artwork for generated fallbacks: {', '.join(unknown_bases)}")
        extension_base_source = ",\n".join(f'        {kotlin_string(ext)} to {kotlin_string(base)}'
                                           for ext, base in sorted(extension_bases.items()))
        mime_base_source = ",\n".join(f'        {kotlin_string(mime)} to {kotlin_string(base)}'
                                      for mime, base in sorted(mime_bases.items()))
        colors = ", ".join(f'0xff{color[1:]}.toInt()' for color in style.label_colors)
        (info.parent / "BundledIconStyle.kt").write_text(f'''package com.infinifolder.theme

// Generated from the theme base SVGs/metadata and registered style profile.
internal object BundledIconStyle {{
    const val APPEARANCE = "{style.appearance}"
    const val PALETTE = "{style.palette}"
    const val LABEL_LEFT = {LABEL_RECT[0]:g}f
    const val LABEL_TOP = {LABEL_RECT[1]:g}f
    const val LABEL_RIGHT = {LABEL_RECT[0] + LABEL_RECT[2]:g}f
    const val LABEL_BOTTOM = {LABEL_RECT[1] + LABEL_RECT[3]:g}f
    const val LABEL_BASELINE = {LABEL_BASELINE:.1f}f
    const val LABEL_STROKE_ALPHA = {round(style.overlay_outline_opacity * 255)}
    val BASE_SVGS = mapOf(
{base_source}
    )
    val EXTENSION_BASES = mapOf(
{extension_base_source}
    )
    val MIME_BASES = mapOf(
{mime_base_source}
    )
    val FILE_ICON_EXTENSION_OVERLAYS = mapOf(
{extension_overlay_source}
    )
    val FILE_ICON_MIME_OVERLAYS = mapOf(
{mime_overlay_source}
    )
    private val labelColors = intArrayOf({colors})
    fun labelColor(label: String): Int = labelColors[
        (label.uppercase(java.util.Locale.ROOT).hashCode() and Int.MAX_VALUE) % labelColors.size]
}}
''', encoding="utf-8")
    print(f"Packaged {len(artwork)} source SVGs as {len(aliases)} logical icons: {asset}")


if __name__ == "__main__":
    main()
