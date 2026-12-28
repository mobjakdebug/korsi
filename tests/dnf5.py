"""Inside the disconnected Fedora namespace created by packaging/fedora/transactions.py."""
import hashlib
import json
import os
from pathlib import Path
import subprocess as sp
import sys
from unittest.mock import patch


LAB = Path('/run/lab')
TARGET = Path('/mnt')
if (__file__ != '/run/check.py' or not __debug__ or os.uname().nodename != 'korsi-dnf-test'
        or not (LAB / 'fixtures.repo').is_file() or not os.statvfs('/').f_flag & os.ST_RDONLY
        or Path.home() != Path('/tmp/home') or os.environ.get('XDG_RUNTIME_DIR') != '/tmp/home'):
    sys.exit('Run packaging/fedora/transactions.py as an unprivileged user.')

sys.path.insert(0, '/run/essentials')
import mirrors
import packages
import software

OPTIONS = ['--releasever=45', '--setopt=reposdir=/run/lab']
PREFS = {'mirror': 'auto', 'offline': False}
HOME = TARGET / 'home/fedora'
DEFAULTS = ('image/png', 'application/x-rpm', 'application/vnd.debian.binary-package',
            'application/vnd.microsoft.portable-executable', 'application/vnd.flatpak.ref')


def query():
    assert os.geteuid() == 1000

    def foot(overrides=(), offline=False):
        args = packages.options(overrides, offline)
        args[1:1] = OPTIONS
        return packages.query(args, 'foot', offline=offline)[0]

    digest = hashlib.sha256((LAB / 'fedora/repodata/repomd.xml').read_bytes()).hexdigest()
    result = ([{'fedora': 'current', 'updates': 'mismatch'}], {'fedora': digest})
    metalink = mirrors.metalink
    # Point the Metalink at a file repository just for this disconnected run.
    with patch.object(mirrors, 'SOURCES', {'fixture': ('TEST', 'file:///run/lab/fedora')}), \
            patch.object(mirrors, 'PATHS', {'fedora': '', 'updates': ''}), \
            patch.object(mirrors, 'bounded', return_value=result), \
            patch.object(mirrors, 'metalink', lambda *a: metalink(*a).replace(b'"https"', b'"file"')):
        with mirrors.routing('fixture', False) as (overrides, routes):
            assert routes == {'fedora': 'fixture', 'updates': 'auto'}
            item = foot(overrides)
            assert item['name'] == 'foot' and item['size'] == 907934 and item['download'] == 420237
            link = Path.home() / 'korsi-mirrors/fedora.xml'
            link.write_bytes(link.read_bytes().replace(digest.encode(), b'0' * 64))
            try:
                foot(overrides)
            except ValueError as exc:
                assert str(exc) == 'repository'
            else:
                raise AssertionError('DNF accepted an incorrect repository digest')
            link.write_bytes(link.read_bytes().replace(b'0' * 64, digest.encode()))
            assert foot(overrides) == item
        assert not link.exists()
        read = packages.read
        with patch.object(packages, 'read', lambda cmd, err: read([cmd[0], *OPTIONS, *cmd[1:]], err)):
            assert packages.catalog({'mirror': 'fixture', 'offline': True}, [], 'foot') == [item]
        assert not link.exists() and item == foot() == foot(offline=True)
    print('Ordinary user: preferred, mixed cache-only and stock queries agree:', item)
    print('Mixed routing, digest rejection, temporary override cleanup and reset passed.')


