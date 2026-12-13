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

This writes `exports/infinifolder-default.zip` and the matching importable
directory `exports/infinifolder-default/`. The export contains the same payload
as the ZIP; generated links never point into missing source files. To prepare the bundled Android
assets and generated Kotlin sources, pass `--assets-dir` and `--kotlin-dir`;
libinfiniui consumers prepare these outputs automatically during their Android build.

To regenerate the artwork from the checked-in bases and reviewed inventory:

```sh
python3 icon/scripts/generate_icons.py --from-metadata
```

Python 3.9 or newer is required.

## File type icon overrides

The icon/file-icon-overrides.csv table explicitly maps extensions and MIME
types to a base icon, optional source overlay, and label. The packager composes
these rows into file icons and emits scaled overlay SVGs under
ui-android/build/generated/default-icon-theme/generated-overlays/. The
icon/bases/cdrom.svg base is used for generic .bin, .cue, ISO and other
optical-disc images; rows with a recognized system MIME add that system's
artwork. File overlays occupy 75% of the icon canvas, folder/place overlays 60%,
including the white outline. Artwork uses 85% alpha;
white outlines independently use 50% alpha. File label plaques are drawn in front of the overlay. Empty or missing overlay images keep the selected base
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
column supplies a directory/category alias. All ordinary source images, including
the former folder-overlay SVGs, now use one CSV-driven generation path. The first
available CSV row wins each alias. Missing source files are logged and can fall
through to later available sources; draft images are never searched.
Folder marks use 60% total size and file marks 75%, with 85% artwork alpha and a
50%-alpha white outline. Each source produces both folder and category artwork;
only the existing corporate/alternate rule uses separate source variants.

During the Gradle build, scaled, 85%-opacity SVG intermediates with white outlines are written under
`ui-android/build/generated/default-icon-theme/generated-overlays/`. Available
CSV artwork is packaged as full-size `category-<alias>` images with a 50%-alpha
white outline and no backing or label. Folder/place marks are layered at 60%
total size and 85% artwork alpha, with the same 50%-alpha white outline over
the shared folder base as `folder-<alias>`. Matching registered binary or disk
ROM associations receive the same 75% architecture stamp. Corporate variants in
`corporate/` supply folder/place art; `corporate alternates/` supplies raw
category and release art. `drafts/` remains in the source tree and is ignored by
the packager.

## Replacing legacy directory artwork

Both portable and Android packages compose the original `directory-*` metadata
icons directly from the current CSV-selected source SVG and base. They do not
trust previously generated directory SVGs in `default theme/svg/`. New
`folder-*` aliases, freedesktop names such as `user-home`, and legacy
`directory-*` names therefore use the illustrated replacements without a prior
manual regeneration step. Packaging does not modify the source layout.

Each package includes `directory-artwork.json` with the selected source and
base hashes for these compositions. The manifest participates in the bundled
theme revision, so the app extracts an updated package into a new cache directory.
Unavailable sources retain existing fallback behavior; file/URI assignments
and type detection are unchanged.

## Consistent composition

See [the pipeline guide](icon/PIPELINE.md) for tight source crops, square fitting,
category/folder correspondence, label placement, independent alpha values, and
source versus generated directory layout. Base images have no added border or
padding beyond aspect-ratio letterboxing, except deliberate balancing space
below the folder tab and above the binary monitor stand. Their front/body centers
align with the overlay center. The shared floppy base depicts a
3½-inch disk with an infinity mark on its label.

The generated bundle content revision is a runtime Kotlin getter. Do not make it
`const`: incremental compilation can retain an old inlined hash in the theme
loader and silently reuse extracted artwork from an earlier build. See the
runtime revision verification notes in [the pipeline guide](icon/PIPELINE.md).

[Documentation index](docs/README.md) · [Development guidance](AGENTS.md).
