"""Resolve the pinned Fedora release and verify the inputs for a local build or VM."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess as sp
import tempfile
from urllib.parse import quote
from urllib.request import urlopen
from xml.etree import ElementTree as ET


HERE = Path(__file__).resolve().parent
PINS = json.loads((HERE / 'inputs.json').read_text())
DEFAULT_CACHE = HERE.parents[1] / 'build/fedora45'
ARCH = PINS['arch']
RELEASE = PINS['release']
REPO = f'Everything/{ARCH}/os'
FINGERPRINT = PINS['key']['fingerprint']


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(path):
    with path.open('rb') as file:
        return hashlib.file_digest(file, 'sha256').hexdigest()


def check(path, spec):
    require(path.is_file() and not path.is_symlink() and path.stat().st_size == spec['bytes']
            and digest(path) == spec['sha256'], f'Missing or invalid input: {path}')


def obtain(path, spec, location, fetch):
    if path.exists() or not fetch:
        check(path, spec)
        return path
    urls = [location] if location.startswith('https://') else [
        f'{base}/releases/{RELEASE}/{quote(location, safe="/^+.")}' for base in PINS['mirrors']]
    path.parent.mkdir(parents=True, exist_ok=True)
    errors = []
    for url in urls:
        try:
            with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
                partial = Path(tmp) / 'download'
                with urlopen(url, timeout=60) as source, partial.open('wb') as dest:
                    require(source.url.startswith('https://'), 'Unexpected redirect')
                    while chunk := source.read(1024 * 1024):
                        dest.write(chunk)
                        require(dest.tell() <= spec['bytes'], 'Input exceeds pinned size')
                check(partial, spec)
                partial.replace(path)
                return path
        except (OSError, ValueError) as error:
            errors.append(f'{url}: {error}')
    raise ValueError('\n'.join(errors))


def key(cache, fetch):
    spec = PINS['key']
    return obtain(cache / 'fedora45.asc', spec, spec['url'], fetch)


def cloud(cache, fetch=False):
    spec = PINS['cloud']
    sums = spec['checksum']
    base = f'Cloud/{ARCH}/images'
    public = key(cache, fetch)
    signed = obtain(cache / sums['name'], sums, f"{base}/{sums['name']}", fetch)
    with tempfile.TemporaryDirectory() as work:
        ring = Path(work).resolve() / 'fedora.gpg'
        sp.run(['gpg', '--homedir', work, '--batch', '--dearmor', '-o', ring, public], check=True)
        verified = sp.check_output(['gpgv', '--homedir', work, '--keyring', ring, '--status-fd=1',
                                    '--output', '-', signed], text=True)
    require(f'[GNUPG:] VALIDSIG {FINGERPRINT} ' in verified, 'Wrong Fedora checksum signer')
    require(f"SHA256 ({spec['name']}) = {spec['sha256']}" in verified.splitlines(),
            'The signed checksum does not match the image pin')
    image = obtain(cache / spec['name'], spec, f"{base}/{spec['name']}", fetch)
    image.chmod(0o444)
    return image


def quickshell(cache, fetch):
    spec = PINS['quickshell']
    rev = spec['revision']
    return obtain(cache / f'quickshell-{rev}.tar.gz', spec,
                  f'https://codeload.github.com/quickshell-mirror/quickshell/tar.gz/{rev}', fetch)


def metadata(cache, fetch, *, primary_only=False):
    root = cache / 'fedora'
    repomd = obtain(root / 'repodata/repomd.xml', PINS['repo'], f'{REPO}/repodata/repomd.xml', fetch)
    data = ET.parse(repomd)
    paths = {'repomd': repomd}
    for kind in (('primary',) if primary_only else ('primary', 'filelists')):
        entry = data.find(f"{{*}}data[@type='{kind}']")
        checksum = entry.find("{*}checksum[@type='sha256']").text
        loc = entry.find('{*}location').attrib['href']
        require(loc == f'repodata/{checksum}-{kind}.xml.zst', f'Unexpected metadata: {loc}')
        spec = {'sha256': checksum, 'bytes': int(entry.find('{*}size').text)}
        paths[kind] = obtain(root / loc, spec, f'{REPO}/{loc}', fetch)
    return paths


def inventory():
    path = HERE / 'cloud-packages.txt'
    require(digest(path) == PINS['cloud']['inventory'], 'Unexpected Fedora Cloud inventory')
    for line in path.read_text().splitlines():
        name_arch, evr = line.split()
        name, arch = name_arch.rsplit('.', 1)
        yield dict(name=name, arch=arch, evr=evr)


def package_sack(paths, scratch):
    import hawkey
    sack = hawkey.Sack(arch=ARCH, cachedir=scratch)
    repo = hawkey.Repo('fedora45-release')
    repo.repomd_fn = str(paths['repomd'])
    repo.primary_fn = str(paths['primary'])
    if 'filelists' in paths:
        repo.filelists_fn = str(paths['filelists'])
    sack.load_repo(repo, load_filelists='filelists' in paths)
    return sack


def catalog(cache, fetch):
    """Check every release name and every curated ID against the primary index."""
    import gzip
    import hawkey
    folder = HERE.parents[1] / 'essentials'
    source = (folder / 'Apps.js').read_text(encoding='utf-8')
    cards, _ = json.JSONDecoder().raw_decode(source.partition('const apps = ')[2])
    names = [row[1] for row in cards]
    require(len(names) == len(set(names)) == 62, 'Expected 62 distinct catalog IDs')
    bundled = gzip.decompress((folder / 'fedora45.txt.gz').read_bytes()).decode('ascii').splitlines()
    paths = metadata(cache, fetch, primary_only=True)
    with tempfile.TemporaryDirectory() as scratch:
        sack = package_sack(paths, scratch)
        available = {p.name for p in hawkey.Query(sack).filter(arch=[ARCH, 'noarch'])}
    require(bundled == sorted(available, key=lambda n: (n.lower(), n)), 'Offline names differ from Fedora')
    require(set(names) <= available, f'Missing Fedora packages: {sorted(set(names) - available)}')
    print(f'Verified {len(names)} curated entries and {len(bundled)} names against the Fedora {RELEASE} release index.')


def resolve(paths, scratch, targets):
    import hawkey
    sack = package_sack(paths, scratch)

    def package(**params):
        selected, = hawkey.Query(sack).filter(**params)
        return selected

    for target in targets:
        groups = PINS['targets'][target]
        names = {name for group in groups for name in PINS['groups'][group]}
        # Resolve *with* the exact guest packages to preserve its Cloud identity.
        base = [package(**row) for row in inventory()] if target.startswith('guest-') else []
        goal = hawkey.Goal(sack)
        for pkg in base:
            goal.install(pkg)
        for name in sorted(names):
            goal.install(package(name=name, arch=[ARCH, 'noarch']))
        require(goal.run(ignore_weak_deps=True), f'Cannot resolve {target}')
        solution = set(goal.list_installs())
        require(solution.issuperset(base), 'Resolution dropped an installed package')
        lines = []
        for pkg in solution.difference(base):
            require(pkg.chksum[0] == hawkey.CHKSUM_SHA256, f'Missing SHA-256: {pkg}')
            lines.append(f'{pkg.chksum[1].hex()} {pkg.downloadsize} {pkg.location}\n')
        yield target, ''.join(sorted(lines)).encode()


def parse_lock(target, data):
    sha = hashlib.sha256(data).hexdigest()
    require(sha == PINS['locks'].get(target), f'Unexpected package set for {target}: {sha}')
    packages = {}
    for line in data.decode().splitlines():
        checksum, size, loc = line.split()
        name = Path(loc).name
        require(loc == f'Packages/{name[0].lower()}/{name}' and name.endswith('.rpm')
                and name not in packages, f'Unexpected package location: {loc}')
        packages[name] = {'sha256': checksum, 'bytes': int(size), 'location': loc}
    return packages


def verify_signatures(public, files):
    # A fresh keyring works with both RPM 4.18 and RPM 6. Require a signature
    # for each package even where rpmkeys accepts a digest alone by default.
    with tempfile.TemporaryDirectory() as db:
        cmd = ['rpmkeys', '--dbpath', db]
        sp.run([*cmd, '--import', public], check=True)
        for start in range(0, len(files), 100):
            batch = files[start:start + 100]
            info = sp.check_output([*cmd, '-Kv', *batch], text=True, env=dict(os.environ, LC_ALL='C'))
            sig = rf'signature, key (?:ID {FINGERPRINT[-8:]}|fingerprint: {FINGERPRINT}): OK$'
            require(len(re.findall(sig, info, re.I | re.M)) == len(batch), 'Missing Fedora signature')


def cached_packages(cache, *targets):
    """Validate completed input locks without requiring a dependency solver."""
    plans = {target: parse_lock(target, (cache / f'{target}.lock').read_bytes()) for target in targets}
    chosen = {name: spec for plan in plans.values() for name, spec in plan.items()}
    files = []
    for name, spec in sorted(chosen.items()):
        path = cache / 'rpms' / name
        check(path, spec)
        files.append(path)
    verify_signatures(key(cache, False), files)
    return plans


def packages(cache, targets, fetch):
    public = key(cache, fetch)
    paths = metadata(cache, fetch)
    with tempfile.TemporaryDirectory() as scratch:
        locks = dict(resolve(paths, scratch, targets))
    chosen = {}
    for target, data in locks.items():
        items = parse_lock(target, data)
        chosen.update(items)
        print(f'{target}: {len(items)} RPMs, {sum(p["bytes"] for p in items.values())} bytes', flush=True)

    def get(name):
        spec = chosen[name]
        return obtain(cache / 'rpms' / name, spec, f"{REPO}/{spec['location']}", fetch)

    with ThreadPoolExecutor(max_workers=6) as pool:
        files = list(pool.map(get, sorted(chosen)))
    verify_signatures(public, files)
    for target, data in locks.items():
        (cache / f'{target}.lock').write_bytes(data)
    print(f'Verified signatures and SHA-256 for {len(files)} distinct Fedora RPMs.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cache', type=Path, default=DEFAULT_CACHE)
    parser.add_argument('--fetch', action='store_true', help='download missing files over HTTPS')
    parser.add_argument('targets', nargs='+', choices=['catalog', 'cloud', 'quickshell', *PINS['targets']])
    args = parser.parse_args()
    require(os.geteuid() != 0, 'Run the input checks as a regular user')
    cache = args.cache.resolve()
    cache.mkdir(parents=True, exist_ok=True)
    if 'catalog' in args.targets:
        catalog(cache, args.fetch)
    if 'cloud' in args.targets:
        print(cloud(cache, args.fetch))
    if 'quickshell' in args.targets:
        print(quickshell(cache, args.fetch))
    targets = [t for t in args.targets if t in PINS['targets']]
    if targets:
        packages(cache, targets, args.fetch)


if __name__ == '__main__':
    main()
