"""Collect notice files from the offline installer RPMs for manual review."""
import argparse
from collections import defaultdict
import csv
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess as sp
import tarfile
import tempfile

from image import DEFAULT_CACHE, ENV, cached_packages, rpm_headers, run, stage_korsi
from inputs import digest, key, require
from sources import LOCAL, PINS, read_payload


RPMFILE_LICENSE = 1 << 7
QUERY = ('RPM\t%{NAME}.%{ARCH}\t%{FILEDIGESTALGO}\t%{SOURCERPM}\t%{LICENSE}\t%{EVR}\n'
         '[%{FILEMODES:perms}\t%{FILENAMES}\t%{FILEDIGESTS}\t%{FILELINKTOS}\t%{FILEFLAGS}\t%{LONGFILESIZES}\n]')
DIRECTORIES = ('/usr/share/doc/', '/usr/share/licenses/', '/usr/libexec/korsi/assets/',
               '/usr/share/qt6/wayland/protocols/')
NOTICE = re.compile(r'(?:^|[-_.])(?:copying|licen[sc]es?|copyright|notices?|ofl|legal|unlicense|patents)(?:$|[-_.])',
                    re.I)


def select(headers, rows):
    """Keep RPM %license declarations separate from filename matches."""
    selected = {}
    current = None
    for mode, path, sha, link, flags, size in headers:
        if mode == 'RPM':
            require(path in rows and path not in selected, f'Unexpected or repeated RPM: {path}')
            row = rows[path]
            require((sha, link, flags, size) == ('8', row['sourcerpm'], row['rpm_license'], row['evr']),
                    f'RPM header differs from the build record: {path}')
            current = selected[path] = {}
            continue
        require(current is not None, 'Missing package header')
        if mode.startswith('d'):
            continue
        if int(flags) & RPMFILE_LICENSE:
            reason = 'rpm_license'
        elif path.startswith(DIRECTORIES) and NOTICE.search(Path(path).name):
            reason = 'filename'
        else:
            continue
        require(path.startswith('/') and not path.startswith('//') and '..' not in Path(path).parts
                and str(Path(path)) == path and path not in current, f'Invalid or repeated notice path: {path}')
        if mode.startswith('l'):
            require(link and not sha, f'Missing notice link target: {path}')
            current[path] = {'reason': reason, 'symlink': link}
        else:
            require(mode.startswith('-') and not link and re.fullmatch('[a-f0-9]{64}', sha)
                    and 0 < int(size) <= 2 * 1024**2, f'Unexpected notice file: {path}')
            current[path] = {'reason': reason, 'sha256': sha, 'bytes': int(size)}
    require(selected.keys() == rows.keys(), 'Missing package header')
    return selected


def collect(stream, records, files):
    """Never extract archive paths. Store only verified regular bytes, named by digest."""
    seen = set()
    with tarfile.open(fileobj=stream, mode='r|', bufsize=256 * 1024) as archive:
        for item in archive:
            path = item.name.removeprefix('.')
            if path not in records:
                continue
            require(path not in seen, f'Duplicate archive entry: {path}')
            seen.add(path)
            record = records[path]
            if 'symlink' in record:
                require(item.issym() and item.linkname == record['symlink'], f'Notice link differs: {path}')
                continue
            require(item.isfile() and item.size == record['bytes'], f'Unexpected notice member: {path}')
            with archive.extractfile(item) as member:
                data = member.read()
            sha = hashlib.sha256(data).hexdigest()
            require(sha == record['sha256'], f'Notice digest differs: {path}')
            target = files / sha
            if not target.exists():
                with target.open('xb') as file:
                    file.write(data)
    require(seen == records.keys(), f'Missing notice files: {sorted(records.keys() - seen)}')


def read_rpm(path, row, records, files):
    with path.open('rb') as rpm:
        require(os.fstat(rpm.fileno()).st_size == int(row['rpm_bytes'])
                and hashlib.file_digest(rpm, 'sha256').hexdigest() == row['sha256'], f'RPM mismatch: {path}')
        if not records:
            return
        rpm.seek(0)
        with sp.Popen(['rpm2archive', '-n', '-'], env=ENV, stdin=rpm, stdout=sp.PIPE) as proc:
            with proc.stdout as stream:
                collect(stream, records, files)
                # Drain any tar padding before waiting for the producer.
                require(not stream.read().strip(b'\0'), f'Unexpected trailing data: {path}')
            require(proc.wait() == 0, f'Could not read the RPM payload: {path}')


