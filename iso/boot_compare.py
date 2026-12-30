"""Compare Fedora installer archive contents with signed RPM file digests and symlink targets."""
import argparse
from collections import Counter, defaultdict
import csv
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess as sp
import tempfile
from xml.etree import ElementTree as ET

from boot_inventory import INITRD, PINS, STAGE, boot_files, packages, read_candidates
from image import DEFAULT_CACHE, ENV, installer_media, rpm_headers, run
from inputs import REPO, digest, key, metadata, obtain, require, verify_signatures


def read(stream, size):
    data = stream.read(size)
    require(len(data) == size, 'Truncated archive')
    return data


def file_hash(stream, size):
    sha = hashlib.sha256()
    while size:
        block = read(stream, min(size, 1024**2))
        sha.update(block)
        size -= len(block)
    return 'file', sha.hexdigest()


def squashfs(stream):
    """Read unsquashfs -pf output for the pinned image. Never follow an archive link."""
    files, links, contents = [], {}, {}
    names = set()
    for line in stream:
        if line == b'#\n':
            break
        # The pseudo file escapes both spaces in firmware names and literal
        # backslashes in systemd unit names. Keep e.g. \x2d as four characters.
        fields = [re.sub(r'\\([\\ ])', r'\1', field) for field in
                  re.split(r'(?<!\\) ', line.decode().removesuffix('\n'))]
        name, kind, *args = fields
        path = '/' + name
        require(path not in names, f'Duplicate SquashFS path: {path}')
        names.add(path)
        if kind == 'D':
            continue
        if kind == 'R':
            require(len(args) == 7 and args[6] == '0', 'Unexpected SquashFS regular file')
            files.append((path, int(args[4]), int(args[5])))
        elif kind == 'S':
            require(len(args) == 5 and args[4], 'Expected a SquashFS symlink target')
            contents[path] = ('symlink', args[4])
        else:
            require(kind == 'L' and len(args) == 1, 'Unexpected SquashFS entry')
            links[path] = '/' + args[0]
    require(stream.readline() == b'# START OF DATA - DO NOT MODIFY\n' and stream.readline() == b'#\n',
            'Missing SquashFS data marker')
    position = 0
    for path, size, offset in files:
        require(size >= 0 and position == offset, f'Unexpected data offset: {path}')
        contents[path] = file_hash(stream, size)
        position += size
    require(not stream.read(1), 'Unexpected trailing SquashFS data')
    for path, original in links.items():
        require(original in contents, f'Unknown SquashFS hard link: {path}')
        contents[path] = contents[original]
    return contents


def initramfs(stream):
    """Read the pinned newc stream. Only one member of a hard-link group carries bytes."""
    contents, groups = {}, defaultdict(list)
    while True:
        header = read(stream, 110)
        require(re.fullmatch(rb'070701[0-9a-fA-F]{104}', header), 'Expected a newc header')
        ino, mode, _, _, links, _, size, major, minor, _, _, length, _ = (
            int(header[i:i + 8], 16) for i in range(6, 110, 8))
        require(1 <= length <= 4096, 'Invalid newc filename length')
        name = read(stream, length)
        require(name.endswith(b'\0'), 'Unterminated newc path')
        read(stream, -(110 + length) % 4)
        if name == b'TRAILER!!!\0':
            require(size == 0 and not stream.read(512).strip(b'\0') and not stream.read(1),
                    'Unexpected trailing initramfs data')
            break
        if stat.S_ISDIR(mode):
            require(size == 0, 'Unexpected newc directory data')
            continue
        path = '/' + name[:-1].decode()
        require(path not in contents, f'Duplicate newc path: {path}')
        if stat.S_ISREG(mode):
            contents[path] = file_hash(stream, size)
            if links > 1:
                groups[major, minor, ino].append((path, size, links))
        else:
            require(stat.S_ISLNK(mode) and links == 1 and 0 < size <= 4096, 'Unexpected newc entry')
            contents[path] = ('symlink', read(stream, size).decode())
        read(stream, -size % 4)
    for members in groups.values():
        payload = [name for name, size, _ in members if size]
        require(len(payload) <= 1 and all(n == len(members) for _, _, n in members), 'Invalid newc hard links')
        if payload:
            for name, _, _ in members:
                contents[name] = contents[payload[0]]
    return contents


def archive(media, spans, kind):
    with media.open('rb') as data:
        if kind == 'stage2':
            cmd = ['unsquashfs', '-quiet', '-no-xattrs', '-processors', '1', '-data-queue', '8', '-frag-queue', '8',
                   '-offset', str(spans[STAGE][0]), '-pf', '-', media]
            parse = squashfs
        else:
            data.seek(spans[INITRD][0])
            cmd = ['xz', '--single-stream', '-dc']
            parse = initramfs
        with sp.Popen(cmd, stdin=data, stdout=sp.PIPE, env=ENV) as proc:
            with proc.stdout:
                result = parse(proc.stdout)
            require(proc.wait() == 0, f'Error reading {kind}')
    return result


def candidates(cache, info, fetch):
    """Resolve only listed candidates. Missing RPMs are normal during an offline review."""
    require(fetch <= {row['rpm'] for row in info.values()}, 'Requested RPM is not a boot candidate')
    index = metadata(cache, False, primary_only=True)
    records = {}
    for node in packages(index['primary']):
        sha = node.findtext("{*}checksum[@type='sha256']")
        if sha not in info:
            continue
        row = info[sha]
        name = row['rpm']
        location = node.find('{*}location').attrib['href']
        require(location == f'Packages/{name[0].lower()}/{name}' and name not in records,
                f'Unexpected candidate location: {location}')
        records[name] = dict(row, sha256=sha, location=location, bytes=int(node.find('{*}size').attrib['package']))
    require(len(records) == len(info), 'Missing candidate package metadata')
    directory = cache / 'rpms'
    needed = sum(records[n]['bytes'] for n in fetch if not (directory / n).exists())
    if needed:
        require(shutil.disk_usage(directory).free >= needed + 64 * 1024**2, 'Insufficient space for requested RPMs')
    present = []
    for name, row in sorted(records.items()):
        path = directory / name
        if name in fetch or path.exists() or path.is_symlink():
            present.append(obtain(path, row, f"{REPO}/{row['location']}", name in fetch))
    public = key(cache, False)
    require(present, 'No candidate RPMs in the cache')
    verify_signatures(public, present)
    return records, headers(present, public, records)


