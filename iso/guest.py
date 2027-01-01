"""Run the read-only Forma storage planner in Fedora 45's installer environment."""
import argparse
from contextlib import closing
from enum import IntEnum
import hashlib
import json
import os
from pathlib import Path
import pwd
import re
import shutil
import stat
import subprocess as sp
import sys
import tempfile


PACKAGES = ('double-conversion', 'jemalloc', 'libb2', 'libglvnd-opengl', 'pcre2-utf16',
            'qt6-qtbase', 'qt6-qtbase-gui', 'qt6-qtdeclarative', 'qt6-qtimageformats', 'qt6-qtsvg',
            'korsi', 'korsi-quickshell')
LIBRARIES = {'libdouble-conversion.so.3', 'libjemalloc.so.2', 'libb2.so.1', 'libOpenGL.so.0', 'libpcre2-16.so.0',
             *(f'libQt6{name}.so.6' for name in (
                 'Core', 'DBus', 'Gui', 'Network', 'OpenGL', 'Qml', 'QmlMeta', 'QmlModels', 'QmlWorkerScript',
                 'Quick', 'QuickControls2', 'QuickControls2Impl', 'QuickControls2Basic', 'QuickControls2BasicStyleImpl',
                 'QuickLayouts', 'QuickTemplates2', 'Svg', 'WaylandClient', 'Widgets'))}
PLUGINS = ('platforms/libqwayland.so', 'wayland-shell-integration/libxdg-shell.so',
           'wayland-decoration-client/libbradient.so', 'imageformats/libqsvg.so', 'imageformats/libqwebp.so')
MODULES = ('QML', 'QtQml', 'QtQml/Models', 'QtQml/WorkerScript', 'QtQuick', 'QtQuick/Window', 'QtQuick/Layouts',
           'QtQuick/Templates', 'QtQuick/Controls', 'QtQuick/Controls/impl', 'QtQuick/Controls/Basic',
           'QtQuick/Controls/Basic/impl')
ASSETS = {'brand/korsi.svg', 'wallpapers/fold-dark.webp', 'fonts/Inter.ttf', 'fonts/JetBrainsMono.ttf',
          'fonts/Vazirmatn.ttf', *(f'icons/lucide/{name}.svg' for name in (
              'check', 'lock-keyhole', 'square', 'arrow-left', 'arrow-right', 'wifi-off', 'fullscreen', 'keyboard', 'info'))}
REVIEWED = 42
PLANNER = '/run/install/repo/planner/guest.py'


class ReviewIssue(IntEnum):
    """Fixed failure categories for the optional console session. Never return REVIEWED here."""
    ACCOUNT = 60
    DISPLAY = 61
    CONSOLE = 62
    OFFLINE = 63
    MEDIA = 64
    PROBE = 65
    TARGET = 66
    PRESERVATION = 67
    CHANGED = 68
    WRITES = 69
    RUNTIME = 70
    COMPOSITOR = 71
    PACKAGES = 72
    WINDOW = 73
    DRAFT = 74


class ReviewError(ValueError):
    def __init__(self, issue, message):
        super().__init__(message)
        self.issue = issue


def require(condition, message, issue=None):
    if not condition:
        if issue is not None:
            raise ReviewError(issue, message)
        raise ValueError(message)


def digest(path):
    with path.open('rb') as file:
        return hashlib.file_digest(file, 'sha256').hexdigest()


