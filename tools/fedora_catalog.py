"""Reproduce Software's name index from the verified Fedora 45 release metadata."""
import argparse
import gzip
import hashlib
from pathlib import Path
import re
import subprocess as sp
import sys
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'packaging/fedora'))
import inputs


def names(primary):
    result = set()
    with sp.Popen(['zstd', '-dc', '--', primary], stdout=sp.PIPE) as process:
        events = ET.iterparse(process.stdout, ('start', 'end'))
        _, root = next(events)
        root_count = int(root.attrib['packages'])
        count = 0
        for event, item in events:
            if event == 'end' and item.tag == '{http://linux.duke.edu/metadata/common}package':
                count += 1
                if item.findtext('{*}arch') in ('noarch', 'x86_64'):
                    name = item.findtext('{*}name')
                    inputs.require(re.fullmatch('[a-zA-Z0-9][a-zA-Z0-9._+-]{0,127}', name)
                                   and not name.lower().endswith('.rpm'), f'Unexpected package: {name}')
                    result.add(name)
                root.clear()
        inputs.require(process.wait() == 0 and count == root_count, 'Incomplete primary index')
    return ''.join(name + '\n' for name in sorted(result, key=lambda x: (x.lower(), x))).encode('ascii')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cache', type=Path, default=inputs.DEFAULT_CACHE)
    parser.add_argument('--fetch', action='store_true', help='Download missing pinned metadata')
    parser.add_argument('--write', action='store_true', help='Replace the bundled names')
    args = parser.parse_args()
    primary = inputs.metadata(args.cache, args.fetch, primary_only=True)['primary']
    data = names(primary)
    target = ROOT / 'essentials/fedora45.txt.gz'
    if args.write:
        with target.open('wb') as raw, gzip.GzipFile(filename='', mode='wb', fileobj=raw, mtime=0) as output:
            output.write(data)
    inputs.require(gzip.decompress(target.read_bytes()) == data, 'Bundled names differ from Fedora')
    print(data.count(b'\n'), 'names,', target.stat().st_size, 'bytes, expanded SHA-256', hashlib.sha256(data).hexdigest())
