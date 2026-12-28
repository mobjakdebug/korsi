"""Local, paged Software search. Only an explicit bridge refresh can start DNF5."""
import gzip
import io
from functools import lru_cache
from itertools import chain, islice
import json
import os
from pathlib import Path
import re
import stat
import sys
import zlib


SEED = Path(__file__).with_name('fedora45.txt.gz')
RELEASE = {'total': 67222, 'date': '', 'routes': {}}
LIMIT = 32 * 1024 * 1024
PAGE = 24
NAME = re.compile(r'[A-Za-z0-9][A-Za-z0-9+._-]{0,127}')
READ_ERRORS = (ValueError, OSError, EOFError, zlib.error, RecursionError)


def location():
    base = Path(os.environ.get('XDG_CACHE_HOME', ''))
    if not base.is_absolute():
        base = Path.home() / '.cache'
    return base / 'korsi' / 'fedora45-v1.tsv.gz'


def snapshot(header_only=False):
    # The header and records belong to one atomic replacement. Cache data is
    # for display only; never build a transaction from a search result.
    path = location()
    if path.parent.is_symlink():
        raise ValueError('cache')
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, 'rb') as raw:
        s = os.fstat(fd)
        if not stat.S_ISREG(s.st_mode) or s.st_uid != os.getuid() or s.st_size > LIMIT:
            raise ValueError('cache')
        with gzip.GzipFile(fileobj=raw, mode='rb') as src:
            meta = json.loads(src.readline(512))
            if (not isinstance(meta, dict) or type(meta.get('total')) is not int or not 0 < meta['total'] <= 250000
                    or not isinstance(meta.get('date'), str) or not re.fullmatch(r'\d{4}-\d\d-\d\d', meta['date'])
                    or not isinstance(meta.get('routes'), dict) or meta['routes'].keys() != {'fedora', 'updates'}
                    or any(not isinstance(v, str) or not re.fullmatch('[a-z0-9]{1,24}', v) for v in meta['routes'].values())):
                raise ValueError('cache')
            if header_only:
                return meta
            data = src.read(LIMIT + 1)
            if len(data) > LIMIT or data.count(b'\n') != meta['total'] or not data.endswith(b'\n'):
                raise ValueError('cache')
            return data, meta


def info():
    if os.getenv('KORSI_SAFE') != '1':
        try:
            return snapshot(True)
        except READ_ERRORS:
            pass
    return RELEASE


def parse(data):
    import packages
    rows = {}
    if not data or len(data) > LIMIT or not data.endswith(b'\n'):
        raise ValueError('metadata')
    for line in io.BytesIO(data):
        fields = line[:-1].decode().split('\t', 5)
        if len(fields) != 6:
            raise ValueError('metadata')
        name, arch, version, repo, size, summary = fields
        packages.checked_name(name)
        if (arch not in packages.ARCHES or not packages.VERSION.fullmatch(version)
                or repo not in ('fedora', 'updates') or not re.fullmatch('[0-9]{1,15}', size)):
            raise ValueError('metadata')
        summary = ' '.join(summary.split())[:300]
        if not summary.isprintable():
            raise ValueError('metadata')
        # Match packages.query's order when both noarch and x86_64 exist.
        row = (arch, repo, version, size, summary)
        if name not in rows or row[:2] < rows[name][:2]:
            rows[name] = row
    if len(rows) > 250000:
        raise ValueError('metadata')
    return rows


def publish(rows, routes, check):
    from datetime import date
    import tempfile
    path = location()
    folder = path.parent
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    if folder.is_symlink() or folder.stat().st_uid != os.getuid() or folder.stat().st_mode & 0o022:
        raise ValueError('indexWrite')
    meta = {'date': date.today().isoformat(), 'routes': routes, 'total': len(rows)}
    with tempfile.TemporaryDirectory(dir=folder) as temp:
        pending = Path(temp) / 'packages'
        with pending.open('xb') as raw:
            os.fchmod(raw.fileno(), 0o600)
            with gzip.GzipFile(fileobj=raw, mode='wb', compresslevel=3) as dest:
                dest.write(json.dumps(meta).encode() + b'\n')
                for name in sorted(rows, key=lambda n: (n.lower(), n)):
                    arch, repo, version, size, summary = rows[name]
                    dest.write(f'{name}\t{summary}\t{version}\t{arch}\t{repo}\t{size}\n'.encode())
            raw.flush()
            os.fsync(raw.fileno())
        check()
        pending.replace(path)
    return meta


