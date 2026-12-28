"""Short-lived, unprivileged JSON bridge for the Korsi Essentials window."""
from datetime import date
import fcntl
import json
import os
from pathlib import Path
import platform
import signal
import stat
import subprocess as sp
import sys
import tempfile

if __name__ == '__main__':
    sys.path.insert(0, str(Path(__file__).resolve().parent))
import mirrors
import packages


def defaults():
    language = os.getenv('LC_ALL') or os.getenv('LC_MESSAGES') or os.getenv('LANG', '')
    return {'language': 'fa' if language.split('.')[0].split('_')[0] == 'fa' else 'en',
            'mirror': 'auto', 'offline': False, 'finished': False}


def valid(prefs):
    return (isinstance(prefs, dict) and prefs.keys() == defaults().keys()
            and prefs['language'] in ('en', 'fa') and isinstance(prefs['mirror'], str)
            and (prefs['mirror'] == 'auto' or prefs['mirror'] in mirrors.SOURCES)
            and type(prefs['offline']) is bool and type(prefs['finished']) is bool)


def directory():
    base = Path(os.environ.get('XDG_CONFIG_HOME', ''))
    if not base.is_absolute():
        base = Path.home() / '.config'
    return base / 'korsi' / 'essentials'


def load():
    folder = directory()
    if folder.is_symlink() or folder.parent.is_symlink():
        raise ValueError('preferences')
    try:
        fd = os.open(folder / 'settings.json', os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except FileNotFoundError:
        return defaults()
    except OSError as exc:
        raise ValueError('preferences') from exc
    with os.fdopen(fd, 'rb') as f:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid() or info.st_size > 2048:
            raise ValueError('preferences')
        try:
            prefs = json.loads(f.read(2049))
        except (ValueError, RecursionError) as exc:
            raise ValueError('preferences') from exc
    if not valid(prefs):
        raise ValueError('preferences')
    return prefs


def save(expected, updated):
    if not valid(expected) or not valid(updated):
        raise ValueError('preferences')
    folder = directory()
    if folder.parent.is_symlink() or folder.is_symlink():
        raise ValueError('preferences')
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    lock = os.open(folder, os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if os.fstat(lock).st_uid != os.getuid() or load() != expected:
            raise ValueError('conflict')
        with tempfile.TemporaryDirectory(dir=folder) as work:
            tmp = Path(work) / 'pending'
            with tmp.open('x', encoding='utf-8') as f:
                os.fchmod(f.fileno(), 0o600)
                json.dump(updated, f, sort_keys=True)
                f.flush()
                os.fsync(f.fileno())
            tmp.replace(folder / 'settings.json')
            os.fsync(lock)
        return {'prefs': updated}
    finally:
        os.close(lock)


def jalali(today):
    # Restrict the cycle to the interval checked against Qt's Jalali calendar.
    if not 1922 <= today.year <= 2056:
        return None
    year = 1400
    days = (today - date(2021, 3, 21)).days

    def length(y):
        return 366 if y % 33 in (1, 5, 9, 13, 17, 22, 26, 30) else 365

    while days < 0:
        year -= 1
        days += length(year)
    while days >= length(year):
        days -= length(year)
        year += 1
    month, day = divmod(days, 31) if days < 186 else divmod(days - 186, 30)
    return [year, month + (1 if days < 186 else 7), day + 1]


def connection():
    # Read NetworkManager's existing state only. Do not trigger a connectivity
    # check, list SSIDs, read saved credentials or change DNS settings.
    def nm(*args):
        out = sp.run(['/usr/bin/nmcli', '--wait', '3', '--colors', 'no', '--get-values', *args],
                     text=True, capture_output=True, check=True, timeout=5,
                     env=dict(os.environ, LC_ALL='C'))
        return out.stdout.strip().splitlines()
    try:
        general = nm('STATE,CONNECTIVITY,NETWORKING,WIFI', 'general', 'status')
        state, internet, enabled, wifi = general[0].split(':') if len(general) == 1 else general
        meters = nm('GENERAL.METERED', 'device', 'show')
        return {'known': True, 'connected': state.startswith('connected'), 'connectivity': internet,
                'enabled': enabled == 'enabled', 'wifi': wifi == 'enabled',
                'metered': any(value.startswith('yes') for value in meters)}
    except (OSError, ValueError, sp.SubprocessError):
        return {'known': False}


def fedora():
    try:
        system = platform.freedesktop_os_release()
        return (system.get('ID') == 'fedora' and system.get('VERSION_ID') == '45'
                and platform.machine() == 'x86_64' and os.access(packages.DNF, os.X_OK))
    except OSError:
        return False


def execute(action, body):
    if not isinstance(body, dict):
        raise ValueError('request')
    safe = os.environ.get('KORSI_SAFE') == '1'
    # A broken preferences file must not prevent recovery. Never trigger a
    # metadata refresh from a safe session, even with a custom source on disk.
    prefs = dict(defaults(), offline=True) if safe else load()
    if action == 'state':
        import catalog
        today = date.today()
        supported = fedora()
        extra = {}
        if body.get('software'):
            import software
            extra['runtimes'] = software.capabilities()
        return {**extra, 'index': catalog.info(), 'prefs': prefs, 'date': today.isoformat(), 'jalali': jalali(today),
                'safe': safe, 'restricted': packages.restricted(),
                'fedora': supported, 'canApply': supported and packages.can_apply(),
                'sources': [{'id': key, 'host': base.split('/')[2], 'country': country}
                            for key, (country, base) in mirrors.SOURCES.items()]}
    if action == 'save':
        if safe:
            raise ValueError('restricted')
        return save(body['expected'], body['prefs'])
    if action == 'connection':
        return connection()
    if action == 'test':
        if prefs['offline']:
            raise ValueError('offline')
        return {'sources': mirrors.bounded(list(mirrors.SOURCES))[0]}
    if action in ('inspect', 'install', 'library', 'manage'):
        import software
        if action in ('install', 'manage') and body.get('prefs') != prefs:
            raise ValueError('conflict')
        return software.request(action, body, prefs)
    if action not in ('refresh', 'details', 'local', 'updates', 'estimate', 'apply'):
        raise ValueError('request')
    if not fedora():
        raise ValueError('fedora')
    if body.get('prefs') != prefs:
        raise ValueError('conflict')
    if action == 'refresh':
        import catalog
        if safe or 'approved' in body:
            raise ValueError('restricted')

        def unchanged():
            if load() != prefs:
                raise ValueError('conflict')
        return {'index': catalog.refresh(prefs, unchanged)}
    if action == 'apply' and not packages.can_apply():
        raise ValueError('restricted' if packages.restricted() else 'terminal')
    result = packages.request(action, body, prefs)
    if action == 'estimate' and not safe and prefs != load():
        raise ValueError('conflict')
    if action == 'apply' and body.get('software'):
        import software
        result['runtimes'] = software.capabilities()
    return result


def main(args):
    if os.geteuid() == 0:
        return {'error': 'root'}
    if len(args) not in (1, 2) or len(args[-1]) > 16384:
        return {'error': 'request'}

    def expired(*_):
        raise TimeoutError('deadline')

    def cancel(*_):
        # Unwind subprocess.run so the metadata reader is killed and reaped,
        # and routing() can remove temporary Metalinks before we exit.
        raise SystemExit(0)

    if args[0] in ('connection', 'test', 'refresh', 'details', 'updates', 'estimate', 'local', 'inspect', 'library'):
        signal.signal(signal.SIGTERM, cancel)
    signal.signal(signal.SIGALRM, expired)
    # A final package transaction belongs to DNF. Never time it out mid-write.
    if args[0] not in ('apply', 'install', 'manage', 'open-image'):
        signal.alarm(30 if args[0] == 'test' else 150)
    try:
        if len(args) == 2 and args[0] == 'describe':
            path = args[1]
            if path.lower().endswith('.rpm'):
                return execute('local', {'path': path, 'prefs': execute('state', {})['prefs']})
            return execute('inspect', {'path': path})
        if len(args) == 2 and args[0] == 'open-image':
            import software
            return software.manage(args[1], 'open')
        return execute(args[0], json.loads(args[1]) if len(args) == 2 else {})
    except (TimeoutError, sp.TimeoutExpired):
        return {'error': 'timeout'}
    except (KeyError, TypeError, RecursionError, json.JSONDecodeError):
        return {'error': 'request'}
    except ValueError as exc:
        return {'error': str(exc) if str(exc).isidentifier() else 'request'}
    except (OSError, sp.SubprocessError):
        return {'error': 'unavailable'}
    finally:
        signal.alarm(0)


if __name__ == '__main__':
    response = main(sys.argv[1:])
    print(json.dumps(response, separators=(',', ':')))
    if sys.argv[1:2] in (['describe'], ['open-image'], ['library']) and 'error' in response:
        sys.exit(1)
