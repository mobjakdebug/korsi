"""Inventory the pinned Fedora boot files and installer archives without mounting or extracting them."""
import argparse
from collections import defaultdict
import csv
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess as sp
import tempfile
from xml.etree import ElementTree as ET

from image import (ARCH, DEFAULT_CACHE, ENV, FEDORA_FILES, REPO_LOCK, SETTINGS, installer_media,
                   output, parse_lock, rpm_headers, run)
from inputs import REPO, check, digest, key, metadata, obtain, require, verify_signatures


PINS = SETTINGS['boot']
STAGE = 'images/install.img'
INITRD = 'images/pxeboot/initrd.img'
# Fedora uses the CD build of GRUB on the ISO and a different binary on disk.
MATCHES = {
    'kernel-core-7.2.11-300.fc45.x86_64.rpm': {
        'images/pxeboot/vmlinuz': '/lib/modules/7.2.11-300.fc45.x86_64/vmlinuz'},
    'shim-x64-16.1-7.x86_64.rpm': {
        'EFI/BOOT/BOOTX64.EFI': '/usr/lib/efi/shim/16.1-7/EFI/BOOT/BOOTX64.EFI',
        'EFI/BOOT/mmx64.efi': '/usr/lib/efi/shim/16.1-7/EFI/fedora/mmx64.efi'},
    Path(PINS['cdboot']['location']).name: {
        'EFI/BOOT/grubx64.efi': '/usr/lib/efi/grub2/1:2.12-81.fc45/EFI/fedora/gcdx64.efi',
        'EFI/BOOT/fonts/unicode.pf2': '/boot/grub2/fonts/unicode.pf2'},
}


def extents(layout, length):
    found = {}
    for line in layout.splitlines():
        match = re.fullmatch(r"File data lba:\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*, '/(.+)'", line)
        if not match or match[5] not in FEDORA_FILES:
            continue
        part, lba, blocks, size = map(int, match.groups()[:4])
        name = match[5]
        require(part == 0 and name not in found and size > 0 and (size + 2047) // 2048 == blocks
                and (lba + blocks) * 2048 <= length, f'Invalid or split boot file: {name}')
        found[name] = (lba * 2048, size)
    require(found.keys() == set(FEDORA_FILES), 'Expected all pinned Fedora boot files')
    return found


def boot_files(media):
    listing = output('xorriso', '-abort_on', 'FAILURE', '-indev', media, '-find', '/', '-type', 'f',
                     '-exec', 'report_lba', '--', stderr=sp.PIPE)
    spans = extents(listing, media.stat().st_size)
    files = {}
    with media.open('rb') as data:
        for name, (offset, size) in sorted(spans.items()):
            data.seek(offset)
            sha = hashlib.sha256()
            remaining = size
            while remaining:
                block = data.read(min(remaining, 1024**2))
                require(block, f'Truncated file: {name}')
                sha.update(block)
                remaining -= len(block)
            files[name] = {'bytes': size, 'sha256': sha.hexdigest()}
    record = ''.join(f"{row['sha256']} {row['bytes']} {name}\n" for name, row in files.items())
    require(hashlib.sha256(record.encode()).hexdigest() == PINS['files'], 'Unexpected Fedora boot file digests')
    return files, spans


def match_boot_rpms(cache, files, fetch_cdboot):
    """Match media contents to exact paths and SHA-256 digests in signed RPM headers."""
    plan = parse_lock((cache / REPO_LOCK).read_bytes())
    public = key(cache, False)
    paths = []
    for name in MATCHES:
        path = cache / 'rpms' / name
        if name == Path(PINS['cdboot']['location']).name:
            obtain(path, PINS['cdboot'], f"{REPO}/{PINS['cdboot']['location']}", fetch_cdboot)
        else:
            check(path, plan[name])
        paths.append(path)
    verify_signatures(public, paths)
    with tempfile.TemporaryDirectory() as db:
        run('rpmkeys', '--dbpath', db, '--import', public)
        for path in paths:
            (source, license_, algorithm), = rpm_headers([path], db, '%{SOURCERPM}\t%{LICENSE}\t%{FILEDIGESTALGO}\n')
            require(algorithm == '8' and source.endswith('.src.rpm'), f'Unexpected RPM header: {path.name}')
            rows = rpm_headers([path], db, '[%{FILENAMES}\t%{FILEDIGESTS}\n]')
            for name, filename in MATCHES[path.name].items():
                require([sha for item, sha in rows if item == filename] == [files[name]['sha256']],
                        f'No unique matching file digest for {name} in {path.name}')
                files[name]['rpm_match'] = {'rpm': path.name, 'file': filename, 'source': source, 'license': license_}


def file_list(kind, listing):
    """Keep regular files and symlinks, including names with spaces. Never resolve links."""
    paths = {}
    for line in listing.splitlines():
        if line.startswith('d'):
            continue
        fields = line.split(maxsplit=5 if kind == 'stage2' else 8)
        require(line.startswith(('-', 'l')) and len(fields) == (6 if kind == 'stage2' else 9),
                f'Unexpected {kind} listing format')
        name = fields[-1]
        if kind == 'stage2':
            require(name.startswith('squashfs-root/'), 'Missing SquashFS prefix')
            name = name.removeprefix('squashfs-root/')
        if line.startswith('l'):
            name, _, target = name.partition(' -> ')
            require(target, 'Missing symlink destination')
            if name == 'lib':
                require(target == 'usr/lib', 'Unexpected /lib symlink')
        require(name and name not in paths and not Path(name).is_absolute() and '..' not in Path(name).parts
                and '\t' not in name, f'Invalid or duplicate {kind} path')
        paths[name] = line[0]
    data = ''.join(f'{paths[n]} {n}\n' for n in sorted(paths)).encode()
    require(hashlib.sha256(data).hexdigest() == PINS[kind], f'Unexpected {kind} inventory')
    return paths


