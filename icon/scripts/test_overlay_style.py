import re
from pathlib import Path
import unittest
import xml.etree.ElementTree as ET
from icon_style import resolve_icon_style
from svg_artwork import svg_overlay, svg_artwork, artwork_document
from generate_icons import load_directory_marker, svg_for
from artwork_catalog import ARTWORK_DIR, load_artwork_catalog, normalized_alias


class OverlayStyleTest(unittest.TestCase):
    source = '<svg viewBox="0 0 128 128"><rect width="128" height="128" fill="#ff0000"/></svg>'

    def compose(self, source=None):
        return ET.fromstring('<svg>' + svg_overlay(source or self.source, 'sample.svg', 16, 16, 96, 96) + '</svg>')[0]

    def test_75_percent_includes_outline_and_opacities_are_independent(self):
        group = self.compose()
        border, original = list(group)
        self.assertIsNone(group.get('opacity'))
        self.assertEqual('0.5', border.get('opacity'))
        self.assertEqual('0.85', original.get('opacity'))
        matrix = list(map(float, re.findall(r'-?[0-9.]+', group.get('transform'))))
        # 128-unit artwork plus the 2-unit white edge on each side occupies 96.
        self.assertAlmostEqual(16, matrix[4] - 2)
        self.assertAlmostEqual(112, matrix[4] + 128 * matrix[0] + 2)
        rect = next(n for n in original.iter() if n.tag.rsplit('}', 1)[-1] == 'rect')
        self.assertEqual('#ff0000', rect.get('fill'))
        outline = next(n for n in border.iter() if n.tag.rsplit('}', 1)[-1] == 'rect')
        self.assertIn('fill:none', outline.get('style'))
        self.assertIn('stroke:#ffffff', outline.get('style'))

    def test_base_is_centered_with_only_aspect_ratio_space(self):
        group = ET.fromstring(svg_artwork('<svg viewBox="10 20 100 50"><rect x="10" y="20" width="100" height="50"/></svg>', 'base.svg', 0, 0, 128, 128))
        self.assertEqual('base', group.get('data-composition'))
        self.assertEqual(1, len(group))
        self.assertEqual('1', group[0].get('opacity'))
        scale, _, _, _, x, y = map(float, re.findall(r'-?[0-9.]+', group.get('transform')))
        self.assertAlmostEqual(0, 10 * scale + x)
        self.assertAlmostEqual(128, 110 * scale + x)
        self.assertAlmostEqual(32, 20 * scale + y)
        self.assertAlmostEqual(96, 70 * scale + y)

    def test_folder_front_and_binary_body_are_centered_without_clipping(self):
        bases = Path(__file__).resolve().parents[1] / 'bases'
        for name, cx, cy, bounds in [
            ('folder.svg', 64, 75, (10.5, 25.5, 117.5, 112.5)),
            ('binary.svg', 64, 51.5, (13.25, 15.25, 114.75, 96)),
        ]:
            with self.subTest(name=name):
                group = ET.fromstring(svg_artwork((bases / name).read_bytes(), name, 0, 0, 128, 128))
                scale, _, _, _, x, y = map(float, re.findall(r'-?[0-9.]+', group.get('transform')))
                self.assertAlmostEqual(64, cx * scale + x, places=5)
                self.assertAlmostEqual(64, cy * scale + y, places=5)
                # The width still fills the canvas; balancing does not shrink it.
                self.assertAlmostEqual(128, (bounds[2] - bounds[0]) * scale, places=5)
                self.assertGreaterEqual(bounds[1] * scale + y, 0)
                self.assertLessEqual(bounds[3] * scale + y, 128)

    def test_folder_overlay_has_small_front_margin(self):
        style = resolve_icon_style()
        self.assertEqual(0.60, style.overlay_scale)
        self.assertEqual(0.75, style.file_overlay_scale)
        # Folder face interior is y=40.5..109.5, centered at y=75.
        face_height = (109.5 - 40.5) * 128 / 107
        margin = (face_height - 128 * style.overlay_scale) / 2
        self.assertGreater(margin, 2.8)
        self.assertLess(margin, 3.0)

    def test_category_is_full_size_without_backing_or_label(self):
        root = ET.fromstring(artwork_document(self.source, 'sample.svg', category=True))
        self.assertEqual('0 0 128 128', root.get('viewBox'))
        self.assertEqual(1, len(root))
        border, original = list(root[0])
        self.assertEqual('0.5', border.get('opacity'))
        self.assertEqual('1', original.get('opacity'))
        scale, _, _, _, x, y = map(float, re.findall(r'-?[0-9.]+', root[0].get('transform')))
        self.assertAlmostEqual(0, x - 2)
        self.assertAlmostEqual(128, x + 128 * scale + 2)

    def test_only_file_and_uri_compositions_have_bottom_label(self):
        file = ET.fromstring(svg_for({'category': 'file_type', 'identifier': '.dsk'}, self.source, 'DSK'))
        folder = ET.fromstring(svg_for({'category': 'directory_type', 'identifier': 'directory:music'}, self.source, 'MUSIC'))
        self.assertTrue(file[-1].tag.endswith('text'))
        self.assertEqual('120', file[-1].get('y'))
        self.assertFalse(any(n.tag.endswith('text') for n in folder))

    def test_open_shapes_and_unique_definition_ids(self):
        group = self.compose('<svg viewBox="0 0 128 128"><defs><linearGradient id="paint"/></defs><g fill="none"><path id="line" stroke="#222" d="M10 10L60 60"/></g></svg>')
        path = next(n for n in group[0].iter() if n.tag.endswith('path'))
        self.assertIn('fill:none', path.get('style'))
        ids = [n.get('id') for n in group.iter() if n.get('id')]
        self.assertEqual(len(ids), len(set(ids)))

    def test_remaining_outline_sources_preserve_border_fit(self):
        records = [r for r in load_artwork_catalog()
                   if 'Outline-only' in r['description'] and r['place_data'] is not None]
        # Only active sources are composed; staged originals are not fallbacks.
        for record in records:
            path = ARTWORK_DIR / record['filename']
            source = ET.parse(path).getroot()
            for node in source.iter():
                if node.tag.rsplit('}', 1)[-1] in {'path', 'rect', 'circle', 'ellipse', 'polygon', 'polyline', 'line'}:
                    self.assertEqual('none', node.get('fill'), path.name)
            group = ET.fromstring(load_directory_marker(path.stem, {normalized_alias(path.stem): record}))
            self.assertEqual('0.5', group[0].get('opacity'))
            self.assertEqual('0.85', group[1].get('opacity'))
            scale = float(group.get('transform').split('(')[1].split()[0])
            box = list(map(float, source.get('viewBox').split()))
            self.assertAlmostEqual(76.8, max(box[2:]) * scale + 4, places=4)


if __name__ == '__main__':
    unittest.main()
