"""Read Fedora package metadata and hand the final, interactive transaction to DNF5."""
from collections import namedtuple
import hashlib
import os
from pathlib import Path
import re
import stat
import subprocess as sp
import tempfile

import mirrors


DNF = '/usr/bin/dnf5'
RPM = '/usr/bin/rpm'
KEYS = '/usr/bin/rpmkeys'
FOOT = '/usr/bin/foot'
SUDO = '/usr/bin/sudo'
QUERY = '%{name}\t%{arch}\t%{evr}\t%{repoid}\t%{downloadsize}\t%{installsize}\n'
Build = namedtuple('Build', 'arch repo version download detail')
NAME = re.compile(r'[A-Za-z0-9][A-Za-z0-9+._-]{0,127}')
VERSION = re.compile(r'[A-Za-z0-9+._:~^-]{1,256}')
ARCHES = ('x86_64', 'noarch')
UBUNTU_TOOLS = ('distrobox', 'podman')
MAX_LOCAL = 1024 ** 3


def restricted():
    return os.environ.get('KORSI_SAFE') == '1' or (
        bool(os.environ.get('KORSI_SESSION_DIR')) and os.environ.get('KORSI_DEVICES') != '1')


def can_apply():
    return (not restricted() and bool(os.environ.get('WAYLAND_DISPLAY'))
            and all(os.access(p, os.X_OK) for p in (FOOT, SUDO)))


def checked_name(value):
    if not isinstance(value, str) or not NAME.fullmatch(value) or value.lower().endswith('.rpm'):
        raise ValueError('name')
    return value


def read(command, error, timeout=105):
    result = sp.run(command, stdin=sp.DEVNULL, capture_output=True, text=True,
                    env=dict(os.environ, LC_ALL='C.UTF-8'), timeout=timeout)
    if result.returncode or len(result.stdout) > 4 * 1024 * 1024:
        raise ValueError(error)
    return result.stdout


def options(routes, offline, local=False):
    # Only the two stock repositories are in scope. Do not run third-party
    # plugins, count installations or inherit a global assume-yes setting.
    args = [DNF, '--no-plugins', '--setopt=assumeyes=False', '--setopt=defaultyes=False',
            '--setopt=install_weak_deps=False', '--setopt=localpkg_gpgcheck=True',
            '--setopt=*.pkg_gpgcheck=True', '--setopt=*.sslverify=True', '--setopt=*.countme=False']
    if local:
        return args + ['--disable-repo=*']
    args += ['--repo=fedora', '--repo=updates', '--setopt=*.skip_if_unavailable=False', *routes]
    if routes and not offline:
        args.append('--refresh')
    return args + (['--cacheonly'] if offline else [])


def latest_by_name(lines, *, summaries=False):
    """Select one complete DNF5 record per name for both browsing and review."""
    rows, alternatives = {}, {}
    for line in lines:
        fields = line.split('\t', 5)
        if len(fields) != 6:
            raise ValueError('metadata')
        name, arch, version, repo, download, detail = fields
        checked_name(name)
        if (arch not in ARCHES or repo not in ('fedora', 'updates') or not VERSION.fullmatch(version)
                or not re.fullmatch('[0-9]{1,15}', download)):
            raise ValueError('metadata')
        if summaries:
            detail = ' '.join(detail.split())[:300]
            if not detail.isprintable():
                raise ValueError('metadata')
        elif not re.fullmatch('[0-9]{1,15}', detail):
            raise ValueError('metadata')
        row = Build(arch, repo, version, download, detail)
        if name not in rows:
            rows[name] = row
        else:
            # --latest-limit=1 applies per architecture. A release package
            # may switch architectures in updates. There are two repos.
            extra = alternatives.setdefault(name, [])
            if len(extra) >= 3:
                raise ValueError('metadata')
            extra.append(row)

    # Batch only collisions through RPM. Keep the old architecture/repo
    # preference as a deterministic tie-breaker for equivalent versions.
    while alternatives:
        candidates = {name: extra.pop() for name, extra in alternatives.items()}
        changes = version_changes((row.version, [rows[name].version]) for name, row in candidates.items())
        for (name, row), change in zip(candidates.items(), changes):
            if change == 'upgrade' or (change == 'installed' and row < rows[name]):
                rows[name] = row
            if not alternatives[name]:
                del alternatives[name]
    return rows


