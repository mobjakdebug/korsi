"""Rebuild the three OpenFWWF files and compare the Fedora RPM and installer archive records."""
import argparse
import csv
import json
import os
from pathlib import Path
import shutil
import subprocess as sp
import tarfile
import tempfile

from boot_compare import headers
from boot_inventory import PINS
from buildenv import extract_root, offline_sandbox, unpack
from image import DEFAULT_CACHE
from inputs import PINS as FEDORA, REPO, check, digest, key, obtain, parse_lock, require, verify_signatures
from sources import REPO as SOURCE_REPO


PACKAGES = PINS['openfwwf']
BUILDER = {'filesystem', 'bash', 'make', 'sed', 'coreutils', 'gcc', 'gcc-c++', 'glibc', 'glibc-devel',
           'gmp', 'libacl', 'libattr', 'libgcc', 'libmpc', 'libselinux', 'libzstd', 'mpfr', 'ncurses-libs',
           'pcre2', 'zlib-ng-compat'}
FIRMWARE = {'/lib/firmware/b43-open/' + name for name in ('b0g0bsinitvals5.fw', 'b0g0initvals5.fw', 'ucode5.fw')}
CONFIG = '/usr/lib/modprobe.d/openfwwf.conf'
NOTICES = {'/usr/share/licenses/b43-openfwwf/' + name for name in ('COPYING', 'LICENSE')}
DOC = '/usr/share/doc/b43-openfwwf/README.openfwwf'
RUNTIME = FIRMWARE | NOTICES | {CONFIG}
ARCHIVES = {'stage2': {('/usr' + name if name in FIRMWARE else name): name for name in RUNTIME},
            'initramfs': {CONFIG: CONFIG}}


def inputs(cache, fetch):
    public = key(cache, False)
    locked = parse_lock('builder', (cache / 'builder.lock').read_bytes())
    tools = {}
    for name, spec in locked.items():
        package = name.rsplit('-', 2)[0]
        if package in BUILDER:
            require(package not in tools, f'Duplicate builder input: {package}')
            tools[package] = cache / 'rpms' / name
            check(tools[package], spec)
    require(tools.keys() == BUILDER, 'Incomplete Fedora toolchain')
    packages = {}
    for role, spec in PACKAGES.items():
        folder, repo = ('srpms', SOURCE_REPO) if role == 'source' else ('rpms', REPO)
        path = cache / folder / Path(spec['location']).name
        packages[role] = obtain(path, spec, f"{repo}/{spec['location']}", fetch)
    verify_signatures(public, [*tools.values(), *packages.values()])
    binary = packages['binary']
    signed = headers([binary], public, {binary.name: {'source': packages['source'].name}})[binary.name]
    require(signed.keys() == RUNTIME | {DOC} and all(row and row[0] == 'file' for row in signed.values()),
            'Unexpected OpenFWWF RPM contents')
    # Extract filesystem first to establish the Fedora /lib and /bin symlinks.
    filesystem = tools.pop('filesystem')
    return packages, [filesystem, *tools.values(), packages['assembler']], signed


def check_archives(directory, rpm, signed):
    report = json.loads((directory / 'comparison.json').read_text())
    require(report['inventory'] == PINS['inventory'], 'Unexpected boot inventory')
    for kind, expected in ARCHIVES.items():
        table = directory / f'{kind}.tsv'
        require(digest(table) == report['archives'][kind]['sha256'], f'Changed {kind} table')
        seen = set()
        with table.open(encoding='utf-8', newline='') as data:
            rows = csv.DictReader(data, delimiter='\t', strict=True)
            require(rows.fieldnames == ['path', 'type', 'sha256_or_link', 'rpm_path', 'matches', 'different',
                                        'no_digest', 'uncached'], f'Unexpected {kind} columns')
            for row in rows:
                require(None not in row and None not in row.values(), f'Incomplete {kind} row')
                path = row['path']
                if path not in expected and row['rpm_path'] not in signed and rpm not in row['matches'].split():
                    continue
                require(path in expected and path not in seen and row['rpm_path'] == expected[path]
                        and row['matches'] == rpm and not any(row[k] for k in ('different', 'no_digest', 'uncached'))
                        and (row['type'], row['sha256_or_link']) == signed[expected[path]],
                        f'Unexpected OpenFWWF record in {kind}: {path}')
                seen.add(path)
        require(seen == expected.keys(), f'Missing OpenFWWF record in {kind}')


