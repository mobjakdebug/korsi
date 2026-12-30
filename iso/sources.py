"""Match the offline installer payload to source RPMs. Network access is opt-in."""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess as sp
import sys
import tempfile
from xml.etree import ElementTree as ET

from boot_inventory import read_candidates
from image import ARCH, DEFAULT_CACHE, RELEASE, REPORT_FIELDS, SETTINGS
from inputs import digest, key, obtain, require, verify_signatures


PINS = SETTINGS['sources']
REPO = 'Everything/source/tree'
LOCAL = {f'korsi.{ARCH}': 'app', f'korsi-quickshell.{ARCH}': 'runtime'}
LOCK = 'installer-sources.lock'
COMBINED_LOCK = 'installer-and-boot-sources.lock'


def read_payload(media):
    """Bind the source names to the verified Fedora rows and both local build records."""
    info = json.loads((media / 'buildinfo.json').read_text())
    require(info['fedora_packages'] == SETTINGS['lock'] and info['fedora'] == RELEASE
            and info['architecture'] == ARCH, 'Unexpected installer build')
    with (media / 'packages.tsv').open(encoding='utf-8', newline='') as data:
        reader = csv.DictReader(data, delimiter='\t', strict=True)
        require(reader.fieldnames == list(REPORT_FIELDS), 'Unexpected packages.tsv columns')
        rows = list(reader)
    fedora, local = [], {}
    inventory = []
    for row in rows:
        require(None not in row and all(row.values()), 'Incomplete package record')
        name, evr = row['name.arch'], row['evr']
        inventory.append(f'{name} {evr}\n')
        if name in LOCAL:
            package = name.split('.')[0]
            require(re.fullmatch(r'[0-9][A-Za-z0-9.~+_-]*', evr), 'Unexpected local RPM version')
            base = f'{package}-{evr}'
            path = f'Packages/k/{base}.{ARCH}.rpm'
            require(name not in local and row['iso_path'] == path and row['sourcerpm'] == f'{base}.src.rpm'
                    and row['sha256'] == info['korsi_packages'][path]['signed'], 'Unexpected local RPM record')
            local[name] = row
        else:
            fedora.append('\t'.join(row.values()) + '\n')
    require(local.keys() == LOCAL.keys() and len(info['korsi_packages']) == len(LOCAL), 'Missing local RPM')
    require(hashlib.sha256(''.join(fedora).encode()).hexdigest() == PINS['fedora_rows'],
            'Fedora package rows differ from the pinned RPM headers')
    expected = ''.join(inventory).encode()
    require((media / 'packages.txt').read_bytes() == expected and
            hashlib.sha256(expected).hexdigest() == info['inventory'], 'Mismatched package inventory')
    return info, rows


def source_lock(stream, wanted):
    """Stream Fedora primary XML without keeping descriptions or unrelated packages."""
    found = {}
    for _, item in ET.iterparse(stream):
        if item.tag.rsplit('}', 1)[-1] != 'package':
            continue
        location = item.find('{*}location').attrib['href']
        name = Path(location).name
        if name in wanted:
            checksum = item.find('{*}checksum')
            size = int(item.find('{*}size').attrib['package'])
            require(name not in found and item.findtext('{*}arch') == 'src' and name.endswith('.src.rpm')
                    and location == f'Packages/{name[0].lower()}/{name}' and size > 0
                    and checksum.get('type') == 'sha256' and re.fullmatch('[0-9a-f]{64}', checksum.text or ''),
                    f'Unexpected or duplicate source entry: {name}')
            found[name] = f'{checksum.text} {size} {location}\n'
        item.clear()
    require(found.keys() == wanted, f'Missing Fedora source entries: {sorted(wanted - found.keys())}')
    return ''.join(sorted(found.values())).encode()


def plan(cache, wanted, fetch_index, *, with_candidates=False):
    lock = cache / (COMBINED_LOCK if with_candidates else LOCK)
    if lock.exists():
        data = lock.read_bytes()
    else:
        root = cache / 'fedora-source'
        index = obtain(root / 'repodata/repomd.xml', PINS['repo'], f'{REPO}/repodata/repomd.xml', fetch_index)
        primary = ET.parse(index).find("{*}data[@type='primary']")
        sha = primary.findtext("{*}checksum[@type='sha256']")
        location = primary.find('{*}location').attrib['href']
        require(location == f'repodata/{sha}-primary.xml.zst', 'Unexpected source index location')
        spec = {'sha256': sha, 'bytes': int(primary.findtext('{*}size'))}
        path = obtain(root / location, spec, f'{REPO}/{location}', fetch_index)
        with sp.Popen(['zstd', '-dc', path], stdout=sp.PIPE) as process:
            with process.stdout:
                data = source_lock(process.stdout, wanted)
            require(process.wait() == 0, 'Invalid compressed source index')
    expected = PINS['with_boot_candidates' if with_candidates else 'lock']
    require(hashlib.sha256(data).hexdigest() == expected, 'Unexpected Fedora source lock')
    files = {}
    for line in data.decode().splitlines():
        sha, size, location = line.split()
        files[Path(location).name] = {'location': location, 'bytes': int(size), 'sha256': sha}
    require(files.keys() == wanted, 'Source lock does not match the installer')
    if not lock.exists():
        with tempfile.TemporaryDirectory(dir=cache) as work:
            pending = Path(work) / lock.name
            pending.write_bytes(data)
            pending.replace(lock)
    return files


