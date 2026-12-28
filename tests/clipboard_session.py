"""Run via tools/session-check.sh --clipboard. Only synthetic copies on a private display."""
from contextlib import contextmanager
import json
import os
from pathlib import Path
import select
import subprocess as sp
import time


def check(session, env, services):
    python = os.environ.get('KORSI_TEST_PYSIDE', '.venv/bin/python' if Path('.venv/bin/python').is_file() else 'python3')
    state = Path(env['XDG_STATE_HOME']) / 'korsi/clipboard/state.json'
    result = session.HOME / 'clipboard-target.json'
    key, wait, expect = session.key, session.wait, session.expect
    panel, close = session.panel, session.close_panel

    @contextmanager
    def client():
        with sp.Popen([python, '-IB', 'tests/clipboard_client.py'], stdin=sp.PIPE, stdout=sp.PIPE, text=True) as child:
            def receive(marker):
                assert select.select([child.stdout], [], [], 8)[0] and child.stdout.readline().strip() == marker, marker

            def send(**data):
                child.stdin.write(json.dumps(data) + '\n')
                child.stdin.flush()
                receive('sent')
            try:
                receive('ready')
                wait(lambda: any(w['title'] == 'Korsi clipboard target' and w['is_focused'] for w in session.niri('windows')), 'target focus')
                yield send
            finally:
                child.stdin.close()
                child.wait(timeout=5)
        expect(windows=0)

    def paste(expected):
        expect(panel='', interactive=False)
        wait(lambda: any(w['title'] == 'Korsi clipboard target' and w['is_focused'] for w in session.niri('windows')), 'target restored')
        result.unlink(missing_ok=True)
        key('ctrl+v')
        wait(result.exists, 'clipboard paste')
        value = json.loads(result.read_text())
        assert value == expected, (value, expected)

    def inspect():
        return json.loads(state.read_bytes())

    def open_panel():
        panel('Super_L+v', 'clipboard')
        time.sleep(0.3)

    def absent(term):
        open_panel()
        session.xdo('type', term)
        key('Return')
        expect(panel='clipboard', interactive=True)
        close()

    with session.nested(env):
        expect(connected=True)
        with client() as send:
            send(text='beforeconsent')
            open_panel()
            assert not state.exists()
            key('ctrl+3')
            key('Return')
            paste({'text': '😀'})
            send(text='beforeconsent')
            assert not state.exists()
        open_panel()
        session.capture('clipboard-start')
        key('Return')
        wait(lambda: state.exists() and inspect()['enabled'], 'explicit opt-in')
        assert state.stat().st_mode & 0o777 == 0o600 and state.parent.stat().st_mode & 0o777 == 0o700
        close()
        absent('beforeconsent')
        with client() as send:
            send(text='Make it yours.')
            send(text='جلسهٔ فردا ساعت ۱۰:۳۰')
            send(text='https://github.com/mobjakdebug/korsi')
            send(image=True)
            send(text='cargo build --release')
            send(sensitive='ignored-marker')
        absent('ignored')
        open_panel()
        session.capture('clipboard-history')
        key('Down')
        key('ctrl+p')
        wait(lambda: len(inspect()['pins']) == 1, 'pin image')
        assert inspect()['pins'][0]['type'] == 'png'
        session.xdo('type', 'make')
        key('ctrl+p')
        wait(lambda: len(inspect()['pins']) == 2, 'pin text')
        session.capture('clipboard-search')
        key('ctrl+2')
        session.capture('clipboard-pins')
        key('ctrl+3')
        session.capture('clipboard-emoji')
        key('ctrl+l')
        session.capture('clipboard-fa')
        key('ctrl+4')
        session.capture('clipboard-symbols')
        close()
        with client() as send:
            open_panel()
            key('Return')
            paste({'text': 'cargo build --release'})
            open_panel()
            key('ctrl+h')
            wait(lambda: not inspect()['enabled'], 'paused')
            close()
            send(text='private-copy')
            panel('alt+shift+v', 'clipboard')
            key('ctrl+h')
            wait(lambda: inspect()['enabled'], 'resumed')
            key('Return')
            paste({'text': 'cargo build --release'})
            absent('private')
            open_panel()
            key('ctrl+3')
            session.xdo('type', 'rocket')
            key('Return')
            paste({'text': '🚀'})
            open_panel()
            key('ctrl+4')
            session.xdo('type', 'zwnj')
            key('Return')
            paste({'text': '\u200c'})
            open_panel()
            session.xdo('type', 'image')
            key('Return')
            paste({'picture': True, 'size': [512, 288]})
        log = session.shell_log()
        assert all(word not in log for word in ('cargo build --release', 'ignored-marker', 'private-copy'))
        print('Super+V and alternate shortcut, text, image, excluded offer, emoji, half-space, pause and paste passed.', flush=True)
    previous = state.read_bytes()
    with session.nested(env, '--safe-mode'):
        expect(connected=True, safe=True)
        with client() as send:
            open_panel()
            key('ctrl+3')
            key('Return')
            paste({'text': '😀'})
        assert state.read_bytes() == previous
    with session.nested(env, *(['--devices'] if services else [])):
        expect(connected=True)
        absent('cargo')
        with client() as send:
            if services:
                expect(hostAvailable=True)
                for mode, end in [('sleep', 'resume'), ('locked', 'active')]:
                    open_panel()
                    session.bus(session.LOGIN, '/org/freedesktop/login1', 'org.korsi.Test.Set', mode)
                    expect(asleep=True, panel='', interactive=False)
                    wait(lambda: any(w['is_focused'] for w in session.niri('windows')), 'focus during mock ' + mode)
                    send(text='excluded' + mode)
                    session.bus(session.LOGIN, '/org/freedesktop/login1', 'org.korsi.Test.Set', end)
                    expect(asleep=False)
                    absent('excluded')
                print('History ignored copies during mock host lock and sleep.', flush=True)
            send(text='Only this session')
            panel('alt+space', 'launcher')
            session.xdo('type', 'clipboard')
            key('Return')
            session.panel_ready('clipboard')
            time.sleep(0.3)
            key('Return')
            paste({'text': 'Only this session'})
            open_panel()
            key('ctrl+2')
            key('Return')
            paste({'picture': True, 'size': [512, 288]})
            open_panel()
            session.xdo('type', 'make')
            key('Return')
            paste({'text': 'Make it yours.'})
            open_panel()
            key('ctrl+Delete')
            wait(lambda: len(inspect()['pins']) == 1, 'remove saved text')
        print('Safe mode, launcher, preference and both pins across sessions, exact pixels and deletion passed.', flush=True)