def query(args, name=None, refresh=False, offline=False):
    cmd = [*args, '-q']
    if refresh and not offline and '--refresh' not in args:
        cmd.append('--refresh')
    cmd += ['repoquery', '--latest-limit=1', '--arch=x86_64,noarch', '--qf', QUERY]
    names = UBUNTU_TOOLS if name == UBUNTU_TOOLS else (checked_name(name),) if name is not None else ()
    cmd += ['--', *names] if names else ['--upgrades']
    rows = latest_by_name(read(cmd, 'cache' if offline else 'repository').splitlines())
    if names and not set(names) <= rows.keys():
        raise ValueError('missing')
    return [dict(name=pkg, arch=rows[pkg].arch, version=rows[pkg].version, repo=rows[pkg].repo,
                 download=int(rows[pkg].download), size=int(rows[pkg].detail))
            for pkg in sorted(names or rows, key=lambda n: (n.lower(), n))]


def catalog(prefs, overrides, name):
    if not prefs['offline']:
        return query(options(overrides, False), name, refresh=name is None)
    return cached_catalog(prefs['mirror'], name)[1]


def cached_catalog(mirror, name):
    for choice in mirrors.cache_choices(mirror):
        args = options(choice, True)
        try:
            return args, query(args, name, offline=True)
        except ValueError as exc:
            if str(exc) != 'cache':
                raise
    raise ValueError('cache')


def local_file(value, copy=None, *, suffix='.rpm', limit=MAX_LOCAL, header=None):
    # A Persian half-space (ZWNJ) is part of normal spelling. Keep it intact
    # while excluding other invisible controls in the path shown for review.
    if (not isinstance(value, str) or not value.startswith('/') or value.startswith('//')
            or not value.lower().endswith(suffix) or not value.replace('\u200c', '').isprintable()
            or len(value.encode()) > 4096):
        raise ValueError('path')
    path = Path(value)
    try:
        if path.resolve(strict=True) != path or not stat.S_ISREG(path.lstat().st_mode):
            raise ValueError('path')
        fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)
    except (OSError, RuntimeError) as exc:
        raise ValueError('path') from exc
    with os.fdopen(fd, 'rb') as f:
        info = os.fstat(f.fileno())
        if not stat.S_ISREG(info.st_mode) or not 0 < info.st_size <= limit:
            raise ValueError('path')
        if header is not None:
            header(f, info.st_size)
            f.seek(0)
        digest = hashlib.sha256()
        for block in iter(lambda: f.read(1024 * 1024), b''):
            digest.update(block)
            if copy:
                copy.write(block)
            if f.tell() > limit:
                raise ValueError('path')
        def identity(s):
            return (s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns)
        try:
            current = path.lstat()
        except OSError as exc:
            raise ValueError('changed') from exc
        if identity(info) != identity(os.fstat(f.fileno())) or identity(info) != identity(current):
            raise ValueError('changed')
    return digest.hexdigest()


def inspect_rpm(path):
    checksum = local_file(path)
    read([KEYS, '--define', '_pkgverify_level all', '-K', '--', path], 'signature', 45)
    header = read([RPM, '-qp', '--qf', '%{NAME}\t%{ARCH}\t%{EVR}\t%{LONGSIZE}\t%{SOURCEPACKAGE}',
                   '--', path], 'metadata', 30)
    fields = header.split('\t')
    if len(fields) != 5:
        raise ValueError('metadata')
    name, arch, evr, size, source = fields
    if arch not in ARCHES or not VERSION.fullmatch(evr) or not size.isdecimal() or source != '(none)':
        raise ValueError('metadata')
    return {'name': checked_name(name), 'arch': arch, 'version': evr, 'repo': 'local',
            'download': 0, 'size': int(size), 'sha256': checksum}


