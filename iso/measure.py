"""Measure installed guest filesystems or sample Linux idle memory and CPU."""
import argparse
from datetime import datetime, timezone
import json
import math
import os
from pathlib import Path
import platform
import statistics
import subprocess as sp
import time


CPU_FIELDS = ('user', 'nice', 'system', 'idle', 'iowait', 'irq', 'softirq', 'steal')
MEMORY_FIELDS = ('MemTotal', 'MemAvailable', 'SwapTotal', 'SwapFree')


def storage():
    """Count each mounted device once for the lab's single-disk UEFI layout."""
    devices = {}
    for path in ('/', '/home', '/boot', '/boot/efi'):
        # --nofsroot omits the Btrfs subvolume suffix (e.g. [/root] or [/home]).
        raw = sp.check_output(['findmnt', '--json', '--bytes', '--nofsroot', '--target', path,
                               '--output', 'SOURCE,TARGET,FSTYPE,SIZE,USED,AVAIL'], timeout=15)
        row, = json.loads(raw)['filesystems']
        device = row['source']
        if not device or not device.startswith('/dev/') or not row['fstype']:
            raise ValueError(f'Expected an installed filesystem at {path}')
        if path == '/boot/efi' and row['target'] != path:
            raise ValueError('Mount the EFI system partition at /boot/efi before measuring')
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
    parser.add_argument('--storage', action='store_true', help='report the lab UEFI filesystems and exit')
    parser.add_argument('--pid', type=int, action='append', default=[], help='process to sample (repeatable)')
    parser.add_argument('--samples', type=int, help='number of readings (default: 31)')
    parser.add_argument('--interval', type=float, help='seconds between readings (default: 1)')
    args = parser.parse_args()
    if args.storage and (args.pid or args.samples is not None or args.interval is not None):
        parser.error('use --storage separately from idle sampling options')
    if len(set(args.pid)) != len(args.pid) or any(pid <= 0 for pid in args.pid):
        parser.error('use distinct positive PIDs')
    count = 31 if args.samples is None else args.samples
    interval = 1 if args.interval is None else args.interval
    if count < 2 or not math.isfinite(interval) or interval <= 0:
        parser.error('use at least two samples and a finite positive interval')
    try:
        result = storage() if args.storage else measure(Path('/proc'), args.pid, count, interval)
    except (OSError, ValueError, sp.SubprocessError) as error:
        parser.exit(1, f'{error}\n')
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == '__main__':
    main()