def headers(paths, public, records):
    result = {}
    query = ('RPM\t%{NAME}-%{VERSION}-%{RELEASE}.%{ARCH}.rpm\t%{FILEDIGESTALGO}\t%{SOURCERPM}\n'
             '[%{FILEMODES:perms}\t%{FILENAMES}\t%{FILEDIGESTS}\t%{FILELINKTOS}\n]')
    with tempfile.TemporaryDirectory() as db:
        run('rpmkeys', '--dbpath', db, '--import', public)
        for first in range(0, len(paths), 24):
            batch = paths[first:first + 24]
            name = None
            for mode, path, sha, target in rpm_headers(batch, db, query):
                if mode == 'RPM':
                    name = path
                    require(name in records and name not in result and sha == '8' and target == records[name]['source'],
                            f'Unexpected candidate RPM header: {name}')
                    result[name] = {}
                elif mode.startswith(('-', 'l')):
                    require(name and path not in result[name], f'Invalid file record: {path}')
                    if mode.startswith('l'):
                        result[name][path] = ('symlink', target) if target else None
                    else:
                        require(not sha or re.fullmatch('[a-f0-9]{64}', sha), f'Unexpected digest: {path}')
                        result[name][path] = ('file', sha) if sha else None
    require(result.keys() == {p.name for p in paths}, 'Missing candidate RPM header')
    return result


def compare(table, out, contents, signed):
    totals = Counter()
    firmware = Counter()
    matched = Counter()
    with table.open(encoding='utf-8', newline='') as source, out.open('x', encoding='utf-8', newline='') as dest:
        writer = csv.writer(dest, delimiter='\t', lineterminator='\n')
        writer.writerow(['path', 'type', 'sha256_or_link', 'rpm_path', 'matches', 'different', 'no_digest', 'uncached'])
        for row in csv.DictReader(source, delimiter='\t'):
            path, lookup = row['path'], row['rpm_path']
            require(path in contents and contents[path][0] == row['type'], f'Unexpected archive entry: {path}')
            actual = contents.pop(path)
            same, different, unknown, missing = [], [], [], []
            for name in row['candidate_rpms'].split():
                if name not in signed:
                    missing.append(name)
                elif signed[name].get(lookup) is None:
                    unknown.append(name)
                elif signed[name][lookup] == actual:
                    same.append(name)
                else:
                    different.append(name)
            matched.update(same)
            writer.writerow([path, *actual, lookup, *(' '.join(items) for items in (same, different, unknown, missing))])
            if same:
                status = actual[0] + '_match'
            elif missing or unknown:
                status = 'incomplete'
            elif different:
                status = 'different'
            else:
                status = 'unlisted'
            totals[status] += 1
            if path.startswith('/usr/lib/firmware/'):
                firmware[status] += 1
    require(not contents, 'Unexpected extra archive files')
    return {'paths': sum(totals.values()), 'results': totals, 'firmware': firmware,
            'matched_paths_by_rpm': matched, 'sha256': digest(out)}


def review(args):
    require(not args.out.exists() and not args.out.is_symlink(), 'Use a new output directory')
    info = read_candidates(args.inventory)
    cache = args.cache.resolve()
    media = installer_media(cache, args.previous_media).resolve()
    _, spans = boot_files(media)
    records, signed = candidates(cache, info, set(args.fetch))
    missing = {name: row['bytes'] for name, row in records.items() if name not in signed}
    summary = {'verified_rpms': len(signed), 'missing_rpms': len(missing), 'missing_bytes': sum(missing.values())}
    report = {'inventory': PINS['inventory'], 'summary': summary, 'missing': missing, 'archives': {}}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=args.out.parent) as temp:
        pending = Path(temp) / 'reports'
        pending.mkdir()
        for kind in ('stage2', 'initramfs'):
            contents = archive(media, spans, kind)
            name = f'{kind}.tsv'
            report['archives'][kind] = compare(args.inventory / name, pending / name, contents, signed)
        (pending / 'comparison.json').write_text(json.dumps(report, indent=2, sort_keys=True) + '\n')
        pending.rename(args.out)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cache', type=Path, default=DEFAULT_CACHE)
    parser.add_argument('--previous-media', type=Path, help='use the pinned 0.4 lab ISO instead of the netinst')
    parser.add_argument('--fetch', action='append', default=[], metavar='NAME.rpm',
                        help='allow this missing candidate RPM download (repeatable)')
    parser.add_argument('inventory', type=Path, help='directory produced by boot_inventory.py')
    parser.add_argument('out', type=Path, help='new local report directory')
    args = parser.parse_args()
    try:
        require(os.geteuid() != 0, 'Compare boot files as a regular user')
        report = review(args)
        print(json.dumps({**report['summary'], **{k: v['results'] for k, v in report['archives'].items()}}, indent=2))
    except (OSError, ValueError, KeyError, ET.ParseError, sp.SubprocessError) as error:
        parser.exit(1, f'Boot file comparison failed: {error}\n')


if __name__ == '__main__':
    main()
