"""Offline installer reviews. Use private data directories and stub all launches."""
import hashlib
import io
import json
import os
from pathlib import Path
import sys
import tarfile
import tempfile
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'essentials'))
import bridge
import packages
import software as sw


def image():
    data = bytearray(224)
    data[:11] = b'\x7fELF\x02\x01\x01\x00AI\x02'
    data[16:20] = b'\x03\0>\0'
    data[40] = 64
    data[58:62] = b'@\0\x01\0'
    data[128:132] = b'hsqs'
    return data


def exe(x86=False):
    data = bytearray(512)
    data[:2] = b'MZ'
    data[60] = 128
    data[128:132] = b'PE\0\0'
    data[132:134] = b'L\x01' if x86 else b'd\x86'
    data[150] = 2
    data[152:154] = b'\x0b\x01' if x86 else b'\x0b\x02'
    return data


def msi():
    data = bytearray(1024)
    data[:8] = bytes.fromhex('d0cf11e0a1b11ae1')
    data[28:32] = b'\xfe\xff\t\0'
    data[512 + 66] = 5
    data[592:608] = bytes.fromhex('84100c0000000000c000000000000046')
    return data


def deb(arch='amd64', compression='gz'):
    control = f'Package: korsi-example\nVersion: 2:1.0-1\nArchitecture: {arch}\n'.encode()
    tar = io.BytesIO()
    with tarfile.open(mode='w:' + compression, fileobj=tar) as archive:
        info = tarfile.TarInfo('./control')
        info.size = len(control)
        archive.addfile(info, io.BytesIO(control))
    def ar(name, payload):
        return (f'{name:<16}{0:<12}{0:<6}{0:<6}{100644:<8}{len(payload):<10}`\n'.encode()
                + payload + b'\n' * (len(payload) % 2))
    return (b'!<arch>\n' + ar('debian-binary', b'2.0\n') + ar('control.tar.' + compression, tar.getvalue())
            + ar('data.tar', bytes(1024)))


REF = b'[Flatpak Ref]\nName=org.example.App\nUrl=https://example.org/repo/\nRuntimeRepo=https://example.org/runtime.flatpakrepo\n'


