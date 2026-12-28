"""Exercise the launcher without relying on installed desktop software or a display."""
import os
from pathlib import Path
import re
import shutil
import subprocess as sp
import tempfile


SOURCE = Path(__file__).resolve().parents[1]
VERSION = re.search(r'^version = "(.+)"$', (SOURCE / 'core/Cargo.toml').read_text(), re.M)[1]


def script(path, body):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text('#!/bin/sh\nset -eu\n' + body + '\n')
    path.chmod(0o700)
    return path


def runtime(path, version, status=0):
    return script(path, f'''if [ "$1" = --version ]; then echo '{version}' >&2; exit {status}; fi
printf '%s\\n' "$0" "$@" "${{KORSI_BACKEND-none}}" "${{KORSI_VIEW-none}}" "${{KORSI_SAFE-none}}"''')


def check(home):
    root = home / 'libexec/Korsi Desktop'
    root.mkdir(parents=True)
    shutil.copy(SOURCE / 'korsi', root / 'korsi')
    first, second = home / 'bin', home / 'other tools'
    first.mkdir()
    link = first / 'korsi'
    link.symlink_to('../libexec/Korsi Desktop/korsi')
    for name in ['bash', 'realpath', 'niri', 'dbus-run-session', 'dbus-update-activation-environment', 'gio', 'setsid']:
        (first / name).symlink_to(shutil.which(name) if name in ('bash', 'realpath') else '/bin/true')
    env = dict(HOME=str(home), PATH=f'{first}:{second.name}', CARGO_TARGET_DIR='my target',
               DISPLAY=':123', XDG_RUNTIME_DIR=str(home), LC_ALL='C')

    def launch(*args, host='auto', code=0, warning=None):
        p = sp.run([link, *args], env=dict(env, KORSI_HOST=host), cwd=home, timeout=5,
                   text=True, capture_output=True)
        assert p.returncode == code, (args, p)
        if warning:
            assert warning in p.stderr, p
        return p.stdout.splitlines()

    assert launch('--version') == [f'Korsi Desktop {VERSION} (Aurora)']
    qt = runtime(first / 'qml6', 'Qml Runtime 6.11.2')
    old = runtime(first / 'quickshell', 'quickshell 0.2.1, revision test')
    assert launch(warning='incompatible Quickshell')[:3] == [str(qt), str(root / 'Preview.qml'), '--']
    launch(host='qs', code=1, warning='0.3.1+')
    launch(host='invalid', code=2, warning='KORSI_HOST')
    for invalid in ['Quickshell 0.3.0', 'Quickshell 0.3.2-dev', 'Quickshell 0.03.2', 'Unknown 0.3.2']:
        runtime(old, invalid)
        launch(host='qs', code=1, warning='incompatible Quickshell')
    runtime(old, 'Quickshell 0.3.2', status=1)
    launch(host='qs', code=1, warning='incompatible Quickshell')

    runtime(old, 'Quickshell 0.3.1 (test)')
    launch('doctor', warning='empty accessibility tree')
    assert launch('desktop')[0] == str(old)
    alias = runtime(first / 'qs', 'quickshell 0.3.2, test')
    assert launch('settings')[0] == str(alias)
    current = runtime(second / 'quickshell', 'Quickshell 0.4.0 (test)')
    assert launch('welcome')[0] == str(current)
    assert launch(host='qt')[0] == str(qt)
    private = runtime(root / 'quickshell/bin/quickshell', 'Quickshell 0.3.2 (test)')
    assert launch() == [str(private), '-p', str(root / 'shell.qml'), '', 'customize', '0']

    helper = f'''if [ "$1" = --version ]; then echo 'korsi-core {VERSION}'; else echo "$0"; fi'''
    release = script(root / 'my target/release/korsi-core', helper)
    debug = script(root / 'my target/debug/korsi-core', helper)
    os.utime(release, (1, 1))
    assert launch('info') == [str(debug)]
    script(debug, 'echo korsi-core 0.0.1')
    assert launch('info', warning='incompatible backend') == [str(release)]
    packaged = script(root / 'korsi-core', helper)
    assert launch('info') == [str(packaged)]
    assert launch('settings')[-3:] == [str(packaged), 'settings', '0']
    for subcommand in ('list', 'pins', 'restore-pins'):
        assert launch('apps', subcommand) == [str(packaged)]
    assert launch('safe-mode')[-3:] == ['', 'customize', '1']
    script(packaged, 'echo korsi-core 0.0.1')
    launch('info', code=1, warning='incompatible backend')
    script(packaged, helper)

    if os.geteuid():
        script(root / 'session/run.sh', 'echo "$KORSI_QS"; echo "${AT_SPI_BUS_ADDRESS-unset}"')
        script(first / 'python3', 'if [ "${3-}" = accessibility ]; then echo unix:path=/fixture; fi')
        for view in ('setup', 'essentials', 'mirrors', 'network', 'apps', 'storage', 'updates'):
            assert launch(view, host='qt')[:5] == [str(private), '-p', str(root / 'essentials.qml'), str(packaged), view]
        assert launch('essentials', '--safe-mode')[-2:] == ['essentials', '1']
        for args in [('software',), ('install',), ('install', 'test file.deb'), ('software', 'test.AppImage')]:
            view = 'software' if args == ('software',) else 'install'
            assert launch(*args)[:5] == [str(private), '-p', str(root / 'software.qml'), str(packaged), view]
        assert launch('software', '--safe-mode')[-2:] == ['software', '1']
        launch('software', 'https://example.org/test.exe', code=2)
        launch('install', 'a', 'b', code=2)
        launch('essentials', '--safe-mode', 'extra', code=2)
        launch('essentials', '--safe-mode', 'status', code=2)
        env['KORSI_SAFE'] = '1'
        assert launch('apps')[-2:] == ['apps', '1']
        env.pop('KORSI_SAFE')
        assert launch('storage', 'scan') == [str(packaged)]
        launch('apps', 'remove', code=2)
        launch('storage', 'purge', code=2)
        env['AT_SPI_BUS_ADDRESS'] = 'unix:path=/inherited'
        assert launch('session', '--accessibility') == [str(private), 'unix:path=/fixture']
        private.unlink()
        current.unlink()
        alias.unlink()
        assert launch('session') == [str(old), 'unset']
        launch('session', '--accessibility', code=1, warning='0.3.2+')
        launch('essentials', code=1, warning='0.3.2+')


if __name__ == '__main__':
    with tempfile.TemporaryDirectory(prefix='korsi-launch-') as tmp:
        check(Path(tmp).resolve())
    print('Launcher: links, runtime versions, host selection, backend paths and safe mode passed.')
