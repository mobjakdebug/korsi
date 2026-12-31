"""Check the offline installation, inspect startup, measure filesystems or sample Linux idle memory and CPU."""
import argparse
from datetime import datetime, timezone
import grp
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import re
import statistics
import subprocess as sp
import tempfile
import time


CPU_FIELDS = ('user', 'nice', 'system', 'idle', 'iowait', 'irq', 'softirq', 'steal')
MEMORY_FIELDS = ('MemTotal', 'MemAvailable', 'SwapTotal', 'SwapFree')
# Device, filesystem type and filesystem root recorded on the installed Fedora VM.
LAB_LAYOUT = {'/': ('/dev/vda3', 'btrfs', '/root'), '/home': ('/dev/vda3', 'btrfs', '/home'),
              '/boot': ('/dev/vda2', 'ext4', '/'), '/boot/efi': ('/dev/vda1', 'vfat', '/')}
BOOT_DEVICES = ('dev-vda1.device', 'dev-vda2.device', 'dev-vda3.device', 'dev-zram0.device')
BOOT_UNITS = ('systemd-hwdb-update.service', 'systemd-sysusers.service', 'systemd-tmpfiles-setup-dev.service',
              'systemd-udev-trigger.service', 'systemd-udevd.service', *BOOT_DEVICES, 'dev-zram0.swap',
              'boot.mount', 'boot-efi.mount', 'home.mount', 'emergency.target', 'systemd-resolved.service',
              'getty@tty1.service', 'serial-getty@ttyS0.service', 'multi-user.target')


def inventory(expected, *, kernel):
    """Repeat the Kickstart comparison on the running system, preserving duplicate rows."""
    if not re.fullmatch(r'[0-9a-f]{64}', expected):
        raise ValueError('Supply the SHA-256 of packages.txt from the host')
    raw = sp.check_output(['/usr/bin/rpm', '-qa', '--qf', '%{NAME}.%{ARCH} %{EVR}\n'],
                          env=dict(os.environ, LC_ALL='C'), timeout=120)
    rows = sorted(line for line in raw.splitlines() if not line.startswith(b'gpg-pubkey.'))
    actual = hashlib.sha256(b''.join(row + b'\n' for row in rows)).hexdigest()
    if not rows or actual != expected:
        raise ValueError(f'Installed inventory differs: {len(rows)} records, SHA-256 {actual}')
    # A fresh lab image ships one Fedora kernel. Its uname release omits the
    # RPM epoch and includes the architecture. Keep epochs in the digest above.
    for name in ('kernel-core', 'kernel-modules-core', 'kernel-modules', 'kernel-modules-extra'):
        prefix = f'{name}.x86_64 '.encode()
        versions = [row.removeprefix(prefix) for row in rows if row.startswith(prefix)]
        if len(versions) != 1:
            raise ValueError(f'Expected one {name}.x86_64 in the installation inventory')
        version = re.fullmatch(rb'(?:[0-9]+:)?([^:\s]+-[^:\s]+)', versions[0])
        if not version or version[1] + b'.x86_64' != kernel.encode():
            raise ValueError(f'Running kernel does not match {name}.x86_64')
    return {'count': len(rows), 'sha256': actual}


def storage(*, check_layout=False):
    """Count each mounted device once for the lab's single-disk UEFI layout."""
    devices = {}
    for path, layout in LAB_LAYOUT.items():
        # Keep SOURCE shared for accounting; FSROOT distinguishes the subvolumes.
        raw = sp.check_output(['findmnt', '--json', '--bytes', '--nofsroot', '--target', path,
                               '--output', 'SOURCE,TARGET,FSTYPE,FSROOT,SIZE,USED,AVAIL'], timeout=15)
        row, = json.loads(raw)['filesystems']
        device = row['source']
        if not device or not device.startswith('/dev/') or not row['fstype']:
            raise ValueError(f'Expected an installed filesystem at {path}')
        if path == '/boot/efi' and row['target'] != path:
            raise ValueError('Mount the EFI system partition at /boot/efi before measuring')
        # --target can report a parent mount. That is useful for --storage only.
        if check_layout and (row['target'] != path or (device, row['fstype'], row.get('fsroot')) != layout):
            raise ValueError(f'Unexpected installation filesystem at {path}')
        if not all(type(row[k]) is int and row[k] >= 0 for k in ('size', 'used', 'avail')):
            raise ValueError(f'Missing filesystem statistics at {path}')
        if device not in devices:
            devices[device] = {'source': device, 'fstype': row['fstype'], 'paths': [],
                               'size_bytes': row['size'], 'used_bytes': row['used'],
                               'available_bytes': row['avail']}
        measured = devices[device]
        if (row['fstype'], row['size']) != (measured['fstype'], measured['size_bytes']):
            raise ValueError(f'Inconsistent filesystem statistics for {device}')
        measured['paths'].append(path)
    return {'filesystems': list(devices.values()),
            'used_bytes': sum(device['used_bytes'] for device in devices.values())}


