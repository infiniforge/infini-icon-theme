# Icon composition pipeline

All compositions are vector SVGs on transparent 128 × 128 square surfaces.
File detection and extension/MIME assignments are outside this pipeline; existing
reviewed metadata and CSV artwork overrides select sources.

| Output | Base | Artwork treatment | Label |
| --- | --- | --- | --- |
| File/MIME and existing URI icons | Tight source, aspect-fitted and centered on the square | Optional mark, 75% including white outline; artwork 85% alpha; outline 50% alpha | Bottom plaque |
| Folder/place icons | Front panel centered; transparent space balances the tab | 60% total mark, 85% artwork alpha, 50% white outline alpha | None |
| Category images | None | Source aspect-fitted to full square; artwork 100% alpha; white outline 50% alpha included inside canvas | None |
| Generic base fallback | Tight base, centered with aspect ratio preserved | No extra frame, stroke or padding | None |

Bases normally have only the letterboxing necessary to preserve their aspect
ratio. Folder and binary bases explicitly balance their tab/stand so the face
holding the overlay is centered on the square. Intrinsic strokes belonging to the source drawing remain part
of that drawing; no border is added to bases.

Folder sources declare `data-composition-center="64 75"`: the fitter adds 12
source units below the tight viewBox, balancing the tab above the front panel.
The binary monitor declares `data-composition-center="64 51.5"`: 8.25 source
units above its bezel balance the stand below. Neither adjustment reduces the
base width. Sources stay tightly cropped; crop maintenance preserves these
center attributes and the compositor supplies the intentional transparent space.
Folder overlays occupy 76.8 units including the white outline, leaving about
2.9 units above and below within the panel interior. File overlays remain at
96 units. Both remain centered at `(64, 64)` on the final canvas.

## Source layout and shared code

- `bases/`: tightly cropped common shapes. `disk.svg` depicts a 3½-inch floppy,
  with a metal shutter and a miniature infinity mark on the paper label.
- `place-category-artwork/`: CSV-indexed marks and architecture artwork.
- Former folder-overlay marks live directly in `place-category-artwork/`;
  filenames with collisions use `-outline.svg` and explicit CSV aliases.
- `place-category-artwork/corporate/` and `corporate alternates/`: the declared
  place versus category/release variants. These source variants are preserved.
- `place-category-artwork/drafts/`: review batches, excluded from production generation.
- `scripts/icon_style.py`: appearance/palette hooks and composition settings.
- `scripts/artwork_catalog.py`: shared CSV reader and first-available alias priority.
- `scripts/svg_artwork.py`: the single fitter, square compositor and vector
  white-outline implementation used by all generators.
- `../default theme/metadata.csv`, `base-assignments.csv`, and
  `file-icon-overrides.csv`: reviewed names, associations, and overrides.

Every ordinary source follows the same generation pass for `folder-<alias>` and
`category-<alias>`. The first available CSV source for an alias wins. Later outline
rows can supply existing art while a preferred proposal is missing. Every source
also gets an explicit `artwork-<normalized-stem>` alias in each presentation.
Only corporate place versus alternate category/release variants remain special.
Draft SVGs are ignored even when their filename matches a missing CSV source.
New artwork is reviewed in batches of twelve under `place-category-artwork/drafts/`.

## Source normalization

Source SVG viewBoxes bound the visible artwork, including intrinsic strokes.
They contain no authoring margins. This also removes the old folder marks'
large empty source canvases, giving old and new marks comparable visible extents.

To normalize edited sources (maintenance command only):

```sh
python3 scripts/normalize_artwork.py
python3 scripts/normalize_artwork.py --check bases
```

This requires `rsvg-convert` and ImageMagick's `magick`. It measures rendered
alpha bounds and updates only SVG viewBoxes; SVG paths remain vector artwork.
Drafts are excluded by default. Use `--include-drafts` with the selected draft
paths when preparing a review batch. Commit the resulting source SVGs. Ordinary theme/Android
packaging uses those checked-in sources and requires Python 3.

## Compose and package

