"""Run signed Korsi RPM lifecycle checks inside a disposable Fedora Cloud guest."""
import argparse
import os
from pathlib import Path
import shutil
import tempfile

from inputs import DEFAULT_CACHE, HERE, cached_packages, cloud, key, require
from vm import overlay, qemu, seed_config, seed_iso


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cache', type=Path, default=DEFAULT_CACHE)
    parser.add_argument('--log', type=Path, default=DEFAULT_CACHE / 'lifecycle.log')
    parser.add_argument('--timeout', type=int, default=4600, help='QEMU timeout in host seconds (default: 4600)')
    phases = parser.add_mutually_exclusive_group()
    phases.add_argument('--preview-only', action='store_true', help='skip the optional nested phase')
    phases.add_argument('--handoff', action='store_true', help='also test Foot, sudo and DNF5 on private Sway')
    parser.add_argument('public_key', type=Path)
    parser.add_argument('runtime', type=Path, help='signed private runtime RPM')
    parser.add_argument('first', type=Path, help='signed Korsi release 1 RPM')
    parser.add_argument('second', type=Path, help='signed Korsi release 2 RPM')
    args = parser.parse_args()
    require(os.geteuid() != 0, 'Run the VM harness as a regular user')
    cache = args.cache.resolve()
    image = cloud(cache)
    targets = ['guest-existing', 'guest-preview']
    if not args.preview_only:
        targets.append('guest-nested')
    if args.handoff:
        targets.append('guest-handoff')
    plans = cached_packages(cache, *targets)
    files = {name for plan in plans.values() for name in plan}
    with tempfile.TemporaryDirectory(prefix='lifecycle-', dir=cache) as work:
        work = Path(work)
        seed = work / 'seed'
        seed.mkdir()
        rpms = seed / 'rpms'
        rpms.mkdir()
        for name in sorted(files):
            shutil.copyfile(cache / 'rpms' / name, rpms / name)
        for target in targets:
            shutil.copyfile(cache / f'{target}.lock', seed / f'{target}.lock')
        for source, name in (
            (key(cache, False), 'fedora45.asc'), (args.public_key, 'local-test.asc'),
            (args.runtime, 'runtime.rpm'), (args.first, 'app1.rpm'), (args.second, 'app2.rpm'),
        ):
            shutil.copyfile(source, seed / name)
        for name in ('cloud-packages.txt', 'guest-lifecycle.sh', 'guest-graphical.py'):
            shutil.copyfile(HERE / name, seed / name)
        seed_config(seed, '''
set -euo pipefail
mkdir -p /run/korsi-lab
mount -o ro,nodev,nosuid,noexec /dev/disk/by-label/cidata /run/korsi-lab
bash /run/korsi-lab/guest-lifecycle.sh
''')
        qemu(work, args.log.resolve(), disk=overlay(work, image), seed=seed_iso(work, seed),
             timeout=args.timeout, marker='KORSI_LIFECYCLE_PASS')


if __name__ == '__main__':
    main()
