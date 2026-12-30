"""Preview the storage planner inside the offline Fedora installer runtime on a private filesystem."""
import argparse
from contextlib import contextmanager
import os
from pathlib import Path
import shutil
import subprocess as sp
import tempfile

from boot_inventory import STAGE, boot_files
from guest import PACKAGES
from image import DEFAULT_CACHE, REPO_LOCK, installer_media, parse_lock, stage_korsi, stage_planner
from inputs import check, key, require, verify_signatures


def prepare(repo, cache, signed, app, runtime):
    """Give the preview only the two keys, planner code and the twelve required RPMs."""
    (repo / 'verify').mkdir(parents=True)
    public = key(cache, False)
    shutil.copyfile(public, repo / 'verify/fedora45.asc')
    fedora = []
    for name, spec in parse_lock((cache / REPO_LOCK).read_bytes()).items():
        if name.rsplit('-', 2)[0] not in PACKAGES:
            continue
        path = repo / spec['location']
        path.parent.mkdir(exist_ok=True, parents=True)
        shutil.copyfile(cache / 'rpms' / name, path)
        check(path, spec)
        fedora.append(path)
    verify_signatures(public, fedora)
    _, private = stage_korsi(signed, (app, runtime), repo, repo.parent)
    stage_planner(repo, [*fedora, *(repo / name for name in private)])


@contextmanager
def stage2(media, mount):
    _, spans = boot_files(media)
    mount.mkdir()
    options = f'ro,nosuid,nodev,offset={spans[STAGE][0]}'
    sp.run(['squashfuse', '-o', options, media, mount], check=True)
    try:
        require(mount.is_mount() and os.statvfs(mount).f_flag & os.ST_RDONLY, 'Expected read-only stage2')
        yield
    finally:
        sp.run(['fusermount3', '-u', mount], check=True)


def command(mount, repo, display):
    # The only host socket exposed is the requested Wayland display. Keep the
    # host's disks, sysfs, network interfaces, home and D-Bus sockets out.
    return ['bwrap', '--unshare-all', '--die-with-parent', '--new-session', '--clearenv',
            '--uid', '65534', '--gid', '65534', '--cap-drop', 'ALL', '--ro-bind', mount, '/',
            '--dev', '/dev', '--proc', '/proc', '--tmpfs', '/tmp', '--tmpfs', '/run',
            '--ro-bind', repo, '/run/install/repo', '--perms', '0700', '--dir', '/tmp/runtime',
            '--ro-bind', display, '/tmp/runtime/wayland-0', '--chdir', '/tmp',
            '--setenv', 'HOME', '/tmp', '--setenv', 'LC_ALL', 'C.UTF-8', '--setenv', 'PATH', '/usr/bin:/usr/sbin',
            '--setenv', 'XDG_RUNTIME_DIR', '/tmp/runtime', '--setenv', 'WAYLAND_DISPLAY', 'wayland-0',
            '--', '/usr/bin/python3', '-IB', '/run/install/repo/planner/guest.py', '--sample']


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cache', type=Path, default=DEFAULT_CACHE)
    parser.add_argument('--previous-media', type=Path, help='use the pinned 0.4 image instead of the cached netinst')
    parser.add_argument('--signed', type=Path, required=True, help='directory from sign-test')
    parser.add_argument('--app', type=Path, required=True, help='original unsigned application RPM')
    parser.add_argument('--runtime', type=Path, required=True, help='original unsigned Quickshell RPM')
    args = parser.parse_args()
    try:
        require(os.geteuid() != 0, 'Preview as a regular user')
        require(os.environ.get('WAYLAND_DISPLAY') and os.environ.get('XDG_RUNTIME_DIR'), 'Use a Wayland session')
        display = Path(os.environ['XDG_RUNTIME_DIR']) / os.environ['WAYLAND_DISPLAY']
        require(display.is_absolute() and display.is_socket(), 'Expected the Wayland display socket')
        for tool in ('squashfuse', 'fusermount3', 'bwrap'):
            require(shutil.which(tool), f'Install {tool} to preview the installer runtime')
        cache = args.cache.resolve()
        media = installer_media(cache, args.previous_media).resolve()
        with tempfile.TemporaryDirectory(prefix='korsi-plan-') as temp:
            scratch = Path(temp).resolve()
            mount, repo = scratch / 'stage2', scratch / 'repo'
            prepare(repo, cache, args.signed, args.app, args.runtime)
            with stage2(media, mount):
                sp.run(command(mount, repo, display), check=True, stdin=sp.DEVNULL)
    except sp.CalledProcessError as error:
        parser.exit(1, f'Planner preview failed: {error.cmd[0]} exited with status {error.returncode}\n')
    except (OSError, ValueError, sp.SubprocessError) as error:
        parser.exit(1, f'Planner preview failed: {error}\n')


if __name__ == '__main__':
    main()
