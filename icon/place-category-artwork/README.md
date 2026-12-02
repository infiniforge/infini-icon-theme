# Place and category artwork

This directory is the single source catalog for place/folder overlays, standalone
category images and architecture artwork. `icon_directory_aliases_regional.csv`
uses column 1 for the SVG filename, column 2 for its description, and all later
columns for directory/category aliases. Every active SVG has a CSV entry.

Both generators use `scripts/artwork_catalog.py`. For an alias, the first CSV
row with available artwork wins. A missing preferred source can fall through to
a later existing source. Missing files are logged and do not stop the build.
The ordinary folder and category use the same source; there is no separate
built-in folder-overlay workflow. Each source also has explicit
`folder-artwork-<normalized-stem>` and `category-artwork-<normalized-stem>` names.

The former folder-overlay sources now live here. Where a filename was already
used by another source or a proposed image, the outline version has an
`-outline.svg` suffix. The CSV retains explicit outline aliases and appropriate
fallback aliases. Existing SVG contents were preserved during the move.

The remaining legacy outline artwork is being replaced with the current
illustrated style: colored fills, gradients and black outlines around the
objects, with tight source bounds. Already approved matching artwork replaces
compatibility copies immediately; twelve compatibility copies and six more
direct semantic matches have been updated this way. See the
[directory reuse plan](DIRECTORY-REUSE.md) for all remaining sources and reusable
components.
A historical `-outline.svg` filename is retained for alias compatibility and
does not require outline-only artwork. All 37 staged monochrome originals and their staging archive have been
removed after replacement approval. The directory reuse table records the
completed replacements. New
replacements are reviewed in `drafts/`; the audiobook composition is approved
and directory sets 06 and 07 are approved. SD Card, Templates, Temporary, Trash and USB Storage are also approved;
Shared is also approved. All simplified directory replacements are now active.
Approval promotes each replacement using the existing filename and CSV aliases.
Both folder and category output use that same source.

Company variants remain the explicit exception: `corporate/` supplies folder/place
marks; `corporate alternates/` supplies category/release marks. Status badges such
as connected/read-only remain in their own badge source directory.

The [pipeline](../PIPELINE.md) tightly fits square surfaces. Folder marks use 60%
total size, file marks 75%, including the 50%-alpha white outline. Mark artwork
uses 85% alpha. Categories use full-size artwork with the same outline and no
backing or label.

## Draft review

New artwork is developed twelve icons at a time in `drafts/`, following proposal
order in the CSV and its descriptions. Reference and attribution details stay in the SVG source descriptions. Drafts do not satisfy missing
production sources and are never implicitly packaged. Promote a reviewed source
to this directory explicitly before updating its proposal status.

## Android category coverage

The CSV includes aliases for all nine concrete Android application categories:
game, audio, video, image, social, news, maps, productivity and accessibility.
See the [Android ApplicationInfo reference](https://developer.android.com/reference/android/content/pm/ApplicationInfo).
Accessibility was added as a described proposal. System and Other proposals cover
the additional fallback categories used by the suite's existing app catalog.
Existing Music/Audio and Photography aliases are reused rather than duplicated.

Design for the folder overlay as well as the standalone category: use broad,
clear shapes and substantial arrows or symbols. Fine detail is optional and
should not be needed to recognize the image at overlay size. Keep black object
outlines, color gradients and tight visible bounds.

[Hardware set 09](drafts/SET-09.md) is approved and active: Channel F, Vectrex,
OpenPandora, Evercade, Ouya, Amiga CD32/CDTV, Amstrad PCW and four MSX generations.

[Hardware set 10](drafts/SET-10.md) is approved and active: Sharp X68000 through
Color Computer 2.

[Set 11](drafts/SET-11.md) is approved and active: six computers from BBC Micro
through SAM Coupe and six arcade subjects from MAME through Naomi. Arcade-board
artwork uses shared ARCADE lettering and no decorative canvas frame.

[Set 12](drafts/SET-12.md) is approved and active: nine arcade motifs and
Accessibility, System and Other. The 3D/fabrication additions are completed in set 13.

[Set 13](drafts/SET-13.md) completes the 284-entry CSV artwork queue. All seven
3D/fabrication sources are promoted. Eight existing corporate folder/place logos
remain absent while their category alternates exist; the generator logs and
skips those missing variants, preserving ordinary fallbacks.