def preservation(disk):
    """Check the unselected VM disk using cached properties, mount information and sysfs."""
    sequence = (disk / 'diskseq').read_bytes().strip()
    # Restrict property lookup to udev. Never mount the filesystem or probe its contents.
    columns = 'NAME,TYPE,SERIAL,SIZE,RO,PTTYPE,FSTYPE,LABEL,MOUNTPOINTS,DISK-SEQ'
    raw = sp.check_output(['/usr/bin/lsblk', '--json', '--bytes', '--tree', '--properties-by', 'udev',
                           '--output', columns], env={'LC_ALL': 'C'}, timeout=15)
    data = json.loads(raw)
    rows = data.get('blockdevices') if isinstance(data, dict) else None
    if not isinstance(rows, list) or not all(isinstance(row, dict) for row in rows):
        raise ValueError('Invalid lab disk list')
    matches = [row for row in rows if row.get('name') in ('vdb', 'vdb1') or row.get('serial') == 'KORSI-KEEP']
    if len(matches) != 1:
        raise ValueError('Expected one preservation disk')
    keep = matches[0]
    children = keep.get('children')
    expected = dict(name='vdb', type='disk', serial='KORSI-KEEP', size=512 * 1024**2,
                    pttype='gpt', fstype=None, label=None)
    if (not all(key in keep and keep[key] == value for key, value in expected.items())
            or not isinstance(children, list) or len(children) != 1):
        raise ValueError('Unexpected preservation disk layout')
    part = children[0]
    if (not isinstance(part, dict) or part.get('name') != 'vdb1' or part.get('type') != 'part'
            or part.get('size') != 256 * 1024**2 or part.get('children', []) != []
            or part.get('pttype') != 'gpt' or part.get('fstype') != 'ext4' or part.get('label') != 'KORSI_KEEP'
            or (disk / 'vdb1/start').read_bytes().strip() != b'2048'):
        raise ValueError('Unexpected preservation partition')
    for row in (keep, part):
        if type(row['size']) is not int or row.get('ro') is not False:
            raise ValueError('Unexpected preservation disk size or access mode')
        if row.get('mountpoints') not in ([], [None]):
            raise ValueError('Expected an unmounted preservation disk and partition')
        if (type(row.get('disk-seq')) is not int or row['disk-seq'] <= 0
                or str(row['disk-seq']).encode() != sequence):
            raise ValueError('Preservation disk identity changed')

    # Linux exposes a single snapshot. Writes and discards each have four
    # counters (requests, merges, sectors, milliseconds). Reads are expected.
    raw = (disk / 'stat').read_bytes()
    fields = raw.split()
    if len(raw.splitlines()) != 1 or len(fields) != 17 or not all(field.isdigit() for field in fields):
        raise ValueError('Invalid preservation disk statistics')
    if any(map(int, fields[4:8] + fields[11:15])):
        raise ValueError('Preservation disk has writes or discards')
    if int(fields[8]) or (disk / 'diskseq').read_bytes().strip() != sequence:
        raise ValueError('Preservation disk is busy or changed during inspection')
    return {'partition': '/dev/vdb1', 'filesystem': 'ext4', 'mounted': False, 'writes': 0, 'discards': 0}


