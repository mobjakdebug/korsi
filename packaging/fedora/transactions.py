"""Test Essentials with real DNF5 and disposable local repositories, without a VM."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess as sp
import sys
import tempfile

from buildenv import extract_root, offline_sandbox
from inputs import DEFAULT_CACHE, HERE, cached_packages as package_sets, key, require

SOURCE = HERE.parents[1]
sys.path.insert(0, str(SOURCE / 'iso'))
from image_inputs import cached_packages


def stage(cache, signed, unsigned, lab, desktop=False):
    files = cached_packages(cache)
    if desktop:
        require((signed / 'previous.rpm').is_file(), 'Use sign-test --previous for the desktop checks')
        extra = package_sets(cache, 'guest-existing')['guest-existing'].keys() - {p.name for p in files}
        files.extend(cache / 'rpms' / name for name in sorted(extra))
        print(f'Including {len(extra)} additional Fedora RPMs for Sway and system Quickshell.', flush=True)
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


def graphical(sandbox, common, root):
    # A new namespace maps the build user to UID 1000. Only the disposable
    # user's home is writable. Launch the installed files, without the checkout.
    args = [*sandbox, '--uid', '1000', '--gid', '1000', *common, '--tmpfs', '/sys',
            '--bind', root / 'home/fedora', '/home/fedora', '--setenv', 'HOME', '/home/fedora',
            '--setenv', 'USER', 'fedora', '--chdir', '/home/fedora',
            '--ro-bind', HERE / 'guest-graphical.py', '/run/guest-graphical.py']
    for phase in ('existing', 'preview', 'nested'):
        sp.run([*args, '--', 'dbus-run-session', '--', 'python3', '-IBu', '/run/guest-graphical.py', phase],
               timeout=240, check=True)
    print('KORSI_INSTALLED_DESKTOP_PASS', flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cache', type=Path, default=DEFAULT_CACHE)
    parser.add_argument('--desktop', action='store_true', help='also test installed apps and nested Niri on Sway')
    parser.add_argument('signed', type=Path, help='sign-test output directory')
    parser.add_argument('unsigned', type=Path, help='unsigned app RPM for the rejection test')
    args = parser.parse_args()
    sandbox = offline_sandbox()
    require(shutil.which('createrepo_c'), 'Install createrepo_c')
    with tempfile.TemporaryDirectory(prefix='korsi-dnf-', dir=os.getenv('TMPDIR')) as temp:
        root, lab = [Path(temp).resolve() / name for name in ('root', 'lab')]
        for folder in (root, lab):
            folder.mkdir()
        files = stage(args.cache.resolve(), args.signed, args.unsigned, lab, args.desktop)
        print(f'Building an offline Fedora test root from {len(files)} verified packages', flush=True)
        extract_root(sandbox, root, files)
        for folder in ('proc', 'dev', 'tmp', 'var', 'run', 'mnt', 'sys'):
            (root / folder).mkdir(exist_ok=True)
        if args.desktop:
            with (root / 'etc/passwd').open('a') as file:
                file.write('fedora:x:1000:1000:Test user:/home/fedora:/bin/bash\n')
            with (root / 'etc/group').open('a') as file:
                file.write('fedora:x:1000:\n')
            (root / 'etc/machine-id').write_text(os.urandom(16).hex() + '\n')
        common = ['--clearenv', '--hostname', 'korsi-dnf-test', '--ro-bind', root, '/', '--dev', '/dev',
                  '--proc', '/proc', '--tmpfs', '/run', '--tmpfs', '/var', '--perms', '01777', '--tmpfs', '/var/tmp',
                  '--perms', '01777', '--tmpfs', '/tmp',
                  '--ro-bind', lab, '/run/lab', '--setenv', 'PATH', '/usr/bin:/usr/sbin',
                  '--setenv', 'LC_ALL', 'C.UTF-8']
        checks = [*common, '--chdir', '/tmp', '--setenv', 'HOME', '/tmp/home', '--setenv', 'XDG_RUNTIME_DIR', '/tmp/home',
                  '--ro-bind', SOURCE / 'essentials', '/run/essentials',
                  '--ro-bind', SOURCE / 'tests/dnf5.py', '/run/check.py']
        sp.run([*sandbox, '--uid', '1000', '--gid', '1000', *checks,
                '--', 'python3', '-IBu', '/run/check.py', 'query'], check=True)
        # Expose the same disposable seed writable only via --installroot.
        sp.run([*sandbox, '--uid', '0', '--gid', '0', '--cap-add', 'CAP_SYS_CHROOT', '--cap-add', 'CAP_DAC_OVERRIDE',
                 *checks, '--bind', root, '/mnt', '--', 'python3', '-IBu', '/run/check.py', 'transactions',
                 *(['--desktop'] if args.desktop else [])], check=True)
        # Give the estimate its own empty user cache, the final RPM database
        # read-only, and no writable --installroot or privileged helper.
        sp.run([*sandbox, '--uid', '1000', '--gid', '1000', *checks,
                '--', 'python3', '-IBu', '/run/check.py', 'estimate',
                *(['--desktop'] if args.desktop else [])], check=True)
        if args.desktop:
            graphical(sandbox, common, root)


if __name__ == '__main__':
    main()
