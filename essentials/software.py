"""User-level installer routes. Examining a file never runs its contents."""
import configparser
from contextlib import contextmanager
import fcntl
import io
import json
import os
from pathlib import Path
import platform
import re
import stat
import subprocess as sp
import tarfile
import tempfile
from urllib.parse import urlsplit

import packages


ROOT = Path(__file__).resolve().parents[1]
WINE = '/usr/bin/wine'
BOX = '/usr/bin/distrobox'
PODMAN = '/usr/bin/podman'
FLATPAK = '/usr/bin/flatpak'
DPKG = '/usr/bin/dpkg-deb'
UBUNTU = 'docker.io/library/ubuntu:24.04'
CONTAINER = 'korsi-ubuntu'
KINDS = ('appimage', 'exe', 'msi', 'deb', 'flatpakref')
LIMIT = 4 * 1024 ** 3


def capabilities():
    terminal = bool(os.getenv('WAYLAND_DISPLAY')) and os.access(packages.FOOT, os.X_OK)
    box, podman = os.access(BOX, os.X_OK), os.access(PODMAN, os.X_OK)
    return {'appimage': platform.machine() == 'x86_64', 'wine': os.access(WINE, os.X_OK),
            'deb': terminal and box and podman, 'distrobox': box, 'podman': podman,
            'flatpakref': terminal and os.access(FLATPAK, os.X_OK)}


def deb_control(name, data):
    # Read only the control member, never unpack package paths or maintainer
    # scripts. Python 3.14+ includes zstd; older hosts may use dpkg-deb.
    import gzip
    import lzma
    import zlib
    limit = 8 * 1024 * 1024
    try:
        if name.endswith(b'.gz'):
            with gzip.GzipFile(fileobj=io.BytesIO(data)) as source:
                data = source.read(limit + 1)
        elif name.endswith(b'.xz'):
            data = lzma.LZMADecompressor(memlimit=128 * 1024 * 1024).decompress(data, max_length=limit + 1)
        elif name.endswith(b'.zst'):
            from compression import zstd
            try:
                data = zstd.ZstdDecompressor().decompress(data, max_length=limit + 1)
            except zstd.ZstdError as exc:
                raise ValueError('format') from exc
        elif name != b'control.tar':
            raise ValueError('format')
        if len(data) > limit:
            raise ValueError('format')
        with tarfile.open(fileobj=io.BytesIO(data), mode='r:') as archive:
            members = [m for m in archive if m.name in ('./control', 'control')]
            if len(members) != 1 or not members[0].isfile() or not 0 < members[0].size <= 256 * 1024:
                raise ValueError('format')
            return archive.extractfile(members[0]).read().decode('utf-8')
    except ImportError as exc:
        raise ValueError('debReader') from exc
    except (ValueError, OSError, EOFError, zlib.error, tarfile.TarError, lzma.LZMAError) as exc:
        raise ValueError('format') from exc


def deb_header(stream, size):
    # Inspect the ar member table without extracting archives or running scripts.
    if stream.read(8) != b'!<arch>\n':
        raise ValueError('format')
    control = None
    for expected in (b'debian-binary', b'control.tar', b'data.tar'):
        record = stream.read(60)
        name = record[:16].rstrip(b' /')
        length = record[48:58].strip()
        if (record[58:] != b'`\n' or not length.isdigit() or not int(length)
                or stream.tell() + int(length) > size):
            raise ValueError('format')
        if expected == b'debian-binary':
            if name != expected or int(length) != 4 or stream.read(4) != b'2.0\n':
                raise ValueError('format')
        else:
            if name not in [expected + suffix for suffix in (b'', b'.gz', b'.xz', b'.zst', b'.bz2', b'.lzma')]:
                raise ValueError('format')
            if expected == b'control.tar' and not os.access(DPKG, os.X_OK):
                if int(length) > 4 * 1024 * 1024:
                    raise ValueError('format')
                control = deb_control(name, stream.read(int(length)))
                stream.seek(int(length) % 2, 1)
            else:
                stream.seek(int(length) + int(length) % 2, 1)
    return control