def local_source(folder, row, package):
    name = row['sourcerpm']
    if folder is None:
        return {'origin': 'local', 'status': 'missing'}
    kind = LOCAL[row['name.arch']]
    build = json.loads((folder / 'buildinfo.json').read_text())
    hashes = build['packages'][kind]['rpms']
    binary = Path(row['iso_path']).name
    for filename in (binary, name):
        path = folder / filename
        require(path.is_file() and not path.is_symlink() and digest(path) == hashes[filename],
                f'Local build mismatch: {filename}')
    require(hashes[binary] == package['unsigned'], f'Different unsigned binary: {binary}')
    return {'origin': 'local', 'status': 'build record matched', 'sha256': hashes[name],
            'bytes': (folder / name).stat().st_size}


def fedora_sources(cache, files, fetch, fetch_index):
    require(fetch <= files.keys(), f'Unknown source RPMs: {sorted(fetch - files.keys())}')
    directory = cache / 'srpms'
    needed = sum(files[name]['bytes'] for name in fetch if not (directory / name).exists())
    if needed:
        require(shutil.disk_usage(directory if directory.exists() else cache).free >= needed + 64 * 1024**2,
                f'Insufficient space for {needed} bytes of requested source RPMs and 64 MiB reserve')
    if fetch_index:
        key(cache, True)
    present, result = [], {}
    for name, spec in sorted(files.items()):
        path = directory / name
        available = path.exists() or path.is_symlink() or name in fetch
        if available:
            present.append(obtain(path, spec, f"{REPO}/{spec['location']}", name in fetch))
        result[name] = dict(spec, origin='fedora', status='signature verified' if available else 'missing')
    if present:
        verify_signatures(key(cache, False), present)
    return result


def review(args):
    require(not (args.boot_inventory and args.fetch_all), 'Use individual --fetch names with --boot-inventory')
    info, rows = read_payload(args.media)
    local = {}
    for row in rows:
        if row['name.arch'] in LOCAL:
            folder = getattr(args, LOCAL[row['name.arch']])
            local[row['sourcerpm']] = local_source(folder, row, info['korsi_packages'][row['iso_path']])
    wanted = {row['sourcerpm'] for row in rows if row['name.arch'] not in LOCAL}
    candidates = read_candidates(args.boot_inventory) if args.boot_inventory else {}
    possible = {row['source'] for row in candidates.values()}
    files = plan(args.cache, wanted | possible, args.fetch_index, with_candidates=bool(candidates))
    fetch = set(files) if args.fetch_all else set(args.fetch)
    fedora = fedora_sources(args.cache, files, fetch, args.fetch_index)
    sources = {**fedora, **local}
    for row in rows:
        record = sources[row['sourcerpm']]
        record.setdefault('binaries', {})[row['name.arch']] = row['rpm_license']
    missing = [r for r in fedora.values() if r['status'] == 'missing']
    report = {'scope': 'installer payload RPMs only', 'iso_sha256': info['iso'], 'binary_count': len(rows),
              'fedora': {'count': len(files), 'bytes': sum(r['bytes'] for r in files.values()),
                         'missing': len(missing), 'missing_bytes': sum(r['bytes'] for r in missing)},
              'local': {'count': len(local), 'missing': sum(r['status'] == 'missing' for r in local.values())},
              'sources': sources}
    if candidates:
        # A path in an archive may have several candidates, or a locally changed file.
        # Keep these leads separate from the binaries actually present on the ISO.
        for row in candidates.values():
            sources[row['source']].setdefault('boot_candidates', {})[row['rpm']] = row['license']
        extra = possible - wanted
        report['scope'] = 'installer payload RPMs and possible owners of boot archive paths'
        report['boot_candidates'] = {'inventory': SETTINGS['boot']['inventory'], 'rpms': len(candidates),
                                     'sources': len(possible), 'additional_sources': len(extra),
                                     'additional_bytes': sum(files[name]['bytes'] for name in extra)}
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('media', type=Path, help='installer output directory containing the three build reports')
    parser.add_argument('--cache', type=Path, default=DEFAULT_CACHE)
    parser.add_argument('--app', type=Path, help='application RPM and SRPM build directory')
    parser.add_argument('--runtime', type=Path, help='private runtime RPM and SRPM build directory')
    parser.add_argument('--boot-inventory', type=Path, help='include possible sources from boot_inventory.py')
    parser.add_argument('--fetch-index', action='store_true', help='download missing source metadata and Fedora key')
    choice = parser.add_mutually_exclusive_group()
    choice.add_argument('--fetch', action='append', default=[], metavar='NAME.src.rpm',
                        help='fetch only this missing Fedora source RPM (repeatable)')
    choice.add_argument('--fetch-all', action='store_true', help='fetch all missing Fedora payload sources')
    parser.add_argument('--require-complete', action='store_true', help='exit 2 after reporting any missing sources')
    args = parser.parse_args()
    try:
        require(os.geteuid() != 0, 'Review source RPMs as a regular user')
        report = review(args)
    except (OSError, ValueError, KeyError, csv.Error, ET.ParseError, sp.SubprocessError) as error:
        parser.exit(1, f'Source review failed: {error}\n')
    print(json.dumps(report, indent=2, sort_keys=True))
    if args.require_complete and (report['fedora']['missing'] or report['local']['missing']):
        sys.exit(2)


if __name__ == '__main__':
    main()
