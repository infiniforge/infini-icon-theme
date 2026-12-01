# Supported type icon set

This directory contains editable SVG bases, reviewed assignments and theme tools.
The canonical generated artwork lives in `../default theme/`, which the app build
reads directly. Python 3.9+ and its standard library are required.

## Bundled icon storage

The Android bundle uses build_icon_theme.py --compact-aliases: each distinct
SVG is stored once under artwork/, while scalable logical names are relative
ZIP symlinks. libinfiniui resolves those links during extraction and copies the
target if the app filesystem cannot create a symlink. Ordinary exported theme
archives keep materialized scalable icon files for broad archive compatibility.
This avoids expanding duplicate SVG payloads for every alias in the APK.

## Theme and style extension hooks

The generators accept theme source/output and base directories, a freedesktop
theme ID/name, an appearance profile, and a label palette. The current build
registers only the existing default appearance and palette, so this keeps
current artwork unchanged and does not add light/dark variants. Future profiles
can be registered in scripts/icon_style.py; both icon generators consume the
same resolved style values for SVG output and Kotlin fallback metadata.

## Regenerate icons

Edit a base SVG in `bases/`, then run:

```sh
python3 scripts/generate_icons.py
```

The generator reads `../supported-types.csv` and creates SVGs for every `file_type`
and `uri_type` row under `../default theme/svg/`, plus a generic folder and common directory
icons for Home, Desktop, Documents, Images/Pictures, Videos/Movies, Audio/Music,
eBooks, Downloads, Archives, Apps, Camera/DCIM, Screenshots, Podcasts, Recordings,
Ringtones, Notifications, Alarms, Wallpapers, Fonts, Themes, Templates, Shared,
Public, Cloud, Offline, Recent, Temporary, Contacts, Calendar, Favorites, Projects,
Backups, Trash, and the generic folder.
The Android directory has its own robot silhouette stamp at 50% opacity.
The folder base stays fully opaque.
Media and Multimedia share a video/music stamp. Books shares the eBooks stamp;
Audiobooks uses a book with headphones. These folder names match regardless of case.
File extensions and URI schemes appear in uppercase on the bottom colored label.
`icon_style.py` supplies the shared readable palette, selected deterministically
from each label; the app uses the same palette for unlisted MIME fallbacks. Folder variants
show only their pictogram stamp, without a description plaque. Directory names,
MIME types and inventory details remain in `../default theme/metadata.csv`.
The theme packager generates folder-name recognition from every `directory_type`
row, so Ringtones, Notifications and the other declared roles reach their artwork
in listings. Logical names are `folder-<role>` (for example `folder-ringtones`).
Music/Audio and Movies/Videos keep their individual artwork instead of sharing
an alias that hides one of the supplied stamps. Existing standard theme aliases
and plain-folder fallbacks remain available.
The generic folder uses the plain folder base. The artwork is built from original,
hand-authored SVG paths and shapes. Regeneration replaces source art and refreshes
the importable theme layout/ZIP; ordinary app builds only package current sources.
The build also compiles the canonical base SVGs and artwork associations into the
app, so runtime fallback icons use these bases without file or network reads.
After editing the palette or generator bases, regenerate the source icons.

The pictogram bases in `bases/` are checked-in source artwork. The standalone
folder badge SVGs in `place-category-artwork/folder-overlays/` are read directly
by `scripts/build_icon_theme.py` when the app theme is packaged. The build emits
scaled, 50%-opacity intermediates under
`ui-android/build/generated/default-icon-theme/generated-overlays/` and creates
both folder and category icons from each badge. Edits to those files do not
require regenerating the default theme source files.