class Software(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve()
        self.enterContext(patch.dict(os.environ, HOME=str(self.home), XDG_DATA_HOME=str(self.home / 'data'),
                                      XDG_CONFIG_HOME=str(self.home / 'config'), KORSI_SAFE='0', KORSI_SESSION_DIR='',
                                      KORSI_DEVICES='0', WAYLAND_DISPLAY='unused', WINEARCH='win32',
                                      CONTAINER_HOST='', CONTAINER_CONNECTION='', DBX_CONTAINER_CUSTOM_HOME='',
                                      DBX_CONTAINER_HOME_PREFIX=''))
        self.enterContext(patch('os.geteuid', return_value=1000))
        self.enterContext(patch.object(sw, 'DPKG', '/missing-dpkg-deb'))
        self.runtime = self.enterContext(patch.object(sw, 'capabilities', return_value={
            'appimage': True, 'wine': True, 'deb': True, 'flatpakref': True}))
        self.launch = self.enterContext(patch('subprocess.Popen', side_effect=AssertionError('unexpected launch')))
        self.cmd = self.enterContext(patch('subprocess.run', side_effect=AssertionError('unexpected command')))
        self.prefs = bridge.defaults()

    def review(self, suffix, data):
        path = self.home / ('بسته‌های کرسی #1 %f.' + suffix)
        path.write_bytes(data)
        row = bridge.execute('inspect', {'path': str(path)})['file']
        self.assertEqual(row['sha256'], hashlib.sha256(data).hexdigest())
        return {'path': str(path), 'file': row, 'prefs': self.prefs, 'approved': True}

    def test_review_formats_without_running_code(self):
        for ext, data in [('AppImage', image()), ('EXE', exe()), ('msi', msi()), ('DEB', deb()), ('flatpakref', REF)]:
            row = self.review(ext, data)['file']
            self.assertEqual(row['kind'], ext.lower())
        self.assertEqual(self.review('exe', exe(True))['file']['arch'], 'x86')
        self.assertFalse(sw.folder().exists())
        self.assertEqual(bridge.execute('library', {}), {'items': [], 'skipped': 0})
        self.launch.assert_not_called(); self.cmd.assert_not_called()

    def test_invalid_and_unsupported_files(self):
        for ext in ('AppImage', 'exe', 'msi', 'deb', 'flatpakref', 'sh'):
            with self.assertRaisesRegex(ValueError, 'format'):
                self.review(ext, b'plain text')
        dll = exe(); dll[151] = 0x20
        document = msi(); document[592] = 0
        for ext, data in [('exe', dll), ('msi', document), ('AppImage', image()[:128]), ('deb', deb()[:-1])]:
            with self.assertRaisesRegex(ValueError, 'format'):
                self.review(ext, data)
        arm = image(); arm[18] = 183
        for ext, data in [('deb', deb('arm64')), ('AppImage', arm)]:
            with self.assertRaisesRegex(ValueError, 'architecture'):
                self.review(ext, data)

    def test_links_controls_limits_and_changed_copy(self):
        request = self.review('AppImage', image()); src = Path(request['path'])
        link = self.home / 'link.AppImage'; link.symlink_to(src)
        with self.assertRaisesRegex(ValueError, 'path'):
            sw.inspect(str(link))
        with self.assertRaisesRegex(ValueError, 'path'):
            sw.inspect(str(self.home / 'a\u202e.AppImage'))
        with patch.object(sw, 'LIMIT', 128), self.assertRaisesRegex(ValueError, 'path'):
            sw.inspect(str(src))
        src.write_bytes(image() + b'changed')
        with self.assertRaisesRegex(ValueError, 'changed'):
            bridge.execute('install', request)
        self.assertEqual(list(sw.folder().iterdir()), [])

    def test_explicit_approval_and_restricted_sessions(self):
        req = self.review('appimage', image())
        with self.assertRaisesRegex(ValueError, 'restricted'):
            bridge.execute('install', dict(req, approved=1))
        with self.assertRaisesRegex(ValueError, 'conflict'):
            bridge.execute('install', dict(req, prefs=dict(self.prefs, offline=True)))
        for env in ({'KORSI_SESSION_DIR': '/private'}, {'KORSI_SAFE': '1'}):
            with patch.dict(os.environ, env):
                req['prefs'] = bridge.execute('state', {})['prefs']
                with self.assertRaisesRegex(ValueError, 'restricted'):
                    bridge.execute('install', req)
                with self.assertRaisesRegex(ValueError, 'restricted'):
                    sw.manage(req['file']['sha256'], 'open')
        self.assertFalse(sw.folder().exists())

    def test_offline_and_missing_tools(self):
        for ext, data in [('exe', exe()), ('msi', msi()), ('deb', deb()), ('flatpakref', REF)]:
            req = self.review(ext, data)
            with self.assertRaisesRegex(ValueError, 'offline'):
                sw.request('install', req, dict(self.prefs, offline=True))
            with patch.object(sw, 'capabilities', return_value=dict.fromkeys(self.runtime.return_value, False)):
                with self.assertRaisesRegex(ValueError, 'runtimeMissing'):
                    bridge.execute('install', req)
        self.assertFalse(sw.folder().exists())

    def test_menu_launch_and_separate_removal(self):
        req = self.review('AppImage', image()); key = req['file']['sha256']
        row, = sw.request('install', req, dict(self.prefs, offline=True))['items']
        self.assertEqual(row['sha256'], key)
        shortcut = sw.menu(key); copy = sw.item_path(key) / 'app.AppImage'
        self.assertEqual(copy.stat().st_mode & 0o777, 0o700)
        self.assertNotIn('%f', next(l for l in shortcut.read_text().splitlines() if l.startswith('Exec=')))
        self.launch.assert_not_called()
        with self.assertRaisesRegex(ValueError, 'duplicate'):
            bridge.execute('install', req)
        self.launch.side_effect = None
        body = dict(req, file=row, operation='open')
        self.assertTrue(bridge.execute('manage', body)['started'])
        self.assertEqual(self.launch.call_args.args[0], [str(copy)])
        with self.assertRaisesRegex(ValueError, 'changed'):
            sw.manage(key, 'remove', dict(row, bytes=1))
        self.assertEqual(bridge.execute('manage', dict(body, operation='remove'))['items'], [])
        self.assertFalse(shortcut.exists() or copy.exists())
        self.assertEqual(Path(req['path']).read_bytes(), image())

    def test_preserve_existing_shortcut_and_unrelated_files(self):
        req = self.review('appimage', image()); key = req['file']['sha256']
        shortcut = sw.menu(key); shortcut.parent.mkdir(parents=True); shortcut.write_text('mine')
        with self.assertRaisesRegex(ValueError, 'library'):
            bridge.execute('install', req)
        self.assertEqual(shortcut.read_text(), 'mine'); self.assertFalse(sw.item_path(key).exists())
        shortcut.unlink(); bridge.execute('install', req)
        extra = sw.item_path(key) / 'data'; extra.write_text('mine')
        with self.assertRaisesRegex(ValueError, 'library'):
            sw.manage(key, 'remove')
        self.assertTrue(shortcut.exists()); self.assertEqual(extra.read_text(), 'mine')
        extra.unlink(); shortcut.write_text('edited')
        with self.assertRaisesRegex(ValueError, 'library'):
            sw.manage(key, 'remove')
        self.assertEqual(shortcut.read_text(), 'edited')

    def test_reject_changed_copy_and_malformed_records(self):
        req = self.review('appimage', image()); key = req['file']['sha256']
        bridge.execute('install', req)
        root = sw.item_path(key); (root / 'app.AppImage').write_bytes(image() + b'altered')
        for action in ('open', 'remove'):
            with self.assertRaisesRegex(ValueError, 'changed'):
                sw.manage(key, action)
        (root / 'item.json').write_text('[]')
        self.assertEqual(sw.library(), {'items': [], 'skipped': 1})
        with self.assertRaisesRegex(ValueError, 'library'):
            sw.manage('../outside', 'open')
        with sw.locked(), self.assertRaisesRegex(ValueError, 'softwareBusy'):
            sw.manage(key, 'remove')

    def test_wine_prefixes_msi_and_error(self):
        seen = []
        def wine(cmd, **kwargs):
            prefix = Path(kwargs['env']['WINEPREFIX']); seen.append(prefix)
            self.assertTrue(prefix.is_dir()); self.assertNotIn('WINEARCH', kwargs['env'])
            self.assertEqual(cmd[0], sw.WINE)
            target = Path(kwargs['cwd']) / cmd[-1]
            self.assertEqual(target.read_bytes(), exe() if len(cmd) == 2 else msi())
            if len(cmd) > 2:
                self.assertEqual(cmd[1:], ['msiexec', '/i', 'reviewed.msi'])
            return Mock(returncode=0)
        self.cmd.side_effect = wine
        req = self.review('exe', exe())
        for request in (req, req, self.review('msi', msi())):
            self.assertEqual(bridge.execute('install', request), {'finished': True})
        self.assertEqual(seen[0], seen[1]); self.assertNotEqual(seen[1], seen[2])
        self.assertFalse(Path(self.cmd.call_args.kwargs['cwd']).exists())
        self.launch.side_effect = None
        sw.manage(req['file']['sha256'], 'uninstaller')
        self.assertEqual(self.launch.call_args.args[0], [sw.WINE, 'uninstaller'])
        self.assertEqual(self.launch.call_args.kwargs['env']['WINEPREFIX'], str(seen[0]))
        self.cmd.side_effect = [Mock(returncode=1)]
        with self.assertRaisesRegex(ValueError, 'wine'):
            bridge.execute('install', req)
        self.assertEqual(len(sw.library()['items']), 2)

    def test_flatpak_sources_and_user_scope(self):
        for bad in (REF.replace(b'https:', b'http:'), REF.replace(b'https://', b'https://user@'),
                    REF.replace(b'RuntimeRepo=https:', b'RuntimeRepo=file:'), REF + b'IsRuntime=true\n',
                    REF.replace(b'org.example.App', b'../file'), REF + b'Url=https://other.invalid/\n'):
            with self.assertRaisesRegex(ValueError, 'format'):
                self.review('flatpakref', bad)
        req = self.review('flatpakref', REF)
        self.assertEqual(req['file']['app'], 'org.example.App')
        self.assertEqual(req['file']['runtimeRepo'], 'https://example.org/runtime.flatpakrepo')
        def run(cmd, **_):
            self.assertEqual(cmd[0], packages.FOOT)
            self.assertEqual(cmd[-5:-1], [sw.FLATPAK, 'install', '--user', '--from'])
            self.assertEqual(Path(cmd[-1]).read_bytes(), REF)
            return Mock(returncode=0)
        self.cmd.side_effect = run
        bridge.execute('install', req)
        self.assertFalse(Path(self.cmd.call_args.args[0][-1]).exists())

    def test_ubuntu_handoff_and_no_host_apt(self):
        req = self.review('deb', deb('all', 'xz'))
        self.assertEqual(req['file']['arch'], 'all'); self.assertEqual(req['file']['app'], 'korsi-example')
        self.cmd.assert_not_called()
        info = Mock(returncode=0, stdout='true false\n')
        box = Mock(returncode=0, stdout=f'{sw.UBUNTU}\ndistrobox\nHOME={self.home}\n')
        self.cmd.side_effect = [info, Mock(returncode=1), Mock(returncode=0), box, Mock(returncode=0)]
        with patch.dict(os.environ, DBX_NON_INTERACTIVE='1'):
            bridge.execute('install', req)
        mode, exists, create, check, enter = [c.args[0] for c in self.cmd.call_args_list]
        self.assertEqual(mode[:3], [sw.PODMAN, 'info', '--format'])
        self.assertEqual(exists[:3], [sw.PODMAN, 'container', 'exists'])
        self.assertEqual(create[-6:], [sw.BOX, 'create', '--name', sw.CONTAINER, '--image', sw.UBUNTU])
        self.assertEqual(self.cmd.call_args_list[2].kwargs['env']['DBX_NON_INTERACTIVE'], '0')
        self.assertEqual(check[:3], [sw.PODMAN, 'container', 'inspect'])
        self.assertEqual(enter[-10:-1], [sw.BOX, 'enter', '--name', sw.CONTAINER, '--no-workdir', '--', 'sudo', 'apt', 'install'])
        self.assertRegex(enter[-1], r'^\./\.korsi-install-[a-z0-9_]+/reviewed\.deb$')
        self.assertFalse((self.home / enter[-1]).exists()); self.assertNotIn('-y', enter)
        self.cmd.reset_mock()
        self.cmd.side_effect = [info, Mock(returncode=0), box, Mock(returncode=0)]
        bridge.execute('install', req)
        self.assertEqual(self.cmd.call_count, 4)
        self.assertEqual(self.cmd.call_args.args[0][:-1], enter[:-1])

    def test_ubuntu_requires_local_rootless_engine_and_shared_home(self):
        req = self.review('deb', deb())
        for name in ('CONTAINER_HOST', 'CONTAINER_CONNECTION', 'DBX_CONTAINER_CUSTOM_HOME', 'DBX_CONTAINER_HOME_PREFIX'):
            with patch.dict(os.environ, {name: 'custom'}), self.assertRaisesRegex(ValueError, 'ubuntu'):
                bridge.execute('install', req)
        self.cmd.assert_not_called()
        for mode in ('false false', 'true true', 'false true', 'unknown'):
            self.cmd.side_effect = [Mock(returncode=0, stdout=mode)]
            with self.assertRaisesRegex(ValueError, 'ubuntu'):
                bridge.execute('install', req)
        self.assertFalse(list(self.home.glob('.korsi-install-*')))

    def test_reject_wrong_box_and_cancelled_terminal(self):
        req = self.review('deb', deb())
        info = Mock(returncode=0, stdout='true false\n')
        for details in (f'other\ndistrobox\nHOME={self.home}', f'{sw.UBUNTU}\nother\nHOME={self.home}',
                        f'{sw.UBUNTU}\ndistrobox\nHOME=/elsewhere', sw.UBUNTU):
            self.cmd.side_effect = [info, Mock(returncode=0), Mock(returncode=0, stdout=details)]
            with self.assertRaisesRegex(ValueError, 'ubuntu'):
                bridge.execute('install', req)
        self.cmd.side_effect = [info, Mock(returncode=1), Mock(returncode=1)]
        with self.assertRaisesRegex(ValueError, 'cancelled'):
            bridge.execute('install', req)
        self.assertFalse(list(self.home.glob('.korsi-install-*')))


if __name__ == '__main__':
    unittest.main()
