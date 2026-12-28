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

OPTIONS = ['--releasever=45', '--setopt=reposdir=/run/lab']
PREFS = {'mirror': 'auto', 'offline': False}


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


def existing_desktop():
    home = TARGET / 'home/fedora'
    for name, data in {
        '.config/niri/config.kdl': '// Maintained by the user.\n',
        '.config/korsi/dock/current.json': '["org.korsi.Preview"]\n',
        '.config/korsi/profiles/local.txt': 'My own notes about my desktop.\n',
        '.config/korsi/essentials/settings.json': '{"language":"fa","finished":true,"mirror":"iut","offline":true}',
        '.config/mimeapps.list': '[Default Applications]\nimage/png=example.desktop\n',
        'Documents/محلی.txt': 'کرسی',
    }.items():
        path = home / name
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open('x') as file:
            file.write(data)
    manual = TARGET / 'etc/yum.repos.d/manual.repo'
    manual.parent.mkdir(exist_ok=True)
    with manual.open('x') as file:
        file.write('[manual]\nname=My local archive\nenabled=0\nbaseurl=file:///opt/archive\n')

    def snapshot():
        entries = {}
        for name in ('home', 'etc/yum.repos.d', 'usr/share/dnf5/repos.d',
                     'usr/share/wayland-sessions', 'usr/share/xsessions', 'etc/systemd/system'):
            for path in (TARGET / name).rglob('*'):
                if path.is_symlink():
                    entries[path] = path.readlink()
                elif path.is_file():
                    entries[path] = (path.stat().st_mode, path.stat().st_mtime_ns, path.read_bytes())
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
    sp.run(['rpmkeys', '--root', TARGET, '--define', '_pkgverify_level all', '-K',
            LAB / 'fedora/runtime.rpm', LAB / 'fedora/app1.rpm', LAB / 'updates/app2.rpm'], check=True)
    dnf = ['--installroot=/mnt', *OPTIONS]
    read = packages.read
    desktop = existing_desktop()
    preserved = desktop()

    def core(*args):
        return sp.check_output([TARGET / 'usr/libexec/korsi/korsi-core', *args], timeout=10,
                               env=dict(os.environ, HOME='/mnt/home/fedora'))

    def check_profile():
        assert json.loads(core('profile', 'export'))['layout'] == 'edge'
        assert json.loads(core('profile', 'export', 'کرسی۱'))['layout'] == 'canvas'
        assert json.loads(core('apps', 'pins')) == ['org.korsi.Preview']

    def inventory():
        return sorted(read([packages.RPM, '--root', '/mnt', '-qa', '--qf', '%{NAME}.%{ARCH} %{EVR}\\n'],
                           'metadata').splitlines())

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
        base = [a for a in options if a != '--repo=updates']
        previous = LAB / 'previous.rpm'
        if previous.is_file():
            local_args = packages.options([], True, True)
            result = run([*local_args, 'install', '--', str(LAB / 'fedora/runtime.rpm'), str(previous)], 'y')
            assert result.returncode == 0, result.stdout[-2000:]
            assert (TARGET / 'usr/libexec/korsi/package-release').read_text().strip() == '0.4.0~dev.3-1.fc45'
            assert not (TARGET / 'usr/share/applications/org.korsi.Essentials.desktop').exists()
            core('profile', 'apply', 'canvas')
            core('profile', 'copy', 'کرسی۱')
            core('profile', 'apply', 'edge')
            check_profile()
            preserved = desktop()
            initial = run(packages.transaction_command(base, 'upgrade', 'korsi'), 'y')
        else:
            initial = run(packages.transaction_command(base, 'install', 'korsi'), 'y')
        assert initial.returncode == 0, initial.stdout[-2000:]
        first = inventory()
        assert (TARGET / 'usr/share/applications/org.korsi.Preview.desktop').is_file()
        assert (TARGET / 'usr/share/applications/org.korsi.Essentials.desktop').is_file()
        assert (TARGET / 'usr/share/applications/org.korsi.Software.desktop').is_file()
        if previous.is_file():
            check_profile()
            print('Upgrade from 0.4.0-dev.3 with an active design, Persian copy and dock pins passed.')
        report = packages.request('updates', {}, PREFS)
        update, = report['updates']
        assert update['name'] == 'korsi' and update['repo'] == 'updates'
        assert report['installed'] == {'korsi.x86_64': [update['version'].replace('-2.fc45', '-1.fc45')]}
        apply('upgrade', update)
        assert not packages.query(options)
        if previous.is_file():
            check_profile()
        assert (TARGET / 'usr/libexec/korsi/package-release').read_text().strip() == update['version']
        print('Selected upgrade installed:', update['version'])
        for operation, targets in [('downgrade', ['/run/lab/fedora/app1.rpm']), ('remove', ['korsi', 'korsi-quickshell'])]:
            result = run([*packages.options([], True, True), '--setopt=clean_requirements_on_remove=False',
                          operation, '--', *targets], 'y')
            assert result.returncode == 0, result.stdout[-2000:]
            if operation == 'downgrade':
                assert packages.installed(update) == [update['version'].replace('-2.fc45', '-1.fc45')]
                assert inventory() == first
                if previous.is_file():
                    check_profile()
        assert not packages.installed(update) and not (TARGET / 'usr/libexec/korsi').exists()
        assert not (TARGET / 'usr/bin/korsi').is_symlink()
        assert not list((TARGET / 'usr/share/applications').glob('org.korsi.*.desktop'))
        assert packages.installed(row) == [row['version']]
        assert inventory() == baseline
    print('Downgrade, removal, exact inventory and desktop preservation passed.')
    print('KORSI_ESSENTIALS_DNF_PASS')


if __name__ == '__main__':
    Path.home().mkdir(mode=0o700)
    {'query': query, 'transactions': transactions}[sys.argv[1]]()