def estimate():
    assert os.geteuid() == 1000 and not (TARGET / 'usr').exists()
    desktop = '--desktop' in sys.argv
    before = sp.check_output(['rpm', '-qa'])
    options = packages.options
    offline = dict(PREFS, offline=True)
    with patch.object(packages, 'options', lambda *args: [*options(*args), *OPTIONS]):
        action = 'updates' if desktop else 'details'
        try:
            packages.request(action, {'name': 'korsi'}, offline)
        except ValueError as exc:
            assert str(exc) == 'cache', exc
        else:
            raise AssertionError('Unexpected data in a fresh cache')
        result = packages.request(action, {'name': 'korsi'}, PREFS)
        expected = (LAB / 'updates/app2.rpm').stat().st_size
        if desktop:
            package, = result['updates']
            assert result['changes'] == ['upgrade']
            body = dict(kind='upgrade', package=package, installed=result['installed']['korsi.x86_64'])
        else:
            assert result['change'] == 'install' and result['installed'] == []
            body = dict(kind='install', package=result['package'], installed=[])
            expected += (LAB / 'fedora/runtime.rpm').stat().st_size
        assert body['package']['name'] == 'korsi' and body['package']['version'].endswith('-2.fc45')
        proposal = packages.request('estimate', dict(body, routes=result['routes']), PREFS)
        assert proposal['count'] == (1 if desktop else 2), proposal
        assert abs(proposal['bytes'] - expected) <= 512 * 1024, proposal
        cached = packages.request(action, {'name': 'korsi'}, offline)
        assert cached == dict(result, routes=dict.fromkeys(mirrors.PATHS, 'cache'))
        assert packages.request('estimate', dict(body, routes=cached['routes']), offline) == proposal
        try:
            packages.request('estimate', dict(body, routes=cached['routes'], installed=['stale']), offline)
        except ValueError as exc:
            assert str(exc) == 'changed', exc
        else:
            raise AssertionError('Estimated against a stale review')
    assert sp.check_output(['rpm', '-qa']) == before and not list(Path.home().rglob('*.rpm'))
    print('KORSI_ESTIMATE_PASS', body['kind'], proposal, 'cold cache refused, inventory unchanged')


def managed_copy():
    # Use an inert Type 2 header fixture. The recovery test must never launch
    # a program, including while 0.4 has no Software entry point.
    data = bytearray(224)
    data[:11] = b'\x7fELF\x02\x01\x01\x00AI\x02'
    data[16:20] = b'\x03\0>\0'
    data[40] = 64
    data[58:62] = b'@\0\x01\0'
    data[128:132] = b'hsqs'
    original = HOME / 'Downloads/برنامهٔ محلی.AppImage'
    original.parent.mkdir()
    original.write_bytes(data)
    with patch.dict(os.environ, HOME=str(HOME)), patch.object(software, 'ROOT', Path('/usr/libexec/korsi')):
        copy = original.with_suffix('.copy')
        with copy.open('xb') as dest:
            row = software.inspect(str(original), dest)
        software.add_entry(row, copy)
        key = row['sha256']
        assert software.inspect(str(software.item_path(key) / 'app.AppImage'))['sha256'] == key
        assert software.menu(key).read_bytes() == software.desktop(row)
        return key


def existing_desktop():
    for name, data in {
        '.config/niri/config.kdl': '// Maintained by the user.\n',
        '.config/sway/config': 'input type:keyboard xkb_layout us\n',
        '.config/quickshell/shell.qml': ('import QtQuick\nimport Quickshell\nShellRoot {\n'
                                         '    FloatingWindow { title: "Existing Quickshell fixture"; '
                                         'implicitWidth: 360; implicitHeight: 240 }\n}\n'),
        '.config/korsi/dock/current.json': '["example","org.korsi.Preview"]\n',
        '.config/korsi/profiles/local.txt': 'My own notes about my desktop.\n',
        '.config/korsi/essentials/settings.json': '{"language":"fa","finished":true,"mirror":"iut","offline":true}',
        '.config/mimeapps.list': '[Default Applications]\n' + ''.join(f'{mime}=example.desktop;\n' for mime in DEFAULTS),
        '.local/share/applications/example.desktop': ('[Desktop Entry]\nType=Application\nName=My viewer\n'
                                                       'Exec=/usr/bin/true %f\nMimeType=' + ';'.join(DEFAULTS) + ';\n'),
        'Documents/محلی.txt': 'کرسی',
    }.items():
        path = HOME / name
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open('x') as file:
            file.write(data)
    manual = TARGET / 'etc/yum.repos.d/manual.repo'
    manual.parent.mkdir(exist_ok=True)
    with manual.open('x') as file:
        file.write('[manual]\nname=My local archive\nenabled=0\nbaseurl=file:///opt/archive\n')

    def snapshot():
        # A preserved mimeapps.list alone does not show that GIO can still
        # resolve the user's chosen handler after the desktop cache changes.
        for mime in DEFAULTS:
            result = sp.check_output(['gio', 'mime', mime], env=dict(os.environ, HOME=str(HOME)),
                                     text=True, timeout=10)
            assert result.splitlines()[0].endswith(': example.desktop'), result
        entries = {}
        for name in ('home', 'etc/yum.repos.d', 'usr/share/dnf5/repos.d',
                     'usr/share/wayland-sessions', 'usr/share/xsessions', 'etc/systemd/system'):
            for path in (TARGET / name).rglob('*'):
                if path.is_symlink():
                    entries[path] = path.readlink()
                elif path.is_file():
                    info = path.stat()
                    entries[path] = (info.st_uid, info.st_gid, info.st_mode, info.st_mtime_ns, path.read_bytes())
        return entries

    assert manual in snapshot()
    return snapshot