def destination(name):
    """Map a regular RPM member to a private runtime path. Never install links or run scriptlets."""
    if name == '/usr/libexec/korsi/quickshell/bin/quickshell':
        return 'bin/quickshell'
    if name.startswith('/usr/libexec/korsi/assets/'):
        asset = name.removeprefix('/usr/libexec/korsi/assets/')
        if asset in ASSETS:
            return 'assets/' + asset
    library = re.fullmatch(r'/usr/lib64/(lib[\w-]+\.so\.\d+)(?:\.\d+)*', name)
    if library and library[1] in LIBRARIES:
        return 'lib/' + library[1]
    if name.startswith('/usr/lib64/qt6/plugins/'):
        suffix = name.removeprefix('/usr/lib64/qt6/plugins/')
        if suffix in PLUGINS:
            return 'plugins/' + suffix
    if name.startswith('/usr/lib64/qt6/qml/'):
        folder, _, file = name.removeprefix('/usr/lib64/qt6/qml/').rpartition('/')
        if folder in MODULES and re.fullmatch(r'qmldir|lib\w+\.so', file):
            return f'qml/{folder}/{file}'
    return None


def runtime(repo, work, records, rpm):
    """Use the installer’s Python RPM bindings with two private, in-memory keyrings."""
    require(set(records) == set(PACKAGES), 'Unexpected planner package set')
    transactions = {}
    for key in ('fedora45', 'korsi-local'):
        ts = rpm.TransactionSet()
        ring = rpm.keyring()
        public = (repo / 'verify' / f'{key}.asc').read_bytes()
        require(ring.addKey(rpm.pubkey(public)) == 0 and ts.setKeyring(ring), 'Cannot load planner key')
        transactions[key] = ts

    seen = set()
    total = 0
    for name in PACKAGES:
        record = records[name]
        path = Path(record['path'])
        require(path.parent == Path('Packages') / name[0] and path.name.startswith(name + '-')
                and path.name.endswith('.x86_64.rpm') and digest(repo / path) == record['sha256'],
                f'Unexpected planner input: {name}')
        ts = transactions['korsi-local' if name in ('korsi', 'korsi-quickshell') else 'fedora45']
        with closing(rpm.fd(str(repo / path))) as package:
            header = ts.hdrFromFdno(package)
            require(header['name'] == name and header['arch'] == 'x86_64' and header['openpgp']
                    and header['filedigestalgo'] == 8, f'Unexpected RPM header: {name}')
            files = rpm.files(header)
            with closing(rpm.fd(package, 'r', header['payloadcompressor'])) as payload, \
                    closing(files.archive(payload)) as archive:
                for member in archive:
                    if not stat.S_ISREG(member.mode) or not (relative := destination(member.name)):
                        continue
                    total += member.size
                    require(relative not in seen and archive.hascontent() and total <= 80 * 1024**2,
                            f'Unexpected planner file: {relative}')
                    target = work / relative
                    target.parent.mkdir(parents=True, exist_ok=True)
                    with closing(rpm.fd(str(target), 'w')) as out:
                        archive.readto(out)
                    require(target.stat().st_size == member.size and digest(target) == member.digest,
                            f'File mismatch: {relative}')
                    seen.add(relative)
    needed = {'bin/quickshell', *('lib/' + n for n in LIBRARIES), *('plugins/' + n for n in PLUGINS),
              *('assets/' + n for n in ASSETS), *(f'qml/{n}/qmldir' for n in MODULES)}
    require(needed <= seen, f'Missing runtime files: {sorted(needed - seen)}')
    (work / 'bin/quickshell').chmod(0o700)


