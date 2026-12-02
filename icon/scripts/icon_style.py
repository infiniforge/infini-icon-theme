"""Extensible style profiles shared by icon SVG generation and Android runtime metadata."""

from dataclasses import dataclass


DEFAULT_PALETTE = "default"
DEFAULT_APPEARANCE = "default"
# Label stroke ends at the square canvas boundary; no extra bottom margin.
LABEL_RECT = (0.75, 100.75, 126.5, 26.5)
LABEL_BASELINE = 120.0

# New palettes can be registered here without changing icon composition.
PALETTES = {
    DEFAULT_PALETTE: (
        "#a63a3a", "#a65e3a", "#8c6d25", "#497c30", "#2f8066", "#2f7487",
        "#405fa0", "#62509b", "#8a4690", "#99476b", "#6f6860", "#3d7373",
    ),
}

# Appearance profiles are the hook for future light/dark surface and contrast
# variants. Only the existing neutral appearance is defined today.
APPEARANCE_STYLES = {
    DEFAULT_APPEARANCE: {
        "label_foreground": "#ffffff",
        "label_outline": "#ffffff",
        "place_overlay_opacity": 0.85,
        "category_overlay_opacity": 0.85,
        "folder_overlay_opacity": 0.85,
        "file_overlay_opacity": 0.85,
        "file_overlay_scale": 0.75,
        "overlay_scale": 0.60,
        "overlay_opacity": 0.85,
        "overlay_outline": "#ffffff",
        "overlay_outline_width": 2.0,
        "overlay_outline_opacity": 0.5,
        "folder_highlight_start": 0.42,
        "folder_highlight_end": 0.08,
    },
}


@dataclass(frozen=True)
class IconStyle:
    appearance: str
    palette: str
    label_colors: tuple[str, ...]
    label_foreground: str
    label_outline: str
    place_overlay_opacity: float
    category_overlay_opacity: float
    folder_overlay_opacity: float
    file_overlay_opacity: float
    file_overlay_scale: float
    overlay_scale: float
    overlay_opacity: float
    overlay_outline: str
    overlay_outline_width: float
    overlay_outline_opacity: float
    folder_highlight_start: float
    folder_highlight_end: float

    def label_color(self, label: str) -> str:
        return _label_color(label, self.label_colors)


def resolve_icon_style(
    appearance: str = DEFAULT_APPEARANCE,
    palette: str = DEFAULT_PALETTE,
) -> IconStyle:
    """Resolve registered appearance and palette IDs into a build-time style."""
    appearance = appearance.strip().lower()
    palette = palette.strip().lower()
    if appearance not in APPEARANCE_STYLES:
        raise ValueError(
            f"Unknown appearance profile {appearance!r}; registered: "
            f"{', '.join(sorted(APPEARANCE_STYLES))}"
        )
    if palette not in PALETTES:
        raise ValueError(
            f"Unknown icon palette {palette!r}; registered: {', '.join(sorted(PALETTES))}"
        )
    values = APPEARANCE_STYLES[appearance]
    return IconStyle(
        appearance=appearance,
        palette=palette,
        label_colors=PALETTES[palette],
        label_foreground=values["label_foreground"],
        label_outline=values["label_outline"],
        place_overlay_opacity=values["place_overlay_opacity"],
        category_overlay_opacity=values["category_overlay_opacity"],
        folder_overlay_opacity=values["folder_overlay_opacity"],
        file_overlay_opacity=values["file_overlay_opacity"],
        file_overlay_scale=values["file_overlay_scale"],
        overlay_scale=values["overlay_scale"],
        overlay_opacity=values["overlay_opacity"],
        overlay_outline=values["overlay_outline"],
        overlay_outline_width=values["overlay_outline_width"],
        overlay_outline_opacity=values["overlay_outline_opacity"],
        folder_highlight_start=values["folder_highlight_start"],
        folder_highlight_end=values["folder_highlight_end"],
    )


def display_label(label: str) -> str:
    return label.strip().lstrip(".").rstrip(":").upper()[:8] or "FILE"


def _label_color(label: str, colors: tuple[str, ...]) -> str:
    # Java String.hashCode, including UTF-16 code units, so the runtime's
    # label colors agree exactly with static theme artwork.
    value = 0
    encoded = label.upper().encode("utf-16-be")
    for offset in range(0, len(encoded), 2):
        value = (31 * value + int.from_bytes(encoded[offset:offset + 2], "big")) & 0xffffffff
    return colors[(value & 0x7fffffff) % len(colors)]


def label_color(label: str, palette: str = DEFAULT_PALETTE) -> str:
    """Compatibility helper; callers may select a registered palette."""
    try:
        colors = PALETTES[palette.strip().lower()]
    except KeyError as error:
        raise ValueError(f"Unknown icon palette {palette!r}") from error
    return _label_color(label, colors)


# Compatibility export; composition lives separately from appearance profiles.
from svg_artwork import svg_overlay