def transactions():
    mounts = {line.split()[4] for line in Path('/proc/self/mountinfo').read_text().splitlines()}
    assert os.geteuid() == 0 and str(TARGET) in mounts and TARGET.samefile('/')
    assert not (TARGET / 'usr/bin/foot').exists() and not (TARGET / 'usr/bin/korsi').exists()
    db = '/tmp/keys'
    Path(db).mkdir()
    sp.run(['rpmkeys', '--dbpath', db, '--import', LAB / 'fedora45.asc'], check=True)
    sp.run(['rpmkeys', '--root', TARGET, '--import', LAB / 'fedora45.asc'], check=True)
    seed = [LAB / 'fedora' / name for name in (LAB / 'seed').read_text().splitlines()]
    sp.run(['rpm', '--root', TARGET, '--define', '_pkgverify_level all', '-i', '--justdb', '--noscripts',
            '--notriggers', '--nosysusers', '--nodeps', '--ignoresize', *seed], check=True)
    sp.run(['rpmkeys', '--root', TARGET, '--import', LAB / 'local-test.asc'], check=True)
    previous = LAB / 'previous.rpm'
    first_rpm = LAB / 'fedora/app1.rpm'
    signed = [LAB / 'fedora/runtime.rpm', first_rpm, LAB / 'updates/app2.rpm']
    if previous.is_file():
        signed.append(previous)
    sp.run(['rpmkeys', '--root', TARGET, '--define', '_pkgverify_level all', '-K', *signed], check=True)
    dnf = ['--installroot=/mnt', *OPTIONS]
    read = packages.read
    desktop = existing_desktop()
    preserved = desktop()

    def core(*args):
        return sp.check_output([TARGET / 'usr/libexec/korsi/korsi-core', *args], timeout=10,
                               env=dict(os.environ, HOME=str(HOME)))

    def check_profile():
        assert json.loads(core('profile', 'export'))['layout'] == 'edge'
        assert json.loads(core('profile', 'export', 'کرسی۱'))['layout'] == 'canvas'
        assert json.loads(core('apps', 'pins')) == ['example', 'org.korsi.Preview']

    def check_release(version, *, legacy=False):
        assert (TARGET / 'usr/libexec/korsi/package-release').read_text().strip() == version
        sp.run(['rpm', '--root', TARGET, '-V', 'korsi', 'korsi-quickshell'], check=True, timeout=30)
        apps = {'Preview'} if legacy else {'Preview', 'Essentials', 'Software'}
        path = TARGET / 'usr/share/applications'
        entries = {entry.name for entry in path.glob('org.korsi.*.desktop')}
        assert entries == {f'org.korsi.{name}.desktop' for name in apps}, entries
        assert (TARGET / 'usr/libexec/korsi/software.qml').is_file() == (not legacy)
        ids = {app['id'] for app in json.loads(core('apps', 'list'))}
        assert {'example', *(f'org.korsi.{name}' for name in apps)} <= ids, ids
        if copy_key:
            assert f'org.korsi.AppImage.{copy_key}' in ids
            if not legacy:
                with patch.dict(os.environ, HOME=str(HOME)):
                    item, = software.library()['items']
                    assert item['sha256'] == copy_key
        if previous.is_file():
            check_profile()

    def inventory():
        return sorted(read([packages.RPM, '--root', '/mnt', '-qa', '--qf', '%{NAME}.%{ARCH} %{EVR}\\n'],
                           'metadata').splitlines())

    def expected(app):
        added = read([packages.RPM, '--root', '/mnt', '-qp', '--qf', '%{NAME}.%{ARCH} %{EVR}\\n',
                      LAB / 'fedora/runtime.rpm', app], 'metadata').splitlines()
        assert len(added) == 2
        return sorted(baseline + added)

    def scoped(command, *args):
        if command[0] == packages.DNF:
            extra = dnf
        elif command[0] == packages.RPM and command[1] in ('-q', '-qa'):
            extra = ['--root', '/mnt']
        else:
            extra = ['--dbpath', db]
        return read([command[0], *extra, *command[1:]], *args)

    def run(argv, answer):
        assert argv[0] == packages.DNF
        result = sp.run([argv[0], *dnf, *argv[1:]], text=True, input=answer + '\n',
                        stdout=sp.PIPE, stderr=sp.STDOUT, timeout=240)
        print('DNF5', argv[-1], 'exit', result.returncode)
        assert desktop() == preserved, 'A session entry, repository, login setting or user file changed'
        return result

    def apply(kind, row, outcome='install', path=None):
        def respond(args, operation, target):
            cmd = packages.transaction_command(args, operation, target)
            result = run(cmd, 'y' if outcome == 'install' else 'n')
            if outcome == 'install':
                assert result.returncode == 0, result.stdout[-2000:]
                if kind == 'local':
                    assert 'Need to download 0 B' in result.stdout, result.stdout[-1000:]
            else:
                diagnostic = 'aborted by the user' if outcome == 'cancel' else 'nothing provides'
                assert result.returncode and diagnostic in result.stdout, result.stdout[-1000:]
                raise ValueError('cancelled')

        body = dict(kind=kind, package=row, approved=True, path=path, installed=packages.installed(row),
                    routes=dict.fromkeys(mirrors.PATHS, 'auto'))
        with patch.object(packages, 'confirm', respond):
            try:
                status = packages.request('apply', body, dict(PREFS, offline=kind == 'local'))
            except ValueError as exc:
                assert outcome != 'install' and str(exc) == 'cancelled' and not packages.installed(row)
            else:
                assert outcome == 'install' and status['present'] and row['version'] in packages.installed(row)

    with patch.object(packages, 'read', scoped):
        for version, current, expected_change in [
            ('2.10-1.fc45', ['2.8-10.fc45'], 'upgrade'),
            ('0:1.02-1', ['1.2-1'], 'installed'),
            ('1:1.0~rc1-1', ['1:1.0-1'], 'older'),
            ('1.0^post1-1', ['1.0-1'], 'upgrade'),
            ('5.0-1', ['1.0-1', '1:1.0-1'], 'older'),
        ]:
            assert packages.change(version, current) == expected_change
        batch = [('2.10-1', ['2.8-1'])] * 63 + [('1.0-1', ['0.9-1', '1:0.1-1']), ('1.0-1', ['1.00-1'])]
        assert packages.version_changes(batch) == ['upgrade'] * 63 + ['older', 'installed']
        print('RPM epoch, release, numeric, pre-release, snapshot and bulk ordering passed.')
        records = ['example\tnoarch\t2.9-1\tfedora\t10\t20', 'example\tx86_64\t2.10-1\tupdates\t30\t40',
                   'other\tx86_64\t9-1\tfedora\t10\t20', 'other\tnoarch\t1:1-1\tupdates\t30\t40']
        for lines in (records, reversed(records)):
            selected = packages.latest_by_name(lines)
            assert selected['example'].version == '2.10-1' and selected['example'].arch == 'x86_64'
            assert selected['other'].version == '1:1-1' and selected['other'].arch == 'noarch'
        print('Newest RPM across architectures passed in both repository orders.')
        foot = str(next((LAB / 'fedora').glob('foot-[0-9]*.rpm')))
        corrupt = Path('/tmp/changed.rpm')
        corrupt.write_bytes(Path(foot).read_bytes()[:-128])
        for bad in (corrupt, LAB / 'unsigned.rpm', LAB / 'updates/app2.rpm'):
            try:
                packages.inspect_rpm(str(bad))
            except ValueError as exc:
                assert str(exc) == 'signature', exc
            else:
                raise AssertionError(f'Unexpected trusted package: {bad}')
        print('Altered, unsigned and untrusted packages rejected.')
        options = packages.options([], False)
        row = packages.query(options, 'foot')[0]
        original = inventory()
        apply('install', row, 'cancel')
        apply('local', packages.inspect_rpm(foot), 'missing dependencies', foot)
        assert inventory() == original
        apply('install', row)
        assert (TARGET / 'usr/bin/foot').is_file() and packages.installed({'name': 'fcft', 'arch': 'x86_64'})
        tz = str(next((LAB / 'fedora').glob('tzdata-[0-9]*.rpm')))
        local = packages.inspect_rpm(tz)
        assert not packages.installed(local)
        apply('local', local, path=tz)
        print('Cancellation, dependency failure, exact install and offline signed local RPM passed.')
        baseline = inventory()
        copy_key = None
        base = [a for a in options if a != '--repo=updates']
        local_args = packages.options([], True, True)
        if previous.is_file():
            result = run([*local_args, 'install', '--', str(LAB / 'fedora/runtime.rpm'), str(previous)], 'y')
            assert result.returncode == 0, result.stdout[-2000:]
            core('profile', 'apply', 'canvas')
            core('profile', 'copy', 'کرسی۱')
            core('profile', 'apply', 'edge')
            old_version = '0.4.0~dev.3-1.fc45'
            check_release(old_version, legacy=True)
            old_inventory = expected(previous)
            assert inventory() == old_inventory
            preserved = desktop()
            initial = run(packages.transaction_command(base, 'upgrade', 'korsi'), 'y')
        else:
            initial = run(packages.transaction_command(base, 'install', 'korsi'), 'y')
        assert initial.returncode == 0, initial.stdout[-2000:]
        first = expected(first_rpm)
        assert inventory() == first
        copy_key = managed_copy()
        preserved = desktop()
        report = packages.request('updates', {}, PREFS)
        update, = report['updates']
        assert update['name'] == 'korsi' and update['repo'] == 'updates'
        assert update['version'].endswith('-2.fc45')
        version = update['version'].removesuffix('-2.fc45') + '-1.fc45'
        assert report['installed'] == {'korsi.x86_64': [version]}
        assert report['changes'] == ['upgrade']
        check_release(version)
        apply('upgrade', update)
        assert inventory() == expected(LAB / 'updates/app2.rpm')
        assert not packages.query(options)
        check_release(update['version'])
        print('Selected upgrade installed:', update['version'])
        result = run([*local_args, 'downgrade', '--', str(first_rpm)], 'y')
        assert result.returncode == 0 and inventory() == first, result.stdout[-2000:]
        check_release(version)
        if previous.is_file():
            # Normal installs must never roll back a package. Downgrade is an
            # explicit recovery step, separate from the Software install flow.
            # Trust the lab key only in this disposable review database, after
            # checking that the Fedora key alone rejected our test packages.
            sp.run(['rpmkeys', '--dbpath', db, '--import', LAB / 'local-test.asc'], check=True)
            review = packages.request('local', {'path': str(previous)}, PREFS)
            assert review['change'] == 'older' and review['installed'] == [version]
            with patch.object(packages, 'confirm', side_effect=AssertionError('Downgrade handed to DNF5')):
                try:
                    request = dict(review, kind='local', path=str(previous), approved=True, change='upgrade')
                    packages.request('apply', request, dict(PREFS, offline=True))
                except ValueError as exc:
                    assert str(exc) == 'downgrade', exc
                else:
                    raise AssertionError('Software accepted a downgrade')
            assert inventory() == first and not list(Path('/tmp').glob('korsi-rpm-*'))
            assert packages.request('local', {'path': str(first_rpm)}, PREFS)['change'] == 'installed'
            print('KORSI_DOWNGRADE_BLOCKED before terminal handoff.')
            downgrade = [*local_args, 'downgrade', '--', str(previous)]
            result = run(downgrade, 'n')
            assert result.returncode and 'aborted by the user' in result.stdout and inventory() == first
            check_release(version)
            result = run(downgrade, 'y')
            assert result.returncode == 0 and inventory() == old_inventory, result.stdout[-2000:]
            check_release(old_version, legacy=True)
            review = packages.request('local', {'path': str(first_rpm)}, PREFS)
            assert review['change'] == 'upgrade' and review['installed'] == [old_version]
            apply('local', review['package'], path=str(first_rpm))
            assert inventory() == first
            check_release(version)
            print('KORSI_ROLLBACK_PASS', old_version, '→', version, '→', old_version, '→', version)
        result = run([*local_args, '--setopt=clean_requirements_on_remove=False', 'remove', '--',
                      'korsi', 'korsi-quickshell'], 'y')
        assert result.returncode == 0, result.stdout[-2000:]
        assert not packages.installed(update) and not (TARGET / 'usr/libexec/korsi').exists()
        assert not (TARGET / 'usr/bin/korsi').is_symlink()
        assert not list((TARGET / 'usr/share/applications').glob('org.korsi.*.desktop'))
        assert packages.installed(row) == [row['version']]
        assert inventory() == baseline
        print('Removal, exact inventory, settings, user shortcut, managed copy and five GIO defaults preserved.')
        if '--desktop' in sys.argv:
            result = run([*local_args, 'install', '--', str(LAB / 'fedora/runtime.rpm'), str(first_rpm)], 'y')
            assert result.returncode == 0 and inventory() == first, result.stdout[-2000:]
            check_release(version)
            sp.run(['glib-compile-schemas', '/mnt/usr/share/glib-2.0/schemas'], check=True)
    print('KORSI_ESSENTIALS_DNF_PASS')


if __name__ == '__main__':
    Path.home().mkdir(mode=0o700)
    {'query': query, 'transactions': transactions, 'estimate': estimate}[sys.argv[1]]()
