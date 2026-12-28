"""Rebuild the offline picker sheet from the pinned @twemoji/svg 15.0.0 npm archive."""
import base64
import hashlib
import io
import json
from pathlib import Path
import sys
import tarfile

import cairosvg
from PIL import Image

archive = Path(sys.argv[1]).read_bytes()
digest = 'ZSPef2B6nBaYnfgdTbAy4jgW95o7pi2xPGwGCU+WMTxo7J6B1lMPTWwSq/wTuiMq+N0khQ90CcvYp1wFoQpo/w=='
if base64.b64encode(hashlib.sha512(archive).digest()).decode() != digest:
    sys.exit('Expected https://registry.npmjs.org/@twemoji/svg/-/svg-15.0.0.tgz')
root = Path(__file__).resolve().parents[1]
source = (root / 'shell/models/Characters.js').read_text(encoding='utf-8')
entries, _ = json.JSONDecoder().raw_decode(source.partition('const emoji = ')[2])
assert len(entries) == len({entry[0] for entry in entries}) == 128
dest = root / 'assets/emoji'
dest.mkdir(exist_ok=True)
sheet = Image.new('RGBA', (16 * 48, 8 * 48))
with tarfile.open(fileobj=io.BytesIO(archive)) as data:
    for i, (char, *_) in enumerate(entries):
        name = '-'.join(f'{ord(c):x}' for c in char if c != '\ufe0f')
        svg = data.extractfile('package/' + name + '.svg').read()
        png = cairosvg.svg2png(bytestring=svg, output_width=48, output_height=48)
        sheet.paste(Image.open(io.BytesIO(png)), (i % 16 * 48, i // 16 * 48))
    (dest / 'LICENSE').write_bytes(data.extractfile('package/license').read())
sheet.save(dest / 'twemoji.webp', lossless=True, method=6)