def lab_disks(data):
    """Accept only vm_test.py's initial layout. No partition table is not proof of a blank disk."""
    # The installer can expose compressed swap as a disk (zram0).
    rows = [item for item in data['blockdevices'] if not (item['type'] == 'disk'
            and re.fullmatch(r'zram\d+', item['name']) and item['fstype'] == 'swap')]
    disks = {item['name']: item for item in rows if item['type'] == 'disk'}
    require(set(disks) == {'vda', 'vdb'} and sum(item['type'] == 'disk' for item in rows) == 2
            and all(item['type'] in ('disk', 'loop', 'rom', 'zram') for item in rows),
            'Expected exactly the two test disks', ReviewIssue.PROBE)
    target, keep = disks['vda'], disks['vdb']
    require(target['serial'] == 'KORSI-INSTALL' and target['size'] == 20 * 1024**3
            and not target.get('children') and all(target[k] is None for k in ('pttype', 'fstype', 'uuid', 'ptuuid', 'label')),
            'Expected the unpartitioned test target', ReviewIssue.TARGET)
    require(keep['serial'] == 'KORSI-KEEP' and keep['size'] == 512 * 1024**2 and keep['pttype'] == 'gpt'
            and keep['fstype'] is None and len(keep.get('children', [])) == 1,
            'Expected the preservation disk', ReviewIssue.PRESERVATION)
    part, = keep['children']
    require(part['name'] == 'vdb1' and part['type'] == 'part' and part['size'] == 256 * 1024**2
            and part['fstype'] == 'ext4' and part['label'] == 'KORSI_KEEP' and not part.get('children'),
            'Expected the preservation filesystem', ReviewIssue.PRESERVATION)
    for item in (target, keep, part):
        require(item['ro'] is False and item['mountpoints'] in ([], [None]), 'Unexpected disk access or mount',
                ReviewIssue.PROBE)
    require(all(type(d['disk-seq']) is int and d['disk-seq'] > 0 for d in (target, keep))
            and target['disk-seq'] != keep['disk-seq'], 'Expected distinct lab disk identities', ReviewIssue.CHANGED)
    return target, keep


def inspect(sysfs=Path('/sys')):
    try:
        return _probe(sysfs)
    except ReviewError:
        raise
    except (OSError, KeyError, TypeError, ValueError, sp.SubprocessError) as error:
        raise ReviewError(ReviewIssue.PROBE, 'Cannot inspect the test disks') from error


def _probe(sysfs):
    require((sysfs / 'firmware/efi').is_dir() and {p.name for p in (sysfs / 'class/net').iterdir()} == {'lo'},
            'Expected the offline UEFI test VM', ReviewIssue.OFFLINE)
    mount = sp.check_output(['/usr/bin/findmnt', '--noheadings', '--raw', '--output', 'FSTYPE,OPTIONS',
                             '--mountpoint', '/run/install/repo'], text=True, timeout=15)
    filesystem, options = mount.split()
    require(filesystem == 'iso9660' and 'ro' in options.split(','), 'Expected a read-only installer ISO', ReviewIssue.MEDIA)
    columns = 'NAME,TYPE,SERIAL,SIZE,RO,PTTYPE,FSTYPE,LABEL,MOUNTPOINTS,MAJ:MIN,DISK-SEQ,UUID,PTUUID'
    raw = sp.check_output(['/usr/bin/lsblk', '--json', '--bytes', '--tree', '--properties-by', 'udev',
                           '--output', columns], timeout=15)
    disks = lab_disks(json.loads(raw))
    for disk in disks:
        block = sysfs / 'block' / disk['name']
        require((block / 'serial').read_text().strip() == disk['serial']
                and int((block / 'diskseq').read_text()) == disk['disk-seq'], 'The test disks changed', ReviewIssue.CHANGED)
        stats = (block / 'stat').read_text().split()
        require(len(stats) >= 15 and all(int(stats[i]) == 0 for i in (4, 6, 11, 13)),
                'Unexpected disk writes or discards', ReviewIssue.WRITES)
    return disks


def draft(sample):
    return {'sample': sample, 'destination': '/dev/vda', 'exclude': ['/dev/vdb'],
            'space': 'free', 'scheme': 'btrfs', 'applied': False}