def report(info, rows, selected):
    binaries = {}
    sources = defaultdict(list)
    present = set()
    for name, row in rows.items():
        source = row['sourcerpm']
        sources[source].append(name)
        if selected[name]:
            present.add(source)
        binaries[name] = {'source': source, 'license': row['rpm_license'], 'rpm_sha256': row['sha256'],
                          'notices': selected[name]}
    entries = [entry for notices in selected.values() for entry in notices.values()]
    unique = {entry['sha256']: entry['bytes'] for entry in entries if 'sha256' in entry}
    gaps = {source: sorted(names) for source, names in sources.items() if source not in present}
    summary = {'rpms': len(rows), 'rpms_with_entries': sum(bool(group) for group in selected.values()),
               'sources': len(sources), 'sources_without_entries': len(gaps),
               'rpm_license': sum(entry['reason'] == 'rpm_license' for entry in entries),
               'filename': sum(entry['reason'] == 'filename' for entry in entries),
               'symlinks': sum('symlink' in entry for entry in entries),
               'unique_files': len(unique), 'unique_bytes': sum(unique.values())}
    return {'inventory': info['inventory'], 'iso': info['iso'], 'korsi_key': info['korsi_key'],
            'summary': summary, 'sources_without_entries': gaps, 'binaries': binaries}


def fedora_records(index):
    """Verify the Fedora portion independently of the two locally signed RPMs."""
    records = {name: row for name, row in index['binaries'].items() if name not in LOCAL}
    require(hashlib.sha256(json.dumps(records, sort_keys=True).encode()).hexdigest() == PINS['fedora_notice_records'],
            'Unexpected Fedora notice records')
    return records


def write_index(out, filename, result):
    index = out / filename
    index.write_text(json.dumps(result, sort_keys=True, indent=2) + '\n')
    sums = [f'{digest(index)}  {filename}\n']
    for file in sorted((out / 'files').iterdir()):
        require(digest(file) == file.name, f'Changed notice: {file}')
        sums.append(f'{file.name}  files/{file.name}\n')
    (out / 'SHA256SUMS').write_text(''.join(sums))


def review(args):
    require(not args.out.exists() and not args.out.is_symlink(), 'Use a new output directory')
    info, payload = read_payload(args.media)
    rows = {row['name.arch']: row for row in payload}
    require(len(rows) == len(payload), 'Duplicate package in the inventory')
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=args.out.parent) as temp:
        scratch = Path(temp).resolve()
        (scratch / 'verify').mkdir()
        fingerprint, private = stage_korsi(args.signed, (args.app, args.runtime), scratch, scratch)
        require(fingerprint == info['korsi_key'] and private == info['korsi_packages'],
                'The Korsi signing key or packages differ from the installer')
        packages = {p.name: p for p in cached_packages(args.cache.resolve())}
        packages.update({Path(name).name: scratch / name for name in private})
        require(len(packages) == len(rows) and set(packages) == {Path(r['iso_path']).name for r in payload},
                'Signed RPM set differs from the installer')
        db = scratch / 'keys'
        run('rpmkeys', '--dbpath', db, '--import', key(args.cache, False))
        out = scratch / 'review'
        files = out / 'files'
        files.mkdir(parents=True)
        selected = {}
        for start in range(0, len(payload), 24):
            batch = payload[start:start + 24]
            paths = [packages[Path(r['iso_path']).name] for r in batch]
            selected.update(select(rpm_headers(paths, db, QUERY), {r['name.arch']: r for r in batch}))
            for path, row in zip(paths, batch, strict=True):
                read_rpm(path, row, selected[row['name.arch']], files)
        result = report(info, rows, selected)
        write_index(out, 'notices.json', result)
        out.rename(args.out)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cache', type=Path, default=DEFAULT_CACHE)
    parser.add_argument('--signed', type=Path, required=True, help='directory from sign-test')
    parser.add_argument('--app', type=Path, required=True, help='original unsigned application RPM')
    parser.add_argument('--runtime', type=Path, required=True, help='original unsigned Quickshell RPM')
    parser.add_argument('media', type=Path, help='installer build report directory')
    parser.add_argument('out', type=Path, help='new local review directory')
    args = parser.parse_args()
    try:
        require(os.geteuid() != 0, 'Collect notices as a regular user')
        result = review(args)
    except (OSError, ValueError, KeyError, csv.Error, sp.SubprocessError, tarfile.TarError) as error:
        parser.exit(1, f'Notice collection failed: {error}\n')
    print(json.dumps(result['summary'], indent=2))


if __name__ == '__main__':
    main()
