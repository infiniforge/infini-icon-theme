# Infini Icon Theme

Canonical SVG artwork and deterministic tools for the InfiniFolder default icon
theme. The Gradle viewer modules consume `default theme/` directly and package
it into the application at build time.

## Theme build extension hooks

The Android build passes --compact-aliases so the bundle stores each distinct
SVG once and uses relative ZIP symlinks for scalable icon names. libinfiniui
resolves those links during extraction and copies targets on filesystems without
symlink support. The ordinary exported theme ZIP keeps standalone icon files.

The icon scripts accept a theme source directory, base artwork directory,
freedesktop theme ID/name, appearance profile, and label palette. These are
build-time extension points; only the existing default appearance and palette
are registered today. No light/dark variants or alternate palettes are
generated yet. Register a style in icon/scripts/icon_style.py and both
generators will use it for SVG labels, overlay opacity and generated Kotlin
fallback metadata.

## Build the importable theme

```sh
python3 icon/scripts/build_icon_theme.py
```

This writes `exports/infinifolder-default.zip`. To prepare the bundled Android
assets and generated Kotlin sources, pass `--assets-dir` and `--kotlin-dir`;
the InfiniScribe and InfiniFolder viewer builds do this automatically.

To regenerate the artwork from the checked-in bases and reviewed inventory:

```sh
python3 icon/scripts/generate_icons.py
```

Python 3.9 or newer is required.

## File type icon overrides

The icon/file-icon-overrides.csv table explicitly maps extensions and MIME
types to a base icon, optional source overlay, and label. The packager composes
these rows into file icons and emits scaled overlay SVGs under
ui-android/build/generated/default-icon-theme/generated-overlays/. The
icon/bases/cdrom.svg base is used for generic .bin, .cue, ISO and other
optical-disc images; rows with a recognized system MIME add that system's
artwork. Non-folder architecture overlays occupy 75% of the icon canvas,
above the label plaque. Empty or missing overlay images keep the selected base
icon, with missing sources reported in the build output. Unambiguous extension
aliases with an overlay point to the stamped artwork, removing the plain alias from
the packaged theme. If an extension maps to multiple registered MIME records, its
original alias remains as a fallback and the extension stamp is omitted, allowing
a detector-resolved MIME stamp to take priority. Generic ISO artwork remains a disc
base; a detected system-specific disc MIME selects its stamped artwork. These
mappings affect the icon theme only and do not change type detection. The builder
also embeds available overlay SVGs in the generated Kotlin fallback metadata.

## Place, category, and emulator artwork

The `icon/place-category-artwork/` directory contains the CSV and source SVGs.
CSV column 1 names the SVG, column 2 records its description, and every later
column supplies a directory or category alias. When a CSV artwork file is absent,
a matching `folder-overlays/` SVG supplies both its directory overlay and category
art; otherwise the missing file is logged and that alias keeps its normal fallback.
Aliases for registered folder roles retain their full-size folder badge even when
CSV place artwork uses the same alias; additional place aliases use the smaller
50%-opacity artwork. Built-in Home, Desktop, storage, and media badges have separate SVG sources in
`icon/place-category-artwork/folder-overlays/`; the packager creates both folder
and category icons for every source image.

During the Gradle build, scaled 50%-opacity SVG intermediates are written under
`ui-android/build/generated/default-icon-theme/generated-overlays/`. Available
CSV artwork is packaged raw as `category-<alias>` and layered at 50% opacity over
the shared folder base as `folder-<alias>`. Matching registered binary or disk
ROM associations receive a smaller architecture stamp. Corporate variants in
`corporate/` supply folder/place art; `corporate alternates/` supplies raw
category and release art. `drafts/` remains in the source tree and is ignored by
the packager.
