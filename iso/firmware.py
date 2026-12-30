"""Look up installer firmware names in WHENCE and price the RPMs absent from the offline payload."""
import argparse
from collections import Counter, defaultdict
import csv
import hashlib
import json
from pathlib import Path
import re
import shlex
import subprocess as sp
from xml.etree import ElementTree as ET

from boot_inventory import PINS, packages
from image import DEFAULT_CACHE
from inputs import metadata, require
from notices import fedora_records


PREFIX = '/usr/lib/firmware/'
COMPRESSION = ('.xz', '.zst')


def firmware_rows(table, expected):
    """Pin the parts of boot_compare's output that stay fixed as more RPMs become available."""
    rows = {}
    digest = hashlib.sha256()
    with table.open(encoding='utf-8', newline='') as data:
        for row in csv.DictReader(data, delimiter='\t', strict=True):
            path = row['path']
            if not path.startswith(PREFIX):
                continue
            kind, value = row['type'], row['sha256_or_link']
            names = sorted(name for k in ('matches', 'different', 'no_digest', 'uncached') for name in row[k].split())
            require(path not in rows and len(set(names)) == len(names), f'Duplicate firmware record: {path}')
            lookup = row['rpm_path']
            digest.update(f"{path}\t{kind}\t{value}\t{lookup}\t{' '.join(names)}\n".encode())
            rows[path] = {'type': kind, 'sha256_or_link': value, 'rpm_path': lookup, 'candidates': names}
    require(digest.hexdigest() == expected, f'Unexpected firmware records: {table}')
    return rows


def whence(text):
    """Keep every declaration in its original section. A section may give several licenses."""
    entries = defaultdict(list)
    sections = {}
    start = None
    for number, line in enumerate(text.splitlines(), 1):
        if re.fullmatch(r'-{10,}', line):
            start = None
            continue
        field, _, value = line.partition(':')
        if field == 'Driver':
            if start is None:
                start = number
                sections[start] = {'drivers': [], 'terms': []}
            sections[start]['drivers'].append(number)
        elif field in ('License', 'Licence'):
            require(start and value.strip(), f'Unexpected license line {number}')
            match = re.search(r'\bSee (.+?) for details\b', value)
            files = re.split(', | and ', match[1]) if match else []
            sections[start]['terms'].append({'line': number, 'references': files})
        elif field in ('File', 'RawFile', 'Link'):
            parts = shlex.split(value)
            require(start and (len(parts) == 3 and parts[1] == '->' if field == 'Link' else len(parts) == 1),
                    f'Unexpected {field} line {number}')
            record = {'kind': field, 'line': number, 'section': start}
            if field == 'Link':
                record['target'] = parts[2]
            entries[parts[0]].append(record)
    require(sections and entries, 'Empty WHENCE')
    return sections, entries


def notice_bytes(directory, record):
    sha = record['sha256']
    path = directory / 'files' / sha
    require(path.is_file() and not path.is_symlink() and path.stat().st_size == record['bytes'],
            f'Missing or invalid firmware notice: {sha}')
    data = path.read_bytes()
    require(hashlib.sha256(data).hexdigest() == sha, f'Changed firmware notice: {sha}')
    return data


def references(directory, payload):
    manifest = payload['linux-firmware-whence.noarch']['notices']['/usr/share/licenses/linux-firmware-whence/WHENCE']
    sections, entries = whence(notice_bytes(directory, manifest).decode())
    notices = payload['linux-firmware.noarch']['notices']
    names = {name for section in sections.values() for term in section['terms'] for name in term['references']}
    verified = {}
    for name in sorted(names):
        record = notices.get('/usr/share/licenses/linux-firmware/' + name)
        if record and 'sha256' in record:
            notice_bytes(directory, record)
            verified[name] = record['sha256']
    return {'sha256': manifest['sha256'], 'sections': sections, 'references': verified,
            'unresolved_references': sorted(names - verified.keys())}, entries


def lookup(name, row, entries):
    """Compare literal spellings before allowing one compression suffix. Never resolve a symlink."""
    suffix = Path(name).suffix
    options = [(name, '')]
    if suffix in COMPRESSION:
        options.append((name.removesuffix(suffix), suffix))
    found = [dict(record, name=key, suffix=ext) for key, ext in options for record in entries.get(key, [])]
    if not found:
        return 'unlisted', found
    if len(found) > 1:
        return 'ambiguous_name', found
    record = found[0]
    kind, ext = record['kind'], record['suffix']
    if (kind == 'Link') != (row['type'] == 'symlink'):
        return 'different_type', found
    if kind == 'Link' and row['sha256_or_link'] != record['target'] + ext:
        return 'different_target', found
    if kind == 'RawFile' and ext:
        return 'compressed_raw_file', found
    return 'listed', found


def annotate(rows, entries, sections):
    counts, terms = Counter(), Counter()
    for path, row in rows.items():
        status, found = lookup(path.removeprefix(PREFIX), row, entries)
        row.update(status=status, whence=found)
        counts[status] += 1
        if len(found) == 1:
            size = len(sections[found[0]['section']]['terms'])
            terms['multiple' if size > 1 else 'single' if size else 'none'] += 1
    return {'paths': len(rows), 'names': counts, 'section_terms_for_unique_names': terms,
            'without_rpm_candidate': sum(not row['candidates'] for row in rows.values())}


def package_sizes(primary, wanted, payload):
    result = {}
    for node in packages(primary):
        name = node.find('{*}location').attrib['href'].rsplit('/', 1)[-1]
        if name not in wanted:
            continue
        require(name not in result, f'Duplicate firmware RPM: {name}')
        sha = node.findtext("{*}checksum[@type='sha256']")
        identity = node.findtext('{*}name') + '.' + node.findtext('{*}arch')
        size = node.find('{*}size').attrib
        result[name] = {'sha256': sha, 'bytes': int(size['package']), 'installed_bytes': int(size['installed']),
                        'in_payload': identity in payload and payload[identity]['rpm_sha256'] == sha}
    require(result.keys() == wanted, 'Firmware RPM missing from the release index')
    absent = [row for row in result.values() if not row['in_payload']]
    return {'candidates': len(result), 'absent': len(absent), 'rpm_bytes': sum(row['bytes'] for row in absent),
            'installed_bytes': sum(row['installed_bytes'] for row in absent)}, result


def review(cache, comparison, notices):
    payload = fedora_records(json.loads((notices / 'notices.json').read_bytes()))
    manifest, entries = references(notices, payload)
    summary, archives, wanted = {}, {}, set()
    for kind, expected in PINS['firmware'].items():
        rows = firmware_rows(comparison / f'{kind}.tsv', expected)
        summary[kind] = annotate(rows, entries, manifest['sections'])
        wanted.update(name for row in rows.values() for name in row['candidates'])
        archives[kind] = rows
    primary = metadata(cache, False, primary_only=True)['primary']
    summary['packages'], rpms = package_sizes(primary, wanted, payload)
    return {'summary': summary, 'whence': manifest, 'rpms': rpms, 'archives': archives}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cache', type=Path, default=DEFAULT_CACHE, help='pinned Fedora release metadata')
    parser.add_argument('comparison', type=Path, help='output directory from boot_compare.py')
    parser.add_argument('notices', type=Path, help='output directory from notices.py')
    args = parser.parse_args()
    try:
        print(json.dumps(review(args.cache, args.comparison, args.notices), indent=2, sort_keys=True))
    except (KeyError, OSError, ValueError, TypeError, csv.Error, sp.SubprocessError, ET.ParseError) as error:
        parser.exit(1, f'Firmware review failed: {error}\n')
