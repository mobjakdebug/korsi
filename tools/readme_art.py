#!/usr/bin/env python3
"""Build the README banner and theme-aware wallpaper strips from local assets."""
from io import BytesIO
import json
from pathlib import Path

from cairosvg import svg2png
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / 'assets'
IMAGES = ROOT / 'docs/images'


def inter(size, weight):
    font = ImageFont.truetype(ASSETS / 'fonts/Inter.ttf', size)
    font.set_variation_by_axes([32, weight])
    return font


def banner():
    size = (2000, 740)
    paper = Image.open(ASSETS / 'wallpapers/fold-dark.webp')
    cover = ImageOps.fit(paper, size, centering=(0.5, 0.46))
    shade = Image.new('L', (size[0], 1))
    shade.putdata([round(210 * max(0, 1 - x / 1550) ** 0.8) for x in range(size[0])])
    cover.paste('#0B0921', (0, 0, *size), shade.resize(size))

    svg = (ASSETS / 'brand/korsi.svg').read_bytes()
    mark = Image.open(BytesIO(svg2png(bytestring=svg, output_width=196, output_height=196)))
    cover.paste(mark, (115, 124), mark)
    label = ImageDraw.Draw(cover)
    label.text((121, 355), 'Korsi Linux', font=inter(146, 640), fill='#FAF9FF', anchor='lt')
    label.text((127, 521), 'Make it yours.', font=inter(68, 420), fill='#D6CFFF', anchor='lt')

    # Keep the Studio pixels at their original resolution in the 2x banner.
    desktop = Image.open(IMAGES / 'lahaf.webp')
    if desktop.size != (1440, 900):
        raise ValueError('Expected the 1440 × 900 capture from tools/screenshots.py')
    studio = desktop.crop((280, 147, 1160, 721))
    mask = Image.new('L', studio.size)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, studio.width - 1, studio.height - 1), 12, 255)
    shadow = Image.new('L', size)
    shadow.paste(200, (990, 107, 990 + studio.width, 107 + studio.height), mask)
    cover.paste('#05031B', (0, 0, *size), shadow.filter(ImageFilter.GaussianBlur(42)))
    cover.paste(studio, (990, 83), mask)
    cover.save(IMAGES / 'korsi.webp', quality=95, method=6)


def wallpapers(variant):
    names = json.loads((ROOT / 'themes/aurora.json').read_text())['wallpapers']
    tile = (320, 236)
    gap = 16
    strip = Image.new('RGBA', ((tile[0] + gap) * len(names) - gap, tile[1]))
    mask = Image.new('L', tile)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, tile[0] - 1, tile[1] - 1), 18, 255)
    for i, name in enumerate(names):
        path = ASSETS / 'wallpapers' / f'{name.lower()}-{variant}.webp'
        paper = ImageOps.fit(Image.open(path), tile, Image.Resampling.LANCZOS)
        strip.paste(paper, (i * (tile[0] + gap), 0), mask)
    strip.save(IMAGES / f'wallpapers-{variant}.webp', quality=90, method=6)


if __name__ == '__main__':
    banner()
    wallpapers('dark')
    wallpapers('light')
