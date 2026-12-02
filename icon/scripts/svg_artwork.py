"""Shared square-canvas compositor for bases, overlays and category images."""
import copy
import math
from pathlib import Path
import re
import xml.etree.ElementTree as ET

SVG_NS = "http://www.w3.org/2000/svg"
ET.register_namespace("", SVG_NS)

def svg_artwork(source, source_name, x, y, width, height, opacity=1.0, style=None, outline=False):
    from icon_style import resolve_icon_style
    style = style or resolve_icon_style()
    root = ET.fromstring(source)
    if root.tag.rsplit("}", 1)[-1] != "svg":
        raise ValueError("root element is not svg")
    raw_view_box = root.attrib.get("viewBox", "").replace(",", " ").split()
    if len(raw_view_box) == 4:
        vx, vy, vw, vh = (float(value) for value in raw_view_box)
    else:
        def dimension(name):
            value = root.attrib.get(name, "128")
            match = re.match(r"[0-9.]+", value)
            return float(match.group(0)) if match else 128.0
        vx = vy = 0.0
        vw, vh = dimension("width"), dimension("height")
    if vw <= 0 or vh <= 0:
        raise ValueError("SVG has an empty viewBox")
    # Tabs and stands can offset the bounds from the surface holding the mark.
    # Add transparent balance space without moving the overlay or loosening
    # the source crop. Crop maintenance preserves this explicit center.
    if not outline and root.get("data-composition-center"):
        center = list(map(float, root.get("data-composition-center").split()))
        if len(center) != 2 or not all(math.isfinite(n) for n in center):
            raise ValueError("SVG composition center must contain two finite coordinates")
        cx, cy = center
        half_width = max(abs(cx - vx), abs(vx + vw - cx))
        half_height = max(abs(cy - vy), abs(vy + vh - cy))
        vx, vy, vw, vh = cx - half_width, cy - half_height, 2 * half_width, 2 * half_height
    border = style.overlay_outline_width if outline else 0.0
    inner_width, inner_height = width - 2 * border, height - 2 * border
    if min(inner_width, inner_height) <= 0:
        raise ValueError("Artwork surface is too small for its outline")
    scale = min(inner_width / vw, inner_height / vh)
    tx = x + border + (inner_width - vw * scale) / 2 - vx * scale
    ty = y + border + (inner_height - vh * scale) / 2 - vy * scale
    prefix = "icon-" + re.sub(r"[^a-zA-Z0-9_-]+", "-", Path(source_name).stem) + "-"
    id_map = {element.attrib["id"]: prefix + element.attrib["id"]
              for element in root.iter() if element.attrib.get("id")}
    for element in root.iter():
        for key, value in list(element.attrib.items()):
            if key == "id":
                element.attrib[key] = id_map.get(value, value)
                continue
            value = re.sub(r"url\(#([^)]+)\)", lambda match: f"url(#{id_map.get(match.group(1), match.group(1))})", value)
            if value.startswith("#"):
                value = "#" + id_map.get(value[1:], value[1:])
            element.attrib[key] = value
        if element.text:
            for old_id, new_id in id_map.items():
                element.text = element.text.replace(f"#{old_id}", f"#{new_id}")
    # Draw a widened white copy behind the original geometry. This uses SVG
    # paths/strokes rather than filters or masks so AndroidSVG can render it.
    outlined = copy.deepcopy(root)
    geometry = {"path", "rect", "circle", "ellipse", "polygon", "polyline", "line", "text", "use"}
    def transform_stretch(value):
        stretch = 1.0
        for operation, args in re.findall(r"([a-zA-Z]+)\(([^)]*)\)", value):
            values = [float(n) for n in re.findall(r"[-+]?(?:[0-9]*\.)?[0-9]+(?:[eE][-+]?[0-9]+)?", args)]
            if operation == "scale" and values:
                stretch *= max(abs(values[0]), abs(values[-1]))
            elif operation == "matrix" and len(values) == 6:
                a, b, c, d = values[:4]
                trace = a*a + b*b + c*c + d*d
                stretch *= math.sqrt((trace + math.sqrt(max(0, trace*trace - 4*(a*d-b*c)**2))) / 2)
        return max(stretch, 1e-12)

    def outline_geometry(element, inherited_fill="black", inherited_width="0", in_defs=False, stretch=1.0):
        stretch *= transform_stretch(element.get("transform", ""))
        tag = element.tag.rsplit("}", 1)[-1]
        css = dict(part.strip().split(":", 1) for part in element.get("style", "").split(";") if ":" in part)
        css = {key.strip(): value.strip() for key, value in css.items()}
        fill = css.get("fill", element.get("fill", inherited_fill))
        stroke_width = css.get("stroke-width", element.get("stroke-width", inherited_width))
        definition = in_defs or tag in {"defs", "clipPath", "mask"}
        if not definition:
            css.pop("filter", None)
        if tag in geometry and not definition:
            match = re.match(r"[0-9.]+", stroke_width)
            original_width = float(match.group(0)) if match else 0.0
            paint = {
                "fill": "none",
                "stroke": style.overlay_outline,
                "stroke-width": f"{original_width + 2 * style.overlay_outline_width / (scale * stretch):.8g}",
                "stroke-linejoin": "round", "stroke-linecap": "round",
                "opacity": "1", "fill-opacity": "1", "stroke-opacity": "1",
            }
            css.update(paint)
            element.set("style", ";".join(f"{key}:{value}" for key, value in css.items()))
            element.attrib.pop("vector-effect", None)
        if not definition:
            element.attrib.pop("filter", None)
            if tag not in geometry:
                css["opacity"] = "1"
                css.pop("filter", None)
                element.set("style", ";".join(f"{key}:{value}" for key, value in css.items()))
        # Outline copies are not referenced by the original artwork.
        if element.get("id"):
            element.set("id", element.get("id") + "-outline")
        for child in element:
            outline_geometry(child, fill, stroke_width, definition, stretch)
    if outline:
        outline_geometry(outlined)
    def group(tree, role, alpha):
        # Preserve presentation inherited from the source SVG root.
        attrs = {key: value for key, value in tree.attrib.items()
                 if key not in {"width", "height", "viewBox", "x", "y", "version", "preserveAspectRatio"}
                 and not key.startswith("data-")}
        inner = ET.Element(f"{{{SVG_NS}}}g", attrs)
        for child in tree:
            if child.tag.rsplit("}", 1)[-1] not in {"title", "desc", "metadata"}:
                inner.append(copy.deepcopy(child))
        outer = ET.Element(f"{{{SVG_NS}}}g", {role: "white" if "outline" in role else "original", "opacity": f"{alpha:.4g}"})
        outer.append(inner)
        return ET.tostring(outer, encoding="unicode")
    border_art = group(outlined, "data-overlay-outline", style.overlay_outline_opacity) if outline else ""
    original_art = group(root, "data-overlay-artwork", opacity)
    return (f'<g data-composition="{ "outlined" if outline else "base" }" '
            f'transform="matrix({scale:.8g} 0 0 {scale:.8g} {tx:.8g} {ty:.8g})">'
            f"{border_art}{original_art}</g>")


def svg_overlay(source, source_name, x, y, width, height, opacity=None, style=None):
    from icon_style import resolve_icon_style
    style = style or resolve_icon_style()
    return svg_artwork(source, source_name, x, y, width, height,
                       style.overlay_opacity if opacity is None else opacity, style, outline=True)


def artwork_document(source, source_name, category=False, style=None):
    """A transparent square surface, with optional outline and no backing or label."""
    content = svg_artwork(source, source_name, 0, 0, 128, 128, 1.0, style, outline=category)
    return (f'<svg xmlns="{SVG_NS}" width="128" height="128" viewBox="0 0 128 128">'
            f'{content}</svg>').encode("utf-8")
