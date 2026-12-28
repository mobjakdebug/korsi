"""Check a refreshed catalog against the same two local Fedora metadata snapshots."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import tempfile
from xml.etree import ElementTree as ET


def primary(repodata):
    manifest = ET.parse(repodata / 'repomd.xml')
    entry = manifest.find("{*}data[@type='primary']")
    checksum = entry.find('{*}checksum')
    path = repodata / Path(entry.find('{*}location').get('href')).name
    if checksum.get('type') != 'sha256' or hashlib.sha256(path.read_bytes()).hexdigest() != checksum.text:
        raise ValueError(f'Primary metadata differs from {repodata}/repomd.xml')
    return path


def check(index, fedora, updates):
    import hawkey  # Development dependency shared with packaging/fedora/inputs.py.

    with tempfile.TemporaryDirectory() as scratch:
        sack = hawkey.Sack(arch='x86_64', cachedir=scratch)
        for name, directory in [('fedora', fedora), ('updates', updates)]:
            repo = hawkey.Repo(name)
            repo.repomd_fn = str(directory / 'repomd.xml')
            repo.primary_fn = str(primary(directory))
            sack.load_repo(repo)

        # Hawkey's latest=1 selects across architectures, independently of
        # DNF5's per-architecture limit and the application's RPM comparisons.
        expected = {}
        for pkg in hawkey.Query(sack).filter(arch=['x86_64', 'noarch'], latest=1):
            row = (' '.join(pkg.summary.split())[:300], pkg.evr, pkg.arch, pkg.reponame, str(pkg.downloadsize))
            expected.setdefault(pkg.name, set()).add(row)

        total = len(expected)
        with gzip.open(index, 'rt', encoding='utf-8') as stream:
            if not total or json.loads(stream.readline())['total'] != total:
                raise ValueError(f'Expected {total} package names')
            for line in stream:
                name, *fields = line.rstrip('\n').split('\t')
                if tuple(fields) not in expected.pop(name, ()):
                    raise ValueError(f'Unexpected, duplicate or outdated catalog row: {name}')
        if expected:
            raise ValueError(f'Missing {len(expected)} rows, including {next(iter(expected))}')
        print(f'All {total} names, summaries, versions, architectures, repositories and download sizes match.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('index', type=Path, help='Korsi fedora45-v1.tsv.gz')
    parser.add_argument('fedora', type=Path, help='Verified release repodata directory')
    parser.add_argument('updates', type=Path, help='Verified updates repodata directory')
    args = parser.parse_args()
    check(args.index, args.fedora.resolve(), args.updates.resolve())
