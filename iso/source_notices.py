"""Find possible notices in Fedora sources whose installed packages had none selected."""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess as sp
import tarfile
import tempfile

from image import DEFAULT_CACHE, ENV
from inputs import require
from notices import report, write_index
from sources import LOCAL, PINS, fedora_sources, plan, read_payload


ARCHIVES = ('.tar', '.tar.gz', '.tgz', '.tar.xz', '.tar.bz2')
NOTICE_NAME = re.compile(r'^(?:copying|licen[sc]es?|copyright|notices?|ofl|unlicense|patents)(?:$|[-_.])', re.I)
HEADER = re.compile(rb'permission is hereby granted|SPDX-License-Identifier:|licensed under|'
                    rb'this (?:file|program|library) is free software|redistribution and use|'
                    rb'mozilla public license|the mit license|copyright \(c\)', re.I)


def groups(info, payload, index):
    """Reconstruct the gaps from the pinned Fedora records, independent of the lab signing key."""
    rows = {row['name.arch']: row for row in payload}
    records = index['binaries']
    fedora = {name: records[name] for name in rows if name not in LOCAL}
    require(hashlib.sha256(json.dumps(fedora, sort_keys=True).encode()).hexdigest() == PINS['fedora_notice_records'],
            'Unexpected Fedora notice records')
    expected = report(info, rows, {name: records[name]['notices'] for name in rows})
    require(index == expected, 'Notice report differs from the installer or its package records')
    return expected['sources_without_entries']


def inspect_member(archive, item, files, findings):
    """Only regular file data can be saved. Header hints record paths, never source excerpts."""
    if not item.isfile():
        return
    name = item.name.removeprefix('./')
    named = NOTICE_NAME.match(Path(name).name)
    if not named and name.endswith(('.spec', '.patch', '.diff')):
        return
    with archive.extractfile(item) as stream:
        if named:
            require(0 < item.size <= 2 * 1024**2, f'Unexpected candidate size: {name}')
            data = stream.read()
            require(len(data) == item.size, f'Truncated candidate: {name}')
            sha = hashlib.sha256(data).hexdigest()
            if not (files / sha).exists():
                with (files / sha).open('xb') as dest:
                    dest.write(data)
            findings['filenames'].append({'path': name, 'bytes': item.size, 'sha256': sha})
        else:
            head = stream.read(8192)
            if b'\0' not in head and HEADER.search(head):
                findings['header_hints'].append(name)


def inspect_archive(stream, files, *, source_rpm=True):
    # Read one level of upstream tarballs inside the signed SRPM. Never extract
    # to a path from either archive or interpret the spec or patches.
    findings = {'filenames': [], 'header_hints': []}
    archives = {}
    seen = set()
    with tarfile.open(mode='r|*', fileobj=stream, bufsize=128 * 1024) as tar:
        for item in tar:
            if item.isdir():
                continue
            name = item.name.removeprefix('./')
            require(name and name not in seen and not name.startswith('/') and '..' not in Path(name).parts,
                    f'Invalid or duplicate archive path: {name}')
            seen.add(name)
            if source_rpm and name.endswith(ARCHIVES):
                require(item.isfile(), f'Expected a regular source archive: {name}')
                with tar.extractfile(item) as nested:
                    archives[name] = inspect_archive(nested, files, source_rpm=False)
            else:
                inspect_member(tar, item, files, findings)
    require(seen, 'Empty source archive')
    if source_rpm:
        findings['archives'] = archives
    return findings


def inspect_rpm(path, spec, files):
    with path.open('rb') as rpm:
        require(os.fstat(rpm.fileno()).st_size == spec['bytes'] and
                hashlib.file_digest(rpm, 'sha256').hexdigest() == spec['sha256'], f'Source RPM mismatch: {path}')
        rpm.seek(0)
        with sp.Popen(['rpm2archive', '-n', '-'], env=ENV, stdin=rpm, stdout=sp.PIPE) as process:
            with process.stdout as stream:
                result = inspect_archive(stream, files)
                require(not stream.read().strip(b'\0'), f'Unexpected trailing data: {path}')
            require(process.wait() == 0, f'Cannot read source RPM: {path}')
    return result


def review(args):
    require(not args.out.exists() and not args.out.is_symlink(), 'Use a new output directory')
    info, rows = read_payload(args.media)
    raw = args.notices.read_bytes()
    gaps = groups(info, rows, json.loads(raw))
    wanted = {row['sourcerpm'] for row in rows if row['name.arch'] not in LOCAL}
    require(gaps.keys() <= wanted, 'Review missing Korsi notices in the local build first')
    locked = plan(args.cache, wanted, False)
    selected = {name: locked[name] for name in gaps}
    # shim-x64 ships signed EFI files. Its build requires a separate source
    # package, which belongs to neither the payload nor the boot candidate lock.
    extra = PINS['shim_unsigned']
    supplementary = Path(extra['location']).name
    require('shim-16.1-7.src.rpm' in gaps and supplementary not in wanted, 'Recheck the shim build inputs')
    selected[supplementary] = extra
    sources = fedora_sources(args.cache, selected, set(args.fetch), False)
    missing = {name: row['bytes'] for name, row in sources.items() if row['status'] == 'missing'}
    require(not missing, f'Missing {sum(missing.values())} source bytes; request individual --fetch names: {missing}')
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=args.out.parent) as temp:
        out = Path(temp) / 'review'
        files = out / 'files'
        files.mkdir(parents=True)
        summary = {'payload_sources': len(gaps), 'supplementary_sources': 1, 'filenames': 0, 'header_hints': 0}
        for name, record in sources.items():
            record['binaries'] = gaps.get(name, [])
            findings = inspect_rpm(args.cache / 'srpms' / name, record, files)
            record['findings'] = findings
            for level in [findings, *findings['archives'].values()]:
                for field in ('filenames', 'header_hints'):
                    summary[field] += len(level[field])
        summary['unique_files'] = len(list(files.iterdir()))
        result = {'notices_sha256': hashlib.sha256(raw).hexdigest(), 'supplementary': supplementary,
                  'summary': summary, 'sources': sources}
        write_index(out, 'source-notices.json', result)
        out.rename(args.out)
    return summary


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cache', type=Path, default=DEFAULT_CACHE)
    parser.add_argument('--fetch', action='append', default=[], metavar='NAME.src.rpm',
                        help='request this missing source only (repeatable); default is offline')
    parser.add_argument('media', type=Path, help='installer build reports')
    parser.add_argument('notices', type=Path, help='matching notices.json from notices.py')
    parser.add_argument('out', type=Path, help='new output directory')
    args = parser.parse_args()
    try:
        require(os.geteuid() != 0, 'Review sources as a regular user')
        print(json.dumps(review(args), indent=2))
    except (KeyError, OSError, ValueError, TypeError, csv.Error, sp.SubprocessError, tarfile.TarError) as error:
        parser.exit(1, f'Source notice review failed: {error}\n')