def reference(stream, size):
    if size > 256 * 1024:
        raise ValueError('format')
    config = configparser.ConfigParser(interpolation=None, delimiters=('=',))
    config.optionxform = str
    try:
        text = stream.read(size).decode('utf-8')
        if '\0' in text or any(line[:1].isspace() and line.strip() for line in text.splitlines()):
            raise ValueError()
        config.read_string(text)
        if config.sections() != ['Flatpak Ref'] or config.defaults():
            raise ValueError()
        ref = config['Flatpak Ref']
        name, source = ref['Name'], ref['Url']
        if (not re.fullmatch(r'[a-zA-Z_][\w-]*(?:\.[\w-]+){2,}', name, re.ASCII) or len(name) > 255
                or ref.getboolean('IsRuntime', fallback=False)):
            raise ValueError()
        for address in (source, ref.get('RuntimeRepo', source)):
            url = urlsplit(address)
            if (url.scheme != 'https' or not url.hostname or url.username is not None or not address.isascii()
                    or not address.isprintable() or any(ch in address for ch in ' \\')):
                raise ValueError()
        return name, source, ref.get('RuntimeRepo', '')
    except (ValueError, configparser.Error, KeyError) as exc:
        raise ValueError('format') from exc


def identify(row, stream, size):
    kind = row['kind']
    row['bytes'] = size
    header = stream.read(512)
    stream.seek(0)
    if kind == 'appimage':
        if (len(header) < 64 or header[:4] != b'\x7fELF' or header[8:11] != b'AI\x02'
                or header[16:18] not in (b'\x02\0', b'\x03\0')):
            raise ValueError('format')
        if header[4:7] != b'\x02\x01\x01' or header[18:20] != b'>\0':
            raise ValueError('architecture')
        # Type 2 appends a SquashFS filesystem after the ELF section table.
        table = int.from_bytes(header[40:48], 'little')
        count = int.from_bytes(header[60:62], 'little')
        offset = table + 64 * count
        if table < 64 or not count or header[58:60] != b'@\0' or offset + 96 > size:
            raise ValueError('format')
        stream.seek(offset)
        if stream.read(4) != b'hsqs':
            raise ValueError('format')
        row['arch'] = 'x86_64'
    elif kind == 'exe':
        offset = int.from_bytes(header[60:64], 'little')
        if header[:2] != b'MZ' or not 64 <= offset <= size - 26:
            raise ValueError('format')
        stream.seek(offset)
        pe = stream.read(26)
        flags = int.from_bytes(pe[22:24], 'little')
        if pe[:4] != b'PE\0\0' or not flags & 2 or flags & 0x2000:
            raise ValueError('format')
        row['arch'] = {(b'L\x01', b'\x0b\x01'): 'x86', (b'd\x86', b'\x0b\x02'): 'x86_64'}.get((pe[4:6], pe[24:]))
        if not row['arch']:
            raise ValueError('architecture')
    elif kind == 'msi':
        if (len(header) != 512 or header[:8] != bytes.fromhex('d0cf11e0a1b11ae1')
                or header[28:30] != b'\xfe\xff' or header[30:32] not in (b'\t\0', b'\x0c\0')):
            raise ValueError('format')
        # Compound documents share this magic. Check the MSI database root CLSID.
        sector = 1 << header[30]
        directory = (int.from_bytes(header[48:52], 'little') + 1) * sector
        if directory + 128 > size:
            raise ValueError('format')
        stream.seek(directory)
        entry = stream.read(128)
        if entry[66] != 5 or entry[80:96] != bytes.fromhex('84100c0000000000c000000000000046'):
            raise ValueError('format')
    elif kind == 'deb':
        row['control'] = deb_header(stream, size)
    elif kind == 'flatpakref':
        row['app'], row['source'], row['runtimeRepo'] = reference(stream, size)