def installed(package, *, exact=False):
    return installed_updates([package], exact=exact)[package['name'] + '.' + package['arch']]


def installed_updates(rows, *, exact=False):
    # One rpmdb read for the whole update list, even after months offline.
    # A package can move between noarch and x86_64. Include both during
    # review, but only the exact requested arch proves the install completed.
    def key(name, arch):
        return name + '.' + arch if exact else name

    versions = {key(p['name'], p['arch']): [] for p in rows}
    if versions:
        # With -qa an absent name is an empty successful result. A database
        # error must stop a review, never make an upgrade look like an install.
        command = [RPM, '-qa', '--qf', '%{NAME}.%{ARCH}\\t%{EVR}\\n']
        if len(rows) == 1:
            command += ['--', checked_name(rows[0]['name'])]
        lines = read(command, 'metadata', 30)
        for line in lines.splitlines():
            package, _, version = line.partition('\t')
            name, _, arch = package.rpartition('.')
            if not name or not arch or not version:
                raise ValueError('metadata')
            target = key(name, arch)
            if arch in ARCHES and target in versions:
                if not VERSION.fullmatch(version):
                    raise ValueError('metadata')
                versions[target].append(version)
    return {p['name'] + '.' + p['arch']: sorted(versions[key(p['name'], p['arch'])]) for p in rows}


def version_changes(candidates):
    """Classify each (candidate EVR, installed EVRs) pair in the original order."""
    # Use RPM's epoch/version/release ordering, including ~ and ^. Compare
    # updates in batches instead of launching a process for every package.
    # 64 comparisons of two 256-byte EVRs fit in one Linux argument.
    result, batch = [], []

    def flush():
        if not batch:
            return
        expressions = ' '.join(expr for _, expr in batch)
        order = read([RPM, '--eval', expressions], 'metadata', 10).split()
        if len(order) != len(batch) or not set(order) <= {'-1', '0', '1'}:
            raise ValueError('metadata')
        for (index, _), comparison in zip(batch, order):
            if comparison == '0':
                result[index] = 'installed'
            elif comparison == '-1' and result[index] != 'installed':
                result[index] = 'older'
        batch.clear()

    for index, (version, current) in enumerate(candidates):
        # Never pass macro syntax, quoting or escapes to RPM's parser.
        if len(current) > 64 or not all(isinstance(v, str) and VERSION.fullmatch(v) for v in [version, *current]):
            raise ValueError('metadata')
        if not current or version in current:
            result.append('installed' if current else 'install')
            continue
        result.append('upgrade')
        for v in current:
            batch.append((index, f'%[v"{version}" > v"{v}" ? 1 : (v"{version}" == v"{v}" ? 0 : -1)]'))
            if len(batch) == 64:
                flush()
    flush()
    return result


def change(version, current):
    return version_changes([(version, current)])[0]


def review(row):
    current = installed(row)
    return {'package': row, 'installed': current, 'change': change(row['version'], current)}


def package_spec(row):
    # Call only after matching the complete reviewed record against DNF5.
    return f"{row['name']}-{row['version']}.{row['arch']}"


def transaction_command(args, operation, target):
    if operation not in ('install', 'upgrade'):
        raise ValueError('request')
    flags = ['--no-allow-downgrade'] if operation == 'install' else []
    targets = target if isinstance(target, tuple) else (target,)
    return [*args, operation, *flags, '--', *targets]


def confirm(args, operation, target):
    if not can_apply():
        raise ValueError('terminal')
    # The terminal owns the TTY. Neither passwords nor automatic answers pass
    # through the shell UI. DNF resolves dependencies and asks its own question.
    command = [FOOT, '--title=Korsi · DNF5', '--hold', '--', SUDO, '--', *transaction_command(args, operation, target)]
    result = sp.run(command, stdin=sp.DEVNULL, stdout=sp.DEVNULL, stderr=sp.DEVNULL,
                    start_new_session=True)
    if result.returncode:
        raise ValueError('cancelled')


