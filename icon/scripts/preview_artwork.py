#!/usr/bin/env python3
"""Render a source-art review sheet without stretching SVGs or changing sources.

Maintenance only: requires rsvg-convert and ImageMagick. Packaging remains Python-only.
Supply SVG paths in the desired review order (normally CSV order).
"""
import argparse
from pathlib import Path
import subprocess
import tempfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('sources', nargs='+', type=Path)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--columns', type=int, default=4)
    parser.add_argument('--size', type=int, default=208)
    args = parser.parse_args()
    if args.columns < 1 or args.size < 32:
        parser.error('columns must be positive and size must be at least 32')
    args.output.parent.mkdir(parents=True, exist_ok=True)
    background = '#e6e5df'
    with tempfile.TemporaryDirectory(prefix='infini-artwork-preview-') as directory:
        temp = Path(directory)
        cards = []
        for index, source in enumerate(args.sources):
            png, card = temp / f'{index}.png', temp / f'{index}-card.png'
            # Supplying both dimensions without this flag distorts rsvg output.
            subprocess.run(['rsvg-convert', '--keep-aspect-ratio', '-w', str(args.size),
                            '-h', str(args.size), str(source), '-o', str(png)], check=True)
            subprocess.run(['magick', str(png), '-background', background, '-gravity', 'center',
                            '-extent', f'{args.size+32}x{args.size+28}', '(',
                            '-size', f'{args.size+32}x30', f'xc:{background}',
                            '-font', 'DejaVu-Sans', '-pointsize', '16', '-fill', '#30352f',
                            '-gravity', 'center', '-annotate', '+0+0', source.stem, ')',
                            '-append', str(card)], check=True)
            cards.append(str(card))
        subprocess.run(['magick', 'montage', *cards, '-background', background,
                        '-geometry', f'{args.size+32}x{args.size+58}+8+8',
                        '-tile', f'{args.columns}x', str(args.output)], check=True)
    print(f'Rendered {len(args.sources)} sources with preserved aspect ratios: {args.output}')


if __name__ == '__main__':
    main()