```sh
# Recompose existing reviewed assignments without changing metadata.
python3 scripts/generate_icons.py --from-metadata
# Or recompose only the existing directory metadata rows from the same catalog.
python3 scripts/generate_icons.py --directories-only
# Package current sources; Android uses --no-layout --compact-aliases.
python3 scripts/build_icon_theme.py
```

Plain `generate_icons.py` also uses reviewed metadata. Legacy inventory-driven
regeneration is available explicitly with `--from-inventory` and requires its
reviewed inventory schema; runtime capability lists are not theme assignments.

When `svgo` is on PATH, regeneration and packaging run it with `--multipass`
for every distinct output SVG. The shared configuration preserves viewBoxes,
titles, and paint references. Both commands also run without SVGO. The Android
build tracks the available SVGO version as a packaging input.

Build outputs are grouped beside one another under the selected build root:
`generated-bases/`, `generated-overlays/`, `generated-categories/`, `assets/`,
and `kotlin/`. The portable ZIP and importable directory share the same payload
under `exports/`; packaging does not rewrite canonical source aliases.
The packager recomposes original `directory-*` metadata icons in memory using
current CSV artwork and bases, rather than reading cached illustrated/outline
directory files. This applies to both ordinary exports and compact Android
assets; missing cached directory SVGs do not require manual regeneration when a
CSV source is available. A missing CSV replacement keeps existing fallbacks.
`directory-artwork.json` records the selected source/base hashes and participates
in the content revision used for bundled extraction. It is diagnostic metadata,
not a new source catalog or runtime type-detection rule.
 Android places these under
`ui-android/build/generated/default-icon-theme/`. SVG fallback bases and file
marks embedded in Kotlin use the same generated artwork as the ZIP.

White outlines are widened vector strokes with no solid white fill or backing.
The compositor reserves their 2-unit extent before fitting artwork: on a
128-unit canvas the complete folder overlay occupies at most 76.8 units and
a file overlay at most 96 units, including the outline. Artwork and outline alpha are separate groups, so 85% artwork alpha
does not reduce the specified 50% outline alpha. The label is drawn last.

## Checks

```sh
python3 -m unittest discover -s scripts -p "test_*.py"
```

Checks cover ordinary aspect-ratio fitting, face-centered folder/binary bases,
folder margins, separate folder/file sizes, the total overlay size, independent
alpha values, category output without a backing/label, and legacy outline art. Packaging regressions inject stale outline SVGs and
missing cached files, check original and standard aliases in both ZIP formats,
and verify that source-only edits refresh those aliases and the bundled revision.
Visual samples should include a plain file, a stamped ROM, the floppy, a place,
and the matching category. Build success does not establish device appearance.

## Review sheets

Use `scripts/preview_artwork.py --output sheet.png source1.svg source2.svg ...`
with sources in CSV order. The renderer preserves each SVG's aspect ratio and
centers it above a separate caption strip. Passing width and height to
`rsvg-convert` without `--keep-aspect-ratio` stretches its output; the preview
helper always enables that flag. This maintenance command requires rsvg-convert
and ImageMagick, and never changes source artwork or the production catalog.

Source art has no decorative outer frame, canvas stroke or background tile.
Intrinsic object outlines and physical borders remain part of the drawing.
Source viewBoxes enclose the visible strokes tightly; aspect-ratio centering and
explicit face-centering anchors supply the only final-canvas spacing. The existing
shared white overlay outline is applied during composition, never as source padding.

## Runtime content revision

The generated `BundledDefaultThemeInfo.CONTENT_REVISION` is a runtime getter, never a
Kotlin `const val`. Artwork-only incremental builds previously updated the
registry and ZIP while leaving an older revision inlined inside
`IconThemeManager`; the app then reused its old extracted icons. Every extraction
path, ready marker and render-cache revision must read the current getter.
The loader uses the new `CONTENT_REVISION` symbol so existing incremental build
outputs must also recompile its three call sites during this migration.
When verifying APKs, checking that the new hash exists somewhere in DEX is
insufficient: verify that the compiled theme loader calls `getCONTENT_REVISION()` and
contains no previous inlined content hash.
