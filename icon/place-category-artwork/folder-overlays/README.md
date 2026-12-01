# Folder overlay source artwork

Each SVG in this directory is the standalone source for one built-in directory
badge, such as Home, Desktop, Downloads, storage locations, and media folders.
The matching role and display label are registered in
`icon/scripts/generate_icons.py`; the pictogram itself stays in its own SVG file.

Keep each file at `viewBox="0 0 128 128"`. During theme packaging,
`icon/scripts/build_icon_theme.py` composes each badge over the shared folder
base and emits both `folder-<role>` and `category-<role>` icons. Scaled,
50%-opacity intermediate SVGs are saved in the build output directory
`generated-overlays/`; Gradle places it at
`ui-android/build/generated/default-icon-theme/generated-overlays/`.
