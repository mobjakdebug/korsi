"""Offline tests for the bundled names, per-user index and runtime transactions."""
import gzip
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess as sp
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'essentials'))
import bridge
import catalog
import mirrors
import packages


DATA = (b'libtest\tnoarch\t1.0-1\tfedora\t10\tExample library\n'
        b'test\tx86_64\t1:2.0-3\tupdates\t300\tTest client\n'
        b'tester\tx86_64\t1.0-2\tfedora\t20\tCommand line\n'
        b'client\tnoarch\t4-2\tfedora\t50\tSimple test suite\n')


def search(query='', offset=0, omit=()):
    return catalog.search(dict(query=query, offset=offset, omit=list(omit)))


class Catalog(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name).resolve()
        self.enterContext(patch.dict(os.environ, HOME=str(self.home), XDG_CACHE_HOME=str(self.home / 'cache'),
                                     XDG_RUNTIME_DIR=str(self.home), XDG_CONFIG_HOME=str(self.home / 'config'), KORSI_SAFE='0'))
        self.net = self.enterContext(patch('mirrors.fetch', side_effect=AssertionError('network')))
        self.run = self.enterContext(patch('subprocess.run', side_effect=AssertionError('subprocess')))
        self.enterContext(patch('bridge.fedora', return_value=True))
        self.prefs = bridge.defaults()
        self.routes = dict.fromkeys(mirrors.PATHS, 'auto')

    def refresh(self):
        self.run.side_effect = [sp.CompletedProcess([], 0, DATA)]
        return bridge.execute('refresh', {'prefs': self.prefs})['index']

    def test_complete_release_names_and_artwork(self):
        data = gzip.decompress(catalog.SEED.read_bytes())
        self.assertEqual(hashlib.sha256(data).hexdigest(), '1e1555bf482465c79e784a492dc035afa9c6378c3c410f914b6df6c372dda920')
        names = data.decode('ascii').splitlines()
        self.assertEqual(len(set(names)), catalog.RELEASE['total'])
        self.assertEqual(names, sorted(names, key=lambda n: (n.lower(), n)))
        source = (ROOT / 'essentials/Apps.js').read_text().split('const apps = ')[1].split('].map')[0]
        curated = json.loads(source + ']')
        ids = [row[1] for row in curated]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertTrue({'python3', 'rust', 'golang', 'gcc-c++', 'nodejs', 'cargo'} <= set(ids) <= set(names))
        for row in curated:
            self.assertTrue(row[3] and re.search('[\u0600-\u06ff]', row[4]))
            icon = row[5] if len(row) > 5 else row[1]
            if icon.startswith('@'):
                continue
            file = 'apps/rust-logo-white-outline' if icon == 'rust' else (
                'lucide/' + icon[1:] if icon.startswith('#') else 'papirus/' + icon)
            self.assertTrue((ROOT / 'assets/icons' / (file + '.svg')).is_file(), file)
        self.assertEqual(bridge.execute('state', {})['index'], catalog.RELEASE)
        self.assertFalse(list(self.home.iterdir()))

    def test_browse_search_and_paging_never_run_dnf(self):
        first, second = search(), search(offset=24)
        self.assertEqual(first['count'], 67222)
        self.assertEqual(first['rows'][0], {'id': '0ad'})
        self.assertEqual(len(first['rows']), 24)
        self.assertEqual(len({r['id'] for r in first['rows'] + second['rows']}), 48)
        self.assertEqual(len(search(offset=67200)['rows']), 22)
        self.assertEqual(search('gCc-c++')['rows'][0]['id'], 'gcc-c++')
        self.assertEqual(search('foot', omit=['foot'])['count'], 21)
        self.assertEqual(search('ThUnAr')['rows'][0]['id'], 'Thunar')
        self.assertGreater(search('rust devel')['count'], 1000)
        self.assertFalse(search('https://example.org/tmp.rpm')['rows'])
        for query, offset in [(1, 0), ('x' * 129, 0), ('', -1), ('', 12.5), ('', True), ('', 300000)]:
            with self.assertRaises(ValueError):
                search(query, offset)
        self.run.assert_not_called()
        self.net.assert_not_called()

    def test_refresh_and_rank_summaries_without_duplicate_apps(self):
        meta = self.refresh()
        self.assertEqual(meta['total'], 4)
        self.assertEqual(meta['routes'], self.routes)
        cmd = self.run.call_args.args[0]
        self.assertTrue({'--repo=fedora', '--repo=updates', '--no-plugins', '--refresh', '--available',
                         '--setopt=*.countme=False', '--arch=x86_64,noarch', '--latest-limit=1', 'repoquery'} <= set(cmd))
        self.assertNotIn('--cacheonly', cmd)
        self.assertEqual(catalog.location().stat().st_mode & 0o777, 0o600)
        hits = search('TEST')
        self.assertEqual([r['id'] for r in hits['rows']], ['test', 'tester', 'libtest', 'client'])
        self.assertEqual(hits['rows'][0], dict(id='test', repo='updates', summary='Test client', arch='x86_64',
                                               bytes=300, version='1:2.0-3'))
        self.assertEqual(search('suite client')['rows'][0]['id'], 'client')
        self.assertEqual(search('fedora')['count'], 0)
        self.assertEqual(search('test', 1, ['test'])['rows'], hits['rows'][2:])
        self.assertEqual(bridge.execute('state', {})['index'], meta)
        self.run.assert_called_once()

    def test_refresh_compares_versions_across_architectures_before_publishing(self):
        data = (b'python3-wcwidth\tnoarch\t0.7.0-6.fc45\tfedora\t162712\tOld\n'
                b'python3-wcwidth\tx86_64\t0.9.2-1.fc45\tupdates\t531918\tNew\n'
                b'tool\tnoarch\t1:2-1\tupdates\t300\tPortable\n'
                b'tool\tx86_64\t9-1\tfedora\t440\tNative\n')
        self.run.side_effect = [sp.CompletedProcess([], 0, data), sp.CompletedProcess([], 0, '1 -1')]
        self.assertEqual(bridge.execute('refresh', {'prefs': self.prefs})['index']['total'], 2)
        rpm = self.run.call_args.args[0]
        self.assertEqual(rpm[:2], [packages.RPM, '--eval'])
        self.assertIn('v"0.9.2-1.fc45" > v"0.7.0-6.fc45"', rpm[2])
        self.assertIn('v"9-1" > v"1:2-1"', rpm[2])
        self.assertEqual(search()['rows'], [
            dict(id='python3-wcwidth', arch='x86_64', version='0.9.2-1.fc45', repo='updates', bytes=531918, summary='New'),
            dict(id='tool', arch='noarch', version='1:2-1', repo='updates', bytes=300, summary='Portable')])
        self.assertEqual(self.run.call_count, 2)

    def test_failed_version_comparison_preserves_the_last_index(self):
        self.refresh()
        original = catalog.location().read_bytes()
        data = DATA + b'test\tnoarch\t1.8-1\tfedora\t60\tPrevious\n'
        for answer in ['', '0 1', 'invalid']:
            self.run.side_effect = [sp.CompletedProcess([], 0, data), sp.CompletedProcess([], 0, answer)]
            with self.assertRaisesRegex(ValueError, 'metadata'):
                bridge.execute('refresh', {'prefs': self.prefs})
            self.assertEqual(catalog.location().read_bytes(), original)

    def test_reused_reader_notices_replacement_and_deletion(self):
        raw = b'{"query":"test","offset":0,"omit":[]}'
        self.refresh()
        with patch('catalog.snapshot', wraps=catalog.snapshot) as read:
            self.assertEqual(json.loads(catalog.reply(raw))['count'], 4)
            self.assertEqual(json.loads(catalog.reply(b'broken')), {'error': 'catalog'})
            self.assertEqual(json.loads(catalog.reply(raw))['rows'][0]['id'], 'test')
            read.assert_called_once()
            catalog.publish(catalog.parse(DATA.splitlines(keepends=True)[0]), self.routes, lambda: None)
            self.assertEqual(json.loads(catalog.reply(raw))['count'], 1)
            self.assertEqual(read.call_count, 2)
            catalog.location().unlink()
            self.assertEqual(json.loads(catalog.reply(raw))['index'], catalog.RELEASE)
            self.assertEqual(catalog.index.cache_info().currsize, 1)
        self.assertEqual(self.run.call_count, 1)

    def test_search_pipe_recovers_after_a_bad_request_and_exits_on_close(self):
        self.refresh()
        with sp.Popen([sys.executable, '-ISB', catalog.__file__, '--stream'],
                      stdin=sp.PIPE, stdout=sp.PIPE, text=True) as reader:
            def ask(line):
                reader.stdin.write(line + '\n')
                reader.stdin.flush()
                return json.loads(reader.stdout.readline())

            request = json.dumps(dict(query='test', offset=0, omit=['tester']))
            self.assertEqual(ask(request)['count'], 3)
            for invalid in ('{', 'null', '{}', '[]', '{"query":true,"offset":0,"omit":[]}'):
                self.assertEqual(ask(invalid), {'error': 'catalog'})
            self.assertEqual(ask(request)['rows'][0]['id'], 'test')
            catalog.location().unlink()
            self.assertEqual(ask(request)['index'], catalog.RELEASE)
            reader.stdin.close()
            self.assertEqual(reader.wait(timeout=5), 0)

    def test_cache_only_refresh_uses_fallback_and_keeps_last_good_copy(self):
        self.refresh()
        offline = dict(self.prefs, mirror='iut', offline=True)
        bridge.save(self.prefs, offline)
        self.run.reset_mock()
        self.run.side_effect = [sp.CompletedProcess([], 1), sp.CompletedProcess([], 0, DATA)]
        result = bridge.execute('refresh', {'prefs': offline})
        self.assertEqual(result['index']['routes'], dict.fromkeys(mirrors.PATHS, 'cache'))
        self.assertEqual(self.run.call_count, 2)
        for call in self.run.call_args_list:
            self.assertIn('--cacheonly', call.args[0])
            self.assertNotIn('--refresh', call.args[0])
        original = catalog.location().read_bytes()
        for error in (OSError('full'), KeyboardInterrupt(), ValueError('conflict')):
            with patch.object(Path, 'replace', side_effect=error), self.assertRaises(type(error)):
                catalog.publish(catalog.parse(DATA), self.routes, lambda: None)
            self.assertEqual(catalog.location().read_bytes(), original)
            self.assertEqual(list(catalog.location().parent.iterdir()), [catalog.location()])
        self.run.side_effect = [sp.CompletedProcess([], 1)] * 4
        with self.assertRaisesRegex(ValueError, 'cache'):
            bridge.execute('refresh', {'prefs': offline})
        self.assertEqual(catalog.location().read_bytes(), original)
        self.net.assert_not_called()

    def test_reject_changed_settings_and_invalid_result(self):
        self.refresh()
        original = catalog.location().read_bytes()
        self.run.side_effect = [sp.CompletedProcess([], 0, DATA)]
        with patch('bridge.load', side_effect=[self.prefs, dict(self.prefs, offline=True)]), self.assertRaisesRegex(ValueError, 'conflict'):
            bridge.execute('refresh', {'prefs': self.prefs})
        for bad in [b'', b'broken\n', DATA[:-1], DATA.replace(b'noarch', b'i686'), DATA.replace(b'updates', b'other'),
                    DATA.replace(b'libtest', b'--option'), DATA.replace(b'Example', b'\x1b'), DATA.replace(b'300', b'-1')]:
            self.run.side_effect = [sp.CompletedProcess([], 0, bad)]
            with self.assertRaises(ValueError):
                bridge.execute('refresh', {'prefs': self.prefs})
        self.assertEqual(catalog.location().read_bytes(), original)

    def test_safe_mode_and_damaged_cache_use_release_index(self):
        self.refresh()
        with patch.dict(os.environ, KORSI_SAFE='1'):
            self.assertEqual(catalog.info(), catalog.RELEASE)
            self.assertEqual(search('rust')['rows'][0], {'id': 'rust'})
            with self.assertRaisesRegex(ValueError, 'restricted'):
                bridge.execute('refresh', {'prefs': dict(self.prefs, offline=True)})
        path = catalog.location()
        path.write_bytes(path.read_bytes()[:-7])
        self.assertEqual(search()['index'], catalog.RELEASE)
        path.unlink()
        path.symlink_to(catalog.SEED)
        self.assertEqual(catalog.info(), catalog.RELEASE)
        self.assertEqual(search('git')['rows'][0], {'id': 'git'})
        self.run.assert_called_once()

    def test_two_tool_install_requires_matching_candidates_and_inventory(self):
        rows = [dict(name=name, arch=arch, version='1.2-3', repo='fedora', download=20, size=60)
                for name, arch in [('distrobox', 'noarch'), ('podman', 'x86_64')]]
        available = self.enterContext(patch('packages.query', return_value=rows))
        current = self.enterContext(patch('packages.installed', return_value=[]))
        confirm = self.enterContext(patch('packages.confirm'))
        result = packages.request('details', dict(name='distrobox', ubuntu=True), self.prefs)
        self.assertEqual(available.call_args.args[1], packages.UBUNTU_TOOLS)
        self.assertEqual(result['companion'], rows[1])
        body = dict(result, approved=True, kind='install')
        with self.assertRaisesRegex(ValueError, 'approval'):
            packages.request('apply', dict(body, approved=False), self.prefs)
        for other in [dict(rows[1], name='wine'), dict(rows[1], version='1.2-2')]:
            with self.assertRaises(ValueError):
                packages.request('apply', dict(body, companion=other), self.prefs)
        current.side_effect = [[], ['1.2-2']]
        with self.assertRaisesRegex(ValueError, 'changed'):
            packages.request('apply', body, self.prefs)
        confirm.assert_not_called()
        current.side_effect = [[], [], ['1.2-3'], []]
        self.assertFalse(packages.request('apply', body, self.prefs)['present'])
        cmd = packages.transaction_command(*confirm.call_args.args)
        self.assertEqual(cmd[-5:], ['install', '--no-allow-downgrade', '--', 'distrobox-1.2-3.noarch', 'podman-1.2-3.x86_64'])
        self.run.assert_not_called()


if __name__ == '__main__':
    unittest.main()
