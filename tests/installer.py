"""Check the offline installer harness without starting QEMU or using an ISO."""
from contextlib import contextmanager
import csv
import hashlib
from io import BytesIO, StringIO
import json
import os
from pathlib import Path
import re
import shutil
import socket
import stat
import subprocess as sp
import sys
import tarfile
import tempfile
import unittest
from unittest.mock import Mock, patch
from xml.etree import ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'iso'))
import boot_compare as compare
import boot_inventory as boot
import firmware
import guest
import image
import image_inputs
import install_replay
import measure
import notices
import openfwwf
import preview_plan
import review
import source_notices
import sources
import vm_test as installer


def counters():
    return {disk: dict.fromkeys(installer.WRITE_FIELDS, 0) for disk in installer.DISK_DEVICES}


def qemu_stats(values):
    return [{'device': name, 'stats': stats} for name, stats in values.items()]


def install_drives():
    result = [{'device': 'iso', 'inserted': {'ro': True, 'file': '/lab/installer.iso'}}]
    for name, file, fmt, size in [('target', 'install.qcow2', 'qcow2', 20 * 1024**3),
                                  ('other', 'keep.raw', 'raw', 512 * 1024**2)]:
        result.append({'device': name, 'inserted': {'ro': False, 'file': file, 'backing_file_depth': 0,
                       'image': {'format': fmt, 'virtual-size': size}}})
    return result


# Anaconda on ttyS0: wrapped labels, cursor movement and two rows of separators.
PAGE = b'=' * 80 + b'\x1b[20;1H' + b'=' * 80 + b'\r\n'
PROGRESS = b'\x1b[22;18Hb\r\n' + PAGE + b'Progress\x1b[K\r\n'
# The complete line from the disconnected Fedora 45 trial, including the console redraw.
POST_LINE = b'\x1b[K\x1b[1;24r\x1b[23;1H\x1b[?25l\x1b[?25hKORSI_INSTALLATION_VERIFIED\n'


def initial_summary(planner=False):
    # The first serial screen, before opening any of the Anaconda pages.
    ks = b'forma.ks' if planner else b'korsi.ks'
    prefix = b'Kernel command line: inst.ks=hd:LABEL=KORSI-45-X86_64:/' + ks + b' inst.ksstrict inst.text inst.pauseatsummary\r\n'
    prefix += b'KORSI_MEDIA_VERIFIED\n'
    if planner:
        prefix += b'KORSI_PLANNER_STARTED\nReview the test disks.\nKORSI_PLANNER_REVIEWED\n'
    return (prefix + b'Starting automated install....\r\n' + PAGE +
            b'\x1b[11AInstallation\x1b[14;1H1) [x] Language settings     2) [x] Time settings\r\n'
            b'  (English (United States))     (Etc/UTC timezone)\r\n'
            b'3) [x] Installation source     4) [x] Software selection\r\n'
            b'  (file:///run/install/repo)     (Korsi on Fedora 45)\r\n'
            b'5) [!] Installation Destination     6) [ ] Network configuration\x1b[K\r\n'
            b'  (Kickstart insufficient)     (No network devices available)\x1b[K\r\n'
            b'7) [ ] User creation\x1b[K\r\n  (No user will be created)\x1b[K\r\n'
            b"\x1b[APlease make a selection from the above ['b' to begin installation, 'q' to quit,\r\n"
            b"'r' to refresh]: \x1b[K\x1b[1;24r\x1b[23;18H\x1b[?25l\x1b[?25h")


def manual_choices():
    pages = [
        'Installation Destination\n1) [x] DISK: 20 GiB (vda)\n2) [x] DISK: 512 MiB (vdb)\n'
        '3) [ ] Select all\n2 disks selected; 20.5 GiB capacity; 20.25 GiB free\nrefresh]: 2',
        'Installation Destination\n1) [x] DISK: 20 GiB (vda)\n2) [ ] DISK: 512 MiB (vdb)\n'
        '3) [ ] Select all\n1 disk selected; 20 GiB capacity; 20 GiB free\nrefresh]: c',
        'Partitioning Options\n2) [x] Use All Space\n3) [ ] Use Free Space\nrefresh]: 3',
        'Partitioning Options\n2) [ ] Use All Space\n3) [x] Use Free Space\nrefresh]: c',
        'Partition Scheme Options\n1) [ ] Standard Partition\n2) [x] Btrfs\nrefresh]: c\n'
        'Saving storage configuration...\nChecking storage configuration...',
        'User creation\n1) [x] Create user\n2) Full name\n3) User name\n   aurora\n'
        '4) [x] Use password\n5) Password\n   Password set.\n6) [x] Administrator\nrefresh]: c',
        'Installation\n1) [x] Language settings 2) [x] Time settings\n'
        '3) [x] Installation source 4) [x] Software selection\n(file:///run/install/repo) (Korsi on Fedora 45)\n'
        '5) [x] Installation Destination 6) [ ] Network configuration\n'
        '(Automatic partitioning   (No network devices available)\n    selected)\n'
        '7) [x] User creation\n(Administrator aurora will be\n   created)\n'
        "Please make a selection from the above ['b' to begin installation, 'q' to quit,\n'r' to refresh]: ",
    ]
    return PAGE.join([b'5\r\n'] + [page.encode().replace(b'\n', b'\x1b[K\r\n') for page in pages]) + b'\x1b[?25h'


def install_summary(planner=False):
    return initial_summary(planner) + manual_choices()


def completed_install():
    return (PROGRESS + b'Setting up the installation environment\r\n.\n\nConfiguring storage\r\n'
            b'Creating disklabel on /dev/vda\r\nCreating ext4 on /dev/vda2\r\n'
            b'Creating btrfs on /dev/vda3\r\nCreating btrfs on /dev/vda3\r\n'
            b'Creating btrfs on /dev/vda3\r\nCreating btrfs on /dev/vda3\r\nCreating efi on /dev/vda1\r\n'
            b'Running pre-installation scripts\r\nRunning pre-installation tasks\r\n'
            b'Installing the software\r\nDownloading packages\r\n'
            b'Preparing transaction from installation source\r\n'
            b'Installing app.x86_64 (1/2)\x1b[K\r\nConfiguring filesystem.x86_64\r\n'
            b'Installing base.noarch (2/2)\r\nConfiguring man-db.x86_64\r\n'
            b'Installing boot loader\r\nPerforming post-installation setup tasks\r\n'
            b'Importing certificates\r\nConfiguring installed system\r\nWriting network configuration\r\n'
            b'Creating users\r\nConfiguring addons\r\n\x1b[AGenerating initramfs\x1b[K\r\n....\n'
            b'Running post-installation scripts\r\n' + POST_LINE + b'.\n\n'
            b'Finalizing installation\x1b[K\r\n.\nComplete!\r\nInstallation complete. Press ENTER to quit: \n'
            b'\x1b[?25h[terminated]\r\n[  OK  ] Reached target poweroff.target - System Power Off.\r\r\r\n'
            b'\x1b]3008;end=9707f315a2944f5c81ce4689e2b61e2f\x1b\\[ 2141.496696] reboot: Power down\r\n')


