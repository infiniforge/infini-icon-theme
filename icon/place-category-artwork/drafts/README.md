# Draft artwork

New icons are reviewed twelve at a time, in CSV proposal order. The production
packager never searches this directory. Sources remain drafts until explicitly
approved and promoted to the main artwork directory. For replacements of an
existing directory source, approval replaces the production file of the same
name and preserves its CSV aliases. The [completed directory reuse table](../DIRECTORY-REUSE.md) records the
37 old monochrome SVGs removed after replacement approval.

Use the established illustrated style: muted color fills, gradients and black
object outlines. Avoid a surrounding canvas border. The full CSV artwork queue
is completed and promoted, including the seven 3D/fabrication images in
[set 13](SET-13.md). There is no active draft batch or remaining proposal row.
New additions start a new review batch. No draft is promoted implicitly.

Keep each SVG tightly cropped to its visible artwork, including its intrinsic
outline. Do not add an outer frame, backing rectangle or decorative canvas border.
Object edges (such as a card, wheel rim or helmet outline) are part of the drawing.
Transparent space on the final square is only for aspect-ratio centering or the
explicit folder/binary face-centering anchors. Shared overlay outlines are applied
by the compositor, rather than baked into these source images.

Before rendering a new batch, run from the theme's `icon/` directory:

```sh
python3 scripts/normalize_artwork.py --include-drafts place-category-artwork/drafts/*.svg
python3 scripts/normalize_artwork.py --check --include-drafts place-category-artwork/drafts/*.svg
```

Use `scripts/preview_artwork.py` for aspect-correct review sheets. Captions and
review-sheet spacing stay outside the source SVGs. Photographic reference links
belong in the batch notes; reference photographs are not embedded in the artwork.

PNG previews are disposable review artifacts. Keep the current review images
while needed, remove superseded or approved previews, and update documentation
links when removing them. SVG sources and attribution notes remain authoritative.

Design for the folder overlay as well as the standalone category: use broad,
clear shapes and substantial arrows or symbols. Fine detail is optional and
should not be needed to recognize the image at overlay size. Keep black object
outlines, color gradients and tight visible bounds.

The approved Calendar uses a seven-column by four-row grid. Fonts uses only
large shaded Tt letterforms. The next set keeps broad features and omits
decorative drive grain, fine minute marks and tiny control labels.

The approved drive family uses exposed hard disks and centered descriptors.
The final USB variant follows the same thick outline and connector treatment.
See [set 08 construction and references](SET-08.md).