def reviewed_operation(kind, selected, reviewed):
    # The same operation could now update a different installed version, or
    # an install could have become an upgrade while the review was open.
    current = installed(selected)
    if current != reviewed or (kind == 'upgrade' and not current):
        raise ValueError('changed')
    # DNF5 can still downgrade an explicitly supplied local file with
    # install --no-allow-downgrade. Recompute this independently of the UI.
    operation = change(selected['version'], current)
    if operation == 'older':
        raise ValueError('downgrade')
    if operation == 'installed':
        raise ValueError('changed')
    return operation


def transaction(args, kind, target, selected, reviewed, companion=None):
    operation = reviewed_operation(kind, selected, reviewed)
    if companion:
        reviewed_operation('install', companion, [])
    confirm(args, operation, target)
    # A closed terminal is not proof of an install. Only claim presence if
    # the exact version we reviewed is now in the system RPM database.
    try:
        return {'present': selected['version'] in installed(selected, exact=True)
                and (not companion or companion['version'] in installed(companion, exact=True))}
    except (OSError, ValueError, sp.TimeoutExpired):
        return {'present': False}


def proposal(result, operation):
    # DNF5 on Fedora 45 has no JSON output for transactions. Require the
    # complete C-locale summary AND the expected refusal. An error also exits 1.
    if result.returncode != 1 or len(result.stdout) + len(result.stderr) > 4 * 1024 * 1024:
        raise ValueError('estimate')
    parts = result.stdout.rstrip().split('\nTransaction Summary:\n')
    if len(parts) != 2:
        raise ValueError('estimate')
    counts = {}
    for line in parts[1].splitlines():
        item = re.fullmatch(r' +(Installing|Upgrading|Replacing): +([1-9][0-9]{0,5}) packages?', line)
        if not item or item[1] in counts:
            raise ValueError('estimate')
        counts[item[1]] = int(item[2])
    if {'install': 'Installing', 'upgrade': 'Upgrading'}.get(operation) not in counts:
        raise ValueError('estimate')
    size = r'[0-9]{1,4} (?:B|KiB|MiB|GiB|TiB)'
    totals = re.fullmatch(
        r'Updating and loading repositories:\nRepositories loaded\.\n'
        rf'Total size of inbound packages is (?P<inbound>{size})\. Need to download (?P<download>{size})\.\n'
        rf'After this operation, (?P<disk>{size}) (?P<change>extra will be used|will be freed) '
        rf'\(install {size}, remove {size}\)\.\nOperation aborted by the user\.\n?', result.stderr)
    if not totals:
        raise ValueError('estimate')

    def amount(key):
        value, unit = totals[key].split()
        if int(value) > 1024:
            raise ValueError('estimate')
        return int(value) * 1024 ** ('B', 'KiB', 'MiB', 'GiB', 'TiB').index(unit)

    # The user and root caches can differ. Quote all incoming RPMs before
    # cache savings, and exclude outgoing versions from the package count.
    inbound, disk = amount('inbound'), amount('disk')
    if not inbound or amount('download') > inbound:
        raise ValueError('estimate')
    return {'count': counts.get('Installing', 0) + counts.get('Upgrading', 0), 'bytes': inbound,
            'disk': -disk if totals['change'] == 'will be freed' else disk}


def lookup_for(body):
    name = checked_name(body['package']['name'])
    if body.get('companion') is not None:
        if (body['kind'] != 'install' or body['installed'] != []
                or (name, body['companion']['name']) != UBUNTU_TOOLS):
            raise ValueError('request')
        return UBUNTU_TOOLS
    return name if body['kind'] == 'install' else None


def reviewed_target(body, rows):
    selected, companion = body['package'], body.get('companion')
    if selected not in rows or (companion is not None and companion not in rows):
        raise ValueError('changed')
    if companion is None:
        return package_spec(selected)
    return package_spec(selected), package_spec(companion)