def refresh(prefs, check):
    import subprocess as sp
    import mirrors
    import packages
    offline = prefs['offline']
    with mirrors.routing(prefs['mirror'], offline) as (overrides, routes):
        choices = mirrors.cache_choices(prefs['mirror']) if offline else [overrides]
        for choice in choices:
            args = packages.options(choice, offline)
            if not offline and '--refresh' not in args:
                args.append('--refresh')
            args += ['-q', 'repoquery', '--available', '--latest-limit=1', '--arch=x86_64,noarch', '--qf',
                     '%{name}\t%{arch}\t%{evr}\t%{repoid}\t%{downloadsize}\t%{summary}\n']
            result = sp.run(args, stdin=sp.DEVNULL, capture_output=True, timeout=120,
                            env=dict(os.environ, LC_ALL='C.UTF-8'))
            if result.returncode == 0:
                rows = parse(result.stdout)
                break
        else:
            raise ValueError('cache' if offline else 'repository')
    try:
        return publish(rows, routes, check)
    except OSError as exc:
        raise ValueError('indexWrite') from exc


def card(line, detailed):
    fields = line.decode().split('\t')
    if len(fields) != (6 if detailed else 1) or not NAME.fullmatch(fields[0]) or fields[0].lower().endswith('.rpm'):
        raise ValueError('cache')
    if not detailed:
        return {'id': fields[0]}
    name, summary, version, arch, repo, size = fields
    if (not summary.isprintable() or len(summary) > 300 or not re.fullmatch(r'[A-Za-z0-9+._:~^-]{1,256}', version)
            or arch not in ('noarch', 'x86_64') or repo not in ('fedora', 'updates') or not re.fullmatch('[0-9]{1,15}', size)):
        raise ValueError('cache')
    return {'id': name, 'summary': summary, 'version': version, 'arch': arch, 'repo': repo, 'bytes': int(size)}


def page(data, meta, terms, offset, exclude, lower):
    # Rank exact names, prefixes, other names and descriptions separately.
    # Count the entire result but decode only the requested page for Qt.
    detailed = bool(meta['date'])
    if not terms and not exclude:
        found = [card(line[:-1], detailed) for line in islice(io.BytesIO(data), offset, offset + PAGE)]
        return {'index': meta, 'count': meta['total'], 'rows': found}
    groups = [[], [], [], []]
    counts = [0] * 4
    # Use a byte search to skip non-matching records in bulk. The ASCII
    # package name and the summary are searchable; version and size are not.
    first = terms[0] if terms else b''
    rest = terms[1:]
    cursor = 0
    while cursor < len(data):
        match = lower.find(first, cursor)
        if match < 0:
            break
        start = lower.rfind(b'\n', 0, match) + 1
        end = lower.index(b'\n', match)
        cursor = end + 1
        name_end = lower.index(b'\t', start, end) if detailed else end
        if exclude and data[start:name_end] in exclude:
            continue
        if match < name_end and (not rest or all(lower.find(t, start, name_end) >= 0 for t in rest)):
            rank = 2 if match != start else 0 if name_end == start + len(first) else 1
        elif detailed:
            summary_end = lower.index(b'\t', name_end + 1, end)
            if match >= summary_end or (rest and any(lower.find(t, start, summary_end) < 0 for t in rest)):
                continue
            rank = 3
        else:
            continue
        counts[rank] += 1
        if len(groups[rank]) < offset + PAGE:
            groups[rank].append(data[start:end])
    found = [card(line, detailed) for line in islice(chain(*groups), offset, offset + PAGE)]
    return {'index': meta, 'count': sum(counts), 'rows': found}


@lru_cache(maxsize=1)
def index(path, stamp):
    # Reuse just one expanded snapshot while typing. An atomic refresh, a
    # replacement from another window or a cache deletion changes the key.
    if path == SEED:
        data, meta = gzip.decompress(SEED.read_bytes()), RELEASE
    else:
        data, meta = snapshot()
    return data, meta, data.lower()


def search(request):
    query, offset, omit = request['query'], request['offset'], request['omit']
    if (not isinstance(query, str) or len(query) > 128 or type(offset) is not int or not 0 <= offset <= 250000
            or not isinstance(omit, list) or len(omit) > 128 or any(not isinstance(n, str) or not NAME.fullmatch(n) for n in omit)):
        raise ValueError('request')
    terms = query.strip().lower().encode().split()
    excluded = {n.encode() for n in omit}
    if os.getenv('KORSI_SAFE') != '1':
        try:
            path = location()
            s = path.lstat()
            data, meta, lower = index(path, (s.st_dev, s.st_ino, s.st_size, s.st_ctime_ns))
            return page(data, meta, terms, offset, excluded, lower)
        except READ_ERRORS:
            pass
    data, meta, lower = index(SEED, None)
    return page(data, meta, terms, offset, excluded, lower)


def reply(raw):
    try:
        if len(raw) > 16384:
            raise ValueError('request')
        return json.dumps(search(json.loads(raw)), separators=(',', ':'))
    except (*READ_ERRORS, TypeError, KeyError):
        return '{"error":"catalog"}'


if __name__ == '__main__':
    if os.geteuid() == 0 or len(sys.argv) != 2:
        sys.exit(1)
    if sys.argv[1] == '--stream':
        while line := sys.stdin.buffer.readline(16385):
            if not line.endswith(b'\n'):
                break
            print(reply(line), flush=True)
    else:
        print(reply(sys.argv[1]))
