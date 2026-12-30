"""Preview the storage planner inside the offline Fedora installer runtime on a private filesystem."""
import argparse
from contextlib import contextmanager
import json
import os
from pathlib import Path
import shutil
import subprocess as sp
import tempfile
import uuid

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


def command(mount, repo, display=None, *, machine_id=None):
    # The only optional host socket is the interactive preview's Wayland display.
    # In headless mode use the pinned install-user account and two private buses.
    require((display is None) != (machine_id is None), 'Choose one preview display mode')
    uid = '65534' if display is not None else '1001'
    cmd = ['bwrap', '--unshare-all', '--die-with-parent', '--new-session', '--clearenv',
           '--uid', uid, '--gid', uid, '--cap-drop', 'ALL', '--ro-bind', mount, '/',
           '--dev', '/dev', '--proc', '/proc', '--tmpfs', '/tmp', '--tmpfs', '/run',
           '--ro-bind', repo, '/run/install/repo', '--perms', '0700', '--dir', '/tmp/runtime',
           '--chdir', '/tmp', '--setenv', 'HOME', '/tmp', '--setenv', 'LC_ALL', 'C.UTF-8',
           '--setenv', 'PATH', '/usr/bin:/usr/sbin', '--setenv', 'XDG_RUNTIME_DIR', '/tmp/runtime']
    if display is not None:
        cmd += ['--ro-bind', display, '/tmp/runtime/wayland-0', '--setenv', 'WAYLAND_DISPLAY', 'wayland-0', '--']
    else:
        cmd += ['--ro-bind', machine_id, '/etc/machine-id', '--setenv', 'GSETTINGS_BACKEND', 'memory',
                '--setenv', 'XDG_DATA_DIRS', '/usr/share/anaconda/window-manager:/usr/share',
                '--setenv', 'XDG_CONFIG_DIRS', '/usr/share/anaconda',
                '--setenv', 'XDG_SESSION_TYPE', 'wayland', '--setenv', 'LIBGL_ALWAYS_SOFTWARE', '1',
                '--setenv', 'LP_NUM_THREADS', '1', '--setenv', 'MESA_SHADER_CACHE_DISABLE', 'true',
                '--', 'dbus-run-session', '--', '/usr/bin/bash', '-eu', '-c',
                'DBUS_SYSTEM_BUS_ADDRESS=$(dbus-daemon --session --fork --print-address=1)\n'
                'export DBUS_SYSTEM_BUS_ADDRESS\nexec "$@"', 'kiosk',
                'gnome-kiosk', '--wayland', '--headless', '--no-x11', '--virtual-monitor=1024x768',
                '--wayland-display=wayland-0', '--']
    return [*cmd, '/usr/bin/python3', '-IB', '/run/install/repo/planner/guest.py', '--sample']


def check_kiosk(mount, repo):
    """Exercise the real planner component under stage2's compositor, without a host display."""
    machine_id = repo.parent / 'machine-id'
    machine_id.write_text(uuid.uuid4().hex + '\n')
    # Only the temporary preview tree gets the test driver. It is never staged on the ISO.
    planner = repo / 'planner'
    scene = planner / 'planner.qml'
    source = scene.read_text()
    require(source.count('InstallPlan {') == 1, 'Expected one storage planner')
    shutil.copyfile(Path(__file__).resolve().parents[1] / 'tests/KioskPlan.qml', planner / 'iso/KioskPlan.qml')
    scene.write_text(source.replace('InstallPlan {', 'KioskPlan {'))
    result = sp.run(command(mount, repo, machine_id=machine_id), check=True, stdin=sp.DEVNULL,
                    stdout=sp.PIPE, text=True, timeout=120)
    expected = {'sample': True, 'applied': False, 'destination': '/dev/vda', 'exclude': ['/dev/vdb'],
                'space': 'free', 'scheme': 'btrfs'}
    require(result.stdout.strip() == json.dumps(expected, sort_keys=True), 'Missing or unexpected sample plan')
    print('GNOME Kiosk: English and Persian sample layouts passed. No plan applied.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cache', type=Path, default=DEFAULT_CACHE)
    parser.add_argument('--previous-media', type=Path, help='use the pinned 0.4 image instead of the cached netinst')
    parser.add_argument('--signed', type=Path, required=True, help='directory from sign-test')
    parser.add_argument('--app', type=Path, required=True, help='original unsigned application RPM')
    parser.add_argument('--runtime', type=Path, required=True, help='original unsigned Quickshell RPM')
    parser.add_argument('--check-kiosk', action='store_true',
                        help='test both languages inside the installer’s headless GNOME Kiosk session')
    args = parser.parse_args()
    try:
        require(os.geteuid() != 0, 'Preview as a regular user')
        if not args.check_kiosk:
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
                if args.check_kiosk:
                    check_kiosk(mount, repo)
                else:
                    sp.run(command(mount, repo, display), check=True, stdin=sp.DEVNULL)
    except sp.CalledProcessError as error:
        parser.exit(1, f'Planner preview failed: {error.cmd[0]} exited with status {error.returncode}\n')
    except (OSError, ValueError, sp.SubprocessError) as error:
        parser.exit(1, f'Planner preview failed: {error}\n')


if __name__ == '__main__':
    main()
