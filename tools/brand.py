#!/usr/bin/env python3
"""Produce the small-size identity and outlined lockups from the master SVG."""
from io import BytesIO
from pathlib import Path
import re

from cairosvg import svg2png
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from PIL import Image, ImageDraw, ImageFilter

ASSETS = Path(__file__).resolve().parents[1] / 'assets'
BRAND = ASSETS / 'brand'
MARK = (BRAND / 'korsi.svg').read_text().split('\n', 1)[1].split('</svg>')[0]
INK, SNOW = '#14161B', '#F3F5FA'
inter = TTFont(ASSETS / 'fonts' / 'Inter.ttf')


def svg(name, body, w=64, h=64):
    xml = f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">\n{body}</svg>\n'
    (BRAND / (name + '.svg')).write_text(xml)
    return xml.encode()


def letters(string, x, y, em, weight, color):
    font = instantiateVariableFont(inter, {'wght': weight, 'opsz': 32})
    glyphs = font.getGlyphSet()
    scale = em / font['head'].unitsPerEm
    out = f'  <g fill="{color}" transform="translate({x} {y}) scale({scale} {-scale})">\n'
    advance = 0
    for char in string:
        glyph = glyphs[font.getBestCmap()[ord(char)]]
        pen = SVGPathPen(glyphs)
        glyph.draw(pen)
        out += f'    <path transform="translate({advance})" d="{pen.getCommands()}"/>\n'
        advance += glyph.width - 24
    return out + '  </g>\n'


def mono(color):
    return re.sub(r'#[0-9A-F]{6}', color, MARK)


for variant, color in [('dark', INK), ('light', SNOW)]:
    svg('korsi-' + variant, mono(color))
    svg('wordmark-' + variant, MARK + letters('Korsi', 74, 53, 58, 650, color), 206)

svg('launcher', mono('#B4ACFF'))
svg('boot-splash', '  <g transform="translate(16 16) scale(1.5)">\n' + MARK + '  </g>\n', 128, 128)
svg('installer', f'  <rect width="340" height="96" fill="{INK}"/>\n  <g transform="translate(16 16)">\n'
    + MARK + letters('Korsi', 74, 53, 58, 650, SNOW) + letters('Linux', 220, 53, 42, 450, '#CBC3FF')
    + '  </g>\n', 340, 96)
svg('distributor-logo', f'  <rect x="2" y="2" width="60" height="60" rx="14" fill="{INK}"/>\n'
    + '  <g transform="translate(9 9) scale(.72)">\n' + MARK + '  </g>\n')
favicon = svg('favicon', f'  <rect width="64" height="64" rx="13" fill="{INK}"/>\n' + MARK)
raster = Image.open(BytesIO(svg2png(bytestring=favicon, output_width=128, output_height=128)))
raster.save(BRAND / 'favicon.ico', sizes=[(16,16), (32,32), (48,48), (64,64)])

# Reused by BorderImage, so window shadows need no live blur or effect layer.
alpha = Image.new('L', (128, 128))
ImageDraw.Draw(alpha).rounded_rectangle((32, 32, 95, 95), radius=13, fill=255)
shadow = Image.new('RGBA', alpha.size, 'black')
shadow.putalpha(alpha.filter(ImageFilter.GaussianBlur(12)))
shadow.save(ASSETS / 'shadow.png', optimize=True)
