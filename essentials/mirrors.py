"""Fedora 45 mirror checks and scoped DNF5 Metalinks. No system configuration writes."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
import fcntl
import hashlib
from http.client import HTTPException
import json
import os
from pathlib import Path
import re
import subprocess as sp
import sys
import time
from urllib.request import HTTPRedirectHandler, Request, build_opener
from xml.etree import ElementTree as ET


# Use the same Fedora 45 x86-64 release pin as the offline builder. Updates
# change daily, so their current digest must come from Fedora over HTTPS.
RELEASE_HASH = 'b773d5b26da503ff3512dd90059216904a980ae046e77ec3cb6e65aec62a5802'
SOURCES = {
    'iut': ('IR', 'https://repo.iut.ac.ir/repo/fedora/linux'),
    '23m': ('DE', 'https://mirror.23m.com/fedora/linux'),
    'kernel': ('Global', 'https://mirrors.kernel.org/fedora'),
    'princeton': ('US', 'https://mirror.math.princeton.edu/pub/fedora/linux'),
}
PATHS = {'fedora': '/releases/45/Everything/x86_64/os', 'updates': '/updates/45/Everything/x86_64'}
UPDATES = 'https://mirrors.fedoraproject.org/metalink?repo=updates-released-f45&arch=x86_64'
INDEX = '/repodata/repomd.xml'


class NoRedirect(HTTPRedirectHandler):
    # A proxy login or a redirect to a new host isn't a successful mirror test.
    def redirect_request(self, *args):
        return None


def fetch(url, limit):
    req = Request(url, headers={'User-Agent': 'Korsi-Essentials/0.6', 'Accept-Encoding': 'identity'})
    with build_opener(NoRedirect).open(req, timeout=5) as response:
        data = response.read(limit + 1)
        if response.status != 200 or len(data) > limit:
            raise ValueError('response')
        return data


def updates_hash():
    try:
        data = fetch(UPDATES, 512 * 1024)
        if b'<!DOCTYPE' in data.upper():
            return None
        # Do not accept an old checksum listed under <mm0:alternates>.
        node = ET.fromstring(data).find('./{*}files/{*}file[@name="repomd.xml"]')
        if node is not None:
            digest = node.findtext('./{*}verification/{*}hash[@type="sha256"]')
            if digest and re.fullmatch('[0-9a-f]{64}', digest):
                return digest
    except (OSError, HTTPException, ValueError, ET.ParseError, LookupError):
        pass
    return None


def probe(mirror, repo):
    start = time.monotonic()
    try:
        data = fetch(SOURCES[mirror][1] + PATHS[repo] + INDEX, 128 * 1024)
        ms = max(1, round(1000 * (time.monotonic() - start)))
        return hashlib.sha256(data).hexdigest(), ms
    except (OSError, HTTPException, ValueError):
        return None, None


def compare(ids):
    with ThreadPoolExecutor(max_workers=5) as pool:
        current = pool.submit(updates_hash)
        tasks = {(key, repo): pool.submit(probe, key, repo) for key in ids for repo in PATHS}
        expected = {'fedora': RELEASE_HASH, 'updates': current.result()}
        rows = []
        for key in ids:
            country, url = SOURCES[key]
            row = {'id': key, 'country': country, 'host': url.split('/')[2]}
            times = []
            for repo, digest in expected.items():
                actual, ms = tasks[key, repo].result()
                row[repo] = ('offline' if not actual else 'unknown' if not digest else
                             'current' if actual == digest else 'mismatch')
                if row[repo] == 'current':
                    times.append(ms)
            row['ms'] = max(times) if times else None
            rows.append(row)
    # Prefer complete matches, then faster verified metadata responses.
    rows.sort(key=lambda r: (sum(r[k] != 'current' for k in PATHS), r['ms'] or 0))
    return rows, expected


def bounded(ids):
    # A socket timeout doesn't bound DNS lookups or a slow stream. Keep the
    # entire probe in a child so even those cases end within a fixed budget.
    result = sp.run([sys.executable, '-IB', str(Path(__file__).resolve()), *ids],
                    stdin=sp.DEVNULL, capture_output=True, timeout=18, check=True)
    return json.loads(result.stdout)


def metalink(repo, digest, preferred):
    """Keep the checksum in the Metalink DNF consumes, including on fallback."""
    root = ET.Element('metalink', version='3.0', xmlns='http://www.metalinker.org/')
    file = ET.SubElement(ET.SubElement(root, 'files'), 'file', name='repomd.xml')
    ET.SubElement(ET.SubElement(file, 'verification'), 'hash', type='sha256').text = digest
    links = ET.SubElement(file, 'resources')
    fallback = [key for key in SOURCES if key != preferred and key != 'iut']
    for rank, name in enumerate([preferred, *fallback]):
        url = SOURCES[name][1] + PATHS[repo] + INDEX
        ET.SubElement(links, 'url', protocol='https', type='https', preference=str(100 - rank)).text = url
    return ET.tostring(root, encoding='utf-8', xml_declaration=True)


def runtime_folder():
    runtime = Path(os.environ.get('XDG_RUNTIME_DIR', ''))
    if (not runtime.is_absolute() or runtime.resolve() != runtime or runtime.stat().st_uid != os.getuid()
            or runtime.stat().st_mode & 0o077):
        raise ValueError('runtime')
    return runtime / 'korsi-mirrors'


def override(repo, path):
    return [f'--setopt={repo}.baseurl=', f'--setopt={repo}.mirrorlist=', f'--setopt={repo}.metalink={path.as_uri()}']


def cache_choices(preference):
    # DNF5 keys each cache by the Metalink URI. With --cacheonly it needs
    # that same URI even though it never reads the file. A previous refresh
    # may have used Fedora defaults for just one of the two repositories.
    if preference != 'auto':
        try:
            folder = runtime_folder()
        except (OSError, ValueError):
            pass
        else:
            base = override('fedora', folder / 'fedora.xml')
            updates = override('updates', folder / 'updates.xml')
            yield base + updates
            yield base
            yield updates
    yield []


@contextmanager
def routing(preference, offline):
    """Select a mirror for this invocation only. Preserve any hand-edited .repo files."""
    routes = dict.fromkeys(PATHS, 'cache' if offline else 'auto')
    if offline or preference == 'auto':
        yield [], routes
        return
    try:
        rows, hashes = bounded([preference])
    except sp.SubprocessError:
        yield [], routes
        return
    if not any(rows[0][repo] == 'current' for repo in PATHS):
        yield [], routes
        return
    # DNF hashes the Metalink URL into its cache path. Random file names would
    # download and retain another full copy of the index on every search.
    folder = runtime_folder()
    folder.mkdir(mode=0o700, exist_ok=True)
    lock = os.open(folder, os.O_DIRECTORY | os.O_NOFOLLOW)
    created = []
    try:
        if os.fstat(lock).st_uid != os.getuid() or os.fstat(lock).st_mode & 0o077:
            raise ValueError('runtime')
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise ValueError('busy') from exc
        options = []
        for repo in PATHS:
            if rows[0][repo] != 'current':
                continue
            path = folder / (repo + '.xml')
            path.unlink(missing_ok=True)
            with path.open('xb') as f:
                created.append(path)
                f.write(metalink(repo, hashes[repo], preference))
            # Keep both trust checks: Metalink for repomd, RPM signatures for packages.
            options += override(repo, path)
            routes[repo] = preference
        yield options, routes
    finally:
        for path in created:
            path.unlink(missing_ok=True)
        os.close(lock)


if __name__ == '__main__':
    requested = list(dict.fromkeys(sys.argv[1:]))
    if not requested or any(key not in SOURCES for key in requested):
        sys.exit(2)
    print(json.dumps(compare(requested)))