def check_outputs(work, binary, signed):
    source = work / 'openfwwf-5.2'
    installed = work / 'installed'
    files = {'/' + str(p.relative_to(installed)) for p in installed.rglob('*') if p.is_symlink() or not p.is_dir()}
    require(files == FIRMWARE | {CONFIG}, 'Unexpected OpenFWWF installation')
    result = {}
    for name, (_, sha) in signed.items():
        reference = binary / name[1:]
        built = source / Path(name).name if name in NOTICES or name == DOC else installed / name[1:]
        require(all(p.is_file() and not p.is_symlink() and digest(p) == sha for p in (built, reference))
                and built.read_bytes() == reference.read_bytes(), f'OpenFWWF content mismatch: {name}')
        result[name] = {'bytes': built.stat().st_size, 'sha256': sha}
    return result


def build(sandbox, root, source, work, mask, jobs):
    work.mkdir()
    unpack(work, [source])
    with tarfile.open(work / 'openfwwf-5.2.tar.gz', 'r:gz') as tar:
        require(all((m.isdir() or m.isfile()) and not m.name.endswith('.fw') for m in tar),
                'Unexpected file in OpenFWWF source')
        tar.extractall(work, filter='data')
    # Follow the pinned spec's prep, build and install steps. Never mount the
    # reference firmware in this namespace. The Makefile ignores install errors,
    # so check the installed files independently after the sandbox exits.
    script = '''
        umask "$1"
        sed -i 's/-o 0 -g 0//' Makefile
        install -p -m 0644 ../README.openfwwf ../openfwwf.conf .
        make -j"$2"
        make install PREFIX=/work/installed/lib/firmware/b43-open
        install -p -D -m 0644 openfwwf.conf /work/installed/usr/lib/modprobe.d/openfwwf.conf
    '''
    sp.run([*sandbox, '--uid', '1000', '--gid', '1000', '--clearenv', '--ro-bind', root, '/',
            '--dev', '/dev', '--proc', '/proc', '--tmpfs', '/tmp', '--bind', work, '/work',
            '--setenv', 'PATH', '/usr/bin', '--setenv', 'HOME', '/tmp', '--setenv', 'LC_ALL', 'C',
            '--chdir', '/work/openfwwf-5.2', '--', 'bash', '-euc', script, 'build', mask, str(jobs)],
           check=True, stdin=sp.DEVNULL, stdout=sp.PIPE, timeout=90)


def review(cache, comparison, fetch=False):
    sandbox = offline_sandbox()
    with tempfile.TemporaryDirectory(prefix='korsi-openfwwf-', dir=os.getenv('TMPDIR')) as temp:
        base = Path(temp).resolve()
        require(shutil.disk_usage(base).free >= 288 * 1024**2, 'Need 288 MiB of temporary space')
        packages, tools, signed = inputs(cache.resolve(), fetch)
        check_archives(comparison, packages['binary'].name, signed)
        binary, root = base / 'reference', base / 'root'
        binary.mkdir()
        root.mkdir()
        unpack(binary, [packages['binary']])
        extract_root(sandbox, root, tools)
        for name in ('dev', 'proc', 'tmp', 'work'):
            (root / name).mkdir(exist_ok=True)
        results = []
        for jobs, mask in enumerate(('077', '022'), 1):
            work = base / f'build-{jobs}'
            build(sandbox, root, packages['source'], work, mask, jobs)
            results.append(check_outputs(work, binary, signed))
        require(results[0] == results[1], 'OpenFWWF rebuilds differ')
        return {'builds': len(results), 'files': results[0], 'toolchain': sorted(p.name for p in tools),
                'builder_lock': FEDORA['locks']['builder'], 'inputs': PACKAGES, 'archive_to_rpm': ARCHIVES}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cache', type=Path, default=DEFAULT_CACHE)
    parser.add_argument('--fetch', action='store_true', help='allow only the pinned source, binary and assembler downloads')
    parser.add_argument('comparison', type=Path, help='boot_compare.py results including b43-openfwwf')
    args = parser.parse_args()
    try:
        print(json.dumps(review(args.cache, args.comparison, args.fetch), indent=2, sort_keys=True))
    except (OSError, ValueError, KeyError, csv.Error, tarfile.TarError, sp.SubprocessError) as error:
        parser.exit(1, f'OpenFWWF check failed: {error}\n')
