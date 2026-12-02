#!/usr/bin/env python3
"""Maintenance-only SVG cropper. Packaging uses the checked-in cropped sources.

Requires rsvg-convert and ImageMagick (magick). It removes empty source margins;
no raster data is written into the SVGs and no square padding is added here.
"""
import argparse
import copy
import re
import subprocess
import tempfile
from pathlib import Path
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
SVG_NS = 'http://www.w3.org/2000/svg'
ET.register_namespace('', SVG_NS)


def crop(path, check=False):
    text = path.read_text(encoding='utf-8-sig')
    root = ET.fromstring(text)
    box = list(map(float, root.get('viewBox').replace(',', ' ').split()))
    vx, vy, vw, vh = box
    scale = 1024 / max(vw, vh)
    width, height = max(1, round(vw * scale)), max(1, round(vh * scale))
    probe = copy.deepcopy(root)
    probe.set('width', str(width)); probe.set('height', str(height))
    probe.set('preserveAspectRatio', 'none')
    with tempfile.TemporaryDirectory(prefix='infini-artwork-crop-') as temp:
        svg, png = Path(temp) / 'source.svg', Path(temp) / 'source.png'
        svg.write_bytes(ET.tostring(probe, encoding='utf-8', xml_declaration=True))
        subprocess.run(['rsvg-convert', '-w', str(width), '-h', str(height), str(svg), '-o', str(png)], check=True)
        bounds = subprocess.check_output(['magick', str(png), '-format', '%@', 'info:'], text=True).strip()
    match = re.fullmatch(r'(\d+)x(\d+)\+(\d+)\+(\d+)', bounds)
    if not match:
        raise ValueError(f'Cannot measure {path}: {bounds}')
    w, h, x, y = map(int, match.groups())
    if w <= 0 or h <= 0:
        raise ValueError(f'Empty artwork: {path}')
    if check:
        if min(x, y) < 0 or max(x, y, width-x-w, height-y-h) > 1:
            raise ValueError(f'Uncropped margins in {path}: {bounds} on {width}x{height}')
        return False
    cropped = (vx + x * vw/width, vy + y * vh/height, w * vw/width, h * vh/height)
    value = ' '.join(f'{n:.10g}' for n in cropped)
    updated = re.sub(r'\bviewBox\s*=\s*([\"\']).*?\1', f'viewBox="{value}"', text, count=1)
    if updated != text:
        path.write_text(updated, encoding='utf-8')
        return True
    return False


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--include-drafts', action='store_true',
                        help='Also crop/check explicitly reviewed draft artwork')
    parser.add_argument('paths', nargs='*', type=Path)
    args = parser.parse_args()
    paths = args.paths or [ROOT / 'bases', ROOT / 'place-category-artwork']
    files = sorted({file for path in paths for file in
                    (path.rglob('*.svg') if path.is_dir() else [path]) if args.include_drafts or 'drafts' not in file.parts})
    changed = 0
    for index, file in enumerate(files, 1):
        changed += crop(file, args.check)
        if index % 25 == 0:
            print(f'Processed {index}/{len(files)} SVGs', flush=True)
    print(f'{"Checked" if args.check else "Normalized"} {len(files)} SVGs; {changed} updated', flush=True)


if __name__ == '__main__':
    main()
