"""Prepare and verify the inputs for the Fedora 45 offline installer."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import subprocess as sp
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'packaging/fedora'))
from inputs import (ARCH, DEFAULT_CACHE, FINGERPRINT, PINS, REPO, check, key,
                    metadata, obtain, package_sack, parse_lock as parse_package_lock, require, verify_signatures)

SETTINGS = json.loads((HERE / 'inputs.json').read_text())
IMAGE_PINS = SETTINGS['netinst']
REPO_LOCK = 'installer.lock'


def netinst(cache, fetch=False):
    # Keep these large inputs under a separate directory from the Cloud image.
    directory = cache / 'installer'
    sums = IMAGE_PINS['checksum']
    base = f'Everything/{ARCH}/iso'
    public = key(cache, fetch)
    signed = obtain(directory / sums['name'], sums, f"{base}/{sums['name']}", fetch)
    with tempfile.TemporaryDirectory() as work:
        ring = Path(work).resolve() / 'fedora.gpg'
        sp.run(['gpg', '--homedir', work, '--batch', '--dearmor', '-o', ring, public], check=True)
        verified = sp.check_output(['gpgv', '--homedir', work, '--keyring', ring, '--status-fd=1',
                                    '--output', '-', signed], text=True)
    require(f'[GNUPG:] VALIDSIG {FINGERPRINT} ' in verified, 'Wrong Fedora checksum signer')
    require(f"SHA256 ({IMAGE_PINS['name']}) = {IMAGE_PINS['sha256']}" in verified.splitlines(),
            'The signed checksum does not match the installer pin')
    image = obtain(directory / IMAGE_PINS['name'], IMAGE_PINS, f"{base}/{IMAGE_PINS['name']}", fetch)
    image.chmod(0o444)
    return image


def solve(sack, names, baseline=()):
    import hawkey

    goal = hawkey.Goal(sack)
    for pkg in baseline:
        goal.install(pkg)
    for name in sorted(names):
        matches = list(hawkey.Query(sack).filter(name=name, arch=[ARCH, 'noarch']))
        require(len(matches) == 1, f'Expected one Fedora {ARCH} or noarch package for {name}')
        goal.install(matches[0])
    require(goal.run(ignore_weak_deps=True), 'Cannot resolve the installer package set')
    packages = goal.list_installs()
    for pkg in packages:
        require(pkg.arch in (ARCH, 'noarch'), f'Unexpected architecture: {pkg}')
        require(pkg.chksum[0] == hawkey.CHKSUM_SHA256, f'Missing SHA-256: {pkg}')
    return packages


def base_packages(sack):
    groups = PINS['groups']
    names = set(SETTINGS['packages']).union(groups['preview'], groups['nested'], groups['bridge'])
    return solve(sack, names)


def lock_bytes(packages):
    return ''.join(sorted(f'{pkg.chksum[1].hex()} {pkg.downloadsize} {pkg.location}\n'
                          for pkg in packages)).encode()


def resolve(cache, fetch):
    paths = metadata(cache, fetch)
    with tempfile.TemporaryDirectory() as scratch:
        return lock_bytes(base_packages(package_sack(paths, scratch)))


def parse_lock(data):
    sha = hashlib.sha256(data).hexdigest()
    require(sha == SETTINGS['lock'], f'Unexpected installer package set: {sha}')
    packages = {}
    for line in data.decode().splitlines():
        checksum, size, loc = line.split()
        name = Path(loc).name
        require(loc == f'Packages/{name[0].lower()}/{name}' and name.endswith('.rpm')
                and name not in packages, f'Unexpected package location: {loc}')
        packages[name] = {'sha256': checksum, 'bytes': int(size), 'location': loc}
    return packages


def cached_packages(cache):
    lock = cache / REPO_LOCK
    plan = parse_lock(lock.read_bytes())
    files = [cache / 'rpms' / name for name in sorted(plan)]
    for path in files:
        check(path, plan[path.name])
    verify_signatures(key(cache, False), files)
    return files


def additions(base, selected, candidates):
    """Count only new RPMs, rejecting replacements and unpinned dependencies."""
    extra = set(selected)
    require(extra.issuperset(base), 'Resolution dropped an installer package')
    extra.difference_update(base)
    files = []
    for pkg in extra:
        name = Path(pkg.location).name
        require(candidates.get(name) == {'location': pkg.location, 'bytes': pkg.downloadsize,
                                         'sha256': pkg.chksum[1].hex()},
                f'Package not in candidate lock: {name}')
        files.append(name)
    return {'count': len(files), 'files': sorted(files),
            'rpm_bytes': sum(pkg.downloadsize for pkg in extra),
            'logical_bytes': sum(pkg.installsize for pkg in extra)}


def compare_apps(cache):
    """Resolve each optional workflow against the same pinned release, offline."""
    candidates = parse_package_lock('candidates', (cache / 'candidates.lock').read_bytes())
    with tempfile.TemporaryDirectory() as scratch:
        sack = package_sack(metadata(cache, False), scratch)
        base = base_packages(sack)
        parse_lock(lock_bytes(base))
        report = {','.join(apps): additions(base, solve(sack, apps, base), candidates)
                  for apps in (['Thunar'], ['ristretto', 'tumbler'], PINS['groups']['candidates'])}
    files = [cache / 'rpms' / name for name in sorted({name for r in report.values() for name in r['files']})]
    for file in files:
        check(file, candidates[file.name])
    verify_signatures(key(cache, False), files)
    return report


def prepare(cache, fetch, packages_only=False):
    if not packages_only:
        print(netinst(cache, fetch), flush=True)
    elif not fetch and (cache / REPO_LOCK).exists():
        files = cached_packages(cache)
        print(f'Verified signatures and SHA-256 for {len(files)} Fedora RPMs.')
        return
    data = resolve(cache, fetch)
    plan = parse_lock(data)
    print(f'Installer repository: {len(plan)} Fedora RPMs, '
          f'{sum(package["bytes"] for package in plan.values())} bytes', flush=True)

    def get(name):
        spec = plan[name]
        return obtain(cache / 'rpms' / name, spec, f"{REPO}/{spec['location']}", fetch)

    with ThreadPoolExecutor(max_workers=6) as pool:
        files = list(pool.map(get, sorted(plan)))
    verify_signatures(key(cache, fetch), files)
    (cache / REPO_LOCK).write_bytes(data)
    print(f'Verified signatures and SHA-256 for {len(files)} Fedora RPMs.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cache', type=Path, default=DEFAULT_CACHE)
    parser.add_argument('--packages-only', action='store_true',
                        help='skip netinst media for offline DNF5 tests')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--fetch', action='store_true', help='download missing inputs over HTTPS')
    mode.add_argument('--compare-apps', action='store_true',
                      help='report optional file and image viewer package costs offline, as JSON')
    args = parser.parse_args()
    require(os.geteuid() != 0, 'Run the input checks as a regular user')
    cache = args.cache.resolve()
    if args.compare_apps:
        if args.packages_only:
            parser.error('--compare-apps and --packages-only cannot be combined')
        print(json.dumps(compare_apps(cache), indent=2, sort_keys=True))
        return
    cache.mkdir(parents=True, exist_ok=True)
    prepare(cache, args.fetch, args.packages_only)


if __name__ == '__main__':
    main()
