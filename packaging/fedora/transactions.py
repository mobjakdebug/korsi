"""Test Essentials with real DNF5 and disposable local repositories, without a VM."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess as sp
import sys
import tempfile

from buildenv import extract_root, offline_sandbox
from inputs import DEFAULT_CACHE, HERE, key, require

SOURCE = HERE.parents[1]
sys.path.insert(0, str(SOURCE / 'iso'))
from image_inputs import cached_packages


def stage(cache, signed, unsigned, lab):
    files = cached_packages(cache)
    fedora = lab / 'fedora'
    updates = lab / 'updates'
    fedora.mkdir()
    updates.mkdir()
    for path in files:
        try:
            os.link(path, fedora / path.name)
        except OSError:
            shutil.copyfile(path, fedora / path.name)
    shutil.copyfile(key(cache, False), lab / 'fedora45.asc')
    shutil.copyfile(signed / 'local-test.asc', lab / 'local-test.asc')
    shutil.copyfile(unsigned, lab / 'unsigned.rpm')
    for name in ('runtime.rpm', 'app1.rpm', 'app2.rpm'):
        shutil.copyfile(signed / name, (updates if name == 'app2.rpm' else fedora) / name)
    if (signed / 'previous.rpm').is_file():
        shutil.copyfile(signed / 'previous.rpm', lab / 'previous.rpm')
    # Only these two small test repositories are visible to DNF. Never read or
    # write the host's .repo files, caches, trust database or installed packages.
    for repo in (fedora, updates):
        sp.run(['createrepo_c', '--quiet', '--workers', '2', repo], check=True)
    (lab / 'fixtures.repo').write_text(''.join(
        f'[{name}]\nname=Test {name}\nbaseurl=file:///run/lab/{name}\npkg_gpgcheck=1\n'
        for name in ('fedora', 'updates')))
    # A namespace with one mapped UID cannot run a system bootstrap that
    # creates dozens of users. Seed a Fedora filesystem as in buildenv, leaving
    # Foot, its font dependency and tzdata for real, signed DNF transactions.
    seed = [file for file in files if not file.name.startswith(('foot-', 'fcft-', 'tzdata-'))]
    require(len(files) - len(seed) == 3, 'Unexpected transaction fixture set')
    seed.sort(key=lambda path: (not path.name.startswith('filesystem-'), path.name))
    (lab / 'seed').write_text(''.join(path.name + '\n' for path in seed))
    return seed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cache', type=Path, default=DEFAULT_CACHE)
    parser.add_argument('signed', type=Path, help='sign-test output directory')
    parser.add_argument('unsigned', type=Path, help='unsigned app RPM for the rejection test')
    args = parser.parse_args()
    sandbox = offline_sandbox()
    require(shutil.which('createrepo_c'), 'Install createrepo_c')
    with tempfile.TemporaryDirectory(prefix='korsi-dnf-', dir=os.getenv('TMPDIR')) as temp:
        root, lab = [Path(temp).resolve() / name for name in ('root', 'lab')]
        for folder in (root, lab):
            folder.mkdir()
        files = stage(args.cache.resolve(), args.signed, args.unsigned, lab)
        print(f'Building an offline Fedora test root from {len(files)} verified packages', flush=True)
        extract_root(sandbox, root, files)
        for folder in ('proc', 'dev', 'tmp', 'var', 'run', 'mnt'):
            (root / folder).mkdir(exist_ok=True)
        common = ['--clearenv', '--hostname', 'korsi-dnf-test', '--ro-bind', root, '/', '--dev', '/dev',
                  '--proc', '/proc', '--tmpfs', '/run', '--tmpfs', '/var', '--perms', '01777', '--tmpfs', '/var/tmp',
                  '--perms', '01777', '--tmpfs', '/tmp',
                  '--ro-bind', lab, '/run/lab', '--ro-bind', SOURCE / 'essentials', '/run/essentials',
                  '--ro-bind', SOURCE / 'tests/dnf5.py', '/run/check.py', '--chdir', '/tmp',
                  '--setenv', 'PATH', '/usr/bin:/usr/sbin', '--setenv', 'HOME', '/tmp/home',
                  '--setenv', 'LC_ALL', 'C.UTF-8', '--setenv', 'XDG_RUNTIME_DIR', '/tmp/home']
        sp.run([*sandbox, '--uid', '1000', '--gid', '1000', *common,
                '--', 'python3', '-IBu', '/run/check.py', 'query'], check=True)
        # Expose the same disposable seed writable only via --installroot.
        sp.run([*sandbox, '--uid', '0', '--gid', '0', '--cap-add', 'CAP_SYS_CHROOT', '--cap-add', 'CAP_DAC_OVERRIDE',
                *common, '--bind', root, '/mnt', '--', 'python3', '-IBu', '/run/check.py', 'transactions'], check=True)


if __name__ == '__main__':
    main()