def archives(media, spans):
    # Read the pinned SquashFS and single XZ stream in place. The kernel follows
    # the compressed cpio archive in the ISO; xz must stop at the first stream.
    stage = output('unsquashfs', '-offset', str(spans[STAGE][0]), '-processors', '1', '-ll', media)
    with media.open('rb') as data:
        data.seek(spans[INITRD][0])
        with sp.Popen(['xz', '--single-stream', '-dc'], stdin=data, stdout=sp.PIPE, env=ENV) as proc:
            with proc.stdout:
                ram = output('cpio', '--quiet', '-itv', '--numeric-uid-gid', stdin=proc.stdout)
            require(proc.wait() == 0, 'Invalid initramfs stream')
    return {'stage2': file_list('stage2', stage), 'initramfs': file_list('initramfs', ram)}


def packages(path):
    with sp.Popen(['zstd', '-dc', path], stdout=sp.PIPE) as proc:
        with proc.stdout:
            for _, item in ET.iterparse(proc.stdout):
                if item.tag.endswith('}package'):
                    yield item
                    item.clear()
        require(proc.wait() == 0, 'Invalid compressed Fedora metadata')


def candidates(index, names):
    """Release paths are review leads only. One file can occur in multiple packages."""
    matches = defaultdict(set)
    for item in packages(index['filelists']):
        if item.get('arch') not in (ARCH, 'noarch'):
            continue
        for entry in item.findall('{*}file'):
            if entry.get('type', 'file') == 'file' and entry.text in names:
                matches[entry.text].add(item.attrib['pkgid'])
    wanted = {sha for ids in matches.values() for sha in ids}
    info = {}
    for item in packages(index['primary']):
        sha = item.findtext("{*}checksum[@type='sha256']")
        if sha in wanted:
            require(sha not in info, 'Ambiguous candidate checksum')
            info[sha] = {'rpm': Path(item.find('{*}location').attrib['href']).name,
                         'license': item.findtext('{*}format/{*}license'),
                         'source': item.findtext('{*}format/{*}sourcerpm')}
    require(info.keys() == wanted, 'Missing candidate in the primary index')
    return matches, info


def write_report(out, files, contents, index):
    names = {'/' + name for archive in contents.values() for name in archive}
    # Both pinned archives use lib -> usr/lib. Some kernel and firmware RPMs
    # record /lib paths. Only fall back when no exact candidate exists.
    aliases = {name: name.removeprefix('/usr') for name in names
               if name.startswith(('/usr/lib/modules/', '/usr/lib/firmware/'))}
    names.update(aliases.values())
    matches, info = candidates(index, names)
    report = {'scope': 'Fedora boot inputs only; archive paths suggest candidates, not verified ownership',
              'files': files, 'archives': {}, 'candidate_rpms': info}
    out.mkdir(parents=True)
    for kind, archive in contents.items():
        table = out / f'{kind}.tsv'
        counts = {'paths': len(archive), 'unmatched': 0, 'multiple': 0, 'via_lib': 0}
        with table.open('x', encoding='utf-8', newline='') as data:
            writer = csv.writer(data, delimiter='\t', lineterminator='\n')
            writer.writerow(['path', 'type', 'rpm_path', 'candidate_rpms'])
            for name, tag in sorted(archive.items()):
                path = '/' + name
                candidate = path
                if path not in matches and path in aliases and archive.get('lib') == 'l' and aliases[path] in matches:
                    candidate = aliases[path]
                    counts['via_lib'] += 1
                rpms = sorted(info[sha]['rpm'] for sha in matches.get(candidate, ()))
                counts['unmatched'] += not rpms
                counts['multiple'] += len(rpms) > 1
                writer.writerow([path, 'file' if tag == '-' else 'symlink', candidate if rpms else '', ' '.join(rpms)])
        report['archives'][kind] = dict(counts, sha256=digest(table))
    (out / 'boot.json').write_text(json.dumps(report, sort_keys=True, indent=2) + '\n')
    return report['archives']


def read_candidates(folder):
    """Only use archive tables from the pinned Fedora boot files and release metadata."""
    path = folder / 'boot.json'
    require(digest(path) == PINS['inventory'], 'Expected the pinned boot inventory')
    report = json.loads(path.read_text())
    for kind, meta in report['archives'].items():
        require(digest(folder / f'{kind}.tsv') == meta['sha256'], f'Changed {kind} inventory')
    return report['candidate_rpms']


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cache', type=Path, default=DEFAULT_CACHE)
    parser.add_argument('--previous-media', type=Path, help='use the pinned 0.4 lab ISO instead of the netinst')
    parser.add_argument('--fetch-cdboot', action='store_true', help='allow one missing Fedora GRUB CD RPM download')
    parser.add_argument('out', type=Path, help='new local report directory')
    args = parser.parse_args()
    try:
        require(os.geteuid() != 0, 'Review boot files as a regular user')
        require(not args.out.exists() and not args.out.is_symlink(), 'Use a new output directory')
        cache = args.cache.resolve()
        index = metadata(cache, False)
        media = installer_media(cache, args.previous_media).resolve()
        files, spans = boot_files(media)
        match_boot_rpms(cache, files, args.fetch_cdboot)
        print(json.dumps(write_report(args.out, files, archives(media, spans), index), indent=2))
    except (OSError, ValueError, KeyError, ET.ParseError, sp.SubprocessError) as error:
        parser.exit(1, f'Boot inventory failed: {error}\n')


if __name__ == '__main__':
    main()