def inspect(path, copy=None):
    if not isinstance(path, str):
        raise ValueError('path')
    kind = Path(path).suffix.lower()[1:]
    if kind not in KINDS:
        raise ValueError('format')
    row = {'kind': kind, 'name': Path(path).name}
    row['sha256'] = packages.local_file(path, copy, suffix='.' + kind, limit=LIMIT,
                                        header=lambda f, size: identify(row, f, size))
    if kind == 'deb':
        info = row.pop('control')
        if info is None:
            info = packages.read([DPKG, '--field', path, 'Package', 'Version', 'Architecture'], 'format', 8)
        fields = {key: value.strip() for key, value in (line.split(':', 1) for line in info.splitlines() if ':' in line)}
        if fields.get('Architecture') not in ('amd64', 'all'):
            raise ValueError('architecture')
        row['arch'] = fields['Architecture']
        if (not re.fullmatch('[a-z0-9][a-z0-9+.-]{1,127}', fields.get('Package', ''))
                or not packages.VERSION.fullmatch(fields.get('Version', ''))):
            raise ValueError('format')
        row['app'] = fields['Package']
        row['version'] = fields['Version']
    return row


def data_home():
    home = Path(os.getenv('XDG_DATA_HOME', ''))
    return home if home.is_absolute() else Path.home() / '.local/share'


def folder():
    return data_home() / 'korsi/software'


def private(path):
    st = path.lstat()
    if not stat.S_ISDIR(st.st_mode) or st.st_uid != os.getuid() or st.st_mode & 0o022 or path.resolve() != path:
        raise ValueError('library')