def first_boot(expected, sysfs=Path('/sys')):
    """Read-only lab checks after console login. Never collect account or network identifiers."""
    if os.geteuid() == 0 or grp.getgrnam('wheel').gr_gid not in os.getgroups():
        raise ValueError('Run as the local administrator without sudo')
    if not (sysfs / 'firmware/efi').is_dir():
        raise ValueError('Expected UEFI firmware')
    if {p.name for p in (sysfs / 'class/net').iterdir()} != {'lo'}:
        raise ValueError('Expected only the loopback interface')
    block = sysfs / 'block'
    if any(block.glob('sr*')):
        raise ValueError('Detach the optical drive before booting')
    for device, serial in [('vda', 'KORSI-INSTALL'), ('vdb', 'KORSI-KEEP')]:
        if (block / device / 'serial').read_text().strip() != serial:
            raise ValueError(f'Unexpected lab disk at {device}')
    # getenforce also exits successfully when SELinux is disabled or permissive.
    if sp.check_output(['/usr/bin/getenforce'], env={'LC_ALL': 'C'}, timeout=15) != b'Enforcing\n':
        raise ValueError('Expected SELinux enforcing')
    kernel = platform.release()
    return {'kernel': kernel, 'uefi': True, 'administrator': True, 'selinux': 'Enforcing',
            'network': 'loopback only', 'inventory': inventory(expected, kernel=kernel),
            'storage': storage(check_layout=True), 'preservation': preservation(block / 'vdb')}


def check_services():
    """Check unit files, current state and firewalld's system bus registration."""
    expected = {'getty@tty1.service': ('enabled', 'active', 'running'),
                'dnf-makecache.timer': ('disabled', 'inactive', 'dead'),
                'firewalld.service': ('enabled', 'active', 'running')}
    report = sp.check_output(['/usr/bin/systemctl', '--system', '--no-pager', 'show',
                              '--property=Id,LoadState,ActiveState,SubState,UnitFileState,MainPID', *expected],
                             env={'LC_ALL': 'C'}, text=True, timeout=30)
    # systemctl can return success for a missing unit. Match complete records,
    # allowing field and unit reordering but never duplicate or missing fields.
    records = {}
    for block in report.removesuffix('\n').split('\n\n'):
        lines = block.splitlines()
        record = dict(line.split('=', 1) for line in lines)
        name = record.get('Id')
        if name not in expected or name in records or len(record) != len(lines):
            raise ValueError('Unexpected or duplicate systemd service record')
        records[name] = record
    pids = {}
    for name, (installed, active, sub) in expected.items():
        fields = records.get(name, {})
        if name.endswith('.service'):
            pid = fields.pop('MainPID', '')
            # The two lab services have separate processes, below Linux's x86-64 PID limit.
            if not re.fullmatch(r'[1-9][0-9]{0,6}', pid) or not 1 < int(pid) < 2**22 or pid in pids.values():
                raise ValueError(f'Expected a distinct running process for {name}')
            pids[name] = pid
        if fields != dict(Id=name, LoadState='loaded', UnitFileState=installed, ActiveState=active, SubState=sub):
            raise ValueError(f'Expected {name} to be loaded, {installed}, {active}, {sub}')
    check_firewall_owner(pids['firewalld.service'])
    result = {name: ', '.join(state) for name, state in expected.items()}
    result['firewalld.service'] += ', owns bus name'
    return result


def check_firewall_owner(pid):
    """Ask the bus itself. Reading firewalld's state property can prompt via polkit."""
    bus = 'org.freedesktop.DBus'
    try:
        reply = sp.check_output([
            '/usr/bin/busctl', '--system', '--no-pager', '--auto-start=no', '--allow-interactive-authorization=no',
            '--timeout=15s', 'call', bus, '/org/freedesktop/DBus', bus,
            'GetConnectionUnixProcessID', 's', 'org.fedoraproject.FirewallD1'],
            env={'LC_ALL': 'C'}, stdin=sp.DEVNULL, stderr=sp.PIPE, timeout=20)
    except (OSError, sp.SubprocessError) as error:
        raise ValueError('Could not verify firewalld on the system bus. Repeat the check after startup.') from error
    if reply != f'u {pid}\n'.encode():
        raise ValueError('Expected the firewalld service process to own its system bus name')


