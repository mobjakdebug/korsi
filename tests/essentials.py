"""Offline Essentials regression tests. Never invoke the system package manager."""
from datetime import date
import json
import os
from pathlib import Path
import subprocess as sp
import sys
import tempfile
import time
import unittest
from unittest.mock import Mock, patch
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'essentials'))
import bridge
import mirrors
import packages


class Essentials(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.home = Path(work.name).resolve()
        self.enterContext(patch.dict(os.environ, HOME=str(self.home), XDG_CONFIG_HOME=str(self.home / 'config'),
                                     XDG_RUNTIME_DIR=str(self.home), LANG='en_US.UTF-8', LC_ALL='', LC_MESSAGES='',
                                     KORSI_SESSION_DIR='', KORSI_SAFE='0', KORSI_DEVICES='0'))
        self.run_cmd = self.enterContext(patch('subprocess.run', side_effect=AssertionError('unexpected command')))
        self.net = self.enterContext(patch('mirrors.fetch', side_effect=AssertionError('unexpected network access')))
        self.prefs = bridge.defaults()
        self.package = {'name': 'foot', 'arch': 'x86_64', 'version': '1.28.0-1.fc45', 'repo': 'fedora',
                        'download': 420237, 'size': 907934}
        self.routes = {'fedora': 'auto', 'updates': 'auto'}

    def test_open_offline_and_persist_only_settings(self):
        os.environ['LC_MESSAGES'] = 'fa_IR.UTF-8'
        initial = bridge.execute('state', {})
        self.assertEqual(initial['prefs'], dict(self.prefs, language='fa'))
        self.assertFalse(bridge.directory().exists())
        updated = dict(initial['prefs'], mirror='iut', finished=True, offline=True)
        bridge.execute('save', {'expected': initial['prefs'], 'prefs': updated})
        self.assertEqual(bridge.load(), updated)
        self.assertEqual((bridge.directory() / 'settings.json').stat().st_mode & 0o777, 0o600)
        with self.assertRaisesRegex(ValueError, 'conflict'):
            bridge.save(initial['prefs'], self.prefs)
        with self.assertRaisesRegex(ValueError, 'offline'):
            bridge.execute('test', {})
        self.assertEqual(bridge.save(updated, self.prefs)['prefs'], self.prefs)
        self.assertEqual([f.name for f in self.home.rglob('*') if f.is_file()], ['settings.json'])
        self.net.assert_not_called()
        self.run_cmd.assert_not_called()

    def test_bad_preferences_preserved(self):
        for values in [{'mirror': 'other'}, {'mirror': []}, {'language': 'de'}, {'offline': 1}, {'unknown': True}]:
            with self.assertRaisesRegex(ValueError, 'preferences'):
                bridge.save(self.prefs, dict(self.prefs, **values))
        folder = bridge.directory()
        folder.mkdir(parents=True)
        path = folder / 'settings.json'
        for data in [b'not-json', b'{}', b' ' * 2049]:
            path.write_bytes(data)
            with self.assertRaisesRegex(ValueError, 'preferences'):
                bridge.save(self.prefs, self.prefs)
            self.assertEqual(path.read_bytes(), data)
        path.unlink()
        other = self.home / 'manual'
        other.write_text(json.dumps(self.prefs))
        path.symlink_to(other)
        with self.assertRaisesRegex(ValueError, 'preferences'):
            bridge.load()
        self.assertTrue(path.is_symlink())
        path.unlink()
        folder.rmdir()
        folder.symlink_to(self.home)
        with self.assertRaisesRegex(ValueError, 'preferences'):
            bridge.save(self.prefs, self.prefs)
        self.assertFalse((self.home / 'settings.json').exists())

    def test_language_date_and_leap_year(self):
        cases = [('2024-03-20', [1403, 1, 1]), ('2025-03-20', [1403, 12, 30]),
                 ('2025-03-21', [1404, 1, 1]), ('2026-09-23', [1405, 7, 1]),
                 ('2026-12-28', [1405, 10, 7]), ('2000-03-20', [1379, 1, 1]), ('2057-01-01', None)]
        for value, expected in cases:
            self.assertEqual(bridge.jalali(date.fromisoformat(value)), expected)

    def test_networkmanager_status_only(self):
        for general in ['connected:portal:enabled:enabled', 'connected\nportal\nenabled\nenabled']:
            self.run_cmd.side_effect = [Mock(stdout=general), Mock(stdout='no\nyes (guessed)')]
            info = bridge.connection()
            self.assertTrue(info['enabled'] and info['wifi'] and info['metered'] and info['connected'])
            self.assertEqual(info['connectivity'], 'portal')
        for call in self.run_cmd.call_args_list:
            self.assertNotIn('check', call.args[0])
            self.assertIn(call.args[0][-1], ('status', 'show'))
        self.run_cmd.side_effect = OSError()
        self.assertEqual(bridge.connection(), {'known': False})

    def test_safe_mode_nested_session_and_platform(self):
        os.environ['KORSI_SAFE'] = '1'
        self.assertFalse(packages.can_apply())
        with patch('bridge.load', side_effect=AssertionError('safe mode read preferences')):
            state = bridge.execute('state', {})
            self.assertTrue(state['prefs']['offline'] and state['restricted'])
            with self.assertRaisesRegex(ValueError, 'offline'):
                bridge.execute('test', {})
        with self.assertRaisesRegex(ValueError, 'restricted'):
            bridge.execute('save', {'expected': self.prefs, 'prefs': self.prefs})
        os.environ.update(KORSI_SAFE='0', KORSI_SESSION_DIR='/nested')
        self.assertTrue(packages.restricted())
        with patch('bridge.fedora', return_value=True), self.assertRaisesRegex(ValueError, 'restricted'):
            bridge.execute('apply', {'prefs': self.prefs, 'approved': True})
        os.environ['KORSI_DEVICES'] = '1'
        self.assertFalse(packages.restricted())
        with patch('bridge.fedora', return_value=False), self.assertRaisesRegex(ValueError, 'fedora'):
            bridge.execute('details', {'prefs': self.prefs, 'name': 'foot'})
        with patch('bridge.fedora', return_value=True), self.assertRaisesRegex(ValueError, 'conflict'):
            bridge.execute('apply', {'prefs': dict(self.prefs, mirror='kernel')})
        with patch('os.geteuid', return_value=0):
            self.assertEqual(bridge.main(['state']), {'error': 'root'})

    def test_release_matches_installer_and_updates_ignore_old_alternates(self):
        pin = json.loads((ROOT / 'packaging/fedora/inputs.json').read_text())
        self.assertEqual(mirrors.RELEASE_HASH, pin['repo']['sha256'])
        content = b'<metalink><files><file name="repomd.xml">%s</file></files></metalink>'
        digest = b'<verification><hash type="sha256">' + b'1' * 64 + b'</hash></verification>'
        old = b'<alternates>' + digest.replace(b'1', b'2') + b'</alternates>'
        self.net.side_effect = [content % (digest + old), content % old, b'<html/>', b'<!DOCTYPE x>' + content % digest, OSError()]
        self.assertEqual(mirrors.updates_hash(), '1' * 64)
        for _ in range(4):
            self.assertIsNone(mirrors.updates_hash())

    def test_bounded_https_no_redirects_or_oversize(self):
        self.assertIsNone(mirrors.NoRedirect().redirect_request(None))
        with patch('mirrors.build_opener') as builder:
            response = builder.return_value.open.return_value.__enter__.return_value
            response.status = 200
            response.read.return_value = b'1234'
            # Call the original function without allowing the test to reach a network.
            with self.assertRaisesRegex(ValueError, 'response'):
                FETCH(mirrors.UPDATES, 3)
            response.read.assert_called_once_with(4)
        self.assertTrue(all(url.startswith('https://') for _, url in mirrors.SOURCES.values()))
        self.run_cmd.side_effect = sp.TimeoutExpired('probe', 18)
        with mirrors.routing('iut', False) as result:
            self.assertEqual(result, ([], self.routes))
        self.assertEqual(self.run_cmd.call_args.kwargs['timeout'], 18)

    def test_ranking_partial_matches_unknown_and_unreachable(self):
        def probe(key, repo):
            if key == 'princeton':
                return None, None
            if repo == 'fedora':
                return mirrors.RELEASE_HASH, 34
            return ('old', 1) if key == 'iut' else ('new', 40 if key == '23m' else 90)
        with patch('mirrors.probe', side_effect=probe), patch('mirrors.updates_hash', return_value='new'):
            rows, _ = mirrors.compare(mirrors.SOURCES)
        self.assertEqual([r['id'] for r in rows], ['23m', 'kernel', 'iut', 'princeton'])
        self.assertEqual((rows[2]['updates'], rows[2]['ms']), ('mismatch', 34))
        self.assertEqual(rows[-1]['fedora'], 'offline')
        with patch('mirrors.probe', side_effect=probe), patch('mirrors.updates_hash', return_value=None):
            rows, _ = mirrors.compare(['iut'])
        self.assertEqual(rows[0]['updates'], 'unknown')

    def test_route_one_repo_fallback_then_reset(self):
        record = ([{'fedora': 'current', 'updates': 'mismatch'}], {'fedora': mirrors.RELEASE_HASH})
        with patch('mirrors.bounded', return_value=record) as checks:
            with mirrors.routing('iut', False) as (options, routes):
                self.assertEqual(routes, dict(self.routes, fedora='iut'))
                self.assertFalse(any('updates' in o for o in options))
                link = self.home / 'korsi-mirrors/fedora.xml'
                self.assertIn('--setopt=fedora.metalink=' + link.as_uri(), options)
                xml = ET.parse(link)
                self.assertEqual(xml.findtext('.//{*}hash'), mirrors.RELEASE_HASH)
                urls = xml.findall('.//{*}url')
                self.assertIn('repo.iut.ac.ir/', urls[0].text)
                self.assertGreater(len(urls), 1)
                self.assertTrue(all(node.text.startswith('https://') for node in urls))
                with self.assertRaisesRegex(ValueError, 'busy'), mirrors.routing('iut', False):
                    pass
                self.assertTrue(link.is_file())
            self.assertFalse(link.exists())
            checks.reset_mock()
            for choice, offline in [('auto', False), ('iut', True)]:
                with mirrors.routing(choice, offline) as (options, routes):
                    self.assertFalse(options)
                    self.assertEqual(routes['updates'], 'cache' if offline else 'auto')
            checks.assert_not_called()

    def test_low_data_can_reopen_mixed_mirror_cache_without_probes_or_writes(self):
        prefs = dict(self.prefs, mirror='iut', offline=True)
        with patch('packages.read', side_effect=[ValueError('cache'),
                   'foot\tx86_64\t1.28.0-1.fc45\tfedora\t420237\t907934\n']) as read:
            self.assertEqual(packages.catalog(prefs, [], 'foot'), [self.package])
            self.assertEqual(read.call_count, 2)
            for call in read.call_args_list:
                command = call.args[0]
                self.assertIn('--cacheonly', command)
                self.assertNotIn('--refresh', command)
                self.assertIn('--setopt=fedora.metalink=' + (self.home / 'korsi-mirrors/fedora.xml').as_uri(), command)
            self.assertFalse(any(arg.startswith('--setopt=updates.') for arg in command))
        self.assertFalse((self.home / 'korsi-mirrors').exists())
        with patch('packages.read', side_effect=ValueError('cache')) as read, self.assertRaisesRegex(ValueError, 'cache'):
            packages.catalog(prefs, [], None)
        self.assertEqual(read.call_count, 4)

    def test_query_preserves_trust_and_reports_sizes(self):
        options = packages.options([], True)
        self.assertIn('--cacheonly', options)
        self.assertIn('--setopt=*.pkg_gpgcheck=True', options)
        self.assertIn('--setopt=*.sslverify=True', options)
        self.assertIn('--setopt=*.countme=False', options)
        self.assertFalse(any(v in options for v in ('-y', '--assumeyes', '--nogpgcheck')))
        with patch('packages.read', return_value='foot\tx86_64\t1.28.0-1.fc45\tfedora\t420237\t907934\n') as read:
            self.assertEqual(packages.query(options, 'foot', offline=True), [self.package])
            self.assertEqual(read.call_args.args[0][-2:], ['--', 'foot'])
            packages.query(options, refresh=True, offline=True)
            self.assertIn('--upgrades', read.call_args.args[0])
            self.assertNotIn('--refresh', read.call_args.args[0])
            read.return_value = 'foot\tx86_64\t1\tthird\t1\t1\n'
            with self.assertRaisesRegex(ValueError, 'metadata'):
                packages.query(options)
            read.return_value = 'invalid header\n'
            with self.assertRaisesRegex(ValueError, 'metadata'):
                packages.query(options)
            read.return_value = ''
            with self.assertRaisesRegex(ValueError, 'missing'):
                packages.query(options, 'unused')

    def test_unapproved_malformed_and_stale_requests(self):
        body = {'kind': 'install', 'package': self.package, 'routes': self.routes}
        with self.assertRaisesRegex(ValueError, 'approval'):
            packages.request('apply', body, self.prefs)
        body['approved'] = True
        with self.assertRaisesRegex(ValueError, 'offline'):
            packages.request('apply', body, dict(self.prefs, offline=True))
        with patch('packages.query', return_value=[dict(self.package, version='new')]):
            with self.assertRaisesRegex(ValueError, 'changed'):
                packages.request('apply', body, self.prefs)
        with self.assertRaisesRegex(ValueError, 'changed'):
            packages.request('apply', dict(body, routes={'fedora': 'iut'}), self.prefs)
        for bad in ['-y', '*.rpm', 'f*', '', 'all upgrades', '@group', '/tmp/a', 'foo.rpm', 'a;ok', 'x\n', None]:
            with self.assertRaisesRegex(ValueError, 'name'):
                packages.checked_name(bad)

    def test_selected_update_and_final_terminal_prompt(self):
        body = {'kind': 'upgrade', 'approved': True, 'package': self.package, 'routes': self.routes,
                'installed': ['1.27.0-1.fc45']}
        self.run_cmd.side_effect = [Mock(returncode=0), Mock(returncode=0)]
        with patch('packages.query', return_value=[self.package, dict(self.package, name='other')]), \
                patch('packages.read', return_value='1\n'), \
                patch('packages.can_apply', return_value=True), patch('packages.installed', return_value=body['installed']) as installed:
            self.assertFalse(packages.request('apply', body, self.prefs)['present'])
            argv = self.run_cmd.call_args.args[0]
            self.assertEqual(argv[0], packages.FOOT)
            self.assertIn(packages.SUDO, argv)
            self.assertIn('--setopt=assumeyes=False', argv)
            self.assertIn('--setopt=defaultyes=False', argv)
            self.assertEqual(argv[-3:], ['upgrade', '--', 'foot-1.28.0-1.fc45.x86_64'])
            self.assertNotIn('other', argv)
            self.assertNotIn('input', self.run_cmd.call_args.kwargs)
            installed.return_value = [self.package['version']]
            with self.assertRaisesRegex(ValueError, 'changed'):
                packages.request('apply', body, self.prefs)
            with self.assertRaisesRegex(ValueError, 'changed'):
                packages.request('apply', dict(body, kind='install'), self.prefs)
            self.run_cmd.assert_called_once()
            installed.side_effect = [[], [self.package['version']]]
            self.assertTrue(packages.request('apply', dict(body, kind='install', installed=[]), self.prefs)['present'])
            self.assertIn('--no-allow-downgrade', self.run_cmd.call_args.args[0])

    def test_rpm_ordering_is_bounded_and_unexpected_results_stop_review(self):
        version = '1:1.28.0~rc^1-1.fc45'
        current = ['1.2-1', '1:1.30-1']
        with patch('packages.read') as read:
            self.assertEqual(packages.change(version, []), 'install')
            self.assertEqual(packages.change(version, [version]), 'installed')
            for invalid in ['1 0', 'a"b', 'a\\b', '%{name}', '1\n', '1' * 257, None]:
                with self.assertRaisesRegex(ValueError, 'metadata'):
                    packages.change(invalid, current)
                with self.assertRaisesRegex(ValueError, 'metadata'):
                    packages.change(version, [invalid])
            with self.assertRaisesRegex(ValueError, 'metadata'):
                packages.change(version, ['1.27'] * 65)
            read.assert_not_called()
            for value in ['1', '1 0 1', '1 invalid', '']:
                read.return_value = value
                with self.assertRaisesRegex(ValueError, 'metadata'):
                    packages.change(version, current)
            for result, operation in [('1 -1', 'older'), ('1 0', 'installed'), ('1 1', 'upgrade')]:
                read.return_value = result
                self.assertEqual(packages.change(version, current), operation)
                command = read.call_args.args[0]
                self.assertEqual(command[:2], [packages.RPM, '--eval'])
                self.assertIn(f'v"{version}" > v"{current[1]}"', command[2])

    def test_update_ordering_in_bounded_batches_with_multiple_installed_versions(self):
        versions = [('2', ['1'])] * 63 + [('2', ['1', '3']), ('2', []), ('2', ['2']), ('2', ['02'])]
        with patch('packages.read', side_effect=['1 ' * 64, '-1 0']) as read:
            self.assertEqual(packages.version_changes(versions),
                             ['upgrade'] * 63 + ['older', 'install', 'installed', 'installed'])
            self.assertEqual([c.args[0][2].count('%[') for c in read.call_args_list], [64, 2])
        with patch('packages.read', return_value='-1') as read, self.assertRaisesRegex(ValueError, 'metadata'):
            packages.version_changes(versions)
        read.assert_called_once()

    def test_newer_installed_version_blocks_catalog_and_selected_update_handoff(self):
        current = ['1.30.0-1.fc45']
        with patch('packages.catalog', return_value=[self.package]), patch('packages.query', return_value=[self.package]), \
                patch('packages.installed', return_value=current), patch('packages.read', return_value='-1'), \
                patch('packages.confirm') as confirm:
            review = packages.request('details', {'name': 'foot'}, self.prefs)
            self.assertEqual(review['change'], 'older')
            for kind in ('install', 'upgrade'):
                body = dict(review, kind=kind, change='upgrade', approved=True)
                with self.assertRaisesRegex(ValueError, 'downgrade'):
                    packages.request('apply', body, self.prefs)
                with self.assertRaisesRegex(ValueError, 'changed'):
                    packages.request('apply', dict(body, installed=[]), self.prefs)
            confirm.assert_not_called()

    def test_architecture_transition_checked_at_review_and_exact_result_required(self):
        db = 'foot.noarch\t2.0-1.fc45\nfoot.i686\t3.0-1.fc45\n'
        with patch('packages.read', return_value=db), patch('packages.catalog', return_value=[self.package]):
            self.assertEqual(packages.installed(self.package), ['2.0-1.fc45'])
            self.assertEqual(packages.installed(self.package, exact=True), [])
        with patch('packages.read', side_effect=[db, '-1']), patch('packages.catalog', return_value=[self.package]):
            result = packages.request('updates', {}, self.prefs)
            self.assertEqual(result['installed'], {'foot.x86_64': ['2.0-1.fc45']})
            self.assertEqual(result['changes'], ['older'])
        with patch('packages.read', side_effect=['', 'foot.noarch\t1.28.0-1.fc45\n']), patch('packages.confirm'):
            self.assertFalse(packages.transaction([], 'install', 'foot', self.package, [])['present'])

    def test_current_versions_for_supported_architectures_only(self):
        db = 'foot.x86_64\t1.2-2.fc45\nfoot.x86_64\t1.2-1.fc45\nfoot.i686\t1.1-1.fc45\nother.noarch\t1\n'
        with patch('packages.catalog', return_value=[self.package]), patch('packages.read', side_effect=[db, '1 1', db]) as read:
            response = packages.request('updates', {}, self.prefs)
            self.assertEqual(response['installed'], {'foot.x86_64': ['1.2-1.fc45', '1.2-2.fc45']})
            self.assertEqual(response['changes'], ['upgrade'])
            self.assertEqual(packages.installed_updates([]), {})
            self.assertEqual(read.call_count, 2)
            self.assertEqual(read.call_args_list[0].args[0][-2:], ['--', 'foot'])
            self.assertEqual(read.call_args.args[0][1], '--eval')
            other = dict(self.package, name='other', arch='noarch')
            self.assertEqual(packages.installed_updates([self.package, other])['other.noarch'], ['1'])
            self.assertNotIn('--', read.call_args.args[0])
            self.assertEqual(read.call_count, 3)

    def test_database_errors_block_review_and_failed_recheck_is_unconfirmed(self):
        with patch('packages.read') as read, patch('packages.confirm') as confirm:
            read.return_value = ''
            self.assertEqual(packages.installed(self.package), [])
            with self.assertRaisesRegex(ValueError, 'changed'):
                packages.transaction([], 'upgrade', 'foot', self.package, [])
            for result in ['foot.x86_64\tbad version', 'broken']:
                read.return_value = result
                with self.assertRaisesRegex(ValueError, 'metadata'):
                    packages.installed(self.package)
            read.side_effect = [ValueError('metadata'), '', sp.TimeoutExpired('rpm', 30)]
            with self.assertRaisesRegex(ValueError, 'metadata'):
                packages.transaction([], 'install', 'foot', self.package, [])
            confirm.assert_not_called()
            self.assertFalse(packages.transaction([], 'install', 'foot', self.package, [])['present'])
            confirm.assert_called_once()

    def test_signed_local_review_rechecks_bytes_and_disables_repos(self):
        path = self.home / 'بسته‌های کرسی.rpm'
        path.write_bytes(b'fixture')
        link = self.home / 'link.rpm'
        link.symlink_to(path)
        for bad in ['a.rpm', str(link), str(path) + '.zip', str(self.home / 'missing.rpm'),
                    '/' + str(path), str(self.home / 'hidden\u202e.rpm')]:
            with self.assertRaisesRegex(ValueError, 'path'):
                packages.local_file(bad)
        def fake(command, error, timeout):
            if command[0] == packages.KEYS:
                self.assertIn('_pkgverify_level all', command)
                return 'signature OK'
            return 'foot\tx86_64\t1.28.0-1.fc45\t907934\t(none)'
        with patch('packages.read', side_effect=fake), patch('packages.installed', return_value=[]):
            selected = packages.inspect_rpm(str(path))
            data = dict(approved=True, kind='local', package=selected, path=str(path), installed=[])
            def check(options, command, dest):
                self.assertIn('--disable-repo=*', options)
                self.assertIn('--setopt=localpkg_gpgcheck=True', options)
                self.assertNotEqual(dest, str(path))
                self.assertEqual(command, 'install')
                self.assertEqual(Path(dest).read_bytes(), path.read_bytes())
            with patch('packages.confirm', side_effect=check) as confirm:
                packages.request('apply', data, dict(self.prefs, offline=True))
                self.assertFalse(Path(confirm.call_args.args[2]).exists())
                with self.assertRaisesRegex(ValueError, 'changed'):
                    packages.request('apply', dict(data, installed=['older']), self.prefs)
                path.write_bytes(b'changed')
                with self.assertRaisesRegex(ValueError, 'changed'):
                    packages.request('apply', data, self.prefs)
                confirm.assert_called_once()

    def test_interrupted_copy_does_not_reach_dnf(self):
        path = self.home / 'old.rpm'
        path.write_bytes(b'one chunk')
        destination = Mock()
        destination.write.side_effect = lambda _: path.unlink()
        with self.assertRaisesRegex(ValueError, 'changed'):
            packages.local_file(str(path), destination)
        self.run_cmd.assert_not_called()


class Cancellation(unittest.TestCase):
    @unittest.skipUnless(os.geteuid(), 'The Essentials bridge requires a regular user')
    def test_stopping_a_read_reaps_the_child_and_removes_metalinks(self):
        # Run the real bridge with only the network and the query replaced.
        # Signal this disposable helper after its child has actually started.
        fixture = '''
import os, sys
sys.path.insert(0, os.getcwd())
import bridge, mirrors, packages
mirrors.bounded = lambda ids: ([{'fedora': 'current', 'updates': 'unknown'}], {'fedora': mirrors.RELEASE_HASH})
def stalled(action, body):
    with mirrors.routing('iut', False):
        reader = "import os,time,pathlib; (pathlib.Path.home()/'reader').write_text(str(os.getpid())); time.sleep(10)"
        packages.read([sys.executable, '-IB', '-c', reader], 'repository', 12)
bridge.execute = stalled
bridge.main(['updates'])
'''
        with tempfile.TemporaryDirectory() as work:
            home = Path(work).resolve()
            pid = home / 'reader'
            xml = home / 'korsi-mirrors/fedora.xml'
            env = dict(os.environ, HOME=str(home), XDG_RUNTIME_DIR=str(home))
            with sp.Popen([sys.executable, '-IB', '-c', fixture], cwd=ROOT / 'essentials', env=env) as worker:
                try:
                    until = time.monotonic() + 5
                    while worker.poll() is None and time.monotonic() < until:
                        if pid.exists() and pid.stat().st_size:
                            break
                        time.sleep(0.02)
                    self.assertTrue(xml.is_file())
                    child = Path('/proc') / str(int(pid.read_text()))
                    self.assertTrue(child.exists())
                finally:
                    worker.terminate()
                    worker.wait(timeout=5)
                self.assertEqual(worker.returncode, 0)
                self.assertFalse(child.exists())
                self.assertFalse(xml.exists())


FETCH = mirrors.fetch

if __name__ == '__main__':
    unittest.main()