class InstallerTest(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.work = Path(scratch.name)

    def test_packages_only_skips_media_but_still_verifies_inputs(self):
        with patch.object(image_inputs, 'netinst', side_effect=AssertionError('unexpected ISO access')), \
                patch.object(image_inputs, 'resolve', return_value=b'fixture') as resolve, \
                patch.object(image_inputs, 'parse_lock', side_effect=ValueError('invalid package lock')) as parse:
            with self.assertRaisesRegex(ValueError, 'invalid package lock'):
                image_inputs.prepare(self.work, False, packages_only=True)
        resolve.assert_called_once_with(self.work, False)
        parse.assert_called_once_with(b'fixture')

    def test_planner_uses_the_existing_signed_rpms_and_stages_only_sources_and_a_manifest(self):
        paths = []
        for name in (*guest.PACKAGES, 'extra'):
            path = self.work / 'Packages' / name[0] / f'{name}-1-1.x86_64.rpm'
            path.parent.mkdir(exist_ok=True, parents=True)
            path.write_bytes(name.encode())
            paths.append(path)
        with self.assertRaisesRegex(ValueError, 'Missing planner packages'):
            image.stage_planner(self.work, paths[1:])
        with self.assertRaisesRegex(ValueError, 'Unexpected planner package'):
            image.stage_planner(self.work, [*paths, paths[0]])
        staged = image.stage_planner(self.work, paths)
        self.assertIn('planner/planner.qml', staged)
        self.assertIn('planner/iso/InstallDisks.qml', staged)
        self.assertIn('planner/iso/InstallKeyboard.qml', staged)
        for part in ('InstallPane', 'InstallFooter', 'InstallWelcome', 'HostShortcuts'):
            self.assertIn(f'planner/iso/{part}.qml', staged)
        self.assertNotIn('planner/iso/PlannerPreview.qml', staged)
        self.assertFalse(any('KioskPlan' in name for name in staged))
        self.assertNotIn('KioskPlan', (self.work / 'planner/planner.qml').read_text())
        self.assertTrue(all(name.startswith('planner/') and not name.endswith(('.so', '.rpm')) for name in staged))
        records = json.loads((self.work / 'planner/runtime.json').read_text())
        self.assertEqual(set(records), set(guest.PACKAGES))
        for name in guest.PACKAGES:
            self.assertEqual(records[name]['sha256'], hashlib.sha256(name.encode()).hexdigest())
        for name in ('packages.txt', 'verify/rpmkeys', 'verify/fedora45.asc', 'verify/korsi-local.asc'):
            p = self.work / name
            p.parent.mkdir(exist_ok=True)
            p.touch()
        (self.work / 'repodata').mkdir()
        image.kickstart(self.work, set(), set(), planner=staged)
        script = (self.work / 'korsi.ks').read_text()
        for name in staged:
            self.assertEqual(script.count(name), 1)
            self.assertIn(f'{guest.digest(self.work / name)}  {name}\n', script)
        self.assertNotIn('KORSI_PLANNER_', script)
        extra = (image.HERE / 'planner.ks').read_text().rstrip()
        forma = (self.work / 'forma.ks').read_text()
        self.assertEqual(forma.replace(extra + '\n\n', ''), script)
        for variant in (script, forma):
            directory = self.work / 'etc/issue.d'
            directory.mkdir(parents=True, exist_ok=True)
            self.run_service_check(kickstart=variant)
            hint = directory / '60-korsi.issue'
            self.assertIn('niri-session', hint.read_text())
            hint.unlink()
            config = variant.split('%packages')[0].splitlines()
            self.assertEqual([line for line in config if line.startswith('services ')],
                             ['services --enabled=getty@tty1.service --disabled=dnf-makecache.timer'])
            self.assertEqual([line for line in config if line.startswith('selinux ')], ['selinux --enforcing'])
            self.assertEqual([line for line in config if line.startswith('firewall ')],
                             ['firewall --enabled --remove-service=ssh'])
            self.assertIn('rootpw --lock', config)
            self.assertNotIn('autologin', variant)
        self.assertLess(forma.index('KORSI_MEDIA_VERIFIED'), forma.index('KORSI_PLANNER_STARTED'))
        self.assertLess(forma.index('KORSI_PLANNER_REVIEWED'), forma.index('%post '))
        self.assertIn('--erroronfail', extra.splitlines()[0])
        self.assertIn('--user install-user --service anaconda --session-type wayland', extra)
        self.assertIn('--vt 6', extra)
        self.assertIn(f'/usr/bin/python3 -IB {guest.PLANNER} --lab --kiosk', extra)

    def test_planner_kickstart_stops_on_cancel_failure_or_missing_review_status(self):
        # Substitute the guest-only helper, console and login state before running Bash.
        body = (image.HERE / 'planner.ks').read_text().split('\n', 1)[1].split('%end')[0]
        body = body.replace('/dev/console', '/dev/null').replace('/proc/self/loginuid', 'loginuid')
        body = body.replace('/usr/bin/systemd-run', 'unit').replace('/usr/libexec/anaconda/run-in-new-session', 'session')
        functions = ('unit() { echo unit; shift 4; "$@"; }\n'
                     'session() { echo session; [[ ! -v WAYLAND_DISPLAY && ! -v DISPLAY && ! -v XAUTHORITY ]] '
                     '|| return 99; return "$result"; }\n')
        # Anaconda 45.30 sets these even in text mode, before running %pre.
        env = dict(os.environ, WAYLAND_DISPLAY='wl-sysinstall-0', DISPLAY=':1', XAUTHORITY='/root/.Xauthority')
        for uid in (4294967295, 1000):
            (self.work / 'loginuid').write_text(str(uid))
            for status in (guest.REVIEWED, 0, 1, 41, 61, 69, 127, 255):
                run = sp.run(['bash', '-c', f'result={status}\n' + functions + body], cwd=self.work,
                             env=env, text=True, capture_output=True, timeout=5)
                lines = run.stdout.splitlines()
                self.assertEqual('unit' in lines, uid == 1000)
                self.assertEqual(lines.count('session'), 1)
                self.assertEqual(run.returncode == 0, status == guest.REVIEWED)
                self.assertEqual('KORSI_PLANNER_STOPPED' in lines, status != guest.REVIEWED)
                self.assertEqual(installer.PLANNER_REVIEWED.decode() in lines, status == guest.REVIEWED)
                records = [line for line in lines if line.startswith('KORSI_PLANNER_')]
                self.assertEqual(records[1:], ['KORSI_PLANNER_REVIEWED'] if status == guest.REVIEWED else
                                 [f'KORSI_PLANNER_EXIT={status}', 'KORSI_PLANNER_STOPPED'])

    def test_planner_kickstart_removes_only_anacondas_default_display_pair(self):
        body = (image.HERE / 'planner.ks').read_text().split('\n', 1)[1].split('%end')[0]
        body = body.replace('/dev/console', '/dev/null').replace('$(< /proc/self/loginuid)', '4294967295')
        body = body.replace('/usr/libexec/anaconda/run-in-new-session', 'session')
        stub = ('session() { [[ -z ${WAYLAND_DISPLAY-}${DISPLAY-}${WAYLAND_SOCKET-} ]] || return 61; return 42; }\n')
        for wayland, x11, socket in [('wl-sysinstall-0', ':1', ''), ('', '', ''), ('host', ':1', ''),
                                     ('wl-sysinstall-0', ':0', ''), ('wl-sysinstall-0', ':1', '9')]:
            env = {'PATH': os.environ['PATH'], 'WAYLAND_DISPLAY': wayland, 'DISPLAY': x11, 'WAYLAND_SOCKET': socket}
            run = sp.run(['bash', '-c', stub + body], cwd=self.work, env=env, text=True, capture_output=True, timeout=5)
            ok = not socket and (wayland, x11) in (('', ''), ('wl-sysinstall-0', ':1'))
            self.assertEqual(run.returncode == 0, ok)
            self.assertEqual('KORSI_PLANNER_EXIT=61\n' in run.stdout, not ok)
            self.assertNotIn('host', run.stdout)

    def test_planner_extracts_only_known_regular_members_to_private_relative_paths(self):
        self.assertEqual(guest.destination('/usr/lib64/libQt6Core.so.6.11.2'), 'lib/libQt6Core.so.6')
        self.assertEqual(guest.destination('/usr/lib64/qt6/qml/QtQuick/Controls/Basic/qmldir'),
                         'qml/QtQuick/Controls/Basic/qmldir')
        self.assertEqual(guest.destination('/usr/libexec/korsi/assets/fonts/Inter.ttf'), 'assets/fonts/Inter.ttf')
        for path in ('/etc/passwd', '/usr/lib64/libQt6Core.so.5', '/usr/lib64/qt6/plugins/../../x',
                     '/usr/lib64/qt6/qml/QtQuick/../../qmldir', '/usr/libexec/korsi/assets/../planner.qml',
                     '/usr/libexec/korsi/korsi', '/usr/lib64/qt6/qml/QtQuick/custom.qml'):
            self.assertIsNone(guest.destination(path))
        with self.assertRaisesRegex(ValueError, 'package set'):
            guest.runtime(self.work, self.work, {}, None)

    def test_planner_preview_never_shares_a_home_sysfs_or_a_block_device(self):
        cmd = preview_plan.command('/stage2', '/repo', '/display')
        self.assertIn('--unshare-all', cmd)
        self.assertIn('--clearenv', cmd)
        self.assertNotIn('--bind', cmd)
        self.assertEqual([cmd[i + 1] for i, arg in enumerate(cmd) if arg == '--ro-bind'],
                         ['/stage2', '/repo', '/display'])
        self.assertEqual(cmd[cmd.index('--uid') + 1], '65534')
        self.assertEqual(cmd[-2:], ['/run/install/repo/planner/guest.py', '--sample'])
        self.assertNotIn('--lab', cmd)

    def test_kiosk_uses_its_own_compositor_and_buses_without_a_host_socket(self):
        for kwargs in ({}, {'display': '/display', 'machine_id': '/id'}):
            with self.assertRaisesRegex(ValueError, 'one preview display mode'):
                preview_plan.command('/stage2', '/repo', **kwargs)
        cmd = preview_plan.command('/stage2', '/repo', machine_id='/id')
        self.assertEqual([cmd[i + 1] for i, arg in enumerate(cmd) if arg == '--ro-bind'],
                         ['/stage2', '/repo', '/id'])
        for arg in ('--unshare-all', '--clearenv', '--new-session', 'dbus-run-session'):
            self.assertIn(arg, cmd)
        self.assertEqual(cmd[cmd.index('--uid') + 1], '1001')
        self.assertEqual(cmd[cmd.index('--cap-drop') + 1], 'ALL')
        self.assertNotIn('--bind', cmd)
        self.assertNotIn('--lab', cmd)
        self.assertEqual(cmd[-3:], [guest.PLANNER, '--sample', '--kiosk'])

    @contextmanager
    def kiosk_user(self):
        user = Mock(pw_uid=1001, pw_gid=1001)
        private = Mock(st_uid=1001, st_mode=stat.S_IFDIR | 0o700)
        temporary = tempfile.TemporaryDirectory
        with (patch.dict(os.environ, {'DBUS_SYSTEM_BUS_ADDRESS': 'private', 'QT_PLUGIN_PATH': 'outside'}, clear=True),
              patch.object(guest.pwd, 'getpwnam', return_value=user), patch.object(guest, '__file__', guest.PLANNER),
              patch.object(os, 'getresuid', return_value=(1001,) * 3), patch.object(os, 'getresgid', return_value=(1001,) * 3),
              patch.object(os, 'getgroups', return_value=[1001]), patch.object(os, 'ttyname', return_value='/dev/tty6'),
              patch.object(Path, 'lstat', return_value=private), patch.object(guest, 'inspect') as inspect,
              patch.object(tempfile, 'TemporaryDirectory', side_effect=lambda **kw: temporary(dir=self.work)) as tmp,
              patch.object(guest.sp, 'run') as run):
            yield run, inspect, tmp, private

    def test_kiosk_rejects_privilege_display_wrong_console_and_unsafe_runtime(self):
        with self.kiosk_user() as (run, inspect, tmp, private):
            for invalid in (patch.object(os, 'getresuid', return_value=(1001, 1001, 0)),
                            patch.object(os, 'getresgid', return_value=(1001, 0, 1001)),
                            patch.object(os, 'getgroups', return_value=[0, 1001]),
                            patch.dict(os.environ, WAYLAND_DISPLAY='host'), patch.dict(os.environ, DISPLAY=':1'),
                            patch.dict(os.environ, WAYLAND_SOCKET='3'), patch.object(os, 'ttyname', return_value='/dev/tty2'),
                            patch.object(guest, '__file__', str(self.work / 'guest.py'))):
                with invalid, self.assertRaises(ValueError):
                    guest.kiosk(False)
            inspect.assert_not_called()
            for uid, mode in [(0, stat.S_IFDIR | 0o700), (1001, stat.S_IFDIR | 0o755), (1001, stat.S_IFLNK | 0o700)]:
                private.st_uid, private.st_mode = uid, mode
                with self.assertRaisesRegex(ValueError, 'private runtime'):
                    guest.kiosk(False)
            tmp.assert_not_called()
            run.assert_not_called()

    def test_sample_kiosk_uses_only_the_virtual_monitor_and_private_bus(self):
        with self.kiosk_user() as (run, inspect, tmp, _), patch.object(Path, 'exists') as exists:
            exists.return_value = True
            with self.assertRaisesRegex(ValueError, 'headless'):
                guest.kiosk(True)
            exists.return_value = False
            with patch.dict(os.environ, clear=True), self.assertRaisesRegex(ValueError, 'headless'):
                guest.kiosk(True)
            run.assert_not_called()
            run.return_value.stdout = json.dumps(guest.draft(True), sort_keys=True) + '\n'
            with patch('sys.stdout', new=StringIO()) as out:
                self.assertIsNone(guest.kiosk(True))
            self.assertEqual(out.getvalue(), run.return_value.stdout)
            tmp.assert_called_once_with(prefix='kiosk-', dir='/tmp/runtime')
            inspect.assert_not_called()
            cmd = run.call_args.args[0]
            for arg in ('/usr/bin/dbus-run-session', '/usr/bin/gnome-kiosk', '--headless', '--no-x11',
                        '--virtual-monitor=1024x768', '--sample'):
                self.assertIn(arg, cmd)
            self.assertNotIn('--lab', cmd)
            env = run.call_args.kwargs['env']
            self.assertEqual(env['DBUS_SYSTEM_BUS_ADDRESS'], 'private')
            self.assertNotIn('KORSI_CONSOLE', env)

    def test_planner_reports_only_known_failures_and_never_promotes_a_child_exit(self):
        issue = guest.ReviewIssue
        self.assertFalse({0, guest.REVIEWED}.intersection(issue))
        for kind in issue:
            self.assertEqual(guest.session_issue(guest.ReviewError(kind, 'private text')), kind)
            failure = sp.CalledProcessError(1, 'gnome-kiosk', output=f'error:{kind.name}\n')
            self.assertEqual(guest.session_issue(failure), kind)
        for text in ('', None, 'error:42\n', 'error:REVIEWED\n', 'error:ACCOUNT', 'error:ACCOUNT\nprivate text',
                     'error:PROBE\nerror:ACCOUNT\n', json.dumps(guest.draft(False), sort_keys=True) + '\n'):
            failure = sp.CalledProcessError(guest.REVIEWED, 'gnome-kiosk', output=text)
            self.assertEqual(guest.session_issue(failure), issue.COMPOSITOR)
        with self.kiosk_user() as (run, inspect, _, _), patch.object(os, 'geteuid', return_value=1001), \
                patch('sys.argv', ['guest.py', '--lab', '--kiosk']), patch('sys.stderr', new=StringIO()), \
                patch('sys.stdout', new=StringIO()) as out:
            for override, expected in ((patch.dict(os.environ, DISPLAY=':1'), issue.DISPLAY),
                                       (patch.object(os, 'ttyname', side_effect=OSError()), issue.CONSOLE),
                                       (patch.object(os, 'getgroups', return_value=[0]), issue.ACCOUNT)):
                with override, self.assertRaises(SystemExit) as error:
                    guest.main()
                self.assertEqual(error.exception.code, expected)
            inspect.assert_not_called()
            run.assert_not_called()
            self.assertEqual(out.getvalue(), '')

    def test_console_kiosk_only_returns_reviewed_for_an_exact_unapplied_lab_plan(self):
        plan = json.dumps(guest.draft(False), sort_keys=True) + '\n'
        with self.kiosk_user() as (run, inspect, tmp, _), patch('sys.stdout', new=StringIO()) as out:
            run.return_value.stdout = ''
            self.assertIsNone(guest.kiosk(False))
            tmp.assert_called_once_with(prefix='kiosk-', dir='/run/user/1001')
            cmd = run.call_args.args[0]
            self.assertEqual(cmd[-2:], [guest.PLANNER, '--lab'])
            self.assertIn('--enable-vt-switch', cmd)
            self.assertNotIn('--headless', cmd)
            env = run.call_args.kwargs['env']
            self.assertEqual(env['XDG_VTNR'], '6')
            self.assertEqual(env['KORSI_CONSOLE'], '1')
            self.assertNotIn('DBUS_SYSTEM_BUS_ADDRESS', env)
            self.assertNotIn('QT_PLUGIN_PATH', env)
            self.assertEqual(env['XDG_RUNTIME_DIR'], env['HOME'])
            self.assertTrue(run.call_args.kwargs['check'])
            for wrong in (plan * 2, plan.rstrip(), plan.replace('false', 'true'), plan.replace('vda', 'vdb'),
                          json.dumps(guest.draft(True), sort_keys=True) + '\n'):
                run.return_value.stdout = wrong
                with self.assertRaisesRegex(ValueError, 'planner output'):
                    guest.kiosk(False)
            run.return_value.stdout = plan
            inspect.side_effect = ['old', 'new', 'same', 'same']
            with self.assertRaisesRegex(ValueError, 'disks changed'):
                guest.kiosk(False)
            self.assertEqual(guest.kiosk(False), guest.REVIEWED)
            run.side_effect = sp.CalledProcessError(42, 'gnome-kiosk')
            inspect.side_effect = ['same']
            with self.assertRaises(sp.CalledProcessError):
                guest.kiosk(False)
            self.assertEqual(out.getvalue(), '')
            self.assertFalse(list(self.work.iterdir()))

    def test_kiosk_requires_one_unapplied_sample_and_uses_only_a_private_copy(self):
        original = Path(__file__).resolve().parents[1] / 'planner.qml'
        source = original.read_bytes()
        expected = {'sample': True, 'applied': False, 'destination': '/dev/vda', 'exclude': ['/dev/vdb'],
                    'scheme': 'btrfs', 'space': 'free'}
        plan = json.dumps(expected, sort_keys=True) + '\n'
        outputs = (plan, '', plan * 2, 'invalid', json.dumps(dict(expected, applied=True), sort_keys=True),
                   json.dumps(dict(expected, sample=False), sort_keys=True))
        with patch.object(preview_plan.sp, 'run') as run, patch('sys.stdout', new=StringIO()) as out:
            for i, result in enumerate(outputs):
                repo = self.work / str(i) / 'repo'
                (repo / 'planner/iso').mkdir(parents=True)
                scene = repo / 'planner/planner.qml'
                scene.write_bytes(source)
                run.return_value.stdout = result
                if i == 0:
                    preview_plan.check_kiosk('/stage2', repo)
                else:
                    with self.assertRaisesRegex(ValueError, 'sample plan'):
                        preview_plan.check_kiosk('/stage2', repo)
                self.assertEqual(original.read_bytes(), source)
                self.assertIn('KioskPlan {', scene.read_text())
                self.assertTrue((repo / 'planner/iso/KioskPlan.qml').is_file())
                self.assertRegex((repo.parent / 'machine-id').read_text(), r'^[0-9a-f]{32}\n$')
                self.assertTrue(run.call_args.kwargs['check'])
                self.assertEqual(run.call_args.kwargs['timeout'], 120)
            self.assertEqual(out.getvalue().count('passed'), 1)

    def planner_disks(self):
        target = dict(name='vda', type='disk', serial='KORSI-INSTALL', size=20 * 1024**3, ro=False,
                      pttype=None, fstype=None, label=None, uuid=None, ptuuid=None, mountpoints=[])
        target['disk-seq'] = 10
        part = dict(name='vdb1', type='part', size=256 * 1024**2, ro=False, label='KORSI_KEEP',
                    fstype='ext4', mountpoints=[None])
        keep = dict(name='vdb', type='disk', serial='KORSI-KEEP', size=512 * 1024**2, ro=False,
                    pttype='gpt', fstype=None, mountpoints=[None], children=[part])
        keep['disk-seq'] = 11
        return target, keep

    def test_planner_accepts_only_the_two_initial_lab_disks(self):
        target, keep = self.planner_disks()
        part, = keep['children']
        swap = dict(name='zram0', type='disk', fstype='swap')
        self.assertEqual(guest.lab_disks({'blockdevices': [keep, {'type': 'rom'}, target, swap]}), (target, keep))
        for other in ([], [target], [keep, target, target], [keep, target, dict(target, name='vdc')],
                      [keep, target, dict(swap, fstype='ext4')], [keep, {**target, 'disk-seq': 11}],
                      [keep, dict(target, children=[part])], [keep, dict(target, fstype='ext4')],
                      [keep, dict(target, pttype='gpt')], [keep, dict(target, serial='KORSI-KEEP')],
                      [keep, dict(target, ro=True)], [keep, dict(target, size=19 * 1024**3)],
                      [target, dict(keep, children=[])], [target, dict(keep, children=[dict(part, label=None)])],
                      [target, dict(keep, children=[dict(part, mountpoints=['/mnt'])])]):
            with self.subTest(other=other), self.assertRaises(ValueError):
                guest.lab_disks({'blockdevices': other})

    def test_guest_probe_requires_read_only_media_no_network_and_zero_writes(self):
        (self.work / 'firmware/efi').mkdir(parents=True)
        (self.work / 'class/net/lo').mkdir(parents=True)
        disks = self.planner_disks()
        for row in disks:
            path = self.work / 'block' / row['name']
            path.mkdir(parents=True)
            (path / 'serial').write_text(row['serial'])
            (path / 'diskseq').write_text(str(row['disk-seq']))
            (path / 'stat').write_text('0 ' * 17)
        mount = 'iso9660 ro,relatime\n'
        raw = json.dumps({'blockdevices': disks}).encode()
        with patch.object(guest.sp, 'check_output') as read:
            read.side_effect = [mount, raw]
            self.assertEqual(guest.inspect(self.work), disks)
            read.side_effect = ['iso9660 rw,relatime\n']
            with self.assertRaisesRegex(ValueError, 'read-only'):
                guest.inspect(self.work)
            for index in (4, 6, 11, 13):
                stats = ['0'] * 17
                stats[index] = '1'
                (path / 'stat').write_text(' '.join(stats))
                read.side_effect = [mount, raw]
                with self.assertRaisesRegex(ValueError, 'writes'):
                    guest.inspect(self.work)
            (path / 'diskseq').write_text('12')
            read.side_effect = [mount, raw]
            with self.assertRaisesRegex(ValueError, 'disks changed'):
                guest.inspect(self.work)
            (self.work / 'class/net/eth0').mkdir()
            with self.assertRaisesRegex(ValueError, 'offline'):
                guest.inspect(self.work)

    @patch.dict(os.environ, WAYLAND_DISPLAY='test', XDG_RUNTIME_DIR='/run/user/65534', DBUS_SESSION_BUS_ADDRESS='host')
    def test_printing_a_plan_rechecks_the_guest_and_never_applies_a_change(self):
        with patch.object(guest, 'inspect') as inspect, patch.object(guest.sp, 'run') as run:
            run.return_value.returncode = 0
            self.assertIsNone(guest.review(self.work, True))
            run.return_value.returncode = guest.REVIEWED
            self.assertTrue(guest.review(self.work, True)['sample'])
            inspect.assert_not_called()
            env = run.call_args.kwargs['env']
            self.assertNotIn('DBUS_SESSION_BUS_ADDRESS', env)
            self.assertEqual(env['HOME'], str(self.work))
            self.assertEqual(env['WAYLAND_DISPLAY'], '/run/user/65534/test')
            inspect.side_effect = ['before', 'changed']
            with self.assertRaisesRegex(ValueError, 'changed'):
                guest.review(self.work, False)
            inspect.side_effect = ['same', 'same']
            self.assertEqual(guest.review(self.work, False), {'sample': False, 'applied': False, 'space': 'free',
                             'scheme': 'btrfs', 'destination': '/dev/vda', 'exclude': ['/dev/vdb']})
            run.return_value.returncode = 1
            with self.assertRaisesRegex(ValueError, 'unexpectedly'):
                guest.review(self.work, True)
            self.assertFalse(list(self.work.iterdir()))

    def test_previous_image_is_pinned_to_the_original_netinst(self):
        media = self.work / 'previous.iso'
        media.write_bytes(b'lab')
        with patch.object(image, 'netinst', return_value='fresh') as fresh:
            self.assertEqual(image.installer_media(self.work, None), 'fresh')
            fresh.assert_called_once_with(self.work)
            with self.assertRaisesRegex(ValueError, 'invalid input'):
                image.installer_media(self.work, media)
            spec = {'sha256': hashlib.sha256(b'lab').hexdigest(), 'bytes': 3,
                    'netinst': image.SETTINGS['netinst']['sha256']}
            with patch.dict(image.SETTINGS, previous_media=spec):
                self.assertEqual(image.installer_media(self.work, media), media)
                media.write_bytes(b'bad')
                with self.assertRaisesRegex(ValueError, 'invalid input'):
                    image.installer_media(self.work, media)
                spec['netinst'] = 'other'
                with self.assertRaisesRegex(ValueError, 'different netinst'):
                    image.installer_media(self.work, media)

    def test_read_only_media_uses_writable_staging_directories(self):
        media = self.work / 'lab.iso'
        tree = self.work / 'staging'
        tree.mkdir()

        def extract(*args):
            # xorriso would create missing parents with the ISO's 0555 mode.
            commands = args[args.index('-extract'):]
            self.assertEqual(len(commands), 3 * len(image.FEDORA_FILES))
            for i, name in enumerate(image.FEDORA_FILES):
                target = tree / name
                self.assertEqual(commands[i * 3:i * 3 + 3], ('-extract', '/' + name, target))
                self.assertTrue(target.parent.is_dir())
                self.assertTrue(target.parent.stat().st_mode & 0o200)
                target.touch(exist_ok=False)

        with patch.object(image, 'run', side_effect=extract) as run:
            image.extract_media(media, tree)
        run.assert_called_once()
        self.assertFalse((tree / 'EFI/BOOT/grub.cfg').exists())
        (tree / 'EFI/BOOT/grub.cfg').write_text('new menu')

    def test_boot_input_readback_rejects_missing_split_truncated_and_altered_files(self):
        data = b'known'
        media = self.work / 'media'
        media.write_bytes(bytes(2048) + data.ljust(2048, b'\x00'))
        layout = "File data lba:  0 ,    1 ,    1 ,    5 , '/image'\n"
        sha = hashlib.sha256(data).hexdigest()
        manifest = hashlib.sha256(f'{sha} 5 image\n'.encode()).hexdigest()
        with patch.object(boot, 'FEDORA_FILES', ('image',)), patch.object(boot, 'output', return_value=layout), \
                patch.dict(boot.PINS, files=manifest):
            for invalid in ('', layout * 2, layout.replace('0 ,', '1 ,'), layout.replace('5 ,', '2049 ,')):
                with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                    boot.extents(invalid, 8192)
            with self.assertRaises(ValueError):
                boot.extents(layout, 2048)
            files, spans = boot.boot_files(media)
            self.assertEqual(files, {'image': {'bytes': 5, 'sha256': sha}})
            self.assertEqual(spans, {'image': (2048, 5)})
            media.write_bytes(bytes(4096))
            with self.assertRaisesRegex(ValueError, 'boot file digests'):
                boot.boot_files(media)

    def test_boot_candidate_must_be_signed_and_match_one_exact_file(self):
        (self.work / boot.REPO_LOCK).write_bytes(b'lock')
        name = Path(boot.PINS['cdboot']['location']).name
        fingerprint = 'a' * 64
        fields = [['grub2.src.rpm', 'GPL', '8']]
        files = {'boot': {'sha256': fingerprint}}
        with patch.object(boot, 'MATCHES', {name: {'boot': '/gcd.efi'}}), patch.object(boot, 'parse_lock'), \
                patch.object(boot, 'obtain') as obtain, patch.object(boot, 'key', return_value='key'), \
                patch.object(boot, 'verify_signatures') as verify, patch.object(boot, 'run'), \
                patch.object(boot, 'rpm_headers') as headers:
            verify.side_effect = ValueError('Missing Fedora signature')
            with self.assertRaisesRegex(ValueError, 'signature'):
                boot.match_boot_rpms(self.work, files, False)
            self.assertFalse(obtain.call_args.args[-1])
            headers.assert_not_called()
            verify.side_effect = None
            hit = ['/gcd.efi', fingerprint]
            for rows in ([['/other.efi', fingerprint]], [['/gcd.efi', 'b' * 64]], [hit, hit]):
                headers.side_effect = [fields, rows]
                with self.assertRaisesRegex(ValueError, 'matching file digest'):
                    boot.match_boot_rpms(self.work, files, False)
            headers.side_effect = [fields, [hit]]
            boot.match_boot_rpms(self.work, files, True)
            verify.assert_called_with('key', [self.work / 'rpms' / name])
            self.assertTrue(obtain.call_args.args[-1])
            self.assertEqual(files['boot']['rpm_match']['source'], 'grub2.src.rpm')

    def test_installer_archive_listing_keeps_spaces_and_never_follows_links(self):
        sha = hashlib.sha256(b'l bin\n- lib/blob 1.xz\n').hexdigest()
        expected = {'bin': 'l', 'lib/blob 1.xz': '-'}
        with patch.dict(boot.PINS, initramfs=sha, stage2=sha):
            for kind, columns in [('stage2', ' root/root 42 2026-01-01 00:00 squashfs-root/'),
                                  ('initramfs', ' 1 0 0 42 Jan 1 00:00 ')]:
                listing = f'd{columns}lib\n-{columns}lib/blob 1.xz\nl{columns}bin -> /usr/bin\n'
                self.assertEqual(boot.file_list(kind, listing), expected)
                for invalid in (listing * 2, listing.replace('lib/blob', '../blob'), listing.replace('bin -> ', ''),
                                listing.replace('blob 1', 'blob 2'), listing.replace('l' + columns, '-' + columns)):
                    with self.subTest(kind=kind), self.assertRaises(ValueError):
                        boot.file_list(kind, invalid)
                with self.assertRaisesRegex(ValueError, 'Unexpected /lib symlink'):
                    boot.file_list(kind, f'l{columns}lib -> /other\n')

    def test_runtime_paths_are_only_candidates_and_ambiguity_is_retained(self):
        def package(sha, arch='x86_64'):
            return ET.fromstring(f'<package xmlns="urn:rpm" pkgid="{sha}" arch="{arch}">'
                                 '<file>/bin/app</file><file type="dir">/etc/foo</file>'
                                 '<file type="ghost">/etc/foo</file><file>/unrelated</file></package>')

        def primary(sha):
            return ET.fromstring(f'<package xmlns="urn:rpm"><checksum type="sha256">{sha}</checksum>'
                                 f'<location href="Packages/a/app-{sha}.rpm"/><format><license>MIT</license>'
                                 f'<sourcerpm>app-{sha}.src.rpm</sourcerpm></format></package>')

        index = {'filelists': [package('a'), package('b', 'noarch'), package('c', 'i686')],
                 'primary': [primary('a'), primary('b'), primary('c')]}
        contents = {'stage2': {'bin/app': '-', 'etc/foo': 'l'}}
        out = self.work / 'inventory'
        with patch.object(boot, 'packages', side_effect=lambda items: items):
            stats = boot.write_report(out, {}, contents, index)['stage2']
            self.assertEqual((stats['paths'], stats['unmatched'], stats['multiple']), (2, 1, 1))
            self.assertEqual((out / 'stage2.tsv').read_text().splitlines()[1:],
                             ['/bin/app\tfile\t/bin/app\tapp-a.rpm app-b.rpm', '/etc/foo\tsymlink\t\t'])
            self.assertEqual(set(json.loads((out / 'boot.json').read_text())['candidate_rpms']), {'a', 'b'})
            index['primary'] = [primary('a')]
            with self.assertRaisesRegex(ValueError, 'Missing candidate'):
                boot.candidates(index, {'/bin/app'})
            index['primary'].append(primary('a'))
            with self.assertRaisesRegex(ValueError, 'Ambiguous'):
                boot.candidates(index, {'/bin/app'})

    def test_kernel_candidate_can_use_the_archive_lib_alias_without_rewriting_its_path(self):
        files = {'usr/lib/modules/core.ko': '-'}
        contents = {'initramfs': files, 'stage2': dict(files, lib='l')}
        matches = {'/lib/modules/core.ko': {'a'}}
        out = self.work / 'report'
        with patch.object(boot, 'candidates', return_value=(matches, {'a': {'rpm': 'kernel.rpm'}})):
            report = boot.write_report(out, {}, contents, {})
        self.assertEqual(report['stage2']['via_lib'], 1)
        self.assertEqual(report['initramfs']['unmatched'], 1)
        self.assertIn('/usr/lib/modules/core.ko\tfile\t/lib/modules/core.ko\tkernel.rpm',
                      (out / 'stage2.tsv').read_text())

    def test_firmware_lib_alias_requires_verified_link_and_prefers_the_direct_spelling(self):
        files = {'usr/lib/firmware/a': '-', 'usr/lib/firmware/b': '-', 'usr/lib/other': '-'}
        matches = {'/lib/firmware/a': {'a'}, '/lib/firmware/b': {'a'}, '/usr/lib/firmware/b': {'b'}}
        info = {'a': {'rpm': 'old.rpm'}, 'b': {'rpm': 'new.rpm'}}
        with patch.object(boot, 'candidates', return_value=(matches, info)) as find:
            report = boot.write_report(self.work / 'inventory', {}, {'stage2': dict(files, lib='l'),
                                                                     'initramfs': files}, {})
        names = find.call_args.args[1]
        self.assertIn('/lib/firmware/a', names)
        self.assertNotIn('/lib/other', names)
        self.assertEqual(report['stage2']['via_lib'], 1)
        self.assertEqual(report['initramfs']['via_lib'], 0)
        for kind in report:
            table = (self.work / 'inventory' / (kind + '.tsv')).read_text()
            self.assertIn('/usr/lib/firmware/b\tfile\t/usr/lib/firmware/b\tnew.rpm', table)
            self.assertEqual('/usr/lib/firmware/a\tfile\t/lib/firmware/a\told.rpm' in table, kind == 'stage2')

    def test_squashfs_comparison_consumes_file_bytes_and_preserves_literal_links(self):
        data = (b'/ D 1 555 0 0\nlib S 1 777 0 0 usr/lib\nusr/lib/boot\\ file R 1 644 0 0 3 0 0\n'
                b'usr/lib/copy L usr/lib/boot\\ file\nusr/lib/empty R 1 644 0 0 0 3 0\n'
                b'usr/lib/link S 1 777 0 0 /outside\nusr/lib/alias L usr/lib/link\n'
                b'usr/lib/systemd\\\\x2dcryptsetup.slice R 1 644 0 0 0 3 0\n'
                b'#\n# START OF DATA - DO NOT MODIFY\n#\nabc')
        files = compare.squashfs(BytesIO(data))
        self.assertEqual(files['/usr/lib/boot file'], ('file', hashlib.sha256(b'abc').hexdigest()))
        self.assertEqual(files['/usr/lib/empty'], ('file', hashlib.sha256(b'').hexdigest()))
        self.assertEqual(files['/usr/lib/copy'], files['/usr/lib/boot file'])
        self.assertEqual(files['/usr/lib/alias'], ('symlink', '/outside'))
        self.assertIn(r'/usr/lib/systemd\x2dcryptsetup.slice', files)
        self.assertEqual(files['/lib'], ('symlink', 'usr/lib'))
        for bad in (data[:-1], data + b'x', data.replace(b'3 0 0', b'3 1 0'), data.replace(b' L ', b' X '),
                    data.replace(b' L usr/lib/link', b' L usr/missing'), data.replace(b'alias L', b'copy L'),
                    data.replace(b'START OF DATA', b'INVALID')):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                compare.squashfs(BytesIO(bad))

    def test_newc_comparison_matches_hard_links_without_extraction(self):
        def member(name, data=b'', mode=0o100644, links=1, inode=1):
            fields = (inode, mode, 0, 0, links, 0, len(data), 0, 0, 0, 0, len(name) + 1, 0)
            header = b'070701' + ''.join(f'{n:08X}' for n in fields).encode() + name + b'\0'
            return header + b'\0' * (-len(header) % 4) + data + b'\0' * (-len(data) % 4)

        trailer = member(b'TRAILER!!!', mode=0) + b'\0' * 8
        first = member(b'usr/bin/one', links=2)
        last = member(b'usr/bin/two', b'data', links=2)
        body = first + member(b'lib', b'usr/lib', 0o120777, inode=2) + last
        files = compare.initramfs(BytesIO(member(b'.', mode=0o40755) + body + trailer))
        self.assertEqual(files['/usr/bin/one'], ('file', hashlib.sha256(b'data').hexdigest()))
        self.assertEqual(files['/usr/bin/two'], files['/usr/bin/one'])
        self.assertEqual(files['/lib'], ('symlink', 'usr/lib'))
        for bad in (body[:-1], body + trailer + b'bad', first + trailer, last + last + trailer,
                    member(b'other', b'payload', links=2) + last + trailer, member(b'device', mode=0o60600) + trailer,
                    member(b'symlink', mode=0o120777) + trailer, body.replace(b'070701', b'XXXXXX') + trailer):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                compare.initramfs(BytesIO(bad))

    def test_boot_comparison_distinguishes_different_incomplete_and_ambiguous_content(self):
        table = self.work / 'files.tsv'
        table.write_text('path\ttype\trpm_path\tcandidate_rpms\n'
                         '/usr/lib/modules/a\tfile\t/lib/modules/a\ta.rpm b.rpm unknown.rpm\n'
                         '/usr/lib/firmware/c\tsymlink\t/usr/lib/firmware/c\ta.rpm b.rpm\n'
                         '/changed\tfile\t/changed\ta.rpm\n/ghost\tfile\t/ghost\ta.rpm\n'
                         '/unlisted\tfile\t\t\n/missing\tfile\t/missing\ta.rpm unknown.rpm\n')
        regular, link = ('file', 'a' * 64), ('symlink', '../b')
        signed = {'a.rpm': {'/lib/modules/a': regular, '/usr/lib/firmware/c': link, '/ghost': None,
                            '/changed': ('file', 'c' * 64), '/missing': link},
                  'b.rpm': {'/lib/modules/a': regular, '/usr/lib/firmware/c': ('symlink', 'b')}}
        files = dict.fromkeys(('/usr/lib/modules/a', '/changed', '/ghost', '/unlisted', '/missing'), regular)
        files['/usr/lib/firmware/c'] = link
        out = self.work / 'compared.tsv'
        result = compare.compare(table, out, dict(files), signed)
        self.assertEqual(result['results'], dict(file_match=1, symlink_match=1, unlisted=1, incomplete=2, different=1))
        self.assertEqual(result['firmware'], {'symlink_match': 1})
        self.assertEqual(result['matched_paths_by_rpm'], {'a.rpm': 2, 'b.rpm': 1})
        self.assertIn('\t/lib/modules/a\ta.rpm b.rpm\t\t\tunknown.rpm\n', out.read_text())
        self.assertIn('\t../b\t/usr/lib/firmware/c\ta.rpm\tb.rpm\t\t\n', out.read_text())
        for i, archive in enumerate([{}, dict(files, extra=link), {**files, '/changed': link}]):
            with self.assertRaises(ValueError):
                compare.compare(table, self.work / f'bad{i}.tsv', archive, signed)

    def test_boot_comparison_requires_pinned_inventory_and_candidate_names(self):
        path = self.work / 'boot.json'
        table = self.work / 'stage2.tsv'
        table.write_bytes(b'paths')
        path.write_text(json.dumps({'archives': {'stage2': {'sha256': image.digest(table)}}, 'candidate_rpms': {}}))
        with self.assertRaisesRegex(ValueError, 'pinned boot'):
            boot.read_candidates(self.work)
        with patch.dict(boot.PINS, inventory=image.digest(path)):
            self.assertEqual(boot.read_candidates(self.work), {})
            table.write_bytes(b'other')
            with self.assertRaisesRegex(ValueError, 'Changed stage2'):
                boot.read_candidates(self.work)
        with patch.object(compare, 'metadata') as index, self.assertRaisesRegex(ValueError, 'not a boot candidate'):
            compare.candidates(self.work, {}, {'other.rpm'})
        index.assert_not_called()

    def test_candidate_checks_reject_bad_signatures_and_only_fetch_requested_rpms(self):
        def entry(name):
            return ET.fromstring(f'<package xmlns="urn:rpm"><checksum type="sha256">{name}</checksum>'
                                 f'<location href="Packages/{name}/{name}.rpm"/><size package="2"/></package>')

        directory = self.work / 'rpms'
        directory.mkdir()
        (directory / 'a.rpm').touch()
        info = {name: {'rpm': f'{name}.rpm'} for name in 'abc'}
        with patch.object(compare, 'metadata', return_value={'primary': 'pinned'}), \
                patch.object(compare, 'packages', return_value=[entry(n) for n in 'abc']), \
                patch.object(compare, 'key', return_value='public'), \
                patch.object(compare, 'obtain', side_effect=lambda path, *_: path) as fetch, \
                patch.object(compare, 'verify_signatures', side_effect=ValueError('bad signature')), \
                patch.object(compare, 'headers') as read:
            with self.assertRaisesRegex(ValueError, 'bad signature'):
                compare.candidates(self.work, info, {'b.rpm'})
            self.assertEqual([(c.args[0].name, c.args[-1]) for c in fetch.call_args_list], [('a.rpm', False), ('b.rpm', True)])
            read.assert_not_called()
            with patch.object(compare.shutil, 'disk_usage', return_value=Mock(free=0)), \
                    self.assertRaisesRegex(ValueError, 'Insufficient space'):
                compare.candidates(self.work, info, {'b.rpm'})

    def test_candidate_headers_require_exact_package_source_and_digest_algorithm(self):
        record = ['RPM', 'app.rpm', '8', 'app.src.rpm']
        records = {'app.rpm': {'source': 'app.src.rpm'}}
        file = ['-rwxr-xr-x', '/bin/app', 'a' * 64, '']
        link = ['lrwxrwxrwx', '/bin/alias', '', 'app']
        paths = [self.work / 'app.rpm']
        with patch.object(compare, 'run'), patch.object(compare, 'rpm_headers') as query:
            query.return_value = [record, file, link]
            self.assertEqual(compare.headers(paths, 'key', records),
                             {'app.rpm': {'/bin/app': ('file', 'a' * 64), '/bin/alias': ('symlink', 'app')}})
            for bad in ([], [file], [record, file, file], [record, record], [record, ['-', '/bin/app', 'bad', '']],
                        [[*record[:2], '1', record[3]]], [[*record[:3], 'other.src.rpm']]):
                query.return_value = bad
                with self.assertRaises(ValueError):
                    compare.headers(paths, 'key', records)

    def test_preview_extracts_only_pinned_efi_files_and_never_an_installer(self):
        old = self.work / 'old.iso'
        cache = self.work / 'cache'
        with self.assertRaisesRegex(ValueError, 'invalid input'):
            image.preview_media(cache, old, self.work)

        def write(tree, scratch, dest, *, with_planner):
            self.assertFalse(with_planner)
            self.assertEqual(tree, self.work / 'iso')
            self.assertEqual(scratch, self.work)
            dest.write_bytes(b'preview')

        with patch.object(image, 'installer_media', return_value=old) as pin, \
                patch.object(image, 'run') as run, patch.object(image, 'write_iso', side_effect=write):
            media = image.preview_media(cache, old, self.work)
        pin.assert_called_once_with(cache, old)
        self.assertEqual(media.read_bytes(), b'preview')
        self.assertEqual(media.stat().st_mode & 0o777, 0o444)
        args = run.call_args.args
        self.assertEqual(args[args.index('-indev') + 1], old)
        self.assertEqual(args[args.index('-extract') + 1::3],
                         ('/EFI/BOOT/BOOTX64.EFI', '/EFI/BOOT/grubx64.efi',
                          '/EFI/BOOT/mmx64.efi', '/EFI/BOOT/fonts/unicode.pf2'))

    def test_menu_stages_both_configurations_all_assets_and_notices(self):
        boot = self.work / 'EFI/BOOT'
        boot.mkdir(parents=True)
        image.stage_menu(self.work)
        for name in ('grub.cfg', 'BOOT.conf'):
            self.assertEqual((boot / name).read_bytes(), (image.HERE / 'grub.cfg').read_bytes())
        source = image.HERE / 'theme'
        files = {p.relative_to(source).as_posix() for p in source.rglob('*') if p.is_file()}
        self.assertEqual(set(image.THEME_FILES), files)
        for name in files:
            self.assertEqual((boot / 'theme' / name).read_bytes(), (source / name).read_bytes())
        self.assertEqual({p.name for p in (self.work / 'licenses').iterdir()},
                         {'Inter-OFL.txt', 'Vazirmatn-OFL.txt', 'Lucide-LICENSE', 'Lucide-FEATHER-LICENSE'})

    def test_boot_menu_keeps_help_separate_and_waits_for_input(self):
        grub = (image.HERE / 'grub.cfg').read_text()
        entries = re.findall(r"^(?:menuentry|submenu) '([^']+)' --class (\S+) \{", grub, re.M)
        self.assertEqual([name for name, _ in entries], ['Install Korsi on Fedora 45',
                         installer.SERIAL_ENTRY.decode(), 'Before you install', 'Power off'])
        for _, icon in entries:
            self.assertIn(f'icons/{icon}.png', image.THEME_FILES)
        self.assertEqual(re.findall(r'^\s*set timeout=(\S+)', grub, re.M), ['-1', '-1'])
        help_page = grub.split("submenu 'Before you install'", 1)[1]
        self.assertIn('cat /KORSI-README.txt', help_page)
        self.assertIn('halt', help_page)
        for instruction in ('linux ', 'initrd ', 'normal_exit', 'read ', 'configfile '):
            self.assertNotIn(instruction, help_page)
        self.assertIn('terminal_output --append serial_efi0', grub)
        self.assertIn('if terminal_output gfxterm', grub)
        guide = (image.HERE / 'media.txt').read_text(encoding='ascii').splitlines()
        self.assertLessEqual(len(guide), 19)
        self.assertLessEqual(max(map(len, guide)), 76)
        if checker := shutil.which('grub-script-check'):
            sp.run([checker, image.HERE / 'grub.cfg'], check=True)

    def test_optional_menu_adds_one_serial_choice_and_fits_the_same_panel(self):
        boot = self.work / 'EFI/BOOT'
        boot.mkdir(parents=True)
        image.stage_menu(self.work, with_planner=True)
        grub = (boot / 'grub.cfg').read_text()
        self.assertEqual(grub, (boot / 'BOOT.conf').read_text())
        entries = re.findall(r"^(?:menuentry|submenu) '([^']+)'", grub, re.M)
        self.assertEqual(entries, ['Install Korsi on Fedora 45', image.SERIAL_TITLE, 'Before you install',
                                   image.PLANNER_TITLE, 'Power off'])
        kernels = [line.split() for line in grub.splitlines() if line.lstrip().startswith('linux ')]
        self.assertEqual(len(kernels), 3)
        self.assertIn(f'inst.ks=hd:LABEL={image.LABEL}:/forma.ks', kernels[-1])
        self.assertEqual([word.replace('/forma.ks', '/korsi.ks') for word in kernels[-1]], kernels[1])
        self.assertIn('inst.pauseatsummary', kernels[-1])
        self.assertIn('console=ttyS0,115200n8', kernels[-1])
        self.assertEqual(grub.count(':/forma.ks'), 1)
        theme = (boot / 'theme/menu.txt').read_text()
        height, row, gap = [int(re.search(rf'^    {k} = (\d+)$', theme, re.M)[1])
                            for k in ('height', 'item_height', 'item_spacing')]
        self.assertLessEqual(5 * row + 4 * gap + 2, height)
        if checker := shutil.which('grub-script-check'):
            sp.run([checker, boot / 'grub.cfg'], check=True)

    def test_grub_layers_and_menu_rows_fit_the_panel(self):
        theme = image.HERE / 'theme'
        for name, count in [('menu', 4), ('guide', 1)]:
            config = (theme / f'{name}.txt').read_text()
            # GRUB paints a canvas in reverse component order.
            self.assertLess(config.index('+ boot_menu'), config.index('+ image'))
            rows = config.split('+ boot_menu {', 1)[1].split('}', 1)[0]
            properties = dict(re.findall(r'^\s*(\w+) = "?([^"\n]+)', rows, re.M))
            self.assertIn(properties['item_font'].encode() + b'\0', (theme / 'boot.pf2').read_bytes())
            height = int(properties['item_height'])
            spacing = int(properties.get('item_spacing', 0))
            # PNG IHDR height of the extra top/bottom strips around the focus row.
            border = sum(int.from_bytes((theme / f'active_{side}.png').read_bytes()[20:24], 'big')
                         for side in ('n', 's'))
            self.assertLessEqual(count * height + (count - 1) * spacing + border, int(properties['height']))

    def test_serial_selection_requires_a_fresh_focus_change(self):
        log = self.work / 'install.serial.log'
        log.write_bytes(b'*' + installer.SERIAL_ENTRY)
        proc = Mock(**{'poll.return_value': None})
        keys = []

        @contextmanager
        def qmp(work):
            def send(name, **args):
                self.assertEqual(name, 'send-key')
                keys.append(args['keys'][0]['data'])
                with log.open('ab') as stream:
                    stream.write(reply)
            yield send

        with patch.object(installer, 'qmp', qmp), patch('time.sleep'), patch('sys.stdout', new=StringIO()):
            reply = b'error: unreadable font'
            with self.assertRaisesRegex(ValueError, 'GRUB error'):
                installer.select_serial(self.work, proc, log)
            self.assertEqual(keys, ['down'])
            log.write_bytes(b'*' + installer.SERIAL_ENTRY)
            reply = b' ' + installer.SERIAL_ENTRY
            with patch('time.monotonic', side_effect=[0, 0, 0, 181]), self.assertRaises(RuntimeError):
                installer.select_serial(self.work, proc, log)
            self.assertEqual(keys, ['down', 'down'])
            reply = b'*' + installer.SERIAL_ENTRY
            installer.select_serial(self.work, proc, log)
            self.assertEqual(keys[-2:], ['down', 'ret'])

    def test_menu_stops_without_selecting_an_entry(self):
        log = self.work / 'menu.serial.log'
        log.write_bytes(installer.SERIAL_ENTRY)
        proc = Mock(spec=sp.Popen, **{'poll.return_value': None, 'wait.return_value': 0})
        order = []

        @contextmanager
        def qmp(work):
            def command(name, **args):
                order.append(name)
                if name == 'screendump':
                    self.assertEqual(Path(args['filename']), work / 'menu.ppm')
                if name == 'query-blockstats':
                    return qemu_stats(counters())
            yield command

        with patch.object(installer, 'qmp', qmp), patch('sys.stdout', new=StringIO()):
            installer.menu_only(self.work, proc, log, timeout=1)
        self.assertEqual(order, ['stop', 'query-blockstats', 'screendump', 'quit'])
        self.assertFalse((self.work / 'install.passed').exists())

    def test_planner_request_does_not_fall_back_to_a_different_boot_entry(self):
        log = self.work / 'install.serial.log'
        log.write_bytes(installer.SERIAL_ENTRY + b'\nPower off')
        proc = Mock(**{'poll.return_value': None})
        keys = []

        @contextmanager
        def qmp(work):
            def send(name, **args):
                key = args['keys'][0]['data']
                keys.append(key)
                with log.open('ab') as output:
                    output.write({'end': b'*Power off', 'up': b'*' + selected, 'ret': b''}[key])
            yield send

        with patch.object(installer, 'qmp', qmp), patch('time.sleep'), patch('sys.stdout', new=StringIO()):
            with self.assertRaisesRegex(ValueError, 'Build the ISO'):
                installer.select_serial(self.work, proc, log, with_planner=True)
            self.assertEqual(keys, [])
            log.write_bytes(installer.PLANNER_ENTRY + b'\nPower off')
            selected = installer.SERIAL_ENTRY
            with patch('time.monotonic', side_effect=[0, 0, 0, 0, 181]), self.assertRaises(RuntimeError):
                installer.select_serial(self.work, proc, log, with_planner=True)
            self.assertEqual(keys, ['end', 'up'])
            selected = installer.PLANNER_ENTRY
            installer.select_serial(self.work, proc, log, with_planner=True)
            self.assertEqual(keys[-3:], ['end', 'up', 'ret'])
        with (patch('sys.argv', ['vm_test.py', 'install', '--with-planner', 'test.iso', str(self.work / 'vm')]),
              patch('sys.stderr', new=StringIO()) as err, self.assertRaises(SystemExit)):
            installer.main()
        self.assertIn('requires --display', err.getvalue())
        self.assertFalse((self.work / 'vm').exists())

    def test_preview_requires_visible_selection_return_and_untouched_disks(self):
        log = self.work / 'preview.serial.log'
        proc = Mock(**{'poll.return_value': None, 'wait.return_value': 0})
        frames = {'menu.ppm': b'menu', 'selected.ppm': b'selected', 'back.ppm': b'menu',
                  'guide.ppm': b'guide', 'text.ppm': b'text'}
        replies = [b'*' + installer.SERIAL_ENTRY, b'*Before you install', b'*Read text guide',
                   b'Press Esc again for the boot menu.', b'*Read text guide', b'Power off',
                   b'*Power off', b'']
        keys = []
        values = counters()

        @contextmanager
        def qmp(work):
            keys.clear()
            log.write_bytes(b'Power off')

            def command(name, **args):
                if name == 'send-key':
                    with log.open('ab') as data:
                        data.write(replies[len(keys)])
                    keys.append(args['keys'][0]['data'])
                elif name == 'screendump':
                    path = Path(args['filename'])
                    self.assertEqual(path.parent, work)
                    path.write_bytes(frames[path.name])
                else:
                    self.assertEqual(name, 'query-blockstats')
                    return qemu_stats(values)
            yield command

        log.write_bytes(b'Power off')
        with patch.object(installer, 'qmp', qmp), patch('time.sleep'), patch('sys.stdout', new=StringIO()):
            for name, message in [('selected.ppm', 'selection'), ('back.ppm', 'restore'),
                                  ('guide.ppm', 'different screens')]:
                with self.subTest(name=name), patch.dict(frames, {name: b'text' if name == 'back.ppm' else b'menu'}), \
                        self.assertRaisesRegex(ValueError, message):
                    installer.exercise_guide(self.work, proc, log, 1)
            values['target']['wr_bytes'] = 1
            with self.assertRaisesRegex(ValueError, 'writes or discards'):
                installer.exercise_guide(self.work, proc, log, 1)
            self.assertEqual(keys[-1], 'end')
            values['target']['wr_bytes'] = 0
            installer.exercise_guide(self.work, proc, log, 1)
            self.assertEqual(keys, ['down', 'down', 'ret', 'ret', 'esc', 'esc', 'end', 'ret'])
            proc.wait.assert_called_once()
            replies[-1:] = [b'*' + installer.PLANNER_ENTRY, b'*Power off', b'']
            frames['planner.ppm'] = b'planner'
            installer.exercise_guide(self.work, proc, log, 1, with_planner=True)
            self.assertEqual(keys[-4:], ['end', 'up', 'down', 'ret'])
            self.assertFalse((self.work / 'install.passed').exists())

    def test_packages_only_fetch_key_and_verify_retained_lock_offline(self):
        with patch.object(image_inputs, 'netinst', side_effect=AssertionError('unexpected ISO access')), \
                patch.object(image_inputs, 'resolve', return_value=b'fixture') as resolve, \
                patch.object(image_inputs, 'parse_lock', return_value={'app.rpm': {'bytes': 123, 'location': 'app.rpm'}}), \
                patch.object(image_inputs, 'key', return_value='key') as key, \
                patch.object(image_inputs, 'obtain', return_value='app') as obtain, \
                patch.object(image_inputs, 'verify_signatures') as verify, \
                patch.object(image_inputs, 'cached_packages', return_value=['app']) as cached:
            image_inputs.prepare(self.work, True, packages_only=True)
            key.assert_called_once_with(self.work, True)
            verify.assert_called_once_with('key', ['app'])
            image_inputs.prepare(self.work, False, packages_only=True)
            cached.assert_called_once_with(self.work)
            obtain.assert_called_once()
            resolve.assert_called_once_with(self.work, True)

    def test_host_report_matches_sorted_guest_inventory(self):
        tree = self.work / 'iso'
        files = [tree / 'Packages/z/zeta.rpm', tree / 'Packages/a/alpha.rpm']
        for path in files:
            path.parent.mkdir(parents=True)
            path.write_bytes(path.name.encode())
        report = self.work / 'packages.tsv'
        headers = [('zeta', '1:2-3', 'noarch', 'zeta-2-3.src.rpm', 'MIT AND ISC', '100'),
                   ('alpha', '4-5', 'x86_64', 'alpha-4-5.src.rpm', 'MIT', '200')]
        with patch.object(image, 'rpm_headers', return_value=headers):
            names = image.package_inventory(tree, files, self.work / 'db', report)
        self.assertEqual(names, {'alpha', 'zeta'})
        self.assertFalse((tree / 'packages.tsv').exists())
        with report.open(newline='') as data:
            rows = list(csv.DictReader(data, delimiter='\t'))
        self.assertEqual((tree / 'packages.txt').read_text(), 'alpha.x86_64 4-5\nzeta.noarch 1:2-3\n')
        self.assertEqual([f"{r['name.arch']} {r['evr']}" for r in rows],
                         (tree / 'packages.txt').read_text().splitlines())
        self.assertEqual(rows[1]['sourcerpm'], 'zeta-2-3.src.rpm')
        self.assertEqual(rows[1]['rpm_license'], 'MIT AND ISC')
        self.assertEqual(rows[1]['logical_installed_bytes'], '100')
        for path, row in zip(reversed(files), rows, strict=True):
            self.assertEqual(row['iso_path'], path.relative_to(tree).as_posix())
            self.assertEqual(int(row['rpm_bytes']), path.stat().st_size)
            self.assertEqual(row['sha256'], hashlib.sha256(path.read_bytes()).hexdigest())

    def test_incomplete_or_ambiguous_rpm_headers_fail_the_build(self):
        package = self.work / 'one.rpm'
        package.write_bytes(b'staged RPM')
        good = ('one', '1-2', 'noarch', 'one-1-2.src.rpm', 'MIT', '123')
        cases = [([], [package]), ([good, good], [package, package])]
        for pos, value in [(2, 'aarch64'), (3, '(none)'), (4, '(none)'), (5, '-1')]:
            row = list(good)
            row[pos] = value
            cases.append(([row], [package]))
        for headers, files in cases:
            with self.subTest(headers=headers), patch.object(image, 'rpm_headers', return_value=headers), \
                    self.assertRaises(ValueError):
                image.package_inventory(self.work, files, self.work / 'db', self.work / 'packages.tsv')
        self.assertFalse((self.work / 'packages.txt').exists())
        self.assertFalse((self.work / 'packages.tsv').exists())

    def test_source_review_binds_payload_headers_local_signatures_and_inventory(self):
        info = {'fedora_packages': image.SETTINGS['lock'], 'fedora': '45', 'architecture': 'x86_64',
                'korsi_packages': {}}
        fedora = 'alpha.noarch\t2-1\talpha-2-1.src.rpm\tISC\tPackages/a/alpha.rpm\tsha\t42\t50\n'
        report = '\t'.join(image.REPORT_FIELDS) + '\n' + fedora
        inventory = 'alpha.noarch 2-1\n'
        for name in ('korsi-quickshell', 'korsi'):
            file = f'Packages/k/{name}-1-2.x86_64.rpm'
            info['korsi_packages'][file] = {'signed': 'a' * 64}
            report += f'{name}.x86_64\t1-2\t{name}-1-2.src.rpm\tMIT\t{file}\t' + 'a' * 64 + '\t34\t50\n'
            inventory += f'{name}.x86_64 1-2\n'
        info['inventory'] = hashlib.sha256(inventory.encode()).hexdigest()
        (self.work / 'buildinfo.json').write_text(json.dumps(info))
        (self.work / 'packages.txt').write_text(inventory)
        tsv = self.work / 'packages.tsv'
        with patch.dict(sources.PINS, fedora_rows=hashlib.sha256(fedora.encode()).hexdigest()):
            for before, after in [('alpha-2-1.src.rpm', 'beta.src.rpm'), ('ISC', 'MIT'), ('sourcerpm', 'source'),
                                  ('a' * 64, 'b' * 64), ('korsi-1-2.src.rpm', 'wrong.src.rpm')]:
                tsv.write_text(report.replace(before, after))
                with self.subTest(before=before), self.assertRaises(ValueError):
                    sources.read_payload(self.work)
            tsv.write_text(report)
            record, rows = sources.read_payload(self.work)
            self.assertEqual(record, info)
            self.assertEqual(len(rows), 3)
            (self.work / 'packages.txt').write_text(inventory + 'extra.x86_64 2-1\n')
            with self.assertRaisesRegex(ValueError, 'inventory'):
                sources.read_payload(self.work)

    def test_comparison_uses_the_available_payload_digest_on_rpm_4_and_6(self):
        for tag in ('PAYLOADDIGEST', 'PAYLOADSHA256'):
            with patch.object(image, 'output', return_value=f'SHA256HEADER\n{tag}\n'):
                self.assertEqual(image.comparison_query().split('\t')[-2:], ['%{SHA256HEADER}', '%{' + tag + '}\n'])
        for missing in ('', 'PAYLOADSHA256', 'SHA256HEADER\nPAYLOADDIGESTALT'):
            with patch.object(image, 'output', return_value=missing), self.assertRaisesRegex(ValueError, 'digest tag'):
                image.comparison_query()

    def test_only_the_unsigned_reference_uses_digest_only_verification(self):
        key = 'A' * 40
        signed = self.work / 'signed'
        signed.mkdir()
        for name in ('local-test.asc', 'app1.rpm', 'runtime.rpm'):
            (signed / name).write_bytes(b'signed')
        reference = self.work / 'original.rpm'
        reference.write_bytes(b'original')
        row = ['korsi', image.VERSION.replace('-', '~') + '-1.fc45', 'x86_64', 'b' * 64, 'c' * 64]
        for i, (signature, original, error) in enumerate([
                ('', row, 'Missing Korsi signature'),
                (f'signature, key fingerprint: {key}: OK', [*row[:4], 'd' * 64], 'differs'),
                (f'signature, key ID {key[-8:]}: OK', row[:3], 'differs')]):
            folder = self.work / str(i)
            (folder / 'verify').mkdir(parents=True)
            with patch.object(image, 'run'), patch.object(image, 'comparison_query', return_value='query'), \
                    patch.object(image, 'output', side_effect=['fpr:::::::::' + key, signature, 'OK']) as output, \
                    patch.object(image, 'rpm_headers', return_value=[row[:len(original)], original]), \
                    self.assertRaisesRegex(ValueError, error):
                image.stage_korsi(signed, (reference, reference), folder, folder)
            self.assertEqual(output.call_args_list[1].args[-3:-1], ('_pkgverify_level all', '-Kv'))
            if signature:
                self.assertEqual(output.call_args_list[2].args[-3:], ('_pkgverify_level digest', '-Kv', reference))
            else:
                self.assertEqual(output.call_count, 2)

    def test_notice_selection_separates_rpm_flags_from_filename_candidates(self):
        row = {'sourcerpm': 'a.src.rpm', 'evr': '1-1', 'rpm_license': 'MIT'}
        header = ['RPM', 'a', '8', 'a.src.rpm', 'MIT', '1-1']
        link = ['lrwxrwxrwx', '/usr/share/licenses/a/COPYING', '', 'TERMS', '128', '5']

        def file(path, flags='0'):
            return ['-r--r--r--', path, 'a' * 64, '', flags, '123']

        entries = [header, link, file('/usr/lib64/python/LICENSE.txt', '130'), file('/usr/share/doc/a/COPYING.LIB'),
                   file('/usr/libexec/korsi/assets/fonts/Inter-OFL.txt'), file('/usr/share/doc/a/COPYINGRIGHT'),
                   file('/usr/share/qt6/wayland/protocols/MIT_LICENSE.txt'), file('/usr/bin/go-licenses.bash'),
                   file('/usr/share/doc/a/README.md'), ['drwxr-xr-x', '/licenses', '', '', '128', '0']]
        found = notices.select(entries, {'a': row})['a']
        self.assertEqual(found[link[1]], {'reason': 'rpm_license', 'symlink': 'TERMS'})
        self.assertEqual(found[entries[2][1]], {'reason': 'rpm_license', 'sha256': 'a' * 64, 'bytes': 123})
        self.assertEqual({path for path, f in found.items() if f['reason'] == 'filename'},
                         {entries[i][1] for i in (3, 4, 6)})
        self.assertEqual(len(found), 5)
        for pos, replacement in [(1, 'b'), (2, '1'), (3, 'b.src.rpm'), (4, 'ISC'), (5, '1-2')]:
            changed = header.copy()
            changed[pos] = replacement
            with self.subTest(header=changed), self.assertRaises(ValueError):
                notices.select([changed], {'a': row})
        for invalid in ([], [link], [header, header], entries + [link], [header, file('/../escape', '128')],
                        [header, [*link[:3], '', *link[4:]]], [header, [*file('/terms', '128')[:-1], '9999999']],
                        [header, ['-rw-------', '/terms', 'bad', '', '128', '12']]):
            with self.subTest(records=invalid), self.assertRaises(ValueError):
                notices.select(invalid, {'a': row})

    @staticmethod
    def notice_stream(entries):
        stream = BytesIO()
        with tarfile.open(fileobj=stream, mode='w') as archive:
            for name, data in entries:
                item = tarfile.TarInfo(name)
                if isinstance(data, str):
                    item.type = tarfile.SYMTYPE
                    item.linkname = data
                    archive.addfile(item)
                else:
                    item.size = len(data)
                    archive.addfile(item, BytesIO(data))
        stream.seek(0)
        return stream

    def test_notice_collection_keeps_distinct_records_but_never_extracts_paths_or_links(self):
        sha = hashlib.sha256(b'abc').hexdigest()
        entry = {'reason': 'rpm_license', 'sha256': sha, 'bytes': 3}
        selected = {'/terms': entry, '/other': dict(entry, reason='filename'),
                    '/link': {'symlink': 'terms', 'reason': 'rpm_license'}}
        stream = self.notice_stream([('./terms', b'abc'), ('./other', b'abc'), ('./link', 'terms'),
                                     ('../outside', b'ignored'), ('./elsewhere', '/etc')])
        notices.collect(stream, selected, self.work)
        self.assertEqual(list(self.work.iterdir()), [self.work / sha])
        self.assertEqual((self.work / sha).read_bytes(), b'abc')
        row = {'sourcerpm': 'a.src.rpm', 'rpm_license': 'MIT', 'sha256': '1' * 64}
        info = {'inventory': 'pinned', 'iso': 'image', 'korsi_key': 'key'}
        data = notices.report(info, {'a': row, 'b': row, 'c': dict(row, sourcerpm='c.src.rpm')},
                              {'a': selected, 'b': {}, 'c': {}})
        self.assertEqual(data['sources_without_entries'], {'c.src.rpm': ['c']})
        self.assertEqual(data['binaries']['b']['notices'], {})
        self.assertEqual(data['summary'], {'rpms': 3, 'rpms_with_entries': 1, 'sources': 2,
                         'sources_without_entries': 1, 'rpm_license': 2, 'filename': 1, 'symlinks': 1,
                         'unique_files': 1, 'unique_bytes': 3})

    def test_notice_collection_rejects_changed_missing_and_repeated_members(self):
        member = ('./note', b'abc')
        selected = {'/note': {'sha256': hashlib.sha256(b'abc').hexdigest(), 'bytes': 3}}
        for entries in ([], [member, member], [('./note', b'abd')], [('./note', b'ab')], [('./note', 'file')]):
            with self.subTest(entries=entries), self.assertRaises(ValueError):
                notices.collect(self.notice_stream(entries), selected, self.work)
        with self.assertRaisesRegex(ValueError, 'link differs'):
            notices.collect(self.notice_stream([('./link', 'other')]), {'/link': {'symlink': 'note'}}, self.work)

    def test_notice_review_checks_even_empty_rpms_and_discards_partial_output(self):
        package = self.work / 'a.rpm'
        package.write_bytes(b'abc')
        row = {'name.arch': 'a', 'rpm_bytes': '3', 'sha256': '1' * 64, 'iso_path': 'Packages/a/a.rpm',
               'sourcerpm': 'a.src.rpm', 'rpm_license': 'MIT', 'evr': '1-1'}
        args = Mock(out=self.work / 'result', cache=self.work)
        info = {'korsi_key': 'key', 'korsi_packages': {}}
        with patch.object(notices, 'read_payload', return_value=(info, [row])), \
                patch.object(notices, 'stage_korsi', return_value=('other', {})) as stage, \
                patch.object(notices, 'cached_packages', return_value=[package]) as cache, \
                patch.object(notices, 'rpm_headers', return_value=[['RPM', 'a', '8', 'a.src.rpm', 'MIT', '1-1']]), \
                patch.object(notices, 'run'), patch.object(notices, 'key'), patch('subprocess.Popen') as proc:
            with self.assertRaisesRegex(ValueError, 'signing key'):
                notices.review(args)
            cache.assert_not_called()
            stage.return_value = ('key', {})
            with self.assertRaisesRegex(ValueError, 'RPM mismatch'):
                notices.review(args)
            proc.assert_not_called()
            self.assertEqual(list(self.work.iterdir()), [package])
            args.out.symlink_to(self.work / 'absent')
            with self.assertRaisesRegex(ValueError, 'new output directory'):
                notices.review(args)

    def test_source_notices_check_the_fedora_records_and_derive_gaps_again(self):
        info = {'iso': 'image', 'inventory': 'inventory', 'korsi_key': 'key'}
        row = {'name.arch': 'a.noarch', 'sourcerpm': 'a.src.rpm', 'rpm_license': 'MIT', 'sha256': 'a' * 64}
        data = notices.report(info, {'a.noarch': row}, {'a.noarch': {}})
        sha = hashlib.sha256(json.dumps(data['binaries'], sort_keys=True).encode()).hexdigest()
        with patch.dict(source_notices.PINS, fedora_notice_records=sha):
            self.assertEqual(source_notices.groups(info, [row], data), {'a.src.rpm': ['a.noarch']})
            for change in ({'iso': 'other'}, {'sources_without_entries': {}}, {'summary': {}}):
                with self.assertRaisesRegex(ValueError, 'report differs'):
                    source_notices.groups(info, [row], dict(data, **change))
            data['binaries']['a.noarch']['notices']['invented'] = {}
            with self.assertRaisesRegex(ValueError, 'Fedora notice records'):
                source_notices.groups(info, [row], data)

    def test_source_notice_candidates_and_hints_do_not_follow_links_or_execute_specs(self):
        upstream = self.notice_stream([('src/LICENSE.txt', b'abc'), ('src/COPYING', '/outside'),
                                       ('src/foo.c', b'// SPDX-License-Identifier: MIT'),
                                       ('src/test', b'\x00Licensed under a license'),
                                       ('src/late', b'x' * 8192 + b'Permission is hereby granted'),
                                       ('src/embedded.tar', b'not opened')])
        outer = self.notice_stream([('./COPYRIGHT', b'abc'), ('./source.tar', upstream.getvalue()),
                                    ('./package.spec', b'Copyright (C)\n%build\nexit 1'),
                                    ('./script', b'Licensed under a license')])
        result = source_notices.inspect_archive(outer, self.work)
        sha = hashlib.sha256(b'abc').hexdigest()
        self.assertEqual(result['filenames'], [{'path': 'COPYRIGHT', 'bytes': 3, 'sha256': sha}])
        self.assertEqual(result['header_hints'], ['script'])
        self.assertEqual(result['archives'], {'source.tar': {
            'filenames': [{'path': 'src/LICENSE.txt', 'bytes': 3, 'sha256': sha}], 'header_hints': ['src/foo.c']}})
        self.assertEqual(list(self.work.iterdir()), [self.work / sha])
        self.assertEqual((self.work / sha).read_bytes(), b'abc')

    def test_source_notice_reader_rejects_ambiguous_paths_and_bad_archives(self):
        for entries in [[('./a', b'1'), ('a', b'2')], [('../LICENSE', b'x')], [('/COPYING', b'x')],
                        [('source.tar', '/outside')], [('LICENSE', b'')], [('COPYRIGHT', b'0' * (2 * 1024**2 + 1))],
                        [('source.tgz', b'truncated')], []]:
            with self.subTest(name=entries[0][0] if entries else 'empty'), \
                    self.assertRaises((ValueError, tarfile.TarError)):
                source_notices.inspect_archive(self.notice_stream(entries), self.work)
        self.assertEqual(list(self.work.iterdir()), [])

    def test_source_notice_review_stays_offline_and_keeps_shim_separate(self):
        name = 'shim-16.1-7.src.rpm'
        extra = Path(sources.PINS['shim_unsigned']['location']).name
        args = Mock(cache=self.work, notices=self.work / 'notices.json', out=self.work / 'review', fetch=[])
        args.notices.write_bytes(b'{}')
        row = {'name.arch': 'shim-x64.x86_64', 'sourcerpm': name}
        missing = {'status': 'missing', 'bytes': 3}
        found = {'status': 'signature verified', 'bytes': 3, 'sha256': 'a' * 64}
        with patch.object(source_notices, 'read_payload', return_value=({}, [row])), \
                patch.object(source_notices, 'groups', return_value={name: [row['name.arch']]}), \
                patch.object(source_notices, 'plan', return_value={name: found}), \
                patch.object(source_notices, 'fedora_sources', return_value={name: found, extra: missing}) as obtain, \
                patch.object(source_notices, 'inspect_rpm', wraps=source_notices.inspect_rpm) as inspect:
            with self.assertRaisesRegex(ValueError, 'Missing 3 source bytes'):
                source_notices.review(args)
            obtain.assert_called_once_with(self.work, {name: found, extra: sources.PINS['shim_unsigned']}, set(), False)
            inspect.assert_not_called()
            self.assertFalse(args.out.exists())
            obtain.return_value = {name: found.copy(), extra: found.copy()}
            (self.work / 'srpms').mkdir()
            (self.work / 'srpms' / name).write_bytes(b'bad')
            with self.assertRaisesRegex(ValueError, 'Source RPM mismatch'), patch('subprocess.Popen') as convert:
                source_notices.review(args)
            convert.assert_not_called()
            self.assertFalse(args.out.exists())
            inspect.return_value = {'archives': {}, 'filenames': [], 'header_hints': []}
            summary = source_notices.review(args)
            self.assertEqual((summary['payload_sources'], summary['supplementary_sources']), (1, 1))
            result = json.loads((args.out / 'source-notices.json').read_text())
            self.assertEqual(result['supplementary'], extra)
            self.assertEqual(result['sources'][extra]['binaries'], [])
            self.assertEqual(result['sources'][name]['binaries'], [row['name.arch']])
            with self.assertRaisesRegex(ValueError, 'new output directory'):
                source_notices.review(args)

    def test_source_index_matches_exact_versions_and_fails_on_duplicates(self):
        entry = ('<package><arch>src</arch><checksum type="sha256">' + 'a' * 64 + '</checksum>'
                 '<size package="32"/><location href="Packages/f/foo-1-2.src.rpm"/></package>')
        wanted = {'foo-1-2.src.rpm'}

        def parse(entries):
            xml = f'<metadata xmlns="urn:test">{entries}</metadata>'
            return sources.source_lock(BytesIO(xml.encode()), wanted)

        other = entry.replace('foo-1', 'foo-2')
        self.assertEqual(parse(other + entry), b'a' * 64 + b' 32 Packages/f/foo-1-2.src.rpm\n')
        for invalid in (entry + entry, other, entry.replace('sha256', 'md5'), entry.replace('32', '0'),
                        entry.replace('Packages/f', '..'), entry.replace('>src<', '>noarch<')):
            with self.assertRaises(ValueError):
                parse(invalid)

    def test_cached_source_lock_needs_no_network_or_decompressor(self):
        lock = self.work / sources.LOCK
        raw = b'a' * 64 + b' 32 Packages/f/foo-1-2.src.rpm\n'
        lock.write_bytes(raw)
        wanted = {'foo-1-2.src.rpm'}
        with patch.dict(sources.PINS, lock=hashlib.sha256(raw).hexdigest()), \
                patch.object(sources, 'obtain') as obtain, patch.object(sources.sp, 'Popen') as decompress:
            self.assertEqual(sources.plan(self.work, wanted, False)['foo-1-2.src.rpm']['bytes'], 32)
            with self.assertRaisesRegex(ValueError, 'does not match'):
                sources.plan(self.work, {'bar.src.rpm'}, False)
            lock.write_bytes(raw.replace(b'32', b'31'))
            with self.assertRaisesRegex(ValueError, 'source lock'):
                sources.plan(self.work, wanted, True)
            obtain.assert_not_called()
            decompress.assert_not_called()

    def test_firmware_rows_pin_archive_data_and_candidate_names_independently_of_cache(self):
        table = self.work / 'stage2.tsv'
        prefix = 'path\ttype\tsha256_or_link\trpm_path\tmatches\tdifferent\tno_digest\tuncached\n'
        path = '/usr/lib/firmware/chip A.xz'
        lookup = path.removeprefix('/usr')
        sha = hashlib.sha256(f'{path}\tsymlink\tA.xz\t{lookup}\ta.rpm b.rpm\n'.encode()).hexdigest()
        row = f'{path}\tsymlink\tA.xz\t{lookup}\t'
        for columns in ('b.rpm\t\t\ta.rpm', 'a.rpm b.rpm\t\t\t', '\ta.rpm\tb.rpm\t'):
            table.write_text(prefix + row + columns + '\n')
            self.assertEqual(firmware.firmware_rows(table, sha), {
                path: {'type': 'symlink', 'sha256_or_link': 'A.xz', 'rpm_path': lookup, 'candidates': ['a.rpm', 'b.rpm']}})
        full = row + 'b.rpm\t\t\ta.rpm\n'
        for change in ('', full * 2, full.replace('b.rpm', 'c.rpm'), full.replace('b.rpm', 'a.rpm'),
                       full.replace('A.xz', 'B.xz'), full.replace('symlink', 'file'),
                       full.replace(f'\t{lookup}\t', f'\t{path}\t')):
            table.write_text(prefix + change)
            with self.assertRaises(ValueError):
                firmware.firmware_rows(table, sha)

    def test_openfwwf_checks_the_archive_spelling_signed_digest_and_unique_match(self):
        rpm = 'firmware.rpm'
        header = 'path\ttype\tsha256_or_link\trpm_path\tmatches\tdifferent\tno_digest\tuncached\n'
        signed = {p: ('file', hashlib.sha256(p.encode()).hexdigest()) for p in openfwwf.RUNTIME}
        report = {'inventory': boot.PINS['inventory'], 'archives': {}}

        def put(archive, rows):
            data = header + ''.join(rows)
            (self.work / f'{archive}.tsv').write_text(data)
            report['archives'][archive] = {'sha256': hashlib.sha256(data.encode()).hexdigest()}
            (self.work / 'comparison.json').write_text(json.dumps(report))

        def check():
            openfwwf.check_archives(self.work, rpm, signed)

        rows = []
        for path in sorted(signed):
            name = '/usr' + path if path.startswith('/lib/') else path
            rows.append(f'{name}\tfile\t{signed[path][1]}\t{path}\t{rpm}\t\t\t\n')
        config, = (line for line in rows if 'modprobe.d/' in line)
        put('stage2', rows)
        put('initramfs', [config])
        check()
        first, *rest = rows
        for altered in ('', first * 2, first[4:], first.replace('\t/lib/', '\t/usr/lib/'),
                        first.replace('file', 'symlink'), first.replace(rpm, rpm + ' other.rpm'),
                        first.replace('\t\t\t', '\t\t\tother.rpm'), first.replace(signed[first.split('\t')[3]][1], '0' * 64),
                        first.rstrip() + '\n'):
            put('stage2', [altered, *rest])
            with self.assertRaises(ValueError):
                check()
        put('stage2', rows)
        for records in ([], [config, first], [config, config]):
            put('initramfs', records)
            with self.assertRaises(ValueError):
                check()
        put('initramfs', [config])
        (self.work / 'stage2.tsv').write_text(header)
        with self.assertRaisesRegex(ValueError, 'Changed stage2'):
            check()

    def test_openfwwf_compares_installed_outputs_even_if_make_ignores_an_error(self):
        binary = self.work / 'reference'
        signed = {}
        built = {}
        for name in openfwwf.RUNTIME | {openfwwf.DOC}:
            signed[name] = ('file', hashlib.sha256(name.encode()).hexdigest())
            if name in openfwwf.NOTICES or name == openfwwf.DOC:
                built[name] = self.work / 'openfwwf-5.2' / Path(name).name
            else:
                built[name] = self.work / 'installed' / name[1:]
            for path in (binary / name[1:], built[name]):
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(name)

        def check():
            return openfwwf.check_outputs(self.work, binary, signed)

        self.assertEqual(check().keys(), signed.keys())
        for name, path in built.items():
            path.unlink()
            with self.assertRaises(ValueError):
                check()
            path.symlink_to(binary / name[1:])
            with self.assertRaises(ValueError):
                check()
            path.unlink()
            path.write_text('changed')
            with self.assertRaises(ValueError):
                check()
            path.write_text(name)
        reference = binary / openfwwf.CONFIG[1:]
        reference.write_text('changed')
        with self.assertRaisesRegex(ValueError, 'content mismatch'):
            check()
        reference.write_text(openfwwf.CONFIG)
        (self.work / 'installed/extra.fw').touch()
        with self.assertRaisesRegex(ValueError, 'Unexpected OpenFWWF installation'):
            check()

    def test_openfwwf_stops_before_extraction_on_missing_input_or_space(self):
        with patch.object(openfwwf, 'offline_sandbox', return_value=[]), \
                patch.object(openfwwf, 'extract_root') as extract, patch.object(openfwwf, 'obtain') as obtain:
            with patch.object(shutil, 'disk_usage', return_value=Mock(free=288 * 1024**2 - 1)), \
                    self.assertRaisesRegex(ValueError, 'temporary space'):
                openfwwf.review(self.work, self.work, fetch=True)
            with patch.object(shutil, 'disk_usage', return_value=Mock(free=288 * 1024**2)), \
                    self.assertRaisesRegex(ValueError, 'fedora45.asc'):
                openfwwf.review(self.work, self.work)
            obtain.assert_not_called()
            extract.assert_not_called()

    def test_whence_keeps_whole_sections_and_both_spellings_without_assigning_one_license(self):
        text = ('WHENCE\n-----------\nDriver: one\nDriver: two\nFile: "chip A.bin"\n'
                'Licence: See A, B and C for details.\nLink: chip\\ B.bin -> "chip A.bin"\n'
                'License: Inline terms\n-----------\nDriver: three\nRawFile: ucode.bin\n')
        sections, entries = firmware.whence(text)
        self.assertEqual(sections[3], {'drivers': [3, 4], 'terms': [
            {'line': 6, 'references': ['A', 'B', 'C']}, {'line': 8, 'references': []}]})
        self.assertEqual(entries['chip B.bin'][0]['target'], 'chip A.bin')
        rows = {firmware.PREFIX + 'chip A.bin.xz': {'type': 'file', 'candidates': ['one.rpm']},
                firmware.PREFIX + 'chip B.bin.xz': {'type': 'symlink', 'sha256_or_link': 'chip A.bin.xz',
                                                    'candidates': []},
                firmware.PREFIX + 'ucode.bin': {'type': 'file', 'candidates': []},
                firmware.PREFIX + 'unknown': {'type': 'file', 'candidates': []}}
        result = firmware.annotate(rows, entries, sections)
        self.assertEqual(result['names'], {'listed': 3, 'unlisted': 1})
        self.assertEqual(result['section_terms_for_unique_names'], {'multiple': 2, 'none': 1})
        self.assertEqual(result['without_rpm_candidate'], 3)
        self.assertEqual(rows[firmware.PREFIX + 'chip B.bin.xz']['whence'][0]['suffix'], '.xz')
        for bad in ('', 'File: a', 'Driver: test\nLink: a => b', 'Driver: test\nFile: name with spaces',
                    'Driver: test\n-----------\nLicence: MIT\nFile: abc'):
            with self.assertRaises(ValueError):
                firmware.whence(bad)

    def test_whence_keeps_ambiguous_names_and_link_disagreements_visible(self):
        _, entries = firmware.whence('Driver: a\nFile: a\nFile: a.xz\nFile: b\nFile: b\nRawFile: c\n'
                                     'Link: ll -> ../dest\nFile: d\nLicense: inline')
        file = {'type': 'file'}
        link = {'type': 'symlink', 'sha256_or_link': '../dest.xz'}
        for name, row, status, count in [('a.xz', file, 'ambiguous_name', 2), ('b', file, 'ambiguous_name', 2),
                                         ('c.zst', file, 'compressed_raw_file', 1), ('d', link, 'different_type', 1),
                                         ('ll', link, 'different_target', 1), ('ll.xz', link, 'listed', 1),
                                         ('ll', file, 'different_type', 1), ('d.xz.xz', file, 'unlisted', 0)]:
            actual, found = firmware.lookup(name, row, entries)
            self.assertEqual((actual, len(found)), (status, count))

    def test_firmware_license_text_requires_matching_bytes_and_skips_unresolved_names(self):
        files = self.work / 'files'
        files.mkdir()
        def put(data):
            sha = hashlib.sha256(data).hexdigest()
            (files / sha).write_bytes(data)
            return {'sha256': sha, 'bytes': len(data)}
        whence = put(b'Driver: sample\nFile: sample\nLicence: See A and B for details.\n')
        notice = put(b'abc')
        payload = {'linux-firmware-whence.noarch': {'notices': {'/usr/share/licenses/linux-firmware-whence/WHENCE': whence}},
                   'linux-firmware.noarch': {'notices': {'/usr/share/licenses/linux-firmware/A': notice}}}
        manifest, _ = firmware.references(self.work, payload)
        self.assertEqual(manifest['references'], {'A': notice['sha256']})
        self.assertEqual(manifest['unresolved_references'], ['B'])
        file = files / notice['sha256']
        file.write_bytes(b'xyz')
        with self.assertRaisesRegex(ValueError, 'Changed firmware notice'):
            firmware.references(self.work, payload)
        file.rename(files / 'outside')
        file.symlink_to('outside')
        with self.assertRaisesRegex(ValueError, 'invalid firmware notice'):
            firmware.references(self.work, payload)

    def test_firmware_cost_requires_matching_payload_digest_and_counts_each_absent_rpm_once(self):
        def node(name, digest):
            return ET.fromstring(f'<package><name>{name}</name><arch>noarch</arch><location href="p/{name}.rpm"/>'
                                 f'<checksum type="sha256">{digest}</checksum><size package="3" installed="7"/></package>')
        records = [node('a', 'x'), node('b', 'y'), node('c', 'z')]
        payload = {'a.noarch': {'rpm_sha256': 'x'}, 'b.noarch': {'rpm_sha256': 'other'}}
        with patch.object(firmware, 'packages', return_value=records):
            summary, rpms = firmware.package_sizes('primary', {'a.rpm', 'b.rpm', 'c.rpm'}, payload)
            self.assertEqual(summary, {'candidates': 3, 'absent': 2, 'rpm_bytes': 6, 'installed_bytes': 14})
            self.assertTrue(rpms['a.rpm']['in_payload'])
            self.assertFalse(rpms['b.rpm']['in_payload'])
            with self.assertRaisesRegex(ValueError, 'missing'):
                firmware.package_sizes('primary', {'unknown.rpm'}, payload)
            records.append(records[0])
            with self.assertRaisesRegex(ValueError, 'Duplicate firmware RPM'):
                firmware.package_sizes('primary', {'a.rpm'}, payload)

    def test_boot_source_review_separates_possible_owners_and_deduplicates_shared_sources(self):
        payload = b'a' * 64 + b' 32 Packages/f/foo-1-2.src.rpm\n'
        extra = b'b' * 64 + b' 49 Packages/g/gui-2-1.src.rpm\n'
        (self.work / sources.LOCK).write_bytes(payload)
        (self.work / sources.COMBINED_LOCK).write_bytes(payload + extra)
        rows = [{'name.arch': 'foo.x86_64', 'sourcerpm': 'foo-1-2.src.rpm', 'rpm_license': 'MIT'}]
        candidates = {'a': {'source': 'foo-1-2.src.rpm', 'rpm': 'foo-1-2.x86_64.rpm', 'license': 'MIT'},
                      'b': {'source': 'gui-2-1.src.rpm', 'rpm': 'gui-2-1.x86_64.rpm', 'license': 'ISC'}}
        args = Mock(boot_inventory=self.work, cache=self.work, fetch_index=False, fetch=[], fetch_all=False)
        with patch.dict(sources.PINS, lock=hashlib.sha256(payload).hexdigest(),
                        with_boot_candidates=hashlib.sha256(payload + extra).hexdigest()), \
                patch.object(sources, 'read_payload', return_value=({'iso': 'test'}, rows)), \
                patch.object(sources, 'read_candidates', return_value=candidates), patch('inputs.urlopen') as url:
            report = sources.review(args)
            self.assertEqual(report['fedora'], {'count': 2, 'bytes': 81, 'missing': 2, 'missing_bytes': 81})
            self.assertEqual(report['boot_candidates']['additional_sources'], 1)
            self.assertEqual(report['boot_candidates']['additional_bytes'], 49)
            self.assertNotIn('binaries', report['sources']['gui-2-1.src.rpm'])
            self.assertEqual(report['sources']['foo-1-2.src.rpm']['binaries'], {'foo.x86_64': 'MIT'})
            self.assertEqual(report['sources']['foo-1-2.src.rpm']['boot_candidates'], {'foo-1-2.x86_64.rpm': 'MIT'})
            args.fetch_all = True
            with self.assertRaisesRegex(ValueError, 'individual'):
                sources.review(args)
            args.fetch_all = False
            args.boot_inventory = None
            payload_only = sources.review(args)
            self.assertNotIn('boot_candidates', payload_only)
            self.assertEqual(payload_only['fedora']['bytes'], 32)
            url.assert_not_called()

    def test_local_source_must_match_both_build_records(self):
        binary, source = 'korsi-1-2.x86_64.rpm', 'korsi-1-2.src.rpm'
        row = {'iso_path': f'Packages/k/{binary}', 'sourcerpm': source, 'name.arch': 'korsi.x86_64'}
        hashes = {name: hashlib.sha256(name.encode()).hexdigest() for name in (binary, source)}
        for name in hashes:
            (self.work / name).write_text(name)
        (self.work / 'buildinfo.json').write_text(json.dumps({'packages': {'app': {'rpms': hashes}}}))
        signed = {'unsigned': hashes[binary]}
        self.assertEqual(sources.local_source(None, row, signed)['status'], 'missing')
        self.assertEqual(sources.local_source(self.work, row, signed)['sha256'], hashes[source])
        with self.assertRaisesRegex(ValueError, 'Different unsigned'):
            sources.local_source(self.work, row, {'unsigned': 'other'})
        for name in hashes:
            (self.work / name).write_bytes(b'wrong')
            with self.assertRaisesRegex(ValueError, 'Local build mismatch'):
                sources.local_source(self.work, row, signed)
            (self.work / name).write_text(name)

    def test_source_downloads_are_explicit_bounded_and_signature_checked(self):
        files = {name: {'sha256': hashlib.sha256(b'ab').hexdigest(), 'bytes': 2,
                        'location': f'Packages/{name[0]}/{name}'} for name in ('a.src.rpm', 'b.src.rpm')}
        cache = self.work / 'srpms'
        cache.mkdir()
        first = cache / 'a.src.rpm'
        first.write_bytes(b'ab')
        with patch.object(sources, 'key', return_value='key') as key, \
                patch.object(sources, 'verify_signatures') as verify, patch('inputs.urlopen') as url:
            data = sources.fedora_sources(self.work, files, set(), False)
            self.assertEqual(data['b.src.rpm']['status'], 'missing')
            key.assert_called_once_with(self.work, False)
            verify.assert_called_once_with('key', [first])
            with self.assertRaisesRegex(ValueError, 'Unknown'):
                sources.fedora_sources(self.work, files, {'../bad.src.rpm'}, False)
            with patch.object(shutil, 'disk_usage', return_value=Mock(free=1024)), \
                    self.assertRaisesRegex(ValueError, 'Insufficient space'):
                sources.fedora_sources(self.work, files, {'b.src.rpm'}, False)
            first.write_bytes(b'ba')
            with self.assertRaisesRegex(ValueError, 'invalid input'):
                sources.fedora_sources(self.work, files, {'a.src.rpm'}, False)
            first.write_bytes(b'ab')
            url.assert_not_called()
            reply = url.return_value.__enter__.return_value
            reply.url = 'https://example.org/source'
            reply.read.side_effect = [b'ab', b'']
            with patch.object(shutil, 'disk_usage', return_value=Mock(free=2**30)):
                sources.fedora_sources(self.work, files, {'b.src.rpm'}, False)
            url.assert_called_once()
            self.assertTrue(url.call_args.args[0].endswith('/Everything/source/tree/Packages/b/b.src.rpm'))
            verify.assert_called_with('key', [first, cache / 'b.src.rpm'])
            verify.side_effect = ValueError('Missing Fedora signature')
            with self.assertRaisesRegex(ValueError, 'signature'):
                sources.fedora_sources(self.work, files, set(), False)

    def test_optional_app_cost_excludes_already_installed_and_shared_rpms(self):
        def package(name, size):
            return Mock(location=f'Packages/{name[0]}/{name}.rpm', downloadsize=size,
                        installsize=3 * size, chksum=(0, hashlib.sha256(name.encode()).digest()))

        base = package('base', 500)
        viewer = package('viewer', 40)
        shared = package('shared', 20)
        candidates = {Path(pkg.location).name: {'location': pkg.location, 'bytes': pkg.downloadsize,
                                               'sha256': pkg.chksum[1].hex()} for pkg in (viewer, shared)}
        selected = [base, viewer, shared, shared]
        self.assertEqual(image_inputs.additions([base], selected, candidates),
                         {'count': 2, 'files': ['shared.rpm', 'viewer.rpm'],
                          'rpm_bytes': 60, 'logical_bytes': 180})
        with self.assertRaisesRegex(ValueError, 'dropped an installer package'):
            image_inputs.additions([base], [viewer, shared], candidates)
        with self.assertRaisesRegex(ValueError, 'candidate lock'):
            image_inputs.additions([base], selected, {})
        for field, value in [('bytes', 41), ('sha256', '0' * 64), ('location', 'elsewhere/viewer.rpm')]:
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, 'candidate lock'):
                changed = {**candidates, 'viewer.rpm': {**candidates['viewer.rpm'], field: value}}
                image_inputs.additions([base], selected, changed)

    def test_terminal_estimates_use_only_pinned_metadata_and_keep_the_baseline(self):
        base = Mock(location='Packages/b/base.rpm', downloadsize=500, chksum=(0, b'base'))
        font = Mock(location='Packages/f/font.rpm', downloadsize=20, installsize=60)
        term = Mock(location='Packages/t/term.rpm', downloadsize=40, installsize=110)
        expected = {'count': 2, 'files': ['font.rpm', 'term.rpm'], 'rpm_bytes': 60, 'logical_bytes': 170}
        with patch.object(image_inputs, 'metadata', return_value={}) as metadata, \
                patch.object(image_inputs, 'package_sack', return_value='sack'), \
                patch.object(image_inputs, 'base_packages', return_value=[base]), \
                patch.object(image_inputs, 'parse_lock') as parse, \
                patch.object(image_inputs, 'solve', return_value=[term, base, font, font]) as solve, \
                patch.object(image_inputs, 'obtain', side_effect=AssertionError('unexpected RPM access')):
            report = image_inputs.estimate_terminals(self.work)
            metadata.assert_called_once_with(self.work, False)
            parse.assert_called_once_with(image_inputs.lock_bytes([base]))
            self.assertEqual(report['basis'], 'fedora-metadata')
            self.assertEqual(report['installer_lock_sha256'], image_inputs.SETTINGS['lock'])
            for request in ('qterminal,dejavu-sans-mono-fonts', 'xfce4-terminal', 'sakura',
                            'sakura,dejavu-sans-mono-fonts', 'lxterminal'):
                self.assertEqual(report['selections'][request], expected)
            self.assertEqual({','.join(c.args[1]) for c in solve.call_args_list}, set(report['selections']))
            self.assertTrue(all(c.args[2] == [base] for c in solve.call_args_list))
            self.assertEqual(list(self.work.iterdir()), [])
            solve.return_value = [term]
            with self.assertRaisesRegex(ValueError, 'dropped an installer package'):
                image_inputs.estimate_terminals(self.work)
            solve.reset_mock()
            parse.side_effect = ValueError('unexpected baseline')
            with self.assertRaisesRegex(ValueError, 'unexpected baseline'):
                image_inputs.estimate_terminals(self.work)
            solve.assert_not_called()

    def test_terminal_estimate_cli_cannot_download_or_prepare_packages(self):
        cache = self.work / 'missing'
        args = ['image_inputs.py', '--cache', str(cache), '--estimate-terminals']
        with patch.object(os, 'geteuid', return_value=1000), \
                patch.object(image_inputs, 'prepare', side_effect=AssertionError('unexpected preparation')), \
                patch.object(image_inputs, 'estimate_terminals', return_value={'test': 1}) as estimate:
            with patch.object(sys, 'argv', args), patch.object(sys, 'stdout', new_callable=StringIO) as out:
                image_inputs.main()
                self.assertEqual(json.loads(out.getvalue()), {'test': 1})
            for flag in ('--fetch', '--compare-apps', '--packages-only'):
                with self.subTest(flag=flag), patch.object(sys, 'argv', [*args, flag]), \
                        patch.object(sys, 'stderr', new_callable=StringIO), self.assertRaises(SystemExit) as error:
                    image_inputs.main()
                self.assertEqual(error.exception.code, 2)
            estimate.assert_called_once_with(cache.resolve())
            self.assertFalse(cache.exists())

    def test_both_grub_entries_leave_destination_and_confirmation_to_the_user(self):
        grub = (image.HERE / 'grub.cfg').read_text()
        kernels = [line.split() for line in grub.splitlines() if line.lstrip().startswith('linux ')]
        self.assertEqual(len(kernels), 2)
        for args in kernels:
            self.assertIn('inst.ksstrict', args)
            self.assertIn('inst.pauseatsummary', args)
            self.assertIn(f'inst.ks=hd:LABEL={image.LABEL}:/korsi.ks', args)
            self.assertIn(f'inst.stage2=hd:LABEL={image.LABEL}', args)
            self.assertNotIn('inst.cmdline', args)
        config = (image.HERE / 'kickstart.ks').read_text().split('%packages')[0]
        commands = {line.split()[0] for line in config.splitlines() if line.strip()}
        self.assertTrue(commands.isdisjoint({'autopart', 'clearpart', 'part', 'partition', 'ignoredisk',
                                            'zerombr', 'bootloader', 'reqpart', 'user'}))

    def test_kickstart_checks_all_staged_packages_with_separate_keys(self):
        needed = {'packages.txt', 'repodata/repomd.xml', 'verify/fedora45.asc',
                  'verify/korsi-local.asc', 'verify/rpmkeys'}
        fedora = {'Packages/f/fedora.rpm', 'Packages/z/z.rpm'}
        private = {'Packages/k/korsi.rpm', 'Packages/k/korsi-quickshell.rpm'}
        for name in needed | fedora | private:
            path = self.work / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(name.encode())
        image.kickstart(self.work, fedora, private)
        self.assertFalse((self.work / 'forma.ks').exists())
        config = (self.work / 'korsi.ks').read_text()
        for name in needed | fedora | private:
            self.assertIn(f'{hashlib.sha256(name.encode()).hexdigest()}  {name}\n', config)
        for files, key in [(fedora, 'fedora45'), (private, 'korsi-local')]:
            self.assertIn(f'verify verify/{key}.asc ' + ' '.join(sorted(files)), config.splitlines())
        for section in ('pre', 'post'):
            command, _, body = config.split(f'%{section} ', 1)[1].partition('\n')
            self.assertIn('--erroronfail', command)
            sp.run(['bash', '-n'], input=body.split('%end', 1)[0], text=True, check=True)

    def run_service_check(self, login=('enabled', 0), timer=('disabled', 1), firewall=('enabled', 0),
                          config_rc=0, ssh=('no', 1), kickstart=None):
        if kickstart is None:
            kickstart = (image.HERE / 'kickstart.ks').read_text()
        post = kickstart.split('%post ', 1)[1].split('%end')[0]
        # Run the actual post script with a matching inventory and simulated target tools.
        script = post.split('\n', 1)[1].replace('/run/korsi-inventory.', './korsi-inventory.')
        script = script.replace('/run/install/repo/packages.txt', 'packages.txt').replace('/dev/console', 'console')
        script = script.replace('/mnt/sysroot/etc', './etc')
        (self.work / 'packages.txt').write_text('example.x86_64 1-1\n')
        functions = '''
chroot() {
    if [[ $1 == /mnt/sysroot && $2 == /usr/bin/rpm ]]; then cat packages.txt; return; fi
    echo "$*" >> args
    case "$3" in
        --check-config) return "$config_rc" ;;
        --query-service=ssh) echo "$ssh_state"; return "$ssh_rc" ;;
        *) return 2 ;;
    esac
}
systemctl() {
    echo "$*" >> args
    case "$3" in
        getty@tty1.service) echo "$login_state"; return "$login_rc" ;;
        dnf-makecache.timer) echo "$timer_state"; return "$timer_rc" ;;
        firewalld.service) echo "$firewall_state"; return "$firewall_rc" ;;
        *) return 2 ;;
    esac
}
'''
        console = self.work / 'console'
        console.unlink(missing_ok=True)
        args = self.work / 'args'
        args.write_text('')
        result = sp.run(['bash', '-c', functions + script], cwd=self.work, capture_output=True,
                        env=dict(os.environ, login_state=login[0], login_rc=str(login[1]),
                                 timer_state=timer[0], timer_rc=str(timer[1]),
                                 firewall_state=firewall[0], firewall_rc=str(firewall[1]), config_rc=str(config_rc),
                                 ssh_state=ssh[0], ssh_rc=str(ssh[1])))
        manager = '--root=/mnt/sysroot is-enabled '
        offline = '/mnt/sysroot /usr/bin/firewall-offline-cmd '
        expected = []
        for command, passes, message in (
            (manager + 'getty@tty1.service', login == ('enabled', 0), b'persistent local login'),
            (manager + 'dnf-makecache.timer', timer == ('disabled', 1), b'DNF metadata timer'),
            (manager + 'firewalld.service', firewall == ('enabled', 0), b'firewalld.service'),
            (offline + '--check-config', config_rc == 0, b'firewall configuration'),
            (offline + '--query-service=ssh', ssh == ('no', 1), b'SSH'),
        ):
            expected.append(command)
            if not passes:
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(message, result.stderr)
                self.assertFalse(console.exists())
                break
        else:
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(console.read_bytes(), installer.INSTALLATION_VERIFIED + b'\n')
        self.assertEqual(args.read_text().splitlines(), expected)

    def test_lab_console_explains_the_desktop_without_a_host_guide(self):
        directory = self.work / 'etc/issue.d'
        directory.mkdir(parents=True)
        hint = directory / '60-korsi.issue'
        self.run_service_check(ssh=('yes', 0))
        self.assertFalse(hint.exists())
        self.run_service_check()
        self.assertEqual(stat.S_IMODE(hint.stat().st_mode), 0o644)
        text = hint.read_text(encoding='ascii')
        self.assertRegex(text, r'\A[ -~\n]+\Z')
        self.assertNotIn('\\', text)  # agetty expands backslash escapes
        self.assertLessEqual(len(text.splitlines()), 8)
        self.assertLessEqual(max(map(len, text.splitlines())), 76)
        commands = ['tty1', 'niri-session', 'Super+D', 'Foot', 'korsi setup', 'Ctrl+L', 'korsi session',
                    'Alt+Shift+Space', 'Persian', 'Alt+Shift+E', 'Super+Shift+E', 'exit']
        positions = [text.index(command) for command in commands]
        self.assertEqual(positions, sorted(positions))
        self.assertFalse(installer.boot_report(BytesIO(text.encode()))['login_prompt'])
        self.assertTrue(installer.boot_report(BytesIO(text.encode() + b'fedora login: '))['login_prompt'])

    def test_lab_console_keeps_other_messages_and_manual_overrides(self):
        etc = self.work / 'etc'
        directory = etc / 'issue.d'
        directory.mkdir(parents=True)
        original = etc / 'issue'
        original.write_text('Fedora\n')
        neighbor = directory / '10-local.issue'
        neighbor.write_text('Local policy\n')
        hint = directory / '60-korsi.issue'
        hint.write_text('My message\n')
        self.run_service_check()
        self.assertEqual(hint.read_text(), 'My message\n')
        hint.unlink()
        for target in (original, self.work / 'absent'):
            hint.symlink_to(target)
            self.run_service_check()
            self.assertEqual(hint.readlink(), target)
            hint.unlink()
        self.assertFalse((self.work / 'absent').exists())
        self.assertEqual(neighbor.read_text(), 'Local policy\n')
        self.assertEqual(original.read_text(), 'Fedora\n')
        relocated = self.work / 'elsewhere'
        directory.rename(relocated)
        directory.symlink_to(relocated)
        self.run_service_check()
        self.assertEqual(list(relocated.iterdir()), [relocated / neighbor.name])

    def test_installation_marker_requires_a_persistent_login_in_the_target(self):
        for login in [('disabled', 1), ('not-found', 4), ('enabled-runtime', 0), ('static', 0), ('enabled', 1)]:
            with self.subTest(login=login):
                self.run_service_check(login=login)

    def test_installation_marker_requires_manual_metadata_refresh(self):
        for timer in [('disabled', 1), ('enabled', 0), ('enabled-runtime', 0), ('not-found', 4),
                      ('alias', 0), ('masked', 1), ('static', 0), ('disabled', 0), ('disabled', 2),
                      ('', 1), ('disabled\nenabled', 1)]:
            with self.subTest(timer=timer):
                self.run_service_check(timer=timer)

    def test_installation_marker_requires_firewalld_and_valid_offline_configuration(self):
        for firewall in [('disabled', 1), ('not-found', 4), ('enabled-runtime', 0), ('masked', 1),
                         ('static', 0), ('enabled', 1), ('', 0), ('enabled\ndisabled', 0)]:
            with self.subTest(firewall=firewall):
                self.run_service_check(firewall=firewall)
        for rc in (1, 2, 127):
            with self.subTest(config_rc=rc):
                self.run_service_check(config_rc=rc)

    def test_installation_marker_requires_explicit_absence_of_ssh_in_default_zone(self):
        for ssh in [('no', 1), ('yes', 0), ('no', 0), ('yes', 1), ('no', 2), ('', 1), ('no\nyes', 1),
                    ('NO', 1), ('no ', 1), ('error', 1), ('no', 127)]:
            with self.subTest(ssh=ssh):
                self.run_service_check(ssh=ssh)

    def test_markers_match_complete_lines(self):
        log = self.work / 'serial.log'
        for marker in (installer.MEDIA_VERIFIED, installer.MEDIA_REJECTED,
                       installer.INSTALLATION_VERIFIED):
            log.write_bytes(b'prefix ' + marker + b'\r\n' + marker + b'_EXTRA\r\n')
            self.assertFalse(installer.verified(log, marker))
            with log.open('ab') as stream:
                stream.write(marker + b'\r\n')
            self.assertTrue(installer.verified(log, marker))

    def test_inventory_message_after_the_anaconda_redraw_is_still_one_complete_line(self):
        log = self.work / 'install.serial.log'
        setup = b'Installing rootfiles.noarch (494/494)\r\n\x1b[ARunning post-installation scripts\r\n'
        marker = installer.INSTALLATION_VERIFIED
        for bad in (POST_LINE[:-1], b'echo ' + POST_LINE, POST_LINE[:-1] + b'_EXTRA\n',
                    POST_LINE.replace(b'23;1H', b'23;2H'), POST_LINE.replace(b'_VER', b'_\x1b[KVER'),
                    b'\x1b[2J' + marker + b'\n', marker + b'\r'):
            with self.subTest(bad=bad):
                self.assertEqual(self.progress(setup + bad), {'phase': 'configuring', 'task': 'scripts'})
                self.assertFalse(installer.verified(log, marker))
        self.assertEqual(self.progress(setup + POST_LINE + b'.\x1b[1;23r\x1b[23;1H\n\n\x1b[AFinalizing installation\x1b[K\r\n'),
                         {'phase': 'verified'})
        self.assertTrue(installer.verified(log, marker))
        self.assertEqual(self.progress(setup + POST_LINE * 2), {'phase': 'attention'})
        self.assertFalse(installer.verified(log, marker))

    def test_post_install_verdict_requires_review_inventory_shutdown_and_both_disk_checks(self):
        log = self.work / 'install.serial.log'
        target, other = self.work / installer.TARGET, self.work / installer.OTHER
        target.write_bytes(b'empty')
        before = installer.digest(target)
        other.write_bytes(b'keep')
        (self.work / 'keep.sha256').write_text(installer.digest(other))
        raw = install_summary()
        proof = {'disks': counters(), 'serial_bytes': len(raw), 'serial_sha256': hashlib.sha256(raw).hexdigest()}
        down = b'[ 500.0] reboot: Power down\r\n'
        done = raw + PROGRESS + POST_LINE + down
        log.write_bytes(done)
        with self.assertRaisesRegex(ValueError, 'still empty'):
            installer.check_installation(self.work, before, proof)
        target.write_bytes(b'installed')
        installer.check_installation(self.work, before, proof)
        for bad in (done[:-len(down)], raw + PROGRESS + down + POST_LINE, done.replace(POST_LINE, b''),
                    done.replace(POST_LINE, POST_LINE * 2), done.replace(POST_LINE, b'Installation failed\n' + POST_LINE),
                    done.replace(PROGRESS, b'r' + PROGRESS), done.replace(b'20 GiB', b'21 GiB')):
            log.write_bytes(bad)
            with self.assertRaises(ValueError):
                installer.check_installation(self.work, before, proof)
        log.write_bytes(done)
        other.write_bytes(b'changed')
        with self.assertRaisesRegex(ValueError, 'unselected disk changed'):
            installer.check_installation(self.work, before, proof)
        self.assertFalse((self.work / 'install.passed').exists())

    def test_requires_every_disk_and_counter(self):
        cases = [None, [], {}, {'target': counters()['target']}]
        for name in installer.WRITE_FIELDS:
            for value in (1, -1, False, None, '0'):
                row = counters()
                row['other'][name] = value
                cases.append(row)
        row = counters()
        del row['target']['wr_bytes']
        cases.append(row)
        for case in cases:
            with self.subTest(case=case), self.assertRaises(ValueError):
                installer.require_zero_writes(case)
        installer.require_zero_writes(counters())

    def test_only_the_expected_lab_drives_are_accepted(self):
        drives = install_drives()
        installer.check_install_drives(drives)
        for items in [drives[:-1], drives + [drives[1]], drives + [{'device': 'extra', 'inserted': {}}]]:
            with self.assertRaises(ValueError):
                installer.check_install_drives(items)
        for i, field, value in [(0, 'ro', False), (0, 'file', ''), (1, 'ro', True), (2, 'file', 'install.qcow2'),
                                (1, 'backing_file_depth', 1), (2, 'virtual-size', 20 * 1024**3),
                                (1, 'format', 'raw')]:
            drive = drives[i]['inserted']
            row = drive['image'] if field in ('format', 'virtual-size') else drive
            with self.subTest(field=field), patch.dict(row, {field: value}), self.assertRaises(ValueError):
                installer.check_install_drives(drives)

    def test_review_requires_last_safe_choices_and_complete_summary(self):
        raw = install_summary()
        self.assertEqual(installer.review_installation(raw), 'aurora')
        self.assertEqual(installer.review_installation(raw.replace(b'aurora', b'guest-2')), 'guest-2')
        for before, after in [(b'KORSI_MEDIA_VERIFIED', b'KORSI_MEDIA_VERIFIED_extra'),
                              (b'[ ] DISK: 512', b'[x] DISK: 512'), (b'20 GiB free', b'19 GiB free'),
                              (b'(vda)', b'(vdb)'), (b'[ ] Use All Space', b'[x] Use All Space'),
                              (b'[x] Use Free Space', b'[ ] Use Free Space'), (b'Btrfs', b'LVM'),
                              (b'refresh]: c', b'refresh]: 2'), (b'Password set.', b''),
                              (b'[x] Use password', b'[ ] Use password'), (b'[x] Administrator', b''),
                              (b'Administrator aurora', b'Administrator other'), (b'file:///', b'https://'),
                              (b'Korsi on Fedora 45', b'Pending'), (b'Automatic partitioning', b'Processing'),
                              (b'No network devices', b'Network devices'), (b'[x] User creation', b'[!] User creation')]:
            with self.subTest(before=before), self.assertRaises(ValueError):
                installer.review_installation(raw.replace(before, after))
        pages = raw.split(PAGE)
        for invalid in [raw + b'b', raw + PAGE, raw + installer.MEDIA_REJECTED, raw + PROGRESS,
                        PAGE.join(pages[:-1] + [pages[2], pages[-1]]),
                        PAGE.join(pages[:-1] + [b'User creation', pages[-1]])]:
            with self.assertRaises(ValueError):
                installer.review_installation(invalid)

    def test_forma_guest_review_requires_ordered_markers_and_manual_anaconda_choices(self):
        trial = install_summary(True)
        verified = installer.MEDIA_VERIFIED
        start, done = installer.PLANNER_STARTED, installer.PLANNER_REVIEWED
        with self.assertRaisesRegex(ValueError, 'Forma'):
            installer.review_installation(install_summary(), with_planner=True)
        block = trial[trial.index(verified):trial.index(done) + len(done)]
        for markers in [(verified,), (start, verified, done), (verified, done), (verified, start),
                        (verified, start, done, done), (verified, start, done + b'_extra'),
                        (verified, start, b'KORSI_PLANNER_STOPPED', done)]:
            with self.assertRaisesRegex(ValueError, 'Forma'):
                installer.review_installation(trial.replace(block, b'\r\n'.join(markers)))
        self.assertEqual(installer.review_installation(trial, with_planner=True), 'aurora')
        for invalid in (trial.replace(b'[ ] DISK:', b'[x] DISK:'), trial.replace(b'[x] Administrator', b'')):
            with self.assertRaises(ValueError):
                installer.review_installation(invalid, with_planner=True)
        proof = {'disks': counters(), 'serial_bytes': len(trial), 'serial_sha256': hashlib.sha256(trial).hexdigest()}
        installer.check_confirmation(proof, trial + PROGRESS, with_planner=True)
        with self.assertRaisesRegex(ValueError, 'Expected b'):
            installer.check_confirmation(proof, trial + b'r' + PROGRESS, with_planner=True)

    def test_full_forma_trial_requires_the_unanswered_handoff_before_manual_choices(self):
        first = initial_summary(True)
        manual = manual_choices()
        done = installer.PLANNER_REVIEWED + b'\n'
        prompt_end = first.index(installer.SUMMARY_PROMPT) + len(installer.SUMMARY_PROMPT)
        boundary = b'x' * (installer.STARTUP_LIMIT - prompt_end - 1) + b'\n' + first
        self.assertEqual(installer.review_installation(first + manual), 'aurora')
        for label, prefix in {
            'no first page': first.partition(PAGE)[0],
            'past startup limit': b'x' + boundary,
            'no pause': first.replace(b'inst.pauseatsummary', b''),
            'other entry': first.replace(b'/forma.ks', b'/korsi.ks'),
            'destination set': first.replace(b'Kickstart insufficient', b'Automatic partitioning selected'),
            'user set': first.replace(b'No user will be created', b'Administrator aurora will be created'),
            'late review': first.replace(done, b'') + b'\r\n' + done,
            'later stop': first + b'\r\n' + installer.PLANNER_STOPPED + b'\n',
            'later duplicate': first + b'\r\n' + done,
        }.items():
            with self.subTest(label=label), patch.object(installer, 'qmp') as monitor:
                raw = prefix + manual
                (self.work / 'install.serial.log').write_bytes(raw)
                with self.assertRaises(ValueError):
                    installer.check_before_confirmation(self.work)
                monitor.assert_not_called()
                self.assertFalse((self.work / installer.PRECONFIRMATION).exists())
                proof = {'disks': counters(), 'serial_bytes': len(raw), 'serial_sha256': hashlib.sha256(raw).hexdigest()}
                with self.assertRaises(ValueError):
                    installer.check_confirmation(proof, raw + PROGRESS, with_planner=True)

        raw = boundary + manual
        (self.work / 'install.serial.log').write_bytes(raw)
        replies = {'query-block': install_drives(), 'query-blockstats': qemu_stats(counters())}
        with patch.object(installer, 'qmp') as monitor, patch('sys.stdout', new=StringIO()):
            monitor.return_value.__enter__.return_value = replies.__getitem__
            installer.check_before_confirmation(self.work)
            monitor.assert_called_once_with(self.work)
        proof = json.loads((self.work / installer.PRECONFIRMATION).read_bytes())
        installer.check_confirmation(proof, raw + PROGRESS, with_planner=True)

    def test_both_entries_require_the_same_bounded_first_prompt_for_review_and_replay(self):
        log = self.work / 'install.serial.log'
        for planner in (False, True):
            first = initial_summary(planner)
            end = first.index(installer.SUMMARY_PROMPT) + len(installer.SUMMARY_PROMPT)
            full = first + manual_choices()
            proof = {'disks': counters(), 'serial_bytes': len(full), 'serial_sha256': hashlib.sha256(full).hexdigest()}
            with self.subTest(planner=planner), patch.object(installer, 'STARTUP_LIMIT', end):
                log.write_bytes(full)
                self.assertEqual(installer.installer_startup(self.work)['task'], 'summary')
                installer.check_initial_summary(first, with_planner=planner)
                installer.check_confirmation(proof, full + PROGRESS, with_planner=planner)
                with self.assertRaises(ValueError):
                    installer.check_confirmation(proof, full + PROGRESS, with_planner=not planner)
                log.write_bytes(b'\n' + first)
                with self.assertRaises(ValueError):
                    installer.installer_startup(self.work)
                with self.assertRaises(ValueError):
                    installer.check_initial_summary(log.read_bytes(), with_planner=planner)
                with self.assertRaises(ValueError):
                    installer.review_installation(b'\n' + full)

    def test_text_review_rejects_incomplete_startup_or_later_markers_before_querying_disks(self):
        first = initial_summary()
        for start in (installer.MEDIA_VERIFIED + b'\n', first.replace(b'inst.pauseatsummary', b''),
                      first.replace(b'/korsi.ks', b'/unknown.ks'), first.replace(b'Kickstart insufficient', b'ready'),
                      first + b'\n' + installer.MEDIA_VERIFIED + b'\n', first + b'\nKORSI_MEDIA_UNKNOWN\n',
                      first + b'\n' + installer.PLANNER_REVIEWED + b'\n'):
            with self.subTest(start=start[:80]), patch.object(installer, 'qmp') as monitor:
                (self.work / 'install.serial.log').write_bytes(start + manual_choices())
                with self.assertRaises(ValueError):
                    installer.check_before_confirmation(self.work)
                monitor.assert_not_called()
                self.assertFalse((self.work / installer.PRECONFIRMATION).exists())

    def test_confirmation_must_immediately_follow_the_reviewed_summary(self):
        raw = install_summary()
        proof = {'disks': counters(), 'serial_bytes': len(raw), 'serial_sha256': hashlib.sha256(raw).hexdigest()}
        installer.check_confirmation(proof, raw + PROGRESS)
        for after in [b'', b'b', b'r' + PAGE + raw + PROGRESS, PAGE + PROGRESS, b'q' + PROGRESS,
                      PROGRESS.replace(b'Progress', b'Installation')]:
            with self.assertRaises(ValueError):
                installer.check_confirmation(proof, raw + after)
        with self.assertRaisesRegex(ValueError, 'does not match'):
            installer.check_confirmation(proof, raw.replace(b'aurora', b'others') + PROGRESS)
        for invalid in [counters(), dict(proof, serial_bytes=True), dict(proof, disks={}),
                        dict(proof, serial_sha256='')]:
            with self.assertRaises(ValueError):
                installer.check_confirmation(invalid, raw + PROGRESS)

    def progress(self, tail, *, summary=None):
        raw = install_summary()
        proof = {'disks': counters(), 'serial_bytes': len(raw), 'serial_sha256': hashlib.sha256(raw).hexdigest()}
        (self.work / installer.PRECONFIRMATION).write_text(json.dumps(proof))
        (self.work / 'install.serial.log').write_bytes((summary or raw) + PROGRESS + tail)
        return installer.installation_progress(self.work)

    def test_progress_requires_the_review_and_only_exposes_complete_package_records(self):
        with self.assertRaisesRegex(ValueError, 'does not match'):
            self.progress(b'', summary=install_summary().replace(b'aurora', b'others'))
        tail = b'Setting up the installation environment\r\n'
        self.assertEqual(self.progress(tail), {'phase': 'preparing'})
        tail += b'Configuring storage\r\nCreating btrfs on /dev/vda3\r\n'
        self.assertEqual(self.progress(tail), {'phase': 'storage'})
        tail += b'Downloading packages\r\nDownloading 494 RPMs, 486.91 MiB / 487.56 MiB (99%) done.\r\n'
        self.assertEqual(self.progress(tail), {'phase': 'reading'})
        tail += b'private line\r\nInstalling <b>html</b>.noarch (1/494)\nInstalling libstdc++.x86_64 (2/494)\x1b[K\r\n'
        next_package = b'Installing foo.noarch (3/494)'
        self.assertEqual(self.progress(tail + next_package),
                         {'phase': 'installing', 'package': 'libstdc++.x86_64', 'current': 2, 'total': 494})
        self.assertEqual(self.progress(tail + next_package + b'\r\n')['current'], 3)

    def test_local_copy_and_transaction_preparation_share_one_phase_until_the_first_package(self):
        tail = b'Downloading packages\r\nDownloading 494 RPMs, 454.48 MiB / 487.56 MiB (93%) done.\r\n'
        first = b'Installing filesystem.x86_64 (1/494)\r\n'
        for line in (b'', b'Preparing transaction from installation source\r\n',
                     b'Configuring xkeyboard-config.noarch\r\n', first[:-1]):
            tail += line
            self.assertEqual(self.progress(tail), {'phase': 'reading'})
        self.assertEqual(self.progress(tail + b'\n'), {'phase': 'installing', 'package': 'filesystem.x86_64',
                                                     'current': 1, 'total': 494})

    def test_progress_rejects_inconsistent_counts_and_accepts_repeated_lines(self):
        tail = b'Installing libusb.x86_64 (2/3)\r\n'
        self.assertEqual(self.progress(tail * 2)['current'], 2)
        for counts in (b'0/3', b'1/3', b'2/3', b'3/4', b'4/3'):
            with self.subTest(counts=counts), self.assertRaisesRegex(ValueError, 'Inconsistent'):
                self.progress(tail + b'Installing app.noarch (' + counts + b')\n')

    def test_final_scriptlets_replace_the_full_bar_only_after_a_complete_record(self):
        tail = b'Installing bash.x86_64 (1/2)\r\nConfiguring filesystem.x86_64\r\n'
        self.assertEqual(self.progress(tail)['phase'], 'installing')
        tail += b'Installing rootfiles.noarch (2/2)\r\nConfiguring grub2-common.noarch'
        self.assertEqual(self.progress(tail)['phase'], 'installing')
        tail += b'\x1b[K\r\nConfiguring private message\r\n'
        self.assertEqual(self.progress(tail), {'phase': 'configuring', 'package': 'grub2-common.noarch'})
        tail += b'Configuring fontconfig.x86_64\r\nConfiguring <b>html</b>.noarch\r\n'
        self.assertEqual(self.progress(tail), {'phase': 'configuring', 'package': 'fontconfig.x86_64'})
        self.assertEqual(self.progress(tail + b'Installing boot loader\r\n'),
                         {'phase': 'configuring', 'task': 'bootloader'})
        self.assertEqual(self.progress(tail + installer.INSTALLATION_VERIFIED + b'\r\n'), {'phase': 'verified'})

    def test_setup_tasks_follow_complete_anaconda_lines_after_the_final_package(self):
        tail = b'Installing app.noarch (1/2)\r\nGenerating initramfs\n'
        self.assertEqual(self.progress(tail)['phase'], 'installing')
        tail += b'Installing rootfiles.noarch (2/2)\r\nConfiguring man-db.x86_64\r\n'
        previous = {'phase': 'configuring', 'package': 'man-db.x86_64'}
        for line, task in ((b'Installing boot loader', 'bootloader'),
                           (b'Performing post-installation setup tasks', 'system'),
                           (b'Importing certificates', 'certificates'),
                           (b'Configuring installed system', 'system'),
                           (b'Writing network configuration', 'network'),
                           (b'Creating users', 'users'), (b'Configuring addons', 'addons'),
                           (b'Generating initramfs', 'initramfs'), (b'Running post-installation scripts', 'scripts')):
            with self.subTest(task=task):
                self.assertEqual(self.progress(tail + b'echo ' + line + b'\n' + line + b' private\n'), previous)
                tail += b'.\n\n\x1b[A' + line + b'\x1b[K\r'
                self.assertEqual(self.progress(tail), previous)
                tail += b'\n'
                previous = {'phase': 'configuring', 'task': task}
                self.assertEqual(self.progress(tail), previous)
        self.assertEqual(self.progress(tail + b'Installation failed\n'), {'phase': 'attention'})

    def test_progress_needs_inventory_poweroff_and_host_pass_in_order(self):
        last = b'Installing app.noarch (3/3)\n'
        self.assertEqual(self.progress(last)['phase'], 'installing')
        setup = last + b'Installing boot loader\r\nRunning post-installation scripts\r\n'
        marker = installer.INSTALLATION_VERIFIED
        for incomplete in (marker, marker + b' EXTRA\n', b'echo ' + marker + b'\r\n'):
            self.assertEqual(self.progress(setup + incomplete), {'phase': 'configuring', 'task': 'scripts'})
        verified = setup + marker + b'\r\n'
        self.assertEqual(self.progress(verified), {'phase': 'verified'})
        prompt = b'Installation complete. Press ENTER to quit\r\n'
        self.assertEqual(self.progress(verified + prompt), {'phase': 'finish'})
        poweroff = b'[   83.0] reboot: Power down\r\n'
        self.assertEqual(self.progress(verified + prompt + poweroff), {'phase': 'poweroff'})
        passed = self.work / 'install.passed'
        self.assertFalse(passed.exists())
        passed.touch()
        self.assertEqual(self.progress(verified + poweroff), {'phase': 'passed'})
        self.assertEqual(self.progress(verified), {'phase': 'verified'})
        for failed in (prompt, poweroff, verified + b'Installation failed\n' + poweroff,
                       verified + b'Traceback (most recent call last):'):
            self.assertEqual(self.progress(failed), {'phase': 'attention'})

    def test_progress_cli_does_not_connect_to_guest_or_change_evidence(self):
        expected = self.progress(b'Downloading packages\r\n')
        before = {p.name: p.read_bytes() for p in self.work.iterdir()}
        with patch.object(installer, 'console', side_effect=AssertionError('Unexpected guest connection')), \
                patch('sys.argv', ['vm_test.py', 'progress', str(self.work)]), patch('sys.stdout', new=StringIO()) as out:
            installer.main()
        self.assertEqual(json.loads(out.getvalue()), expected)
        self.assertEqual({p.name: p.read_bytes() for p in self.work.iterdir()}, before)

    def test_replay_matches_named_packages_once_without_a_vm_or_install_verdict(self):
        inventory = self.work / 'packages.txt'
        inventory.write_bytes(b'base.noarch 1-1\nlibstdc++.x86_64 1:2-3\n')
        self.progress(b'Installing libstdc++.x86_64 (1/2)\x1b[K\r\nConfiguring filesystem.x86_64\r\n'
                      b'Installing base.noarch (2/2)\n')
        before = {p.name: p.read_bytes() for p in self.work.iterdir()}
        with patch.object(installer, 'qmp', side_effect=AssertionError('Unexpected guest connection')):
            self.assertEqual(installer.replay_packages(self.work, inventory), {
                'package_records': 2, 'inventory_sha256': hashlib.sha256(inventory.read_bytes()).hexdigest()})
        self.assertFalse((self.work / 'install.passed').exists())
        self.assertEqual({p.name: p.read_bytes() for p in self.work.iterdir()}, before)

    def test_replay_rejects_missing_duplicate_or_unexpected_records_and_stale_review(self):
        inventory = self.work / 'packages.txt'
        packages = b'base.noarch 1-1\napp.x86_64 2-1\n'
        inventory.write_bytes(packages)
        first = b'Installing base.noarch (1/2)\r\n'
        last = b'Installing app.x86_64 (2/2)\r\n'
        log = self.work / 'install.serial.log'
        self.progress(first + last)
        for tail in (first, first + last.rstrip(), last, first + first + last, first + last + b'Installation failed\n',
                     first + last + b'Installing broken.rpm (3/2)\n',
                     first + last.replace(b'app.x86_64', b'base.noarch'), first + last.replace(b'app', b'other'),
                     first + last.replace(b'2/2', b'2/3')):
            log.write_bytes(install_summary() + PROGRESS + tail)
            with self.subTest(tail=tail), self.assertRaises(ValueError):
                installer.replay_packages(self.work, inventory)
        self.progress(first + last)
        for invalid in (b'', packages + b'app.x86_64 3-2\n', packages.replace(b'.noarch', b'')):
            inventory.write_bytes(invalid)
            with self.assertRaises(ValueError):
                installer.replay_packages(self.work, inventory)
        inventory.write_bytes(packages)
        log.write_bytes(log.read_bytes().replace(b'aurora', b'others'))
        with self.assertRaisesRegex(ValueError, 'does not match'):
            installer.replay_packages(self.work, inventory)

    def complete_recording(self, planner=False):
        inventory = self.work / 'packages.txt'
        inventory.write_bytes(b'base.noarch 1-1\napp.x86_64 2-1\n')
        raw = install_summary(planner)
        proof = {'disks': counters(), 'serial_bytes': len(raw), 'serial_sha256': hashlib.sha256(raw).hexdigest()}
        (self.work / installer.PRECONFIRMATION).write_text(json.dumps(proof))
        (self.work / 'install.serial.log').write_bytes(raw + completed_install())
        return inventory

    def test_complete_replay_checks_both_entries_without_opening_guest_or_writing_evidence(self):
        for planner in (False, True):
            inventory = self.complete_recording(planner)
            before = {p.name: p.read_bytes() for p in self.work.iterdir()}
            with patch.object(installer, 'qmp', side_effect=AssertionError('Unexpected monitor access')), \
                    patch.object(installer, 'console', side_effect=AssertionError('Unexpected console access')):
                self.assertEqual(install_replay.replay_complete(self.work, inventory), {
                    'package_records': 2, 'inventory_sha256': hashlib.sha256(inventory.read_bytes()).hexdigest()})
            self.assertEqual({p.name: p.read_bytes() for p in self.work.iterdir()}, before)

    def test_complete_replay_explains_interruption_after_last_package(self):
        for planner in (False, True):
            inventory = self.complete_recording(planner)
            log = self.work / 'install.serial.log'
            log.write_bytes(log.read_bytes().split(b'Installing boot loader')[0])
            with self.assertRaisesRegex(ValueError, '2 package records matched.*inventory.*Do not boot'):
                install_replay.replay_complete(self.work, inventory)
            self.assertFalse((self.work / 'install.passed').exists())

    def test_complete_replay_requires_every_stage_once_in_order(self):
        tail = completed_install()
        for label in (*install_replay.PREPARATION, *installer.SETUP_TASKS, installer.INSTALLATION_VERIFIED,
                      *install_replay.FINISH, b'reboot: Power down'):
            with self.subTest(label=label):
                self.assertEqual(tail.count(label), 1)
                for change in (b'', label + b'\r\n' + label, b'echo ' + label, label + b' extra'):
                    with self.assertRaises(ValueError):
                        install_replay.check_stages(tail.replace(label, change), 2)
        for first, last in ((b'Downloading packages', b'Configuring storage'),
                            (b'Installing app.x86_64 (1/2)\x1b[K', b'Preparing transaction from installation source'),
                            (b'Installing base.noarch (2/2)', b'Installing boot loader'),
                            (b'Generating initramfs', b'Creating users'),
                            (b'Finalizing installation', b'Complete!'), (b'[terminated]', b'Complete!')):
            changed = tail.replace(first, b'@').replace(last, first).replace(b'@', last)
            with self.subTest(first=first, last=last), self.assertRaises(ValueError):
                install_replay.check_stages(changed, 2)

    def test_complete_replay_rejects_stale_refreshed_failed_and_incomplete_recordings(self):
        inventory = self.complete_recording(True)
        log = self.work / 'install.serial.log'
        raw = log.read_bytes()
        # A pre-existing host verdict must never fill gaps in the serial evidence.
        (self.work / 'install.passed').touch()
        for change in (raw[:-1], raw + b'late data', raw[:raw.index(b'Press ENTER')],
                       raw.replace(b'aurora', b'others'), raw.replace(PROGRESS, b'r\r\n' + PROGRESS),
                       raw.replace(b'/dev/vda2', b'/dev/vdb2'), raw.replace(b'Creating ext4', b'Creating xfs'),
                       raw.replace(b'Creating users', b'Creating disklabel on /dev/vdb\r\nCreating users'),
                       raw.replace(b'base.noarch', b'other.noarch'), raw.replace(b'2/2', b'1/2'),
                       raw.replace(POST_LINE, POST_LINE.replace(b'23;1H', b'23;8H')),
                       raw.replace(b'INSTALLATION_VERIFIED', b'INSTALLATION_\x1b[KVERIFIED'),
                       raw.replace(b'Creating users\r\n', b'Creating users\r'),
                       raw.replace(b'\nComplete!', b'\nKORSI_PLANNER_STOPPED\nComplete!'),
                       raw.replace(b'\nComplete!', b'\nInstalling truncated.noarch\nComplete!'),
                       raw.replace(b'\nComplete!', b'\nInstallation failed\nComplete!'),
                       raw.replace(b'[terminated]', b'[terminated]\n[FAILED] unit')):
            self.assertNotEqual(change, raw)
            log.write_bytes(change)
            with self.subTest(bytes=len(change)), self.assertRaises(ValueError):
                install_replay.replay_complete(self.work, inventory)
        self.assertEqual((self.work / 'install.passed').read_bytes(), b'')

    def test_complete_replay_rejects_replaced_recording(self):
        inventory = self.complete_recording()
        replay = installer.replay_packages

        def replace(*args):
            result = replay(*args)
            self.complete_recording(planner=True)
            return result

        with patch.object(installer, 'replay_packages', replace), self.assertRaisesRegex(ValueError, 'changed'):
            install_replay.replay_complete(self.work, inventory)

    def test_records_only_verified_zero_writes(self):
        log = self.work / 'install.serial.log'
        evidence = self.work / installer.PRECONFIRMATION
        values = counters()

        @contextmanager
        def qmp(work):
            self.assertEqual(work, self.work)

            def command(name):
                if name == 'query-block':
                    return install_drives()
                self.assertEqual(name, 'query-blockstats')
                if changed:
                    log.write_bytes(install_summary() + b'r')
                return qemu_stats(values)

            yield command

        with patch.object(installer, 'qmp', qmp), patch('sys.stdout', new=StringIO()):
            with self.assertRaisesRegex(ValueError, 'verify the media'):
                installer.check_before_confirmation(self.work)
            raw = install_summary()
            log.write_bytes(raw)
            changed = False
            values['other']['unmap_operations'] = 1
            with self.assertRaisesRegex(ValueError, 'writes or discards'):
                installer.check_before_confirmation(self.work)
            self.assertFalse(evidence.exists())
            values['other']['unmap_operations'] = 0
            changed = True
            with self.assertRaisesRegex(ValueError, 'changed during review'):
                installer.check_before_confirmation(self.work)
            self.assertFalse(evidence.exists())
            changed = False
            log.write_bytes(raw)
            installer.check_before_confirmation(self.work)
            self.assertEqual(json.loads(evidence.read_text()), {'disks': counters(), 'serial_bytes': len(raw),
                             'serial_sha256': hashlib.sha256(raw).hexdigest()})
            installer.check_confirmation(json.loads(evidence.read_text()), raw + PROGRESS)
            with self.assertRaises(FileExistsError):
                installer.check_before_confirmation(self.work)

    def test_forma_rechecks_the_guest_and_never_sends_confirmation(self):
        raw = install_summary()
        log = self.work / 'install.serial.log'
        evidence = self.work / installer.PRECONFIRMATION
        probes = []

        @contextmanager
        def qmp(work):
            def command(name):
                probes.append(name)
                if name == 'query-block':
                    return drives
                self.assertEqual(name, 'query-blockstats')
                return qemu_stats(values)
            yield command

        def window(name, record):
            self.assertEqual(name, 'aurora')
            self.assertEqual(probes, ['query-block', 'query-blockstats'])
            self.assertFalse(evidence.exists())
            if action == 'cancel':
                return False
            if action == 'refresh':
                log.write_bytes(raw + b'r')
            if action == 'replace':
                drives[0]['inserted']['file'] = 'other.iso'
            if action == 'write':
                values['other']['wr_bytes'] = 512
            record()
            return True

        with patch.object(installer, 'qmp', qmp), patch('review.show', side_effect=window) as dialog, \
                patch('sys.stdout', new=StringIO()):
            for action in ('cancel', 'refresh', 'replace', 'write', 'confirm'):
                with self.subTest(action=action):
                    probes.clear()
                    log.write_bytes(raw)
                    drives, values = install_drives(), counters()
                    if action == 'confirm':
                        installer.check_before_confirmation(self.work, forma=True)
                        self.assertEqual(probes, ['query-block', 'query-blockstats'] * 2)
                        self.assertEqual(log.read_bytes(), raw)
                        installer.check_confirmation(json.loads(evidence.read_text()), raw + PROGRESS)
                    else:
                        with self.assertRaises(ValueError):
                            installer.check_before_confirmation(self.work, forma=True)
                        self.assertFalse(evidence.exists())
            with self.assertRaisesRegex(ValueError, 'already been reviewed'):
                installer.check_before_confirmation(self.work, forma=True)
            self.assertEqual(dialog.call_count, 5)

    def test_forma_stops_before_display_for_unexpected_inputs(self):
        log = self.work / 'install.serial.log'
        with patch('review.show') as show, patch.object(installer, 'qmp') as monitor:
            for raw in [install_summary().replace(b'aurora', b'foo\xe2\x80\xaebar'),
                        install_summary().replace(b'[ ] DISK: 512', b'[x] DISK: 512')]:
                log.write_bytes(raw)
                with self.assertRaises(ValueError):
                    installer.check_before_confirmation(self.work, forma=True)
            monitor.assert_not_called()
            show.assert_not_called()

    def test_stops_rejected_guest_before_querying_writes(self):
        log = self.work / 'reject.serial.log'
        log.write_bytes(installer.MEDIA_REJECTED + b'\r\n')
        proc = Mock(spec=sp.Popen, **{'poll.return_value': None, 'wait.return_value': 0})
        order = []

        @contextmanager
        def qmp(work):
            self.assertEqual(work, self.work)

            def command(name):
                order.append(name)
                if name == 'query-blockstats':
                    return qemu_stats(counters())

            yield command

        with patch.object(installer, 'qmp', qmp), patch('sys.stdout', new=StringIO()):
            installer.reject(self.work, proc, log, timeout=1)
        self.assertEqual(order, ['stop', 'query-blockstats', 'quit'])
        proc.wait.assert_called_once_with(timeout=10)

    def test_planner_short_run_and_cancellation_stop_before_checking_both_disks(self):
        log = self.work / 'install.serial.log'
        prefix = installer.MEDIA_VERIFIED + b'\r\n' + installer.PLANNER_STARTED + b'\r\n'
        target, other = self.work / installer.TARGET, self.work / installer.OTHER
        target.write_bytes(b'blank')
        other.write_bytes(b'preserve')
        (self.work / 'keep.sha256').write_text(installer.digest(other) + '\n')
        before = installer.digest(target)
        proc = Mock(**{'poll.return_value': None, 'wait.return_value': 0})
        actions = []
        values = counters()

        @contextmanager
        def qmp(work):
            def query(name):
                actions.append(name)
                if name == 'query-block':
                    return install_drives()
                if name == 'query-blockstats':
                    return qemu_stats(values)
            yield query

        def run(outcome, *, stop=True):
            actions.clear()
            log.write_bytes(prefix + outcome + b'\r\n')
            installer.planner_review(self.work, proc, log, 1, before, stop=stop)

        with patch.object(installer, 'qmp', qmp), patch('sys.stdout', new=StringIO()):
            run(installer.PLANNER_REVIEWED, stop=False)
            self.assertEqual(actions, ['query-block', 'query-blockstats'])
            run(installer.PLANNER_REVIEWED)
            self.assertEqual(actions, ['stop', 'query-blockstats', 'quit'])
            with self.assertRaisesRegex(ValueError, 'cancelled or failed'):
                run(installer.PLANNER_STOPPED, stop=False)
            self.assertEqual(actions, ['stop', 'query-blockstats', 'quit'])
            with self.assertRaisesRegex(ValueError, 'preservation.*Both disks unchanged'):
                run(b'KORSI_PLANNER_EXIT=67\n' + installer.PLANNER_STOPPED)
            self.assertEqual(actions, ['stop', 'query-blockstats', 'quit'])
            with self.assertRaisesRegex(ValueError, 'Forma'):
                run(b'KORSI_PLANNER_EXIT=42\n' + installer.PLANNER_STOPPED)
            self.assertEqual(actions, ['stop', 'query-blockstats', 'quit'])
            values['other']['unmap_bytes'] = 1
            with self.assertRaisesRegex(ValueError, 'writes or discards'):
                run(installer.PLANNER_REVIEWED)
            values['other']['unmap_bytes'] = 0
            target.write_bytes(b'changed')
            with self.assertRaisesRegex(ValueError, 'target disk changed'):
                run(installer.PLANNER_REVIEWED)
            other.write_bytes(b'changed')
            with self.assertRaisesRegex(ValueError, 'unselected disk changed'):
                run(installer.PLANNER_STOPPED)
        self.assertFalse((self.work / 'install.passed').exists())
        self.assertFalse((self.work / installer.PRECONFIRMATION).exists())

    def test_startup_only_reports_observed_steps_through_the_first_summary(self):
        log = self.work / 'install.serial.log'
        for planner in (False, True):
            boot, rest = initial_summary(planner).split(installer.MEDIA_VERIFIED)
            start = b'anaconda 45.30-1.fc45 for Fedora 45 started.\r\n'
            scripts = b'15:52:39 Running pre-installation scripts\r\n'
            raw = b'firmware\r\n'

            def expect(task):
                log.write_bytes(raw)
                self.assertEqual(installer.installer_startup(self.work), {'phase': 'startup', 'task': task})

            expect('waiting')
            raw += boot
            expect('linux')
            raw += b'Welcome to \x1b[0;34mFedora Linux 45 (Forty Five)\x1b[0m!\r\r\n'
            expect('fedora')
            raw += start[:-1]
            expect('fedora')
            raw += b'\nprivate details\n' + scripts
            expect('checks')
            raw += installer.MEDIA_VERIFIED
            expect('checks')
            raw += b'\n'
            expect('media')
            if planner:
                raw += installer.PLANNER_STARTED + b'\n'
                expect('planner')
                raw += installer.PLANNER_REVIEWED + b'\n'
                expect('reviewed')
            raw += rest[rest.index(PAGE):].split(b'refresh]: ')[0] + b'refresh]:'
            expect('reviewed' if planner else 'media')
            raw += b' '
            expect('summary')
            raw += manual_choices() + PROGRESS + POST_LINE + b'private data\n'
            (self.work / 'install.passed').touch()
            expect('summary')
            self.assertFalse((self.work / installer.PRECONFIRMATION).exists())

    def test_startup_stops_on_errors_and_rejects_unexpected_records(self):
        log = self.work / 'install.serial.log'
        raw = initial_summary(True)
        boot = raw.partition(installer.MEDIA_VERIFIED)[0]
        for failure in [installer.MEDIA_REJECTED, b'Kernel panic', b'Traceback (most recent call last)']:
            log.write_bytes(boot + failure + b' private log\r\n')
            self.assertEqual(installer.installer_startup(self.work), {'phase': 'attention'})
        log.write_bytes(raw.split(installer.PLANNER_REVIEWED)[0] + installer.PLANNER_STOPPED + b'\r\n')
        self.assertEqual(installer.installer_startup(self.work), {'phase': 'startup', 'task': 'stopped'})
        for bad in [raw.replace(b'/forma.ks', b'/unknown.ks'), raw.replace(b'/forma.ks', b'/korsi.ks'),
                    raw.replace(installer.PLANNER_STARTED + b'\n', b''), raw.replace(b'Kickstart insufficient', b'X'),
                    raw.replace(installer.MEDIA_VERIFIED, b'KORSI_MEDIA_UNKNOWN\n' + installer.MEDIA_VERIFIED),
                    raw.replace(installer.PLANNER_REVIEWED, installer.PLANNER_STOPPED),
                    boot + installer.MEDIA_VERIFIED + b'\n' + installer.MEDIA_VERIFIED + b'\n',
                    boot + installer.PLANNER_STARTED + b'\n', boot + b'KORSI_MEDIA_VERIFIED_extra\n',
                    raw.split(installer.PLANNER_REVIEWED)[0] + b'KORSI_PLANNER_UNKNOWN\n',
                    boot + b'x' * (1024 * 1024), boot + POST_LINE]:
            log.write_bytes(bad)
            with self.assertRaises(ValueError):
                installer.installer_startup(self.work)

    def test_review_diagnostic_requires_one_exit_then_stop_and_cannot_approve_a_review(self):
        log = self.work / 'install.serial.log'
        prefix, rest = initial_summary(True).split(installer.PLANNER_REVIEWED)
        stop = installer.PLANNER_STOPPED + b'\r\n'
        expected = {0: 'no-draft', 1: 'session', 255: 'session', **{i.value: i.name.lower() for i in guest.ReviewIssue}}
        for status, reason in expected.items():
            line = f'KORSI_PLANNER_EXIT={status}\r\n'.encode()
            started = prefix + b'private details\r\n' + line
            for unfinished in (started[:-1], started, started + stop[:-1]):
                log.write_bytes(unfinished)
                self.assertEqual(installer.installer_startup(self.work), {'phase': 'startup', 'task': 'planner'})
            log.write_bytes(started + stop)
            self.assertEqual(installer.installer_startup(self.work),
                             {'phase': 'startup', 'task': 'stopped', 'reason': reason})
            self.assertEqual(installer.check_planner_records(started + stop, installer.PLANNER_STOPPED), reason)
            self.assertEqual(log.read_bytes(), started + stop)
            with self.assertRaises(ValueError):
                installer.check_initial_summary(started + installer.PLANNER_REVIEWED + rest, with_planner=True)
            with self.assertRaises(ValueError):
                installer.review_installation(started + installer.PLANNER_REVIEWED + rest + manual_choices(),
                                              with_planner=True)
        for value in (b'', b'-1', b'42', b'00', b'069', b'256', b'9999', b'61 private', b'private'):
            bad = prefix + b'KORSI_PLANNER_EXIT=' + value + b'\n' + stop
            log.write_bytes(bad)
            with self.assertRaisesRegex(ValueError, 'Forma'):
                installer.check_planner_records(bad, installer.PLANNER_STOPPED)
            with self.assertRaises(ValueError):
                installer.installer_startup(self.work)
        for bad in (prefix + line * 2 + stop, prefix + stop + line, line + prefix + stop,
                    prefix + line + stop + installer.PLANNER_REVIEWED + b'\n',
                    prefix + line[:-1] + stop, prefix + line + b'private\r' + stop,
                    prefix.replace(installer.MEDIA_VERIFIED, b'KORSI_MEDIA_EXTRA\n' + installer.MEDIA_VERIFIED) + line + stop):
            log.write_bytes(bad)
            with self.assertRaises(ValueError):
                installer.installer_startup(self.work)
            with self.assertRaises(ValueError):
                installer.check_planner_records(bad, installer.PLANNER_STOPPED)
        for outcome in (installer.PLANNER_STOPPED, installer.PLANNER_REVIEWED):
            for end in (b'', b'\r', b'\rprivate\n'):
                with self.assertRaisesRegex(ValueError, 'Forma'):
                    installer.check_planner_records(prefix + outcome + end, outcome)
        self.assertEqual(list(self.work.iterdir()), [log])

    def test_startup_cli_is_read_only_and_never_prints_private_log_lines(self):
        log = self.work / 'install.serial.log'
        raw = initial_summary(False).split(installer.MEDIA_VERIFIED)[0] + b'private user name\r\n'
        log.write_bytes(raw + b'anaconda 45.30-1.fc45 for Fedora 45 started.\r\n')
        with patch('sys.argv', ['vm_test.py', 'startup', str(self.work)]), patch('sys.stdout', new=StringIO()) as out, \
                patch.object(installer, 'console', side_effect=AssertionError('Unexpected VM connection')):
            installer.main()
        self.assertEqual(json.loads(out.getvalue()), {'phase': 'startup', 'task': 'anaconda'})
        self.assertEqual(list(self.work.iterdir()), [log])
        self.assertTrue(log.read_bytes().startswith(raw))

    def test_initial_summary_requires_one_unanswered_offline_page_after_the_expected_review(self):
        for planner in (False, True):
            raw = initial_summary(planner)
            installer.check_initial_summary(raw, with_planner=planner)
            installer.check_initial_summary(raw + b'\n\x1b[22;18H', with_planner=planner)
            with self.assertRaises(ValueError):
                installer.check_initial_summary(raw, with_planner=not planner)
            for old, new in [(b'inst.ks=', b'inst.ks=other inst.ks='), (b'Kernel command line:', b'Output:'),
                             (b'inst.pauseatsummary', b''), (b'inst.text', b'inst.cmdline'), (b'inst.ksstrict', b''),
                              (b'KORSI_MEDIA_VERIFIED', b'KORSI_MEDIA_VERIFIED_extra'),
                              (b'KORSI_MEDIA_VERIFIED', b'KORSI_MEDIA_UNKNOWN\nKORSI_MEDIA_VERIFIED'),
                             (b'file:///run/install/repo', b'https://example.org'),
                             (b'Korsi on Fedora 45', b'Pending'), (b'[!] Installation', b'[x] Installation'),
                             (b'Kickstart insufficient', b'Automatic partitioning selected'),
                             (b'No network devices available', b'Connected'), (b'[ ] User', b'[x] User'),
                             (b'No user will be created', b'Administrator guest will be created'),
                             (b"'b' to begin installation", b'Continue'), (b'refresh]: ', b'refresh]:')]:
                with self.subTest(planner=planner, old=old), self.assertRaises(ValueError):
                    installer.check_initial_summary(raw.replace(old, new), with_planner=planner)
            for bad in [install_summary(), raw + b'5', raw + b'b', raw + b' ', raw + b'\r\n', raw + PROGRESS, raw + PAGE,
                        raw + installer.MEDIA_REJECTED, raw + POST_LINE, raw + b'\nTraceback (most recent call last)',
                        raw + raw, raw.replace(PAGE, PAGE + b'Another answer\r\n' + PAGE)]:
                with self.assertRaises(ValueError):
                    installer.check_initial_summary(bad, with_planner=planner)
        raw = initial_summary(True)
        for marker in (b'', installer.PLANNER_STOPPED, installer.PLANNER_REVIEWED + b'\n' + installer.PLANNER_REVIEWED):
            with self.assertRaises(ValueError):
                installer.check_initial_summary(raw.replace(installer.PLANNER_REVIEWED, marker), with_planner=True)
        before, after = raw.split(installer.PLANNER_REVIEWED)
        with self.assertRaises(ValueError):
            installer.check_initial_summary(before + after + b'\n' + installer.PLANNER_REVIEWED + b'\n', with_planner=True)

    def test_stop_at_summary_checks_the_final_transcript_and_disks_without_sending_input(self):
        log = self.work / 'install.serial.log'
        target, other = self.work / installer.TARGET, self.work / installer.OTHER
        target.write_bytes(b'blank')
        other.write_bytes(b'preserve')
        (self.work / 'keep.sha256').write_text(installer.digest(other) + '\n')
        before = installer.digest(target)
        proc = Mock(**{'poll.return_value': None, 'wait.return_value': 0})
        image = Path('/lab/installer.iso')
        values = counters()
        replies = {'stop': {}, 'query-block': install_drives(), 'query-blockstats': qemu_stats(values), 'quit': {}}
        command = Mock(side_effect=replies.__getitem__)

        def run():
            installer.stop_at_summary(self.work, proc, log, 1, before, image, with_planner=True)

        def late_input(timeout):
            log.write_bytes(raw + b'5')
            return 0

        raw = initial_summary(True)
        with patch.object(installer, 'qmp') as monitor, patch('sys.stdout', new=StringIO()):
            monitor.return_value.__enter__.return_value = command
            log.write_bytes(raw.split(b'refresh]:')[0] + b'refre')
            with patch('time.monotonic', side_effect=[0, 2]), self.assertRaisesRegex(RuntimeError, 'initial Anaconda'):
                run()
            command.assert_not_called()
            with patch('time.sleep', side_effect=lambda _: log.write_bytes(raw)) as pause:
                run()
            pause.assert_called_once()
            self.assertEqual([c.args[0] for c in command.call_args_list], list(replies))
            proc.wait.assert_called_once_with(timeout=10)
            stopped = raw.split(installer.PLANNER_REVIEWED)[0] + b'KORSI_PLANNER_EXIT=61\n' + installer.PLANNER_STOPPED
            log.write_bytes(stopped + b'\r')
            with patch('time.sleep', side_effect=lambda _: log.write_bytes(stopped + b'\r\n')) as pause, \
                    self.assertRaisesRegex(ValueError, 'display.*Both disks unchanged'):
                run()
            pause.assert_called_once()
            for record in (installer.MEDIA_REJECTED, installer.PLANNER_STOPPED, b'Kernel panic'):
                log.write_bytes(record + b'\n')
                with self.assertRaises(ValueError):
                    run()
            log.write_bytes(raw)
            with patch.object(proc, 'wait', side_effect=late_input), self.assertRaises(ValueError):
                run()
            log.write_bytes(raw)
            with patch.dict(replies['query-block'][0]['inserted'], file='/different.iso'), self.assertRaises(ValueError):
                run()
            with patch.dict(values['other'], wr_bytes=1), self.assertRaisesRegex(ValueError, 'writes or discards'):
                run()
            target.write_bytes(b'changed')
            with self.assertRaisesRegex(ValueError, 'target disk changed'):
                run()
            other.write_bytes(b'changed')
            with self.assertRaisesRegex(ValueError, 'unselected disk changed'):
                run()
        self.assertFalse((self.work / 'install.passed').exists())
        self.assertFalse((self.work / installer.PRECONFIRMATION).exists())

    def test_summary_trial_stops_before_installation_in_both_modes(self):
        image = self.work / 'lab.iso'
        image.touch()
        (self.work / installer.TARGET).touch()
        argv = ['vm_test.py', '--accel', 'tcg', '--display', 'gtk', 'install', '--stop-at-summary']
        with patch.object(installer.os, 'geteuid', return_value=1000), \
                patch.object(installer, 'create_disk_files') as create, patch.object(installer, 'guest') as guest, \
                patch.object(installer, 'select_serial') as select, patch.object(installer, 'stop_at_summary') as stop, \
                patch.object(installer, 'poweroff') as poweroff, patch.object(installer, 'planner_review') as review, \
                patch('sys.stdout', new=StringIO()) as out, patch('sys.stderr', new=StringIO()):
            guest.return_value.__enter__.return_value = Mock(), self.work / 'install.serial.log'
            with patch('sys.argv', argv + ['--with-planner', '--stop-after-review', str(image), str(self.work)]), \
                    self.assertRaises(SystemExit):
                installer.main()
            create.assert_not_called()
            for planner in (False, True):
                flags = ['--with-planner'] if planner else []
                with patch('sys.argv', argv + flags + [str(image), str(self.work)]):
                    installer.main()
                self.assertEqual(select.call_args.kwargs['with_planner'], planner)
                self.assertEqual(stop.call_args.kwargs['with_planner'], planner)
            self.assertEqual(stop.call_count, 2)
            self.assertNotIn(' attach ', out.getvalue())
            poweroff.assert_not_called()
            review.assert_not_called()
        self.assertFalse((self.work / 'install.passed').exists())
        self.assertFalse((self.work / installer.PRECONFIRMATION).exists())

    def test_planner_wait_requires_complete_lines_across_serial_writes(self):
        log = self.work / 'install.serial.log'
        log.write_bytes(b'echo ' + installer.PLANNER_REVIEWED + b'\r\n' + installer.PLANNER_STOPPED)
        proc = Mock(**{'poll.return_value': None})
        with patch('time.sleep', side_effect=lambda _: log.write_bytes(log.read_bytes() + b'\r\n')) as pause:
            result = installer.wait_for_record(proc, log, 1, {installer.PLANNER_REVIEWED, installer.PLANNER_STOPPED})
        self.assertEqual(result, installer.PLANNER_STOPPED)
        pause.assert_called_once()

    def test_repeated_boot_keeps_both_logs_including_failed_starts(self):
        self.assertEqual(installer.boot_log_name(self.work), 'boot')
        original = self.work / 'boot.serial.log'
        original.write_bytes(b'first boot')
        self.assertEqual(installer.boot_log_name(self.work), 'boot-2')
        (self.work / 'boot-2.qemu.log').write_bytes(b'failed start')
        (self.work / 'boot-3.serial.log').symlink_to('missing')
        proc = Mock(**{'poll.return_value': 0})
        with patch.object(installer, 'start_installed'), patch.object(installer, 'qemu_command') as command, \
                patch.object(installer.sp, 'Popen') as launch, patch('sys.stdout', new=StringIO()):
            launch.return_value = proc
            with installer.guest(self.work, None, 2048, 'boot', 'none') as (_, log):
                self.assertEqual(log.name, 'boot-4.serial.log')
                self.assertEqual(command.call_args.args[2], log.name)
                self.assertTrue((self.work / 'boot-4.qemu.log').is_file())
        self.assertEqual(original.read_bytes(), b'first boot')
        self.assertEqual((self.work / 'boot-2.qemu.log').read_bytes(), b'failed start')
        self.assertTrue((self.work / 'boot-3.serial.log').is_symlink())
        self.assertFalse((self.work / 'missing').exists())

    def test_boot_lock_covers_disk_recheck_and_host_verdict(self):
        for name in (installer.TARGET, installer.VARS, installer.OTHER, 'install.passed'):
            (self.work / name).touch()
        (self.work / 'keep.sha256').write_text(installer.digest(self.work / installer.OTHER))
        proc = Mock(**{'poll.return_value': 0, 'wait.return_value': 0})

        def startup(work, process, *, tcg_threads):
            self.assertIs(process, proc)
            self.assertEqual(tcg_threads, 2)
            (work / 'boot.serial.log').write_bytes(b'reboot: Power down\n')

        events = []
        real_check = installer.unchanged

        def locked(event):
            with (self.work / '.guest.lock').open('ab') as other:
                with self.assertRaises(BlockingIOError):
                    installer.fcntl.flock(other, installer.fcntl.LOCK_EX | installer.fcntl.LOCK_NB)
            events.append(event)

        def check_disk(work):
            if proc.wait.called:
                locked('disk')
            real_check(work)

        def output(message, **kwargs):
            if message.startswith('Clean poweroff after'):
                self.assertTrue(kwargs['flush'])
                locked('verdict')

        argv = ['vm_test.py', '--accel', 'tcg', 'boot', str(self.work)]
        with patch('sys.argv', argv), patch.object(installer.os, 'geteuid', return_value=1000), \
                patch.object(installer, 'start_installed', side_effect=startup), patch.object(installer, 'qemu_command'), \
                patch.object(installer.sp, 'Popen') as launch, patch('builtins.print', side_effect=output), \
                patch.object(installer, 'unchanged', side_effect=check_disk):
            launch.return_value = proc
            installer.main()
        self.assertEqual(events, ['disk', 'verdict'])
        with (self.work / '.guest.lock').open('ab') as other:
            installer.fcntl.flock(other, installer.fcntl.LOCK_EX | installer.fcntl.LOCK_NB)

    def test_boot_report_keeps_failures_after_recovery_and_stops_at_login(self):
        raw = (b"[   34.501104] (gene[151]: '/usr/lib/systemd/system-generators/dracut-crypt-generator' failed with exit status 2.\r\n"
               b'[\x1b[0;1;31m TIME \x1b[0m] Timed out waiting for device private-uuid.\r\r\n'
               b'[DEPEND] Dependency failed for home.mount - /home.\r\r\n'
               b'[FAILED] Failed to start a service.\r\n'
               b'You are in emergency mode. After logging in, type "journalctl -xb" to view\r\n'
               b'\x1bM\r\x1b[K[\x1b[0;32m  OK  \x1b[0m] Mounted \x1b[0;1;39mboot.mount\x1b[0m - /boot.\r\r\n'
               b'[  OK  ] Mounted home.mount - /home.\r\n[  OK  ] Mounted boot-efi.mount - /boot/efi.\r\n')
        result = installer.boot_report(BytesIO(raw))
        self.assertEqual(result, {'login_prompt': False, 'emergency': True, 'kernel_panic': False,
                                  'device_timeouts': 1, 'dependency_failures': 1, 'failed_units': 1, 'audit_start_failures': 0,
                                  'dracut_generator_error': True, 'mounts_seen': ['/boot', '/boot/efi', '/home']})
        after = b'Kernel panic - not syncing: shell text\n'
        stream = BytesIO(raw + b'private-host login: private-user\r\n' + after)
        self.assertEqual(installer.boot_report(stream), dict(result, login_prompt=True))
        self.assertEqual(stream.read(), after)
        self.assertTrue(installer.boot_report(BytesIO(after))['kernel_panic'])

    def test_boot_report_separates_failed_service_start_audits_from_status_lines(self):
        failed = (b'[  247.586614] audit: type=1130 audit(1798675145.705:30): pid=1 uid=0 auid=4294967295 '
                  b'ses=4294967295 subj=system_u:system_r:init_t:s0 msg=\'unit=private-name comm="systemd" '
                  b'exe="/usr/lib/systemd/systemd" hostname=? addr=? terminal=? res=failed\'\r\n')
        success = failed.replace(b'failed', b'success')
        for other in (success, failed[:-1], failed.replace(b'1130', b'1131'), failed.replace(b'pid=1 ', b'pid=12 '),
                      failed.replace(b'comm="systemd"', b'comm="other"'), b'fedora login: user\n' + failed,
                      b'echo ' + failed, failed.replace(b"res=failed'", b"res=failed' extra")):
            with self.subTest(other=other):
                self.assertEqual(installer.boot_report(BytesIO(other))['audit_start_failures'], 0)
        report = installer.boot_report(BytesIO(failed + success + b'[FAILED] Failed to start a service.\n'
                                               + failed + b'fedora login: user\n' + failed))
        self.assertEqual(report['audit_start_failures'], 2)
        self.assertEqual(report['failed_units'], 1)
        self.assertNotIn('private-name', json.dumps(report))

    def test_boot_report_cli_is_read_only_and_never_claims_a_pass(self):
        log = self.work / 'boot.serial.log'
        raw = b'echo fedora login: example\n[  OK  ] Mounted home.mount - /home.'
        log.write_bytes(raw)
        with patch.object(installer, 'qmp', side_effect=AssertionError('Unexpected connection')), \
                patch('sys.argv', ['vm_test.py', 'boot-report', str(log)]), patch('sys.stdout', new=StringIO()) as out:
            installer.main()
        self.assertFalse(any(json.loads(out.getvalue()).values()))
        self.assertEqual(log.read_bytes(), raw)
        self.assertEqual(list(self.work.iterdir()), [log])
        self.assertTrue(installer.boot_report(BytesIO(b'fedora login: '))['login_prompt'])
        self.assertFalse(installer.boot_report(BytesIO(b'fedora login:'))['login_prompt'])

    def test_boot_window_receives_only_the_existing_report_before_login(self):
        log = self.work / 'private-boot-file.log'
        raw = (b'[ TIME ] Timed out waiting for device private-device.\r\n'
               b'You are in emergency mode.\r\n[  OK  ] Mounted home.mount - /home.\r\n'
               b'private-host login: private-name\r\n[FAILED] private session\n' + b'x' * 1024**2)
        log.write_bytes(raw)
        expected = installer.boot_report(BytesIO(raw))
        self.assertTrue(expected['emergency'] and expected['login_prompt'])
        self.assertEqual((expected['device_timeouts'], expected['failed_units'], expected['mounts_seen']),
                         (1, 0, ['/home']))
        self.assertNotIn('private', json.dumps(expected))
        app = Mock()
        app.exec.return_value = 0
        with patch.object(installer, 'qmp', side_effect=AssertionError('Unexpected VM connection')), \
                patch.object(installer, 'console', side_effect=AssertionError('Unexpected console')), \
                patch.object(review, 'open_window', return_value=(app, None, None)) as window:
            self.assertTrue(review.show_boot(log))
            window.assert_called_once_with('BootReport.qml', {'report': expected})
            app.exec.assert_called_once_with()
            self.assertEqual(log.read_bytes(), raw)
            self.assertEqual(list(self.work.iterdir()), [log])

    def test_boot_snapshot_refuses_special_files_and_bounds_input_before_login(self):
        path = self.work / 'boot.serial.log'
        path.touch()
        self.assertFalse(any(review.boot_snapshot(path).values()))
        prompt = b'fedora login: '
        prefix = b'x' * (1024**2 - len(prompt) - 1) + b'\n'
        path.write_bytes(prefix + prompt)
        self.assertTrue(review.boot_snapshot(path)['login_prompt'])
        path.write_bytes(prefix + prompt + b'private-user\r\n[FAILED] private session\n')
        self.assertEqual(review.boot_snapshot(path), installer.boot_report(BytesIO(prefix + prompt)))
        path.write_bytes(prefix + prompt[:-1])
        self.assertFalse(review.boot_snapshot(path)['login_prompt'])
        link = self.work / 'link'
        link.symlink_to(path)
        fifo = self.work / 'fifo'
        os.mkfifo(fifo)
        with patch.object(review, 'open_window', side_effect=AssertionError('Unexpected window')):
            for wrong in (link, fifo, self.work):
                with self.assertRaisesRegex(ValueError, 'regular boot log'):
                    review.show_boot(wrong)
            with self.assertRaises(FileNotFoundError):
                review.show_boot(self.work / 'missing')
            for too_long in (b'x' + prefix + prompt, b'x' * (1024**2 + 1)):
                path.write_bytes(too_long)
                with self.assertRaisesRegex(ValueError, '1 MiB'):
                    review.show_boot(path)

    def test_gtk_install_native_size_and_small_display_escape_hatch(self):
        firmware = self.work / 'code.fd', self.work / 'vars.fd'
        with patch.object(installer, 'locate_firmware', return_value=firmware):
            for display, expected in [('gtk', 'gtk,zoom-to-fit=off'), ('gtk-fit', 'gtk,zoom-to-fit=on'),
                                      ('sdl', 'sdl')]:
                for gl in (False, True):
                    args = installer.qemu_command(self.work / 'lab.iso', 2304, 'menu.log', display, virgl=gl)
                    self.assertEqual(args[args.index('-display') + 1], expected + (',gl=on' if gl else ''))

    def test_qemu_is_offline_and_boot_has_no_iso(self):
        firmware = self.work / 'code.fd', self.work / 'vars.fd'
        image = self.work / 'installer,lab.iso'
        with patch.object(installer, 'locate_firmware', return_value=firmware):
            installed = installer.qemu_command(None, 2304, 'boot.log', 'none')
            accelerated = installer.qemu_command(None, 2304, 'boot.log', 'gtk', virgl=True)
            live = installer.qemu_command(image, 2304, 'install.log', 'none')
        for args in (installed, accelerated, live):
            self.assertIn('-nodefaults', args)
            self.assertEqual(args[args.index('-nic') + 1], 'none')
            self.assertNotIn('-fw_cfg', args)
        for args in (installed, accelerated):
            self.assertFalse(any('id=iso' in arg for arg in args))
            self.assertIn('-S', args)
        self.assertNotIn('-S', live)
        self.assertIn('virtio-vga,romfile=', live)
        self.assertIn('virtio-vga-gl,romfile=', accelerated)
        self.assertEqual(accelerated[accelerated.index('-display') + 1], 'gtk,gl=on')
        escaped = str(image).replace(',', ',,')
        self.assertIn(f'if=none,id=iso,format=raw,file={escaped},readonly=on', live)

    def test_boot_resumes_only_after_checking_the_actual_disks(self):
        with socket.socket(socket.AF_UNIX) as sock:
            sock.bind(str(self.work / installer.MONITOR))
            proc = Mock(**{'poll.return_value': None})
            disks = install_drives()[1:]
            changed = counters()
            changed['other']['unmap_operations'] = 1
            for state, drives, values in [('running', disks, counters()), ('prelaunch', install_drives(), counters()),
                                          ('prelaunch', disks[:1], counters()), ('prelaunch', disks, changed),
                                          ('prelaunch', disks, counters())]:
                replies = {'query-status': {'status': state}, 'query-block': drives,
                           'query-blockstats': qemu_stats(values), 'cont': {}}
                command = Mock(side_effect=replies.__getitem__)
                with patch.object(installer, 'qmp') as monitor, patch('sys.stdout', new=StringIO()):
                    monitor.return_value.__enter__.return_value = command
                    if state == 'prelaunch' and drives == disks and values == counters():
                        installer.start_installed(self.work, proc)
                        self.assertEqual([call.args[0] for call in command.call_args_list], list(replies))
                    else:
                        with self.assertRaises(ValueError):
                            installer.start_installed(self.work, proc)
                        self.assertNotIn('cont', [call.args[0] for call in command.call_args_list])
        (self.work / installer.MONITOR).unlink()
        proc.poll.return_value = 1
        with self.assertRaisesRegex(ValueError, 'Cannot reach QEMU'):
            installer.start_installed(self.work, proc)

    def test_tcg_boot_checks_host_threads_for_both_cpus_before_resuming(self):
        # props.thread-id describes the guest topology, not the host worker.
        def cpu(index, tid):
            return {'cpu-index': index, 'thread-id': tid, 'props': {'thread-id': 0}}

        with socket.socket(socket.AF_UNIX) as sock, patch.object(installer, 'qmp') as monitor, \
                patch('sys.stdout', new=StringIO()):
            sock.bind(str(self.work / installer.MONITOR))
            proc = Mock(**{'poll.return_value': None})
            first = cpu(0, 28)
            for count in (1, 2):
                valid = [cpu(1, 28 if count == 1 else 29), first]
                for rows in ([], [first], [first, first], [first, cpu(1, 28 if count == 2 else 29)],
                             [*valid, cpu(2, 30)], [first, cpu(2, 28)], [first, cpu(1, None)],
                             [first, cpu(1, True)], [first, cpu(1, 0)], [{'cpu-index': 1}, first], valid):
                    replies = {'query-status': {'status': 'prelaunch'}, 'query-cpus-fast': rows,
                               'query-block': install_drives()[1:], 'query-blockstats': qemu_stats(counters()), 'cont': {}}
                    command = Mock(side_effect=replies.__getitem__)
                    monitor.return_value.__enter__.return_value = command
                    with self.subTest(count=count, rows=rows):
                        if rows is valid:
                            installer.start_installed(self.work, proc, tcg_threads=count)
                            self.assertEqual([c.args[0] for c in command.call_args_list], list(replies))
                        else:
                            with self.assertRaisesRegex(ValueError, 'TCG'):
                                installer.start_installed(self.work, proc, tcg_threads=count)
                            self.assertNotIn('cont', [c.args[0] for c in command.call_args_list])

    def test_sampler_is_an_opt_in_firmware_file_for_installed_boots_only(self):
        firmware = self.work / 'code.fd', self.work / 'vars.fd'
        sampler = self.work / 'lab,copy' / 'measure.py'
        sampler.parent.mkdir()
        sampler.write_bytes(installer.SAMPLER.read_bytes())
        with patch.object(installer, 'locate_firmware', return_value=firmware), \
                patch.object(installer, 'SAMPLER', sampler):
            plain = installer.qemu_command(None, 2304, 'boot.log', 'gtk', virgl=True)
            args = installer.qemu_command(None, 2304, 'boot.log', 'gtk', virgl=True, with_sampler=True)
            start = args.index('-fw_cfg')
            self.assertEqual(args[start + 1], 'name=opt/org.korsi/measure.py,file=' +
                             str(sampler).replace(',', ',,'))
            self.assertEqual(args[:start] + args[start + 2:], plain)
            with self.assertRaisesRegex(ValueError, 'installed boots'):
                installer.qemu_command(self.work / 'installer.iso', 2304, 'install.log', 'none',
                                       with_sampler=True)
            sampler.unlink()
            with self.assertRaisesRegex(ValueError, 'regular file'):
                installer.qemu_command(None, 2304, 'boot.log', 'none', with_sampler=True)
            sampler.symlink_to(__file__)
            with self.assertRaisesRegex(ValueError, 'regular file'):
                installer.qemu_command(None, 2304, 'boot.log', 'none', with_sampler=True)

    def test_host_space_uses_work_filesystem_and_counts_file_backed_ram_once(self):
        work = self.work / 'new' / 'guest'
        mib = 1024**2
        for full, ram, needed in [(True, 0, 2560), (True, 2304, 4864), (False, 0, 64), (False, 1024, 1088)]:
            with self.subTest(full=full, ram=ram), patch.object(shutil, 'disk_usage') as usage:
                usage.side_effect = [FileNotFoundError(), usage.return_value, FileNotFoundError(), usage.return_value]
                usage.return_value.free = needed * mib - 1
                with self.assertRaisesRegex(ValueError, f'{needed} MiB'):
                    installer.check_install_space(work, full=full, file_ram_mib=ram)
                self.assertEqual([args.args[0] for args in usage.call_args_list], [work.parent, self.work])
                usage.return_value.free += 1
                installer.check_install_space(work, full=full, file_ram_mib=ram)
        self.assertFalse(work.parent.exists())
        with self.assertRaisesRegex(ValueError, 'negative'):
            installer.check_install_space(work, full=True, file_ram_mib=-1)

    def test_low_host_space_stops_before_install_or_review_creates_files(self):
        image = self.work / 'lab.iso'
        image.touch()
        work = self.work / 'other' / 'new'
        with patch.object(installer.os, 'geteuid', return_value=1000), patch.object(shutil, 'disk_usage') as usage, \
                patch.object(installer, 'create_disk_files') as create, patch.object(installer, 'guest') as start:
            for mode, ram, expected in [([], [], 2560), (['--with-planner'], [], 2560),
                                        (['--with-planner', '--stop-after-review'], [], 64),
                                        (['--stop-at-summary'], [], 64),
                                        (['--stop-at-summary'], ['--file-ram', '--memory', '1600'], 1664),
                                        ([], ['--file-ram'], 4864)]:
                usage.return_value.free = expected * 1024**2 - 1
                argv = ['vm_test.py', '--icount', '--display', 'gtk', *ram, 'install', *mode, str(image), str(work)]
                with patch('sys.argv', argv), patch('sys.stderr', new=StringIO()) as err, self.assertRaises(SystemExit) as e:
                    installer.main()
                self.assertEqual(e.exception.code, 2)
                self.assertIn(f'{expected} MiB', err.getvalue())
                self.assertIn('host', err.getvalue())
            usage.side_effect = OSError('cannot read host filesystem')
            with patch('sys.argv', argv), patch('sys.stderr', new=StringIO()) as err, self.assertRaises(SystemExit):
                installer.main()
            self.assertIn('cannot read host filesystem', err.getvalue())
            create.assert_not_called()
            start.assert_not_called()
        self.assertFalse(work.parent.exists())

    def test_install_and_reject_stop_before_creating_disks_without_kvm(self):
        image = self.work / 'lab.iso'
        image.touch()
        with patch.object(installer.os, 'geteuid', return_value=1000), \
                patch.object(installer.os, 'access', return_value=False), \
                patch.object(installer, 'create_disk_files') as create, patch.object(installer, 'guest') as start:
            for action in ('install', 'reject'):
                argv = ['vm_test.py', action, str(image), str(self.work / 'new')]
                with patch('sys.argv', argv), patch('sys.stderr', new=StringIO()) as err, self.assertRaises(SystemExit) as e:
                    installer.main()
                self.assertEqual(e.exception.code, 2)
                self.assertIn('./tools/check.sh installer', err.getvalue())
                self.assertEqual(installer.accelerator(action, 'tcg', False), 'tcg')
                self.assertEqual(installer.accelerator(action, None, True), 'tcg')
            for action in ('boot', 'menu', 'preview'):
                self.assertEqual(installer.accelerator(action, None, False), 'tcg')
                with self.assertRaisesRegex(ValueError, 'KVM is unavailable'):
                    installer.accelerator(action, 'kvm', False)
            create.assert_not_called()
            start.assert_not_called()

    def test_kvm_uses_host_cpu_and_never_silently_falls_back_to_emulation(self):
        with patch.object(installer.os, 'uname', return_value=Mock(machine='x86_64')), \
                patch.object(installer.os, 'access', return_value=True) as access:
            for action in ('install', 'reject', 'boot'):
                self.assertEqual(installer.accelerator(action, None, False), 'kvm')
            access.assert_called_with('/dev/kvm', os.R_OK | os.W_OK)
            for action in ('menu', 'preview'):
                self.assertEqual(installer.accelerator(action, None, False), 'tcg')
                self.assertEqual(installer.accelerator(action, 'kvm', False), 'kvm')
            with self.assertRaisesRegex(ValueError, 'icount'):
                installer.accelerator('install', 'kvm', True)
        with patch.object(installer.os, 'uname', return_value=Mock(machine='aarch64')), \
                patch.object(installer.os, 'access', return_value=True), self.assertRaises(ValueError):
            installer.accelerator('install', None, False)
        firmware = self.work / 'code.fd', self.work / 'vars.fd'
        with patch.object(installer, 'locate_firmware', return_value=firmware):
            for image in (None, self.work / 'install.iso'):
                args = installer.qemu_command(image, 2304, 'serial.log', 'none', accel='kvm')
                self.assertEqual(args[args.index('-accel') + 1], 'kvm')
                self.assertEqual(args[args.index('-cpu') + 1], 'host')
                self.assertEqual(args[args.index('-nic') + 1], 'none')
                self.assertEqual('-S' in args, image is None)
                self.assertNotIn('-icount', args)
                with self.assertRaises(ValueError):
                    installer.qemu_command(image, 2304, 'serial.log', 'none', accel='kvm', icount=True)

    def test_single_thread_boot_changes_only_the_tcg_thread_setting(self):
        firmware = self.work / 'code.fd', self.work / 'vars.fd'
        args = (None, 2048, 'boot.log', 'gtk')
        with patch.object(installer, 'locate_firmware', return_value=firmware):
            standard = installer.qemu_command(*args, virgl=True, with_sampler=True)
            single = installer.qemu_command(*args, virgl=True, with_sampler=True, single_thread=True)
            for opts in ({'accel': 'kvm'}, {'icount': True}):
                with self.assertRaises(ValueError):
                    installer.qemu_command(*args, single_thread=True, **opts)
            with self.assertRaises(ValueError):
                installer.qemu_command(self.work / 'lab.iso', *args[1:], single_thread=True)
        self.assertEqual(standard[standard.index('-accel') + 1], 'tcg,thread=multi')
        standard[standard.index('-accel') + 1] = 'tcg,thread=single'
        self.assertEqual(single, standard)
        self.assertEqual(single[single.index('-smp') + 1], '2')
        self.assertNotIn('-icount', single)
        self.assertNotIn('-rtc', single)

    def test_single_thread_cli_requires_explicit_normal_clock_tcg_boot(self):
        for name in (installer.TARGET, installer.VARS, installer.OTHER, 'install.passed'):
            (self.work / name).touch()
        (self.work / 'keep.sha256').write_text(installer.digest(self.work / installer.OTHER))
        proc = Mock(**{'poll.return_value': 0})
        with patch.object(installer.os, 'geteuid', return_value=1000), patch.object(installer, 'start_installed') as start, \
                patch.object(installer, 'locate_firmware', return_value=(self.work / 'code.fd', None)), \
                patch.object(installer.sp, 'Popen', return_value=proc) as launch, patch.object(installer, 'poweroff'), \
                patch('sys.stdout', new=StringIO()), patch('sys.stderr', new=StringIO()):
            for flags in ([], ['--accel', 'kvm'], ['--icount'], ['--accel', 'tcg', '--icount']):
                argv = ['vm_test.py', *flags, 'boot', '--single-thread', str(self.work)]
                with patch('sys.argv', argv), self.assertRaises(SystemExit) as error:
                    installer.main()
                self.assertEqual(error.exception.code, 2)
            launch.assert_not_called()
            for flags in (['--accel', 'tcg', 'boot', '--single-thread'], ['--icount', 'boot']):
                with patch('sys.argv', ['vm_test.py', *flags, str(self.work)]):
                    installer.main()
                start.assert_called_with(self.work, proc, tcg_threads=1)
                command = launch.call_args.args[0]
                self.assertIn('tcg,thread=single', command)
                self.assertEqual('-icount' in command, '--icount' in flags)

    def test_instruction_counted_clock_uses_single_threaded_tcg(self):
        firmware = self.work / 'code.fd', self.work / 'vars.fd'
        image = self.work / 'installer.iso'
        with patch.object(installer, 'locate_firmware', return_value=firmware):
            default = installer.qemu_command(image, 2304, 'install.log', 'none')
            timed = installer.qemu_command(image, 2304, 'install.log', 'none', icount=True)
        self.assertEqual(default[default.index('-accel') + 1], 'tcg,thread=multi')
        self.assertNotIn('-icount', default)
        self.assertEqual(timed[timed.index('-accel') + 1], 'tcg,thread=single')
        self.assertEqual(timed[timed.index('-icount') + 1], 'shift=0,align=off,sleep=on')
        self.assertEqual(timed[timed.index('-rtc') + 1], 'clock=vm')
        self.assertEqual(timed[timed.index('-nic') + 1], 'none')

    def test_file_backed_ram_uses_the_private_work_directory_without_an_extra_disk(self):
        firmware = self.work / 'code.fd', self.work / 'vars.fd'
        with patch.object(installer, 'locate_firmware', return_value=firmware):
            for image in (None, self.work / 'install.iso'):
                args = (image, 1792, 'serial.log', 'none')
                default = installer.qemu_command(*args)
                mapped = installer.qemu_command(*args, file_ram=True)
                self.assertNotIn('-object', default)
                self.assertEqual(mapped[mapped.index('-machine') + 1], 'q35,memory-backend=ram')
                start = mapped.index('-object')
                self.assertEqual(mapped[start + 1], 'memory-backend-file,id=ram,size=1792M,mem-path=.,'
                                                     'share=on,discard-data=on,dump=off')
                del mapped[start:start + 2]
                mapped[mapped.index('-machine') + 1] = 'q35'
                self.assertEqual(mapped, default)

    def test_storage_counts_btrfs_subvolumes_once(self):
        data = {'/': ('/dev/vda3', 'btrfs', 1300), '/home': ('/dev/vda3', 'btrfs', 1301),
                '/boot': ('/dev/vda2', 'ext4', 110), '/boot/efi': ('/dev/vda1', 'vfat', 9)}

        def findmnt(command, timeout):
            self.assertEqual(command[0], 'findmnt')
            self.assertIn('--nofsroot', command)
            self.assertIn('--bytes', command)
            target = command[command.index('--target') + 1]
            source, fstype, used = data[target]
            return json.dumps({'filesystems': [{'source': source, 'target': target, 'fstype': fstype,
                                                'fsroot': {'/': '/root', '/home': '/home'}.get(target, '/'),
                                                'size': 2048, 'used': used, 'avail': 100}]})

        with patch.object(measure.sp, 'check_output', findmnt):
            report = measure.storage()
            self.assertEqual(report['used_bytes'], 1419)
            self.assertEqual([fs['paths'] for fs in report['filesystems']], [['/', '/home'], ['/boot'], ['/boot/efi']])
            self.assertEqual(measure.storage(check_layout=True), report)
            data['/home'] = ('/dev/vda4', 'ext4', 60)
            self.assertEqual(measure.storage()['used_bytes'], 1479)
            with self.assertRaisesRegex(ValueError, 'Unexpected installation filesystem'):
                measure.storage(check_layout=True)
            data['/home'] = ('/dev/vda3', 'ext4', 60)
            with self.assertRaisesRegex(ValueError, 'Inconsistent'):
                measure.storage()
            data['/home'] = ('/dev/vda4', 'ext4', None)
            with self.assertRaisesRegex(ValueError, 'Missing filesystem statistics'):
                measure.storage()

    def test_first_boot_requires_the_mounted_subvolumes_and_whole_boot_filesystems(self):
        # findmnt --target /home also succeeds when only / is mounted.
        layout = {'/': ('/dev/vda3', 'btrfs', '/root'), '/home': ('/dev/vda3', 'btrfs', '/home'),
                  '/boot': ('/dev/vda2', 'ext4', '/'), '/boot/efi': ('/dev/vda1', 'vfat', '/')}
        rows = {path: dict(source=source, target=path, fstype=fs, fsroot=root, size=2048, used=40, avail=500)
                for path, (source, fs, root) in layout.items()}

        def findmnt(command, timeout):
            path = command[command.index('--target') + 1]
            return json.dumps({'filesystems': [rows[path]]})

        with patch.object(measure.sp, 'check_output', side_effect=findmnt) as query:
            for path, change in [('/home', rows['/']), ('/home', {'fsroot': '/root'}),
                                 ('/home', {'fsroot': None}), ('/', {'fsroot': '/home'}),
                                 ('/boot', {'fsroot': '/subdir'}), ('/boot/efi', {'fsroot': '/EFI'})]:
                with self.subTest(path=path, change=change), patch.dict(rows[path], change):
                    self.assertEqual(measure.storage()['used_bytes'], 120)
                    with self.assertRaisesRegex(ValueError, 'Unexpected installation filesystem at ' + path):
                        measure.storage(check_layout=True)
            self.assertEqual(measure.storage(check_layout=True)['used_bytes'], 120)
            command = query.call_args.args[0]
            self.assertIn('FSROOT', command[command.index('--output') + 1].split(','))

    def test_storage_fails_on_unmounted_efi_or_non_device_root(self):
        row = {'target': '/', 'source': '/dev/vda2', 'fstype': 'ext4', 'size': 99, 'used': 66, 'avail': 32}
        with patch.object(measure.sp, 'check_output', return_value=json.dumps({'filesystems': [row]})):
            with self.assertRaisesRegex(ValueError, 'Mount the EFI'):
                measure.storage()
        row.update(source='overlay', fstype='overlay')
        with patch.object(measure.sp, 'check_output', return_value=json.dumps({'filesystems': [row]})):
            with self.assertRaisesRegex(ValueError, 'installed filesystem'):
                measure.storage()

    def test_boot_inventory_matches_kickstart_sort_and_excludes_only_rpm_keys(self):
        rows = (b'K.x86_64 1:2-3\napp.noarch 0.6~dev.3-2\nkernel-core.x86_64 1:7.2-3.fc45\n'
                b'kernel-modules-core.x86_64 7.2-3.fc45\nkernel-modules-extra.x86_64 7.2-3.fc45\n'
                b'kernel-modules.x86_64 7.2-3.fc45\n')
        kernel = '7.2-3.fc45.x86_64'
        pin = hashlib.sha256(rows).hexdigest()
        with patch.object(measure.sp, 'check_output') as rpm:
            for invalid in ('', 'packages.txt', 'a' * 63, '!' * 64):
                with self.assertRaisesRegex(ValueError, 'SHA-256'):
                    measure.inventory(invalid, kernel=kernel)
            rpm.assert_not_called()
            rpm.return_value = b'gpg-pubkey.(none) 1-2\n' + b''.join(reversed(rows.splitlines(keepends=True)))
            self.assertEqual(measure.inventory(pin, kernel=kernel), {'count': 6, 'sha256': pin})
            rpm.assert_called_once()
            self.assertEqual(rpm.call_args.args[0], ['/usr/bin/rpm', '-qa', '--qf', '%{NAME}.%{ARCH} %{EVR}\n'])
            self.assertEqual(rpm.call_args.kwargs['env']['LC_ALL'], 'C')
            for wrong in (b'', rows + rows, rows.replace(b'1:', b''), rows + b'gpg-pubkey-extra.noarch 1-2\n'):
                rpm.return_value = wrong
                with self.assertRaisesRegex(ValueError, 'inventory differs'):
                    measure.inventory(pin, kernel=kernel)

    def test_boot_requires_one_matching_kernel_and_each_module_package(self):
        packages = [b'kernel-core', b'kernel-modules-core', b'kernel-modules', b'kernel-modules-extra']
        rows = [name + b'.x86_64 7.2.11-300.fc45\n' for name in packages]

        def replay(lines, release='7.2.11-300.fc45.x86_64'):
            pin = hashlib.sha256(b''.join(sorted(lines))).hexdigest()
            with patch.object(measure.sp, 'check_output', return_value=b''.join(lines)):
                return measure.inventory(pin, kernel=release)

        self.assertEqual(replay(rows)['count'], 4)
        for wrong in ('', '7.2.11-300.fc45', '7.2.11-300.fc45.aarch64', '7.2.11-300.fc45.x86_64+debug',
                      '7.2.10-300.fc45.x86_64', '7.2.11-301.fc45.x86_64', '7.2.11-300.fc45.x86_64\n'):
            with self.subTest(release=wrong), self.assertRaisesRegex(ValueError, 'Running kernel'):
                replay(rows, wrong)
        for row, name in zip(rows, packages):
            others = [other for other in rows if other != row]
            for replacement in ([], [row, row], [row.replace(b'x86_64', b'noarch')],
                                [row.replace(b'7.2', b'invalid:7.2')], [row.replace(b'300', b'301')]):
                with self.subTest(row=row, replacement=replacement), self.assertRaisesRegex(ValueError, name.decode()):
                    replay(others + replacement)

    def lab_sysfs(self):
        for path in ('firmware/efi', 'class/net/lo', 'block/vda', 'block/vdb'):
            (self.work / path).mkdir(parents=True)
        for disk, name in (('vda', 'INSTALL'), ('vdb', 'KEEP')):
            (self.work / 'block' / disk / 'serial').write_text(f'KORSI-{name}\n')

    def preservation_fixture(self):
        self.lab_sysfs()
        disk = self.work / 'block/vdb'
        (disk / 'vdb1').mkdir()
        (disk / 'vdb1/start').write_text('2048\n')
        (disk / 'diskseq').write_text('2\n')
        # Reads and wait times from the installed guest's fifth boot.
        (disk / 'stat').write_text('     113 0 23168 348 0 0 0 0 0 367 348 0 0 0 0 0 0\n')
        target, keep = self.planner_disks()
        keep.update({'disk-seq': 2, 'label': None, 'mountpoints': []})
        keep['children'][0].update({'disk-seq': 2, 'mountpoints': [], 'pttype': 'gpt'})
        swap = dict(name='zram0', type='disk', fstype='swap', mountpoints=['[SWAP]'])
        return disk, {'blockdevices': [swap, dict(target, pttype='gpt'), keep]}

    def test_preservation_uses_udev_and_requires_the_unmounted_lab_partition(self):
        disk, data = self.preservation_fixture()
        keep = data['blockdevices'][-1]
        part, = keep['children']
        with patch.object(measure.sp, 'check_output', side_effect=lambda *a, **kw: json.dumps(data)) as query:
            result = measure.preservation(disk)
            self.assertEqual(result, {'partition': '/dev/vdb1', 'filesystem': 'ext4', 'mounted': False,
                                      'writes': 0, 'discards': 0})
            query.assert_called_once_with(['/usr/bin/lsblk', '--json', '--bytes', '--tree', '--properties-by',
                                           'udev', '--output', 'NAME,TYPE,SERIAL,SIZE,RO,PTTYPE,FSTYPE,LABEL,'
                                           'MOUNTPOINTS,DISK-SEQ'], env={'LC_ALL': 'C'}, timeout=15)
            for row in (keep, part):
                with patch.dict(row, mountpoints=[None]):
                    self.assertEqual(measure.preservation(disk), result)
                for key, value in [('name', 'vdc'), ('type', 'loop'), ('disk-seq', 3), ('disk-seq', 2.0),
                                   ('ro', True), ('ro', 0), ('size', 1), ('size', float(row['size'])),
                                   ('mountpoints', None), ('mountpoints', ['/private']),
                                   ('mountpoints', [None, '/private']), ('pttype', 'dos'), ('fstype', 'xfs'),
                                   ('label', 'private')]:
                    with self.subTest(row=row['name'], key=key, value=value), patch.dict(row, {key: value}):
                        with self.assertRaises(ValueError) as stopped:
                            measure.preservation(disk)
                        self.assertNotIn('private', str(stopped.exception))
                for key in ('name', 'disk-seq', 'size', 'ro', 'pttype', 'fstype', 'label', 'mountpoints'):
                    with patch.dict(row), self.assertRaises(ValueError):
                        del row[key]
                        measure.preservation(disk)
            for changes in [dict(serial='KORSI-INSTALL'), dict(children=None),
                            dict(children=[]), dict(children=[None]), dict(children=[part, part])]:
                with patch.dict(keep, changes), self.assertRaises(ValueError):
                    measure.preservation(disk)
            with patch.dict(part, children=[{'type': 'crypt'}]), self.assertRaises(ValueError):
                measure.preservation(disk)
            (disk / 'vdb1/start').write_text('4096\n')
            with self.assertRaisesRegex(ValueError, 'partition'):
                measure.preservation(disk)

    def test_preservation_fails_on_missing_ambiguous_or_replaced_devices(self):
        disk, data = self.preservation_fixture()
        keep = data['blockdevices'][-1]
        with patch.object(measure.sp, 'check_output') as query:
            for rows in (None, {}, [], [None], [{}], [keep, keep], [keep, dict(keep, name='vdc')],
                         [keep, keep['children'][0]]):
                query.return_value = json.dumps({'blockdevices': rows})
                with self.subTest(rows=rows), self.assertRaises(ValueError):
                    measure.preservation(disk)
            for wrong in (b'[]', b'{}', b'{'):
                query.return_value = wrong
                with self.assertRaises(ValueError):
                    measure.preservation(disk)
            for error in (sp.CalledProcessError(1, 'lsblk'), sp.TimeoutExpired('lsblk', 15), FileNotFoundError()):
                query.side_effect = error
                with self.assertRaises(type(error)):
                    measure.preservation(disk)

            def replace(*args, **kwargs):
                (disk / 'diskseq').write_text('3\n')
                return json.dumps(data)

            query.side_effect = replace
            with self.assertRaisesRegex(ValueError, 'changed'):
                measure.preservation(disk)

    def test_preservation_requires_complete_idle_statistics_without_writes_or_discards(self):
        disk, data = self.preservation_fixture()
        path = disk / 'stat'
        original = path.read_bytes()
        with patch.object(measure.sp, 'check_output', return_value=json.dumps(data)):
            for index in (4, 5, 6, 7, 8, 11, 12, 13, 14):
                fields = original.split()
                fields[index] = b'1'
                path.write_bytes(b' '.join(fields) + b'\n')
                with self.subTest(index=index), self.assertRaisesRegex(ValueError, 'busy' if index == 8 else 'writes'):
                    measure.preservation(disk)
            for bad in (b'', original[:-3], original.rstrip() + b' 0\n', original.replace(b'348 ', b'348\n'),
                        original.replace(b'113', b'1_13'), original.replace(b'113', b'-113')):
                path.write_bytes(bad)
                with self.subTest(stats=bad), self.assertRaisesRegex(ValueError, 'statistics'):
                    measure.preservation(disk)
            path.unlink()
            with self.assertRaises(FileNotFoundError):
                measure.preservation(disk)

    def test_first_boot_requires_the_lab_uefi_disks_user_and_loopback_only(self):
        self.lab_sysfs()
        with patch.object(measure.os, 'geteuid', return_value=1000) as user, \
                patch.object(measure.os, 'getgroups', return_value=[10, 1000]) as groups, \
                patch.object(measure.grp, 'getgrnam', return_value=Mock(gr_gid=10)), \
                patch.object(measure.sp, 'check_output', return_value=b'Enforcing\n') as mode, \
                patch.object(measure, 'preservation', return_value={'writes': 0}) as keep, \
                patch.object(measure, 'storage', return_value={'used_bytes': 419}) as storage, \
                patch.object(measure, 'inventory', return_value={'count': 494}) as packages:
            for uid, gids in ((0, [10]), (1000, [1000])):
                user.return_value, groups.return_value = uid, gids
                with self.assertRaisesRegex(ValueError, 'administrator'):
                    measure.first_boot('pin', self.work)
            groups.return_value = [10]
            for path, reason in (('class/net/eth0', 'loopback'), ('block/sr0', 'optical')):
                (self.work / path).mkdir()
                with self.assertRaisesRegex(ValueError, reason):
                    measure.first_boot('pin', self.work)
                (self.work / path).rmdir()
            (self.work / 'firmware/efi').rmdir()
            with self.assertRaisesRegex(ValueError, 'UEFI'):
                measure.first_boot('pin', self.work)
            (self.work / 'firmware/efi').mkdir()
            serial = self.work / 'block/vda/serial'
            serial.write_text('KORSI-KEEP')
            with self.assertRaisesRegex(ValueError, 'vda'):
                measure.first_boot('pin', self.work)
            packages.assert_not_called()
            storage.assert_not_called()
            keep.assert_not_called()
            mode.assert_not_called()
            serial.write_text('KORSI-INSTALL')
            result = measure.first_boot('pin', self.work)
            self.assertEqual(result['selinux'], 'Enforcing')
            mode.assert_called_once_with(['/usr/bin/getenforce'], env={'LC_ALL': 'C'}, timeout=15)
            self.assertEqual(result['inventory']['count'], 494)
            self.assertEqual(result['storage']['used_bytes'], 419)
            self.assertEqual(result['preservation'], {'writes': 0})
            keep.assert_called_once_with(self.work / 'block/vdb')
            storage.assert_called_once_with(check_layout=True)
            packages.assert_called_once_with('pin', kernel=result['kernel'])

    def test_first_boot_requires_a_complete_successful_enforcing_result(self):
        self.lab_sysfs()
        with patch.object(measure.os, 'geteuid', return_value=1000), \
                patch.object(measure.os, 'getgroups', return_value=[10]), \
                patch.object(measure.grp, 'getgrnam', return_value=Mock(gr_gid=10)), \
                patch.object(measure.sp, 'check_output') as mode, \
                patch.object(measure, 'inventory') as packages, patch.object(measure, 'storage') as storage:
            for reply in (b'Permissive\n', b'Disabled\n', b'', b'Enforcing', b'Enforcing\nPermissive\n',
                          b'Enforcing\nEnforcing\n', b'private Enforcing\n'):
                mode.return_value = reply
                with self.subTest(reply=reply), self.assertRaisesRegex(ValueError, '^Expected SELinux enforcing$'):
                    measure.first_boot('pin', self.work)
            for error in (FileNotFoundError(), sp.TimeoutExpired('getenforce', 15),
                          sp.CalledProcessError(2, 'getenforce', output=b'Enforcing\n')):
                mode.side_effect = error
                with self.subTest(error=error), self.assertRaises(type(error)):
                    measure.first_boot('pin', self.work)
            packages.assert_not_called()
            storage.assert_not_called()

    @staticmethod
    def timing_blocks():
        # Active entry times from the fourth guest (the disk nodes, not UUID aliases).
        times = {'systemd-udevd.service': 149907638, 'dev-vda1.device': 174035874,
                 'dev-vda2.device': 175450968, 'dev-vda3.device': 183170856}
        return {name: f'Id={name}\nLoadState=loaded\nActiveState={"active" if name in times else "inactive"}\n'
                      f'InactiveExitTimestampMonotonic=0\nActiveEnterTimestampMonotonic={times.get(name, 0)}'
                for name in measure.BOOT_UNITS}

    def test_boot_timing_reports_only_the_last_transitions_and_preserves_signed_differences(self):
        rows = self.timing_blocks()
        rows['home.mount'] = rows['home.mount'].replace('loaded', 'not-found')
        rows['emergency.target'] = rows['emergency.target'].replace('ActiveEnterTimestampMonotonic=0',
                                                                   'ActiveEnterTimestampMonotonic=165341780')
        udev = 'systemd-udevd.service'
        rows[udev] = rows[udev].replace('Monotonic=0', 'Monotonic=141331437')
        raw = '\n\n'.join(reversed(rows.values())) + '\n'
        with patch.object(measure.sp, 'check_output', return_value=raw) as show, \
                patch.object(measure.time, 'monotonic_ns', return_value=300_000_000_000):
            result = measure.boot_timing()
            self.assertEqual(show.call_args.args[0], ['/usr/bin/systemctl', '--system', '--no-pager', 'show', '--all',
                             '--property=Id,LoadState,ActiveState,InactiveExitTimestampMonotonic,ActiveEnterTimestampMonotonic',
                             *measure.BOOT_UNITS])
            self.assertEqual(show.call_args.kwargs['env'], {'LC_ALL': 'C'})
            self.assertGreater(show.call_args.kwargs['timeout'], 0)
            self.assertEqual(result['clock'], 'CLOCK_MONOTONIC')
            self.assertEqual(tuple(result['units']), measure.BOOT_UNITS)
            self.assertEqual(result['units'][udev]['last_inactive_exit_us'], 141331437)
            self.assertEqual(result['units']['emergency.target']['last_active_enter_us'], 165341780)
            self.assertEqual(result['units']['home.mount']['load'], 'not-found')
            self.assertIsNone(result['units']['home.mount']['last_active_enter_us'])
            self.assertEqual(result['device_minus_udevd_us'], {'dev-vda1.device': 24128236, 'dev-vda2.device': 25543330,
                                                              'dev-vda3.device': 33263218, 'dev-zram0.device': None})
            show.return_value = raw.replace('149907638', '200000000')
            self.assertEqual(measure.boot_timing()['device_minus_udevd_us']['dev-vda1.device'], -25964126)
            for changed in (rows[udev].replace('=active', '=failed'), rows[udev].replace('149907638', '0')):
                show.return_value = raw.replace(rows[udev], changed)
                self.assertEqual(measure.boot_timing()['device_minus_udevd_us'], dict.fromkeys(measure.BOOT_DEVICES))

    def test_boot_timing_rejects_incomplete_or_malformed_systemctl_replies(self):
        rows = self.timing_blocks()
        raw = '\n\n'.join(rows.values()) + '\n'
        device = rows['dev-vda1.device']
        with patch.object(measure.sp, 'check_output') as show, \
                patch.object(measure.time, 'monotonic_ns', return_value=200_000_000_000):
            for altered in ('', device, raw.replace(device + '\n\n', ''), raw + '\n' + device,
                            raw.replace('dev-vda1.device', 'dev-vda2.device'), raw.replace('dev-vda1.device', 'private'),
                            raw.replace('=loaded', '=private'), raw.replace('=active', '=private'),
                            raw.replace('=loaded', '=loaded\nLoadState=loaded'), raw.replace('LoadState=loaded\n', ''),
                            raw.replace('=active', '=active\nDescription=private'),
                            *(raw.replace('174035874', value) for value in ('', '-1', '1s', '1.0', '200000001'))):
                show.return_value = altered
                with self.assertRaises(ValueError) as error:
                    measure.boot_timing()
                self.assertNotIn('private', str(error.exception))
            show.side_effect = sp.CalledProcessError(1, 'systemctl', output=raw)
            with self.assertRaises(sp.CalledProcessError):
                measure.boot_timing()

    def test_boot_timing_is_separate_from_first_boot_storage_and_sampling(self):
        with patch.object(measure, 'boot_timing', return_value={'units': {}}) as timing, \
                patch.object(measure, 'first_boot') as first, patch.object(measure, 'recovery') as recovery, \
                patch('sys.stdout', new=StringIO()) as out, patch('sys.stderr', new=StringIO()):
            cmd = ['measure.py', '--boot-timing']
            for extra in (['--first-boot', 'pin'], ['--check-recovery'], ['--check-services'], ['--storage'],
                          ['--pid', '1'], ['--samples', '2'], ['--interval', '1']):
                with patch('sys.argv', cmd + extra), self.assertRaises(SystemExit):
                    measure.main()
            timing.assert_not_called()
            with patch('sys.argv', cmd):
                measure.main()
            timing.assert_called_once_with()
            self.assertEqual(json.loads(out.getvalue()), {'units': {}})
            first.assert_not_called()
            recovery.assert_not_called()

    def test_new_install_requires_persistent_tty1_firewalld_and_inactive_disabled_timer(self):
        tty = ('Id=getty@tty1.service\nLoadState=loaded\nActiveState=active\n'
               'SubState=running\nUnitFileState=enabled\nMainPID=537')
        timer = 'Id=dnf-makecache.timer\nLoadState=loaded\nActiveState=inactive\nSubState=dead\nUnitFileState=disabled'
        firewall = tty.replace('getty@tty1', 'firewalld').replace('537', '743')
        report = '\n\n'.join((tty, timer, firewall)) + '\n'
        with patch.object(measure.sp, 'check_output', return_value=report) as show, \
                patch.object(measure, 'check_firewall_owner') as owner:
            result = measure.check_services()
            owner.assert_called_once_with('743')
            self.assertEqual(result, {'getty@tty1.service': 'enabled, active, running',
                                      'dnf-makecache.timer': 'disabled, inactive, dead',
                                      'firewalld.service': 'enabled, active, running, owns bus name'})
            command = show.call_args.args[0]
            self.assertEqual(command, ['/usr/bin/systemctl', '--system', '--no-pager', 'show',
                                       '--property=Id,LoadState,ActiveState,SubState,UnitFileState,MainPID',
                                       'getty@tty1.service', 'dnf-makecache.timer', 'firewalld.service'])
            self.assertEqual(show.call_args.kwargs['env']['LC_ALL'], 'C')
            self.assertGreater(show.call_args.kwargs['timeout'], 0)
            show.return_value = firewall + '\n\n' + timer + '\n\n' + '\n'.join(reversed(tty.splitlines())) + '\n'
            self.assertEqual(measure.check_services(), result)
            owner.side_effect = ValueError('unregistered firewalld')
            with self.assertRaisesRegex(ValueError, 'unregistered firewalld'):
                measure.check_services()
            owner.reset_mock()
            for wrong in ('', tty, timer, report + '\n' + tty, report.replace(tty, timer),
                          tty + '\n\n' + timer + '\n', report.replace(firewall, tty),
                          report.replace('\nMainPID=743', ''), report.replace(timer, timer + '\nMainPID=998'),
                          *(report.replace('743', pid) for pid in ('', '0', '1', '0743', '537', '4194304',
                                                                  '۷۴۳', '743\nMainPID=743', '743\nExtra=1')),
                          report.replace(firewall, firewall.replace('running', 'exited')),
                          report.replace(firewall, firewall.replace('enabled', 'enabled-runtime')),
                          report.replace(firewall, firewall.replace('active', 'failed')),
                          report.replace('running', 'exited'), report.replace('tty1', 'tty2'),
                          report.replace('=active', '=inactive'), report.replace('=inactive', '=active'),
                          report.replace('=enabled', '=enabled-runtime'), report.replace('dead', 'waiting'),
                          report.replace('disabled', 'enabled'), report.replace('disabled', 'masked'),
                          report.replace('dnf-', 'dnf5-'), report.replace('=loaded', '=not-found'),
                          report.replace('LoadState=loaded', 'LoadState=loaded\nLoadState=loaded')):
                show.return_value = wrong
                with self.subTest(wrong=wrong), self.assertRaises(ValueError):
                    measure.check_services()
            show.side_effect = sp.CalledProcessError(1, command, output=report)
            with self.assertRaises(sp.CalledProcessError):
                measure.check_services()
            owner.assert_not_called()

    def test_firewall_registration_queries_only_the_bus_without_activation_or_prompts(self):
        with patch.object(measure.sp, 'check_output', return_value=b'u 743\n') as call:
            measure.check_firewall_owner('743')
            call.assert_called_once_with([
                '/usr/bin/busctl', '--system', '--no-pager', '--auto-start=no', '--allow-interactive-authorization=no',
                '--timeout=15s', 'call', 'org.freedesktop.DBus', '/org/freedesktop/DBus', 'org.freedesktop.DBus',
                'GetConnectionUnixProcessID', 's', 'org.fedoraproject.FirewallD1'],
                env={'LC_ALL': 'C'}, stdin=sp.DEVNULL, stderr=sp.PIPE, timeout=20)

    def test_firewall_registration_rejects_different_owners_and_incomplete_or_ambiguous_replies(self):
        with patch.object(measure.sp, 'check_output') as call:
            for reply in (b'', b'u 0\n', b'u 537\n', b'u 7430\n', b's "743"\n', b'u 743', b'u 743\n' * 2,
                          b'u 743\nprivate\n', b'\xff'):
                call.return_value = reply
                with self.subTest(reply=reply):
                    with self.assertRaisesRegex(ValueError, 'firewalld') as error:
                        measure.check_firewall_owner('743')
                    self.assertNotIn('private', str(error.exception))
                    self.assertNotIn('743', str(error.exception))
            for failure in (sp.CalledProcessError(1, ['busctl'], output=b'u 743\n'),
                            sp.TimeoutExpired(['busctl'], 20), FileNotFoundError()):
                call.side_effect = failure
                with self.subTest(failure=failure), self.assertRaisesRegex(ValueError, 'firewalld'):
                    measure.check_firewall_owner('743')

    def test_service_check_is_optional_after_inventory_and_before_recovery(self):
        with patch.object(measure, 'first_boot', return_value={'uefi': True}) as boot, \
                patch.object(measure, 'check_services', return_value={'example': 'verified'}) as services, \
                patch.object(measure, 'recovery', return_value={'design': True}) as recovery, \
                patch('sys.stdout', new=StringIO()) as out, patch('sys.stderr', new=StringIO()):
            for args in ([], ['--storage']):
                with patch('sys.argv', ['measure.py', '--check-services', *args]), self.assertRaises(SystemExit):
                    measure.main()
            cmd = ['measure.py', '--first-boot', 'pin']
            with patch('sys.argv', cmd):
                measure.main()
            self.assertEqual(json.loads(out.getvalue()), {'uefi': True})
            out.seek(0)
            out.truncate()
            with patch('sys.argv', cmd + ['--check-services', '--check-recovery']):
                boot.side_effect = ValueError('unexpected inventory')
                with self.assertRaises(SystemExit):
                    measure.main()
                services.assert_not_called()
                boot.side_effect = None
                services.side_effect = ValueError('unexpected timer')
                with self.assertRaises(SystemExit):
                    measure.main()
                self.assertEqual(out.getvalue(), '')
                recovery.assert_not_called()
                services.side_effect = None
                measure.main()
            result = json.loads(out.getvalue())
            self.assertEqual(result['services'], {'example': 'verified'})
            self.assertEqual(result['recovery'], {'design': True})

    def test_recovery_requires_explicit_request_and_successful_first_boot_checks(self):
        with patch.object(measure, 'first_boot', return_value={'uefi': True}) as first, \
                patch.object(measure, 'recovery', return_value={'design': True}) as recover, \
                patch('sys.stdout', new=StringIO()) as out, patch('sys.stderr', new=StringIO()):
            with patch('sys.argv', ['measure.py', '--check-recovery']), self.assertRaises(SystemExit):
                measure.main()
            first.assert_not_called()
            cmd = ['measure.py', '--first-boot', 'expected']
            with patch('sys.argv', cmd):
                measure.main()
            self.assertEqual(json.loads(out.getvalue()), {'uefi': True})
            out.seek(0)
            out.truncate()
            with patch('sys.argv', cmd + ['--check-recovery']):
                first.side_effect = ValueError('unexpected inventory')
                with self.assertRaises(SystemExit):
                    measure.main()
                self.assertEqual(out.getvalue(), '')
                recover.assert_not_called()
                first.side_effect = None
                measure.main()
            recover.assert_called_once_with()
            self.assertEqual(json.loads(out.getvalue()), {'uefi': True, 'recovery': {'design': True}})

    def test_recovery_uses_a_disposable_home_and_cleans_up_failed_commands(self):
        with patch.object(measure.os, 'geteuid', return_value=0), self.assertRaisesRegex(ValueError, 'sudo'):
            measure.recovery()
        with patch.object(measure.os, 'geteuid', return_value=1000), \
                patch.dict(os.environ, HOME=str(self.work), XDG_CONFIG_HOME=str(self.work),
                           DBUS_SESSION_BUS_ADDRESS='host', WAYLAND_DISPLAY='host'), \
                patch.object(measure.sp, 'check_output', side_effect=sp.TimeoutExpired('profile', 60)) as run:
            with self.assertRaises(sp.TimeoutExpired):
                measure.recovery()
        self.assertEqual(run.call_args.args[0], ['/usr/bin/korsi', 'profile', 'apply', 'canvas'])
        options = run.call_args.kwargs
        env = options['env']
        home = Path(env['HOME'])
        self.assertEqual(home.parent, Path('/tmp'))
        self.assertNotEqual(home, self.work)
        self.assertEqual(Path(env['XDG_CONFIG_HOME']), home / '.config')
        self.assertEqual(Path(options['cwd']), home)
        self.assertEqual(options['stdin'], sp.DEVNULL)
        self.assertNotIn('DBUS_SESSION_BUS_ADDRESS', env)
        self.assertNotIn('WAYLAND_DISPLAY', env)
        self.assertFalse(home.exists())
        self.assertEqual(list(self.work.iterdir()), [])

    def test_recovery_rejects_lost_backups_even_if_the_restore_returned_success(self):
        def command(args, *, env, **kwargs):
            folder = Path(env['XDG_CONFIG_HOME']) / 'korsi/preview'
            if args[1:] == ['profile', 'apply', 'edge']:
                folder.mkdir(parents=True)
                (folder / 'current.json').write_bytes(b'{"layout":"edge"}')
                (folder / 'previous.json').write_bytes(b'{"layout":"canvas"}')
            if args[1:] == ['profile', 'restore']:
                self.assertEqual((folder / 'current.json').read_bytes(), b'{')
                (folder / 'current.json').write_bytes((folder / 'previous.json').read_bytes())
                (folder / 'previous.json').write_bytes(b'{')
            return {'export': b'{"layout":"canvas"}', 'pin': b'["org.korsi.Preview"]',
                    'pins': b'[]'}.get(args[2], b'')

        with patch.object(measure.os, 'geteuid', return_value=1000), patch.object(measure.sp, 'check_output', command):
            with self.assertRaisesRegex(ValueError, 'recover the test preview'):
                measure.recovery()

    def test_idle_sampler_parses_linux_counters(self):
        proc = self.work
        (proc / 'meminfo').write_text('MemTotal: 2176000 kB\nMemFree: 1000 kB\n'
                                    'MemAvailable: 1900000 kB\nSwapTotal: 1000000 kB\nSwapFree: 998000 kB\n')
        (proc / 'stat').write_text('cpu 150 2 17 400 1 0 2 4 120 3\ncpu0 50 0 2 180 1 0 1 2 60 1\n')
        self.assertEqual(measure.memory(proc), {'total_kib': 2176000, 'available_kib': 1900000,
                                                'used_kib': 276000, 'swap_total_kib': 1000000,
                                                'swap_used_kib': 2000})
        self.assertEqual(measure.cpu_work(dict.fromkeys(measure.CPU_FIELDS, 0), measure.cpu(proc)),
                         {'active_percent': 29.69, 'iowait_percent': 0.17, 'steal_percent': 0.69})
        (proc / '24').mkdir()
        stat = proc / '24/stat'
        tail = 'S 0 0 0 0 0 0 0 0 0 0 14 15 0 0 0 0 0 0 228 0 0'
        stat.write_text(f'24 (foo ) bar) {tail}\n')
        rollup = proc / '24/smaps_rollup'
        rollup.write_text('Rss: 2000 kB\nPss: 123 kB\nPss_Anon: 81 kB\nSwap: 88 kB\nSwapPss: 61 kB\n')
        self.assertEqual(measure.identity(stat), (228, 29))
        self.assertEqual(measure.task(proc, 24, 228), {'pss_kib': 123, 'swap_pss_kib': 61, 'ticks': 29})
        self.assertIsNone(measure.task(proc, 24, 227))
        rollup.write_text('Pss: 123 kB\nSwap: 99 kB\n')
        self.assertEqual(measure.task(proc, 24, 228), {'pss_kib': 123, 'swap_pss_kib': None, 'ticks': 29})
        rollup.unlink()
        self.assertEqual(measure.task(proc, 24, 228), {'pss_kib': None, 'swap_pss_kib': None, 'ticks': 29})
        stat.unlink()
        self.assertIsNone(measure.task(proc, 24, 228))

    def test_missing_measurements_do_not_count_as_zero(self):
        self.assertEqual(measure.summarize([None, None]), {'samples': 0})
        self.assertEqual(measure.summarize([None, 0, 42, None]),
                         {'samples': 2, 'min': 0, 'median': 21, 'max': 42})
        ticks = dict.fromkeys(measure.CPU_FIELDS, 0)
        self.assertIsNone(measure.cpu_work(ticks, ticks))
        self.assertIsNone(measure.cpu_work(dict(ticks, iowait=8), dict(ticks, user=20)))
        with patch.object(measure, 'identity', return_value=(1, 10)), \
                patch.object(measure, 'task', side_effect=[{'ticks': 10, 'pss_kib': 30, 'swap_pss_kib': 0},
                                                           None]):
            result = measure.measure(Path('/proc'), [24], 2, 0.01)['summary']['processes'][24]
        self.assertEqual(result['pss_kib']['samples'], 1)
        self.assertEqual(result['swap_pss_kib']['median'], 0)
        self.assertIsNone(result['one_cpu_percent'])

    def test_process_group_sums_concurrent_readings_and_skips_partial_totals(self):
        def reading(pss, swap, ticks):
            return {'pss_kib': pss, 'swap_pss_kib': swap, 'ticks': ticks}

        rows = [{'seconds': 0, 'processes': {1: reading(100, 0, 1), 2: reading(70, 2, 4)}},
                {'seconds': 1, 'processes': {1: reading(20, 1, 3), 2: reading(90, None, 6)}},
                {'seconds': 2, 'processes': {1: reading(45, 2, 5), 2: reading(120, 4, 7)}}]
        report = measure.process_summary(rows, [1, 2], 100)
        # The individual medians sum to 135 KiB; the median of the totals is 165.
        self.assertEqual(report['pss_kib'], {'samples': 3, 'median': 165, 'min': 110, 'max': 170})
        self.assertEqual(report['swap_pss_kib'], {'samples': 2, 'median': 4, 'min': 2, 'max': 6})
        self.assertEqual(report['one_cpu_percent'], 3.5)
        rows[2]['processes'][1] = None
        report = measure.process_summary(rows, [1, 2], 100)
        self.assertEqual(report['pss_kib']['median'], 140)
        self.assertEqual(report['swap_pss_kib']['samples'], 1)
        self.assertIsNone(report['one_cpu_percent'])
        self.assertIsNone(measure.process_summary(rows, [], 100))

    def test_idle_sampler_accepts_a_live_process(self):
        pid = os.getpid()
        report = measure.measure(Path('/proc'), [pid], 2, 0.02)
        summary = report['summary']
        self.assertEqual(len(report['samples']), 2)
        self.assertEqual(report['interval_seconds'], 0.02)
        self.assertGreater(report['online_cpus'], 0)
        self.assertEqual(summary['selected_processes'], summary['processes'][pid])
        self.assertGreater(summary['seconds'], 0)
        self.assertEqual(summary['used_kib']['samples'], 2)
        self.assertGreaterEqual(summary['processes'][pid]['one_cpu_percent'], 0)


if __name__ == '__main__':
    unittest.main()