def boot_timing():
    """Last system manager transitions, even on an incomplete or recovered boot."""
    fields = ('Id', 'LoadState', 'ActiveState', 'InactiveExitTimestampMonotonic', 'ActiveEnterTimestampMonotonic')
    raw = sp.check_output(['/usr/bin/systemctl', '--system', '--no-pager', 'show', '--all',
                           '--property=' + ','.join(fields), *BOOT_UNITS],
                          env={'LC_ALL': 'C'}, text=True, timeout=60)
    now = time.monotonic_ns() // 1000

    def timestamp(value):
        if not re.fullmatch(r'[0-9]{1,20}', value) or int(value) > now:
            raise ValueError('Invalid monotonic boot timestamp')
        # Zero means the manager has no timestamp for this transition.
        return int(value) or None

    units = {}
    for block in raw.removesuffix('\n').split('\n\n'):
        lines = block.splitlines()
        row = dict(line.split('=', 1) for line in lines)
        if len(lines) != len(fields) or row.keys() != set(fields):
            raise ValueError('Incomplete systemd timing record')
        name, load, state = row['Id'], row['LoadState'], row['ActiveState']
        if name not in BOOT_UNITS or name in units:
            raise ValueError('Unexpected systemd timing unit')
        if (load not in ('stub', 'loaded', 'not-found', 'bad-setting', 'error', 'merged', 'masked')
                or state not in ('active', 'reloading', 'inactive', 'failed', 'activating', 'deactivating',
                                 'maintenance', 'refreshing')):
            raise ValueError('Unexpected systemd unit state')
        units[name] = {'load': load, 'state': state,
                       'last_inactive_exit_us': timestamp(row['InactiveExitTimestampMonotonic']),
                       'last_active_enter_us': timestamp(row['ActiveEnterTimestampMonotonic'])}
    if units.keys() != set(BOOT_UNITS):
        raise ValueError('Missing systemd timing unit')

    def active(name):
        row = units[name]
        if row['load'] == 'loaded' and row['state'] == 'active':
            return row['last_active_enter_us']
        return None

    # A restarted udevd can be newer than the devices. Keep the sign. Neither
    # transition is the dispatch time of a /dev/disk/by-uuid job.
    udev = active('systemd-udevd.service')
    differences = {}
    for name in BOOT_DEVICES:
        stamp = active(name)
        differences[name] = stamp - udev if stamp and udev else None
    return {'clock': 'CLOCK_MONOTONIC', 'units': {name: units[name] for name in BOOT_UNITS},
            'device_minus_udevd_us': differences}


def recovery():
    """Exercise the installed CLI in a throwaway home with no graphical or bus connection."""
    if os.geteuid() == 0:
        raise ValueError('Run the recovery check without sudo')
    with tempfile.TemporaryDirectory(prefix='korsi-recovery-', dir='/tmp') as tmp:
        config = Path(tmp) / '.config'
        env = {'HOME': tmp, 'XDG_CONFIG_HOME': str(config), 'PATH': '/usr/bin:/usr/sbin',
               'LC_ALL': 'C.UTF-8', 'XDG_CURRENT_DESKTOP': 'Korsi:niri'}

        def run(*args, core=False):
            binary = '/usr/libexec/korsi/korsi-core' if core else '/usr/bin/korsi'
            return sp.check_output([binary, *args], env=env, cwd=tmp, stdin=sp.DEVNULL, timeout=60)

        name = 'کرسی۱'
        run('profile', 'apply', 'canvas')
        design = json.loads(run('profile', 'export'))
        if design.get('layout') != 'canvas':
            raise ValueError('Could not apply the test design')
        run('profile', 'copy', name)
        run('profile', 'remove', name)
        run('profile', 'apply', 'edge')
        app = 'org.korsi.Preview'
        pins = json.loads(run('apps', 'pin', app, core=True))
        run('apps', 'unpin', app, core=True)
        if app not in pins or app in json.loads(run('apps', 'pins')):
            raise ValueError('Could not change the test dock')

        # Each store has a different recovery command. Keep the known-good
        # previous file and require an exact restore after a truncated save.
        for folder, command in [('preview', ('profile', 'restore')), ('profiles', ('profile', 'restore-copies')),
                                ('dock', ('apps', 'restore-pins'))]:
            store = config / 'korsi' / folder
            current, previous = store / 'current.json', store / 'previous.json'
            backup = previous.read_bytes()
            if current.read_bytes() == backup:
                raise ValueError(f'Missing distinct {folder} test values')
            current.rename(store / 'saved.json')
            with current.open('xb') as f:
                f.write(b'{')
            run(*command)
            if current.read_bytes() != backup or previous.read_bytes() != backup:
                raise ValueError(f'Failed to recover the test {folder}')
        if (json.loads(run('profile', 'export')) != design or json.loads(run('profile', 'export', name)) != design
                or json.loads(run('apps', 'pins')) != pins):
            raise ValueError('Recovered test settings differ')
    return {'design': True, 'library': True, 'dock': True}