@contextmanager
def locked():
    base = data_home()
    base.mkdir(mode=0o700, parents=True, exist_ok=True)
    for path in (base, base / 'korsi', folder()):
        path.mkdir(mode=0o700, exist_ok=True)
        private(path)
    fd = os.open(folder(), os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise ValueError('softwareBusy') from exc
        yield
    finally:
        os.close(fd)


def item_path(key):
    if not isinstance(key, str) or not re.fullmatch('[0-9a-f]{64}', key):
        raise ValueError('library')
    return folder() / key


def menu(key):
    return data_home() / 'applications' / f'org.korsi.AppImage.{key}.desktop'


def desktop(row):
    # Escape both the desktop-entry string layer and Exec field codes. Never
    # interpolate an imported filename into an executable command.
    launcher = str(ROOT / 'korsi')
    if not launcher.replace('\u200c', '').isprintable():
        raise ValueError('library')
    exe = re.sub(r'(["`$\\])', r'\\\1', launcher).replace('\\', '\\\\').replace('%', '%%')
    label = Path(row['name']).stem.strip().replace('\\', '\\\\') or 'AppImage'
    return (f'[Desktop Entry]\nType=Application\nName={label} (AppImage)\n'
            f'Exec="{exe}" software open {row["sha256"]}\nIcon=application-x-executable\n'
            'Terminal=false\nCategories=Utility;\n').encode()


def small_file(path):
    st = path.lstat()
    if not stat.S_ISREG(st.st_mode) or st.st_uid != os.getuid() or st.st_nlink != 1 or st.st_size > 8192:
        raise ValueError('library')
    return path.read_bytes()


def record(key):
    root = item_path(key)
    private(root)
    item = json.loads(small_file(root / 'item.json'))
    if (not isinstance(item, dict) or set(item) != {'name', 'kind', 'bytes', 'sha256'} or item['sha256'] != key
            or item['kind'] not in ('appimage', 'exe', 'msi') or type(item['bytes']) is not int or not 0 < item['bytes'] <= LIMIT
            or not isinstance(item['name'], str) or Path(item['name']).name != item['name']
            or not item['name'].replace('\u200c', '').isprintable()
            or not item['name'].lower().endswith('.' + item['kind'])):
        raise ValueError('library')
    return item


def library():
    entries, skipped = [], 0
    if folder().exists():
        private(folder())
        for path in folder().iterdir():
            if not re.fullmatch('[0-9a-f]{64}', path.name):
                continue
            try:
                entries.append(record(path.name))
            except (OSError, ValueError, RecursionError):
                skipped += 1
    return {'items': sorted(entries, key=lambda r: r['name'].casefold()), 'skipped': skipped}


def add_entry(row, source=None):
    key = row['sha256']
    target = item_path(key)
    image = row['kind'] == 'appimage'
    with locked():
        if target.exists() or target.is_symlink():
            if not image and record(key)['kind'] == row['kind']:
                return target
            raise ValueError('duplicate')
        with tempfile.TemporaryDirectory(dir=folder()) as work:
            temp = Path(work)
            entry = temp / 'entry'
            entry.mkdir(mode=0o700)
            metadata = {k: row[k] for k in ('kind', 'name', 'bytes', 'sha256')}
            (entry / 'item.json').write_text(json.dumps(metadata))
            if image:
                shortcut = menu(key)
                shortcut.parent.mkdir(exist_ok=True)
                private(shortcut.parent)
                source.chmod(0o700)
                source.rename(entry / 'app.AppImage')
                (temp / 'launcher').write_bytes(desktop(row))
                # Link without replacing any existing desktop entry. Roll back
                # the new directory if another program already owns the name.
                entry.rename(target)
                try:
                    os.link(temp / 'launcher', shortcut)
                except OSError as exc:
                    target.rename(entry)
                    raise ValueError('library') from exc
            else:
                (entry / 'prefix').mkdir(mode=0o700)
                entry.rename(target)
    return target


def wine_env(root):
    prefix = root / 'prefix'
    private(prefix)
    env = dict(os.environ, WINEPREFIX=str(prefix))
    env.pop('WINEARCH', None)
    return env


def manage(key, operation, expected=None):
    if packages.restricted() or not os.geteuid():
        raise ValueError('restricted')
    with locked():
        root = item_path(key)
        row = record(key)
        if expected is not None and row != expected:
            raise ValueError('changed')
        if operation == 'uninstaller' and row['kind'] in ('exe', 'msi'):
            sp.Popen([WINE, 'uninstaller'], env=wine_env(root), start_new_session=True,
                     stdin=sp.DEVNULL, stdout=sp.DEVNULL, stderr=sp.DEVNULL)
            return {'started': True}
        if row['kind'] != 'appimage' or operation not in ('open', 'remove'):
            raise ValueError('request')
        image = root / 'app.AppImage'
        if image.lstat().st_nlink != 1 or inspect(str(image))['sha256'] != key:
            raise ValueError('changed')
        if operation == 'open':
            env = os.environ.copy()
            if not os.access('/dev/fuse', os.R_OK | os.W_OK):
                env['APPIMAGE_EXTRACT_AND_RUN'] = '1'
            sp.Popen([str(image)], cwd=Path.home(), env=env, start_new_session=True,
                     stdin=sp.DEVNULL, stdout=sp.DEVNULL, stderr=sp.DEVNULL)
            return {'started': True}
        shortcut = menu(key)
        private(shortcut.parent)
        if small_file(shortcut) != desktop(row) or set(root.iterdir()) != {image, root / 'item.json'}:
            raise ValueError('library')
        shortcut.unlink()
        image.unlink()
        (root / 'item.json').unlink()
        root.rmdir()
    return library()


def terminal(command, env=None):
    result = sp.run([packages.FOOT, '--title=Korsi Software', '--hold', '--', *command],
                    env=env, stdin=sp.DEVNULL, stdout=sp.DEVNULL, stderr=sp.DEVNULL, start_new_session=True)
    if result.returncode:
        raise ValueError('cancelled')


def ubuntu(path, digest):
    # Never redirect an install to a remote engine or silently override a
    # separate Distrobox home to make our temporary file visible there.
    if any(os.getenv(name) for name in ('CONTAINER_HOST', 'CONTAINER_CONNECTION',
                                        'DBX_CONTAINER_CUSTOM_HOME', 'DBX_CONTAINER_HOME_PREFIX')):
        raise ValueError('ubuntu')
    mode = packages.read([PODMAN, 'info', '--format', '{{.Host.Security.Rootless}} {{.Host.ServiceIsRemote}}'],
                         'ubuntu', 15)
    if mode.strip() != 'true false':
        raise ValueError('ubuntu')
    env = dict(os.environ, DBX_CONTAINER_MANAGER='podman', DBX_NON_INTERACTIVE='0')
    status = sp.run([PODMAN, 'container', 'exists', CONTAINER], capture_output=True, timeout=15)
    if status.returncode == 1:
        terminal([BOX, 'create', '--name', CONTAINER, '--image', UBUNTU], env)
    elif status.returncode != 0:
        raise ValueError('ubuntu')
    # A user may already have an unrelated Podman container with this name.
    # Request only the image, manager label and HOME used by --no-workdir.
    fields = ('{{.ImageName}}\n{{.Config.Labels.manager}}'
              '{{range .Config.Env}}{{if eq (printf "%.5s" .) "HOME="}}\n{{.}}{{end}}{{end}}')
    box = packages.read([PODMAN, 'container', 'inspect', '--format', fields, CONTAINER], 'ubuntu', 15)
    if box.splitlines() != [UBUNTU, 'distrobox', 'HOME=' + str(Path.home())]:
        raise ValueError('ubuntu')
    if packages.local_file(str(path), suffix='.deb', limit=LIMIT) != digest:
        raise ValueError('ubuntu')
    # Only the container runs APT. Pass a fixed relative path under the shared
    # home; neither the original filename nor package metadata is shell code.
    relative = './' + str(path.relative_to(Path.home()))
    terminal([BOX, 'enter', '--name', CONTAINER, '--no-workdir', '--', 'sudo', 'apt', 'install', relative], env)


def request(action, body, prefs):
    if action == 'inspect':
        return {'file': inspect(body['path'])}
    if action == 'library':
        return library()
    if not os.geteuid() or packages.restricted() or body.get('approved') is not True:
        raise ValueError('restricted')
    row = body['file']
    kind = row['kind']
    if action == 'manage':
        if prefs['offline'] and body['operation'] == 'uninstaller':
            raise ValueError('offline')
        return manage(row['sha256'], body['operation'], row)
    if action != 'install' or kind not in KINDS:
        raise ValueError('request')
    if kind != 'appimage' and prefs['offline']:
        raise ValueError('offline')
    if not capabilities()['wine' if kind in ('exe', 'msi') else kind]:
        raise ValueError('runtimeMissing')
    base = Path.home() if kind == 'deb' else None
    if kind == 'appimage':
        with locked():
            base = folder()
    with tempfile.TemporaryDirectory(prefix='.korsi-install-', dir=base) as work:
        dest = Path(work) / ('reviewed.' + kind)
        with dest.open('xb') as out:
            if inspect(body['path'], out) != row:
                raise ValueError('changed')
        if kind == 'appimage':
            add_entry(row, dest)
            return library()
        if kind == 'deb':
            ubuntu(dest, row['sha256'])
        elif kind == 'flatpakref':
            terminal([FLATPAK, 'install', '--user', '--from', str(dest)])
        else:
            root = add_entry(row)
            command = [WINE, str(dest)] if kind == 'exe' else [WINE, 'msiexec', '/i', dest.name]
            result = sp.run(command, env=wine_env(root), cwd=work, stdin=sp.DEVNULL,
                            stdout=sp.DEVNULL, stderr=sp.DEVNULL, start_new_session=True)
            if result.returncode:
                raise ValueError('wine')
    # The program or terminal exiting does not prove an installation succeeded.
    return {'finished': True}