def kiosk(sample):
    """Run the planner as install-user. Fedora's session helper owns the VT and PAM session."""
    try:
        user = pwd.getpwnam('install-user')
    except KeyError as error:
        raise ReviewError(ReviewIssue.ACCOUNT, 'Missing installer user') from error
    require(user.pw_uid == user.pw_gid == 1001 and os.getresuid() == (1001,) * 3 and os.getresgid() == (1001,) * 3
            and 0 not in os.getgroups(), 'Expected the unprivileged installer user', ReviewIssue.ACCOUNT)
    require(not any(os.environ.get(name) for name in ('WAYLAND_DISPLAY', 'DISPLAY', 'WAYLAND_SOCKET')),
            'Start the planner from a separate installer session', ReviewIssue.DISPLAY)
    # Use the same compositor and entry point for the isolated sample test.
    # Only the test namespace has no sysfs and a private substitute for the system bus.
    if sample:
        require(not Path('/sys/block').exists() and os.environ.get('DBUS_SYSTEM_BUS_ADDRESS'),
                'Use --check-kiosk for a headless sample')
        flags = ['--headless', '--virtual-monitor=1024x768']
        runtime_dir = '/tmp/runtime'
    else:
        try:
            terminal = os.ttyname(0)
        except OSError as error:
            raise ReviewError(ReviewIssue.CONSOLE, 'Missing installer terminal') from error
        require(terminal == '/dev/tty6' and Path(__file__).resolve() == Path(PLANNER),
                'Expected the installer ISO and virtual console 6', ReviewIssue.CONSOLE)
        before = inspect()
        flags = ['--enable-vt-switch']
        runtime_dir = '/run/user/1001'
    directory = Path(runtime_dir).lstat()
    require(stat.S_ISDIR(directory.st_mode) and directory.st_uid == user.pw_uid and not directory.st_mode & 0o077,
            'Expected a private runtime directory for install-user', ReviewIssue.RUNTIME)
    with tempfile.TemporaryDirectory(prefix='kiosk-', dir=runtime_dir) as tmp:
        env = {'HOME': tmp, 'PATH': '/usr/bin:/usr/sbin', 'LC_ALL': 'C.UTF-8', 'XDG_RUNTIME_DIR': tmp,
               'XDG_CONFIG_DIRS': '/usr/share/anaconda', 'XDG_DATA_DIRS': '/usr/share/anaconda/window-manager:/usr/share',
               'XDG_SESSION_TYPE': 'wayland', 'GSETTINGS_BACKEND': 'memory', 'MESA_SHADER_CACHE_DISABLE': 'true'}
        if sample:
            env.update(DBUS_SYSTEM_BUS_ADDRESS=os.environ['DBUS_SYSTEM_BUS_ADDRESS'],
                       LIBGL_ALWAYS_SOFTWARE='1', LP_NUM_THREADS='1')
        else:
            env.update(XDG_SEAT='seat0', XDG_VTNR='6', KORSI_CONSOLE='1')
        command = ['/usr/bin/dbus-run-session', '--', '/usr/bin/gnome-kiosk', '--wayland', '--no-x11',
                   '--wayland-display=wayland-0', *flags, '--', '/usr/bin/python3', '-IB', PLANNER,
                   '--sample' if sample else '--lab']
        result = sp.run(command, env=env, cwd=tmp, check=True, stdout=sp.PIPE, text=True)
    # The compositor can exit normally on cancellation. Only an explicit
    # review returns a draft. Do not send the draft to the installer journal.
    if not result.stdout:
        return None
    require(result.stdout == json.dumps(draft(sample), sort_keys=True) + '\n', 'Unexpected planner output', ReviewIssue.DRAFT)
    if sample:
        print(result.stdout, end='')
        return None
    require(inspect() == before, 'The VM disks changed during the session', ReviewIssue.CHANGED)
    return REVIEWED


