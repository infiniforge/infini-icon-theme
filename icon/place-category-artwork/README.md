# Place and category SVG source

This directory is the canonical source for the additional Infinifolder place,
category, and emulator architecture artwork. `icon_directory_aliases_regional.csv`
uses the first column for the source SVG filename, the second for its description,
and all remaining columns for directory/category aliases.

The theme packager consumes the CSV artwork in this directory directly. The
`folder-overlays/` child holds standalone source SVGs for built-in directory badges;
`icon/scripts/generate_icons.py` uses those files to regenerate the standard
`directory-*.svg` artwork. It does not read from an application
checkout. Keep `drafts/` for unfinished work; draft assets do not enter the theme.

For company artwork, `corporate/` supplies folder/place marks and `corporate
alternates/` supplies release/category marks. Missing files are reported during
packaging and their aliases fall back to the regular theme.
