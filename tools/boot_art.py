"""Recreate Korsi's UEFI installer theme from the original desktop artwork."""
from io import BytesIO
from pathlib import Path
import subprocess

from cairosvg import svg2png
from PIL import Image, ImageDraw, ImageFont, ImageOps, features


ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / 'assets'
OUT = ROOT / 'iso/theme'
TEXT = '#F3F5FA'
SECONDARY = '#C3C4D0'
ACCENT = '#C5BDFF'
LINE = '#3A3948'


def font(size, weight=500, fa=False):
    name = 'Vazirmatn' if fa else 'Inter'
    face = ImageFont.truetype(ASSETS / f'fonts/{name}.ttf', size * 2)
    face.set_variation_by_axes([weight] if fa else [min(32, max(14, size)), weight])
    return face


def svg(path, size):
    raw = (ASSETS / path).read_bytes().replace(b'currentColor', ACCENT.encode())
    with Image.open(BytesIO(svg2png(bytestring=raw, output_width=size * 2, output_height=size * 2))) as img:
        return img.convert('RGBA')


def save(image, name):
    # GRUB's PNG reader needs 8-bit truecolor. Keep alpha only on the overlay.
    scaled = image.resize((image.width // 2, image.height // 2), Image.Resampling.LANCZOS)
    scaled.save(OUT / name, optimize=True)


def panel(guide):
    # A fixed-size center panel keeps the text sharp on every supported GOP mode.
    card = Image.new('RGBA', (1072, 888))
    draw = ImageDraw.Draw(card)
    draw.rounded_rectangle((1, 1, 1070, 886), 44, fill='#191922', outline='#565267', width=2)

    def label(x, y, text, size, weight=500, color=TEXT, *, fa=False, right=False):
        opts = dict(font=font(size, weight, fa), anchor='rm' if fa or right else 'lm',
                    direction='rtl' if fa else 'ltr')
        left, _, end, _ = draw.textbbox((x * 2, y * 2), text, **opts)
        if left < 36 or end > 1036:
            raise ValueError(f'Label outside the boot panel: {text}')
        draw.text((x * 2, y * 2), text, fill=color, **opts)

    card.alpha_composite(svg('brand/korsi.svg', 52), (52, 52))
    label(92, 40, 'Korsi Linux', 28, 650)
    label(93, 68, 'Make it yours.', 15, 450, SECONDARY)
    label(506, 40, 'UEFI   /   x86-64', 14, 600, ACCENT, right=True)
    label(506, 66, 'Fedora 45', 14, 450, SECONDARY, right=True)
    draw.line((60, 201, 1012, 201), LINE, 2)
    if guide:
        label(30, 130, 'Before you install', 20, 620)
        label(506, 130, 'پیش از نصب', 19, 600, ACCENT, fa=True)
        for i, (en, fa) in enumerate([
                ('Use an empty virtual disk. Keep the other disk unchecked.',
                 'یک دیسک مجازی خالی را انتخاب کنید. دیسک دیگر را علامت نزنید.'),
                ('Choose Use Free Space and create a local administrator.',
                 'فضای آزاد را انتخاب کنید و یک حساب مدیر محلی بسازید.'),
                ('Check the destination before pressing b to install.',
                 'پیش از زدن کلید b برای نصب، دیسک مقصد را بررسی کنید.'),
                ('After shutdown, eject the ISO and start the VM again.',
                 'پس از خاموش شدن، فایل ایزو را جدا و ماشین مجازی را روشن کنید.')]):
            label(30, 170 + i * 52, en, 16, 500)
            label(506, 193 + i * 52, fa, 16, 440, SECONDARY, fa=True)
        label(30, 393, 'Esc   Back', 15, 550, ACCENT)
        label(506, 393, 'بازگشت با Esc', 16, 500, ACCENT, fa=True)
    else:
        label(30, 131, 'Offline installer', 20, 620)
        label(506, 131, 'نصب آفلاین', 19, 600, ACCENT, fa=True)
        label(30, 159, 'Test build for disposable virtual machines only.', 15, 450, SECONDARY)
        draw.line((60, 778, 1012, 778), LINE, 2)
        label(30, 415, '↑ ↓  Choose       Enter  Select', 14, 550, SECONDARY)
        label(506, 415, 'راهنمای فارسی: گزینهٔ سوم', 15, 500, ACCENT, fa=True)
    save(card, 'guide.png' if guide else 'panel.png')


def build():
    if not features.check('raqm'):
        raise SystemExit('Use Pillow with libraqm for Persian shaping')
    (OUT / 'icons').mkdir(parents=True, exist_ok=True)
    with Image.open(ASSETS / 'wallpapers/fold-dark.webp') as wallpaper:
        background = ImageOps.fit(wallpaper.convert('RGB'), (1440, 900), Image.Resampling.LANCZOS)
        background = Image.blend(background, Image.new('RGB', background.size, '#0D0B22'), 0.33)
        background.save(OUT / 'fold.jpg', quality=90, optimize=True, progressive=False)
    for guide in (False, True):
        panel(guide)
    for name in ('monitor', 'square', 'book-open', 'power'):
        icon = svg(f'icons/lucide/{name}.svg', 22)
        if name == 'square':
            draw = ImageDraw.Draw(icon)
            draw.line([(12, 14), (19, 21), (12, 28)], fill=ACCENT, width=3)
            draw.line([(21, 28), (31, 28)], fill=ACCENT, width=3)
        save(icon, f'icons/{name}.png')

    # GRUB scales the middle of this highlight independently of its corners.
    # The north and south slices count as extra padding only on the selected
    # row. Keep them one pixel high so the label stays put when focus moves.
    tile = Image.new('RGBA', (44, 88))
    ImageDraw.Draw(tile).rounded_rectangle((1, 1, 42, 86), 18, fill='#403765', outline='#B4ACFF', width=2)
    tile = tile.resize((22, 44), Image.Resampling.LANCZOS)
    for i, (left, right) in enumerate(((0, 10), (10, 12), (12, 22))):
        for j, (top, bottom) in enumerate(((0, 1), (1, 43), (43, 44))):
            suffix = ('nw n ne', 'w c e', 'sw s se')[j].split()[i]
            tile.crop((left, top, right, bottom)).save(OUT / f'active_{suffix}.png')

    # Only the selectable GRUB titles use a bitmap font. Keep the original
    # Fedora Unicode font for the editor, console and text fallback.
    subprocess.run(['grub-mkfont', '-n', 'Korsi Boot', '-s', '19', '-r', '0x20-0x7e',
                    '-o', OUT / 'boot.pf2', ASSETS / 'fonts/Inter.ttf'], check=True)


if __name__ == '__main__':
    build()