`base-assignments.csv` stores a reviewed base-icon assignment for every file type,
including its MIME type, inventory notes, source paths, and assignment rationale.
The generator checks this cache against the inventory and stops if file types or
their supporting details changed, so new associations cannot silently use the
generic binary base. Review and add a cache row when the inventory changes.
The assignments use the project's registered MIME and extension associations,
cross-checked against the [freedesktop shared MIME database](https://cgit.freedesktop.org/xdg/shared-mime-info/tree/data/freedesktop.org.xml.in).
They select a display icon; they do not prove a file's actual content. Content
detection can override an ambiguous or misleading filename extension.

## Regenerate only directory and storage roles

```sh
python3 scripts/generate_icons.py --directories-only
```

This preserves existing file/URI/base artwork and custom directory rows while
updating the generator's directory roles. It is useful when changing stamps
without changing reviewed file assignments. The import layout and ZIP are rebuilt.
The new storage roles and theme override keys are documented in the
[default theme](../default%20theme/README.md#storage-and-application-locations).

## File icon overrides

The file-icon-overrides.csv table maps either an extension or MIME type to a
base SVG, optional overlay artwork, and display label. The builder composes the
overlay onto the selected base and writes the scaled overlay intermediate under
the same generated-overlays build directory. An empty overlay image produces a
labeled base icon; a missing overlay is logged and falls back to that base.
This table supplies the generic cdrom base for .bin, .cue, ISO and other disc
images, plus architecture marks for registered ROM and system-specific disc
MIME types. Unambiguous extensions with overlays replace their plain theme aliases
with the stamped artwork. An extension mapped to multiple registered MIME records
keeps its original alias and omits its extension stamp, so a detector-resolved MIME
stamp can take priority. A specific MIME stamp wins when the extension supplies
only a generic base, so detected system-specific disc formats can replace the
generic ISO artwork. The generated Kotlin fallback also uses available overlay
SVGs. These associations affect artwork only and do not perform format detection.

The bases/cdrom.svg file supplies generic optical-disc imagery and is also
available as the media-optical theme icon. Gradle tracks the bases directory and
override CSV, so edits rebuild the packaged theme and its generated Kotlin
fallback metadata.

## Place, category, and emulator artwork

`place-category-artwork/` contains CSV-indexed source SVGs used by
`scripts/build_icon_theme.py`. It creates raw `category-<alias>` icons and
50%-opacity `folder-<alias>` overlays. Matching registered binary or disk ROM
formats receive a reduced architecture stamp. Company variants in `corporate/`
serve place overlays; `corporate alternates/` supplies category and release art.
When CSV artwork is absent, a matching `folder-overlays/` SVG supplies its folder
and category aliases. Aliases matching a registered folder role always retain that
role's full-size folder badge; extra CSV place aliases use the smaller 50%-opacity
place artwork. If neither source exists, packaging logs the missing file and keeps
the normal fallback. Draft files remain in
`place-category-artwork/drafts/` and are ignored by the packager.

## Prepare the Freeicon submission bundle

```sh
python3 scripts/build_freeicon_pack.py
```

This reads the current canonical theme and refreshes `freeicon-pack/` with its SVG
source files, metadata CSV, and submission notes. It never copies that export back
over the canonical source. It also refreshes the importable theme package. Freeicon currently requests original SVG source files and says
CSV metadata is optional; the bundle is arranged for its contributor review and
handoff process. Upload is a manual contributor workflow.

## Contents

- `bases/`: common pictograms, including the shared folder shape. Keep their SVG `viewBox` at `0 0 128 128`.
- `place-category-artwork/folder-overlays/`: standalone SVG source for the built-in Home, Desktop, media, storage, and other folder badges. The packager layers these over `bases/folder.svg`.
- `base-assignments.csv`: one explicit, traceable pictogram choice per supported file extension.
- `scripts/`: deterministic generators and shared label palette; Python standard library only.
- `../default theme/svg/`: source icons used directly by the app.
- `scripts/build_icon_theme.py`: generate freedesktop aliases and `../exports/infinifolder-default.zip` for import.
- `../default theme/scalable/`: disposable logical filename aliases; ZIP exports dereference them.
- `freeicon-pack/`: submission-ready copy of the generated SVG set.