def memory(proc):
    result = {}
    for line in (proc / 'meminfo').read_text().splitlines():
        name, _, data = line.partition(':')
        if name in MEMORY_FIELDS:
            value, unit = data.split()
            if unit != 'kB':
                raise ValueError(f'Unexpected unit for {name}: {unit}')
            result[name] = int(value)
    if not all(name in result for name in MEMORY_FIELDS):
        raise ValueError('Missing memory counters in /proc/meminfo')
    total, available, swap, free = (result[name] for name in MEMORY_FIELDS)
    return {'total_kib': total, 'available_kib': available, 'used_kib': total - available,
            'swap_total_kib': swap, 'swap_used_kib': swap - free}


def cpu(proc):
    with (proc / 'stat').open() as data:
        first = data.readline().split()
    if len(first) < 9 or first[0] != 'cpu':
        raise ValueError('Missing aggregate CPU counters in /proc/stat')
    # Guest time is already counted in user and nice.
    return dict(zip(CPU_FIELDS, map(int, first[1:9]), strict=True))


def identity(path):
    _, close, tail = path.read_text().rpartition(')')
    stat = tail.split()
    if not close or len(stat) < 20:
        raise ValueError(f'Invalid process stat in {path}')
    # Fields 14, 15 and 22, with the third field at index zero.
    return int(stat[19]), int(stat[11]) + int(stat[12])


def task(proc, pid, start):
    path = proc / str(pid)
    try:
        if identity(path / 'stat')[0] != start:
            return None
        sizes = {'Pss:': None, 'SwapPss:': None}
        try:
            with (path / 'smaps_rollup').open() as smaps:
                for line in smaps:
                    fields = line.split()
                    if len(fields) == 3 and fields[0] in sizes and fields[2] == 'kB':
                        sizes[fields[0]] = int(fields[1])
        except OSError:
            # Kernel threads, permissions and process exit can hide PSS.
            pass
        actual, ticks = identity(path / 'stat')
        if actual != start:
            return None
        return {'pss_kib': sizes['Pss:'], 'swap_pss_kib': sizes['SwapPss:'], 'ticks': ticks}
    except (FileNotFoundError, ProcessLookupError, PermissionError):
        return None


def cpu_work(before, after):
    delta = {key: after[key] - before[key] for key in CPU_FIELDS}
    if any(value < 0 for value in delta.values()) or not (total := sum(delta.values())):
        return None
    work = sum(delta[key] for key in ('user', 'nice', 'system', 'irq', 'softirq'))
    return {f'{name}_percent': round(100 * value / total, 2)
            for name, value in [('active', work), ('iowait', delta['iowait']), ('steal', delta['steal'])]}


def summarize(values):
    seen = [value for value in values if value is not None]
    return {'samples': len(seen), 'median': statistics.median(seen),
            'min': min(seen), 'max': max(seen)} if seen else {'samples': 0}