def review(work, sample):
    before = None if sample else inspect()
    # No inherited desktop configuration, host bus, Qt plugins or search paths.
    env = {'PATH': '/usr/bin:/usr/sbin', 'HOME': str(work), 'LC_ALL': 'C.UTF-8',
           'XDG_RUNTIME_DIR': str(work), 'WAYLAND_DISPLAY': str(Path(os.environ['XDG_RUNTIME_DIR']) /
                                                              os.environ['WAYLAND_DISPLAY']),
           'LD_LIBRARY_PATH': str(work / 'lib'), 'QT_PLUGIN_PATH': str(work / 'plugins'),
           'QML_IMPORT_PATH': str(work / 'qml'), 'QT_QPA_PLATFORM': 'wayland',
           'QT_QUICK_CONTROLS_STYLE': 'Basic', 'QT_QUICK_BACKEND': 'software',
           'QT_WAYLAND_DISABLE_WINDOWDECORATION': '1', 'KORSI_PLAN': 'sample' if sample else 'lab',
           'KORSI_CONSOLE': '1' if not sample and os.environ.get('KORSI_CONSOLE') == '1' else '0'}
    code = sp.run([work / 'bin/quickshell', '--no-color', '-p', work / 'planner.qml'], env=env, cwd=work,
                  stdin=sp.DEVNULL, stdout=sys.stderr).returncode
    if code == 0:
        return None
    require(code == REVIEWED, 'The planner closed unexpectedly', ReviewIssue.WINDOW)
    require(sample or inspect() == before, 'The VM disks changed during review', ReviewIssue.CHANGED)
    return draft(sample)


def session_issue(error):
    if isinstance(error, ReviewError):
        return error.issue
    if isinstance(error, sp.CalledProcessError):
        # GNOME Kiosk collapses nonzero child exits to failure. The private
        # stdout pipe can carry a fixed error tag instead of a draft. Only
        # inspect it on failure; never relay arbitrary text or exit codes.
        for issue in ReviewIssue:
            if error.stdout == f'error:{issue.name}\n':
                return issue
        return ReviewIssue.COMPOSITOR
    return ReviewIssue.RUNTIME


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--sample', action='store_true', help='use example data without inspecting any disks')
    mode.add_argument('--lab', action='store_true', help='inspect only the disposable offline VM layout')
    parser.add_argument('--kiosk', action='store_true', help='start GNOME Kiosk in the dedicated installer session')
    args = parser.parse_args()
    if os.geteuid() == 0:
        parser.exit(ReviewIssue.ACCOUNT if args.lab and args.kiosk else 1, 'Run the planner as an unprivileged user.\n')
    if args.kiosk:
        try:
            return kiosk(args.sample)
        except (OSError, ValueError, KeyError, TypeError, sp.SubprocessError) as error:
            parser.exit(1 if args.sample else session_issue(error), f'Cannot start the planner session: {error}\n')
    if not os.environ.get('WAYLAND_DISPLAY') or not os.environ.get('XDG_RUNTIME_DIR'):
        parser.exit(1, 'Use an unprivileged Wayland session inside the Fedora 45 installer runtime.\n')
    try:
        import rpm
    except ImportError:
        parser.exit(1, 'The installer’s Python RPM bindings are required.\n')
    folder = Path(__file__).resolve().parent
    try:
        records = json.loads((folder / 'runtime.json').read_text())
        with tempfile.TemporaryDirectory(prefix='korsi-', dir=os.environ['XDG_RUNTIME_DIR']) as temp:
            work = Path(temp)
            runtime(folder.parent, work, records, rpm)
            shutil.copyfile(folder / 'planner.qml', work / 'planner.qml')
            for name in ('iso', 'forma', 'themes'):
                shutil.copytree(folder / name, work / name)
            result = review(work, args.sample)
        if result:
            print(json.dumps(result, sort_keys=True))
    except (OSError, ValueError, TypeError, KeyError, rpm.error, sp.SubprocessError) as error:
        if args.lab and os.environ.get('KORSI_CONSOLE') == '1':
            issue = error.issue if isinstance(error, ReviewError) else ReviewIssue.PACKAGES
            print(f'error:{issue.name}', flush=True)
        parser.exit(1, f'Cannot review the storage plan: {error}\n')


if __name__ == '__main__':
    sys.exit(main())