def estimate(body, prefs):
    kind, selected = body['kind'], body['package']
    if not os.geteuid() or kind not in ('install', 'upgrade') or 'approved' in body:
        raise ValueError('request')
    lookup = lookup_for(body)
    routes = body['routes']
    if not isinstance(routes, dict) or routes.keys() != mirrors.PATHS.keys():
        raise ValueError('changed')
    if prefs['offline']:
        if routes != dict.fromkeys(mirrors.PATHS, 'cache'):
            raise ValueError('changed')
        args, rows = cached_catalog(prefs['mirror'], lookup)
    else:
        # Reconstruct only the reviewed Metalink URIs. Never probe a mirror
        # or recreate a Metalink to estimate a transaction, even when online.
        overrides = []
        for repo in mirrors.PATHS:
            if routes[repo] == 'auto':
                continue
            if routes[repo] != prefs['mirror']:
                raise ValueError('changed')
            overrides.extend(mirrors.override(repo, mirrors.runtime_folder() / (repo + '.xml')))
        args = options(overrides, True)
        rows = query(args, lookup, offline=True)
    target = reviewed_target(body, rows)
    operation = reviewed_operation(kind, selected, body['installed'])
    companion = body.get('companion')
    if companion:
        reviewed_operation('install', companion, [])
    cmd = transaction_command([*args, '--assumeno'], operation, target)
    result = sp.run(cmd, stdin=sp.DEVNULL, capture_output=True, text=True, timeout=90,
                    env=dict(os.environ, LC_ALL='C.UTF-8'))
    # Building a solver cache can take a while. Discard the proposal if a
    # different transaction has since changed the selected package.
    if installed(selected) != body['installed'] or (companion and installed(companion)):
        raise ValueError('changed')
    return proposal(result, operation)


def request(action, body, prefs):
    offline = prefs['offline']
    if action == 'estimate':
        return estimate(body, prefs)
    if action == 'local':
        return review(inspect_rpm(body['path']))
    if action == 'apply':
        if body.get('approved') is not True:
            raise ValueError('approval')
        kind, selected = body['kind'], body['package']
        if kind == 'local':
            if body.get('companion') is not None:
                raise ValueError('request')
            # Hand DNF a private copy of exactly the reviewed bytes. Check it
            # again with the host trust store. Local mode never fetches deps.
            with tempfile.TemporaryDirectory(prefix='korsi-rpm-') as folder:
                dest = Path(folder) / 'reviewed.rpm'
                with dest.open('xb') as copy:
                    digest = local_file(body['path'], copy)
                if digest != selected['sha256'] or inspect_rpm(str(dest)) != selected:
                    raise ValueError('changed')
                return transaction(options([], True, True), 'install', str(dest), selected, body.get('installed'))
        if kind not in ('install', 'upgrade') or offline:
            raise ValueError('offline' if offline else 'request')
        lookup = lookup_for(body)
    with mirrors.routing(prefs['mirror'], offline) as (overrides, routes):
        if action == 'details':
            # Distrobox also accepts Docker. Korsi uses rootless Podman,
            # so request both exact packages together on a clean system.
            if body.get('ubuntu') is True:
                if body['name'] != 'distrobox':
                    raise ValueError('request')
                rows = catalog(prefs, overrides, UBUNTU_TOOLS)
                box, engine = [next(r for r in rows if r['name'] == name) for name in UBUNTU_TOOLS]
                if installed(box) or installed(engine):
                    raise ValueError('changed')
                return {'package': box, 'companion': engine, 'installed': [], 'change': 'install', 'routes': routes}
            row = catalog(prefs, overrides, checked_name(body['name']))[0]
            return {**review(row), 'routes': routes}
        if action == 'updates':
            rows = catalog(prefs, overrides, None)
            current = installed_updates(rows)
            changes = version_changes((p['version'], current[p['name'] + '.' + p['arch']]) for p in rows)
            return {'updates': rows, 'changes': changes, 'installed': current, 'routes': routes}
        if action != 'apply':
            raise ValueError('request')
        if body['routes'] != routes:
            raise ValueError('changed')
        args = options(overrides, False)
        candidates = query(args, lookup)
        target = reviewed_target(body, candidates)
        return transaction(args, kind, target, selected, body.get('installed'), body.get('companion'))