def process_summary(rows, pids, hz):
    """Sum simultaneous readings before computing medians; skip incomplete totals."""
    if not pids:
        return None

    def total(row, key):
        result = 0
        for pid in pids:
            sample = row['processes'][pid]
            if sample is None or sample[key] is None:
                return None
            result += sample[key]
        return result

    summary = {key: summarize(total(row, key) for row in rows) for key in ('pss_kib', 'swap_pss_kib')}
    elapsed = rows[-1]['seconds'] - rows[0]['seconds']
    before, after = (total(row, 'ticks') for row in (rows[0], rows[-1]))
    usage = None
    if elapsed > 0 and before is not None and after is not None and after >= before:
        usage = round(100 * (after - before) / hz / elapsed, 2)
    summary['one_cpu_percent'] = usage
    return summary


def measure(proc, pids, count, interval):
    hz = os.sysconf('SC_CLK_TCK')
    starts = {pid: identity(proc / str(pid) / 'stat')[0] for pid in pids}
    utc = datetime.now(timezone.utc).isoformat(timespec='seconds')
    started = time.monotonic()
    rows = []
    for index in range(count):
        if index:
            time.sleep(max(0, started + index * interval - time.monotonic()))
        now = time.monotonic()
        rows.append({'seconds': now - started, 'memory': memory(proc), 'cpu_ticks': cpu(proc),
                     'processes': {pid: task(proc, pid, start) for pid, start in starts.items()}})

    first, last = rows[0], rows[-1]
    return {'utc': utc, 'kernel': platform.release(), 'clock_ticks_per_second': hz,
            'online_cpus': os.sysconf('SC_NPROCESSORS_ONLN'), 'interval_seconds': interval,
            'summary': {'seconds': last['seconds'] - first['seconds'],
                        'system_cpu': cpu_work(first['cpu_ticks'], last['cpu_ticks']),
                        'used_kib': summarize(row['memory']['used_kib'] for row in rows),
                        'swap_used_kib': summarize(row['memory']['swap_used_kib'] for row in rows),
                        'selected_processes': process_summary(rows, pids, hz),
                        'processes': {pid: process_summary(rows, [pid], hz) for pid in pids}},
            'samples': rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--storage', action='store_true', help='report the lab UEFI filesystems and exit')
    mode.add_argument('--boot-timing', action='store_true', help='show the last systemd transitions for lab boot units')
    mode.add_argument('--first-boot', metavar='SHA256', help='check the lab guest against the host packages.txt digest')
    parser.add_argument('--check-services', action='store_true',
                        help='after --first-boot, require tty1 and firewalld running and the DNF metadata timer disabled')
    parser.add_argument('--check-recovery', action='store_true',
                        help='after --first-boot, test design and dock recovery in a temporary home')
    parser.add_argument('--pid', type=int, action='append', default=[], help='process to sample (repeatable)')
    parser.add_argument('--samples', type=int, help='number of readings (default: 31)')
    parser.add_argument('--interval', type=float, help='seconds between readings (default: 1)')
    args = parser.parse_args()
    if args.check_services and args.first_boot is None:
        parser.error('--check-services requires --first-boot')
    if args.check_recovery and args.first_boot is None:
        parser.error('--check-recovery requires --first-boot')
    if ((args.storage or args.boot_timing or args.first_boot is not None)
            and (args.pid or args.samples is not None or args.interval is not None)):
        parser.error('use --storage, --boot-timing or --first-boot separately from idle sampling options')
    if len(set(args.pid)) != len(args.pid) or any(pid <= 0 for pid in args.pid):
        parser.error('use distinct positive PIDs')
    count = 31 if args.samples is None else args.samples
    interval = 1 if args.interval is None else args.interval
    if count < 2 or not math.isfinite(interval) or interval <= 0:
        parser.error('use at least two samples and a finite positive interval')
    try:
        if args.boot_timing:
            result = boot_timing()
        elif args.first_boot is not None:
            result = first_boot(args.first_boot)
            if args.check_services:
                result['services'] = check_services()
            if args.check_recovery:
                result['recovery'] = recovery()
        else:
            result = storage() if args.storage else measure(Path('/proc'), args.pid, count, interval)
    except (KeyError, OSError, ValueError, sp.SubprocessError) as error:
        parser.exit(1, f'{error}\n')
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == '__main__':
    main()
