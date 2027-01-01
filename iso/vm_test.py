"""Run the installer on new disposable disks in an offline x86-64 OVMF guest."""
import argparse
from contextlib import contextmanager
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import select
import shutil
import socket
import subprocess as sp
import sys
import tempfile
import termios
import time
import tty

from guest import REVIEWED, ReviewIssue
from image_inputs import require
from image import ARCH, DEFAULT_CACHE, PLANNER_TITLE, RELEASE, SERIAL_TITLE, VERSION, preview_media
from inputs import digest
from vm import locate_firmware

TARGET = 'install.qcow2'
OTHER = 'keep.raw'
CONSOLE = 'console.sock'
MONITOR = 'qmp.sock'
VARS = 'uefi-vars.fd'
SAMPLER = Path(__file__).resolve().with_name('measure.py')
SAMPLER_ITEM = 'opt/org.korsi/measure.py'
SERIAL_ENTRY = SERIAL_TITLE.encode()
PLANNER_ENTRY = PLANNER_TITLE.encode()
PLANNER_STARTED = b'KORSI_PLANNER_STARTED'
PLANNER_REVIEWED = b'KORSI_PLANNER_REVIEWED'
PLANNER_STOPPED = b'KORSI_PLANNER_STOPPED'
MEDIA_VERIFIED = b'KORSI_MEDIA_VERIFIED'
MEDIA_REJECTED = b'KORSI_MEDIA_REJECTED (see /tmp/pre-anaconda-logs/korsi-verify.log)'
INSTALLATION_VERIFIED = b'KORSI_INSTALLATION_VERIFIED'
SUMMARY_PROMPT = b'refresh]: '
STARTUP_LIMIT = 1024 * 1024
# Fedora 45 on ttyS0 can repaint the 80×24 display just before %post writes
# to /dev/console. Allow that exact prefix, never controls inside the message.
ANACONDA_REDRAW = b'\x1b[K\x1b[1;24r\x1b[23;1H\x1b[?25l\x1b[?25h'
INVENTORY_LINE = re.compile(rb'^[ \t]*(?:' + re.escape(ANACONDA_REDRAW) + rb')?'
                            + INSTALLATION_VERIFIED + rb'[ \t]*\r?\n', re.M)
PRECONFIRMATION = 'before-install.json'
DISK_DEVICES = ('target', 'other')
WRITE_FIELDS = ('wr_operations', 'wr_bytes', 'unmap_operations', 'unmap_bytes', 'wr_highest_offset')
RPM_NAME = rb'([A-Za-z0-9_+.-]{1,100}\.(?:x86_64|noarch))'
PACKAGE_RECORD = re.compile(rb'^Installing ' + RPM_NAME + rb' \(([0-9]{1,5})/([0-9]{1,5})\)\r?\n', re.M)
SETUP_TASKS = {
    b'Installing boot loader': 'bootloader',
    b'Performing post-installation setup tasks': 'system',
    b'Importing certificates': 'certificates',
    b'Configuring installed system': 'system',
    b'Writing network configuration': 'network',
    b'Creating users': 'users',
    b'Configuring addons': 'addons',
    b'Generating initramfs': 'initramfs',
    b'Running post-installation scripts': 'scripts',
}
INSTALL_ERROR = re.compile(rb'KORSI_MEDIA_REJECTED|Installation failed|Installer encountered|Press ENTER to exit|'
                           rb'Kernel panic|Traceback \(most recent call last\)', re.I)


def accelerator(action, requested, icount):
    """Keep a long installer run on software emulation an explicit choice."""
    if icount:
        require(requested != 'kvm', '--icount is only available with software emulation')
        return 'tcg'
    if requested == 'tcg' or (requested is None and action in ('menu', 'preview')):
        return 'tcg'
    if os.uname().machine == 'x86_64' and os.access('/dev/kvm', os.R_OK | os.W_OK):
        return 'kvm'
    require(requested is None and action == 'boot',
            'KVM is unavailable. Use ./tools/check.sh installer for quick checks. '
            'A software installation can take hours; explicitly use --accel tcg or --icount to proceed.')
    return 'tcg'


def check_install_space(work, *, full, file_ram_mib):
    """Check the host filesystem before creating any part of the VM work directory."""
    # The first 494-package trial allocated just under 2 GiB of qcow2 data.
    # A short review only allocates metadata, the preservation fixture and logs.
    # These are minimums for this test, not reservations or guest disk sizes.
    require(file_ram_mib >= 0, 'File-backed RAM cannot be negative')
    needed = (2560 if full else 64) + file_ram_mib
    directory = work.parent
    while True:
        try:
            available = shutil.disk_usage(directory).free
            break
        except FileNotFoundError:
            if directory == directory.parent:
                raise
            directory = directory.parent
    require(available >= needed * 1024**2,
            f'Need at least {needed} MiB free on the host for this trial; '
            f'{available // 1024**2} MiB available at {directory}. Choose another work directory or free space.')


def create_disk_files(work):
    work.mkdir(parents=True, mode=0o700)
    _, vars_ = locate_firmware()
    shutil.copyfile(vars_, work / VARS)
    sp.run(['qemu-img', 'create', '-q', '-f', 'qcow2', work / TARGET, '20G'], check=True)
    other = work / OTHER
    with other.open('xb') as data:
        data.truncate(512 * 1024**2)
    sp.run(['sfdisk', '--no-reread', '--no-tell-kernel', '--quiet', other], check=True,
           input='label: gpt\nunit: sectors\n\nstart=2048, size=524288, type=L, name=Keep\n', text=True)
    marker = work / 'files'
    marker.mkdir()
    (marker / 'KEEP.txt').write_text('This filesystem must survive installation.\n')
    sp.run(['mke2fs', '-q', '-F', '-t', 'ext4', '-b', '4096', '-L', 'KORSI_KEEP',
            '-d', marker, '-E', 'offset=1048576', other, '65536'], check=True)
    (work / 'keep.sha256').write_text(digest(other) + '\n')


def unchanged(work):
    require(digest(work / OTHER) == (work / 'keep.sha256').read_text().strip(),
            'The unselected disk changed')


def qemu_command(image, memory, log, display, *, virgl=False, icount=False, with_sampler=False,
                 file_ram=False, accel='tcg', single_thread=False):
    code, _ = locate_firmware()
    args = ['qemu-system-x86_64']
    if directory := os.environ.get('QEMU_DATA_DIR'):
        args += ['-L', directory]
    graphics = 'virtio-vga-gl' if virgl else 'virtio-vga'
    # GTK can feed its initial 640 × 480 viewport back to virtio. Start at
    # the firmware's native size for media; keep detached boot comparisons stable.
    if display == 'gtk' and image is not None:
        display = 'gtk,zoom-to-fit=off'
    elif display == 'gtk-fit':
        display = 'gtk,zoom-to-fit=on'
    display = display + ',gl=on' if virgl else display
    require(accel in ('tcg', 'kvm') and not (icount and accel == 'kvm'), 'Invalid accelerator or guest clock')
    require(not single_thread or (image is None and accel == 'tcg' and not icount),
            'Use --single-thread only for a normal-clock TCG disk boot')
    cpu = 'host' if accel == 'kvm' else 'max'
    if accel == 'tcg':
        accel = 'tcg,thread=single' if icount or single_thread else 'tcg,thread=multi'
    machine = 'q35'
    if file_ram:
        # The VM's working directory is private. Passing a directory lets QEMU
        # unlink its temporary RAM file as soon as the mapping is created.
        machine += ',memory-backend=ram'
        args += ['-object', f'memory-backend-file,id=ram,size={memory}M,mem-path=.,'
                 'share=on,discard-data=on,dump=off']
    args += ['-nodefaults', '-no-user-config', '-machine', machine, '-accel', accel,
             '-cpu', cpu, '-smp', '2', '-m', str(memory), '-display', display, '-monitor', 'none',
             '-nic', 'none', '-no-reboot', '-device', f'{graphics},romfile=', '-device', 'virtio-rng-pci',
             '-chardev', f'socket,id=console,path={CONSOLE},server=on,wait=off,logfile={log}',
              '-serial', 'chardev:console', '-qmp', f'unix:{MONITOR},server=on,wait=off']
    if icount:
        args += ['-icount', 'shift=0,align=off,sleep=on', '-rtc', 'clock=vm']
    if with_sampler:
        require(image is None, 'The sampler is only available on installed boots')
        require(SAMPLER.is_file() and not SAMPLER.is_symlink(), f'Missing regular file: {SAMPLER}')
        # A read-only firmware item, without mounting a host directory or adding a disk.
        file = str(SAMPLER).replace(',', ',,')
        args += ['-fw_cfg', f'name={SAMPLER_ITEM},file={file}']

    def drive(name, path, fmt, device, suffix='', readonly=False):
        file = str(path).replace(',', ',,')
        read = ',readonly=on' if readonly else ''
        args.extend(['-drive', f'if=none,id={name},format={fmt},file={file}{read}',
                     '-device', f'{device},drive={name}{suffix}'])

    file = str(code.resolve()).replace(',', ',,')
    args += ['-drive', f'if=pflash,unit=0,format=raw,readonly=on,file={file}',
             '-drive', f'if=pflash,unit=1,format=raw,file={VARS}']
    drive('target', TARGET, 'qcow2', 'virtio-blk-pci', ',serial=KORSI-INSTALL,bootindex=2')
    drive('other', OTHER, 'raw', 'virtio-blk-pci', ',serial=KORSI-KEEP')
    if image:
        drive('iso', image, 'raw', 'ide-cd', ',bus=ide.1,bootindex=1', readonly=True)
    else:
        # Keep firmware and guest CPUs stopped until we check the actual devices.
        args.append('-S')
    return args


def boot_log_name(work):
    """Choose a fresh pair of logs under the guest lock, including after a failed start."""
    attempt = 1
    while True:
        name = 'boot' if attempt == 1 else f'boot-{attempt}'
        if not any(os.path.lexists(work / f'{name}.{suffix}.log') for suffix in ('serial', 'qemu')):
            return name
        attempt += 1


@contextmanager
def guest(work, image, memory, tag, display, *, virgl=False, icount=False, with_sampler=False,
          file_ram=False, accel='tcg', single_thread=False):
    with (work / '.guest.lock').open('ab') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise RuntimeError(f'The test guest is already running in {work}') from None
        for name in (CONSOLE, MONITOR):
            (work / name).unlink(missing_ok=True)
        if tag == 'boot':
            tag = boot_log_name(work)
        log = f'{tag}.serial.log'
        require(not os.path.lexists(work / log), f'Log already exists: {log}')
        command = qemu_command(image, memory, log, display, virgl=virgl, icount=icount,
                               with_sampler=with_sampler, file_ram=file_ram, accel=accel, single_thread=single_thread)
        print(f'QEMU accelerator: {accel}' + (' (instruction-counted clock)' if icount else ''), flush=True)
        try:
            with (work / f'{tag}.qemu.log').open('xb') as diagnostics:
                proc = sp.Popen(command, cwd=work, stdin=sp.DEVNULL, stdout=diagnostics, stderr=sp.STDOUT)
                try:
                    if image is None:
                        threads = 1 if icount or single_thread else 2
                        start_installed(work, proc, tcg_threads=threads if accel == 'tcg' else None)
                    yield proc, work / log
                finally:
                    if proc.poll() is None:
                        proc.terminate()
                        try:
                            proc.wait(timeout=10)
                        except sp.TimeoutExpired:
                            proc.kill()
                            proc.wait()
        finally:
            for name in (CONSOLE, MONITOR):
                (work / name).unlink(missing_ok=True)


def console(work, path=CONSOLE):
    client = socket.socket(socket.AF_UNIX)
    try:
        client.connect(str(work / path))
    except BaseException:
        client.close()
        raise
    return client


@contextmanager
def qmp(work):
    with console(work, MONITOR) as client:
        client.settimeout(10)
        with client.makefile('rb') as stream:
            require('QMP' in json.loads(stream.readline()), 'Missing QEMU monitor greeting')

            def command(name, **arguments):
                request = {'execute': name, 'arguments': arguments, 'id': name}
                client.sendall((json.dumps(request) + '\r\n').encode())
                for line in stream:
                    response = json.loads(line)
                    if response.get('id') == name:
                        require('return' in response, f'QEMU monitor: {response.get("error")}')
                        return response['return']
                raise EOFError(f'No QEMU monitor reply for {name}')

            command('qmp_capabilities')
            yield command


def require_zero_writes(result):
    require(isinstance(result, dict) and result.keys() == set(DISK_DEVICES) and
            all(isinstance(row, dict) and row.keys() == set(WRITE_FIELDS) and
                all(type(value) is int for value in row.values()) for row in result.values()),
            'Expected QEMU write and discard counters for both guest disks')
    require(all(value == 0 for row in result.values() for value in row.values()),
            'A guest disk has already received writes or discards')


def zero_writes(command):
    stats = {node.get('device'): node['stats'] for node in command('query-blockstats')}
    result = {name: {field: stats.get(name, {}).get(field) for field in WRITE_FIELDS}
              for name in DISK_DEVICES}
    require_zero_writes(result)
    print(json.dumps(result, sort_keys=True), flush=True)
    return result


def check_lab_drives(blocks, *, installed=False):
    """Require the expected disks, and the read-only installer only during installation."""
    attached = [row for row in blocks if 'inserted' in row]
    drives = {row['device']: row['inserted'] for row in attached}
    expected = set(DISK_DEVICES) if installed else {*DISK_DEVICES, 'iso'}
    require(len(drives) == len(attached) and drives.keys() - {'pflash0', 'pflash1'} == expected,
            'Expected just the lab disks with the ISO detached' if installed else 'Expected the lab disks and ISO')
    for name, filename, size, fmt in (('target', TARGET, 20 * 1024**3, 'qcow2'),
                                      ('other', OTHER, 512 * 1024**2, 'raw')):
        drive = drives[name]
        image = drive.get('image', {})
        require(drive.get('file') == filename and drive.get('ro') is False
                and drive.get('backing_file_depth') == 0 and image.get('format') == fmt
                and image.get('virtual-size') == size, f'Unexpected {name} disk in the guest')
    return drives


def check_install_drives(blocks):
    iso = check_lab_drives(blocks)['iso']
    require(iso.get('ro') is True and isinstance(iso.get('file'), str) and iso['file'],
            'Expected a read-only ISO')
    return iso['file']


def start_installed(work, proc, *, tcg_threads=None):
    deadline = time.monotonic() + 30
    while not (work / MONITOR).is_socket():
        require(proc.poll() is None and time.monotonic() < deadline, 'Cannot reach QEMU before installed boot')
        time.sleep(0.05)
    with qmp(work) as command:
        require(command('query-status')['status'] == 'prelaunch', 'Expected a stopped guest before firmware boot')
        if tcg_threads is not None:
            # Top-level thread-id is the host worker. props.thread-id is part
            # of the guest CPU topology and may be zero for both vCPUs.
            cpus = command('query-cpus-fast')
            require(len(cpus) == 2 and all(type(cpu.get('cpu-index')) is int and
                                          type(cpu.get('thread-id')) is int and cpu['thread-id'] > 0 for cpu in cpus)
                    and {cpu['cpu-index'] for cpu in cpus} == {0, 1}
                    and len({cpu['thread-id'] for cpu in cpus}) == tcg_threads,
                    'Unexpected TCG thread assignment before firmware boot')
            print(f'Checked TCG: 2 virtual CPUs, {tcg_threads} host CPU thread{"s" if tcg_threads != 1 else ""}.', flush=True)
        check_lab_drives(command('query-block'), installed=True)
        zero_writes(command)
        print('Checked both lab disks before firmware boot. ISO detached.', flush=True)
        command('cont')


def serial_text(raw):
    return re.sub(rb'\x1b\[[0-?]*[ -/]*[@-~]|\x1b[()][ -~]', b'', raw)


# Linux AUDIT_SERVICE_START from PID 1 on the pinned Fedora image. A failed
# start can be visible here even when the console drops the [FAILED] line.
FAILED_START = re.compile(rb'\[\s*\d+\.\d+\] audit: type=1130 audit\(\d+\.\d+:\d+\): pid=1 uid=0 '
                          rb"[^']*msg='unit=\S+ " rb'comm="systemd" exe="/usr/lib/systemd/systemd" '
                          rb"[^']* res=failed'")


def boot_report(stream):
    """Report observable events up to the first Fedora serial login prompt, without echoing the log."""
    # An emergency startup may later mount all three filesystems and reach a login.
    # Keep both sets of facts. Never include device UUIDs, account names or console input.
    lines = []
    prompt = False
    for raw in stream:
        text = serial_text(raw)
        if re.search(rb'(?:^|\r)[a-zA-Z0-9_.-]+ login: ', text):
            prompt = True
            break
        if text.endswith(b'\n'):
            # A systemd progress redraw may precede the status on the same line.
            lines.append(text.rstrip(b'\r\n').rsplit(b'\r', 1)[-1])
    text = b'\n'.join(lines)
    mounts = {'boot.mount': '/boot', 'boot-efi.mount': '/boot/efi', 'home.mount': '/home'}
    return {
        'login_prompt': prompt,
        'mounts_seen': [path for unit, path in mounts.items()
                        if f'[  OK  ] Mounted {unit} - {path}.'.encode() in lines],
        'device_timeouts': sum(line.startswith(b'[ TIME ] Timed out waiting for device ') for line in lines),
        'failed_units': sum(line.startswith(b'[FAILED] ') for line in lines),
        'audit_start_failures': sum(FAILED_START.fullmatch(line) is not None for line in lines),
        'dependency_failures': sum(line.startswith(b'[DEPEND] Dependency failed for ') for line in lines),
        'emergency': b'Reached target emergency.target' in text or b'You are in emergency mode.' in text,
        'kernel_panic': b'Kernel panic - not syncing:' in text,
        'dracut_generator_error': b"/dracut-crypt-generator' failed with exit status " in text,
    }


def startup_records(raw):
    """Allow a single diagnostic immediately before a stop, never on a successful review."""
    # A bare CR can be a terminal redraw or the first half of CRLF.
    lines = raw.split(b'\n')
    pending = lines.pop()
    require(b'KORSI_MEDIA_' not in pending and b'KORSI_PLANNER_' not in pending, 'Incomplete Forma record')
    records = [line.removesuffix(b'\r') for line in lines if b'KORSI_MEDIA_' in line or b'KORSI_PLANNER_' in line]
    if len(records) < 3 or not records[2].startswith(b'KORSI_PLANNER_EXIT='):
        return records, None
    match = re.fullmatch(rb'KORSI_PLANNER_EXIT=(0|[1-9][0-9]{0,2})', records[2])
    require(match and records[:2] == [MEDIA_VERIFIED, PLANNER_STARTED] and records[3:] in ([], [PLANNER_STOPPED])
            and int(match[1]) <= 255 and int(match[1]) != REVIEWED, 'Invalid Forma stop record')
    code = int(match[1])
    try:
        reason = ReviewIssue(code).name.lower()
    except ValueError:
        reason = 'session' if code else 'no-draft'
    return records[:2] + records[3:], reason


def check_planner_records(raw, outcome=PLANNER_REVIEWED):
    markers, reason = startup_records(raw)
    require(outcome in (PLANNER_REVIEWED, PLANNER_STOPPED) and markers == [MEDIA_VERIFIED, PLANNER_STARTED, outcome],
            'Expected one Forma disk review after media verification')
    return reason


def planner_selected(boot):
    commands = [line.split() for line in serial_text(boot).splitlines() if b'Kernel command line: ' in line]
    require(len(commands) == 1 and {b'inst.ksstrict', b'inst.text', b'inst.pauseatsummary'} <= set(commands[0]),
            'Expected the Fedora text installer with a manual summary')
    paths = [arg for arg in commands[0] if arg.startswith(b'inst.ks=')]
    prefix = b'inst.ks=hd:LABEL=KORSI-45-X86_64:/'
    require(paths in ([prefix + b'korsi.ks'], [prefix + b'forma.ks']), 'Unexpected Kickstart for the installer')
    return paths[0] == prefix + b'forma.ks'


def check_initial_summary(raw, *, with_planner):
    """Require the first unanswered page of the pinned Fedora 45 text installer."""
    require(SUMMARY_PROMPT in raw[:STARTUP_LIMIT], 'No initial summary within the startup log limit')
    boot, verified, output = raw.partition(MEDIA_VERIFIED)
    require(verified and boot.endswith(b'\n') and output.startswith((b'\n', b'\r\n')) and raw.count(b'KORSI_MEDIA_') == 1
            and not INSTALL_ERROR.search(serial_text(raw)) and INSTALLATION_VERIFIED not in raw,
            'Expected successful media verification before the first summary')
    # Standalone review and replay infer the entry from the kernel. The VM
    # harness also knows which entry it requested and must verify that choice.
    planner = planner_selected(boot)
    require(with_planner is None or planner == with_planner, 'Unexpected Forma or text Kickstart for the summary')
    if planner:
        check_planner_records(raw)
    else:
        require(b'KORSI_PLANNER_' not in raw, 'Unexpected Forma review')
    # Cursor movement can put the title and first numbered item next to each other.
    # Require the entire page, including its position after the review, so a later
    # refresh or a partially configured installation cannot substitute for it.
    tail = serial_text(output)
    pages = re.split(rb'={40,}', tail)
    require(len(pages) == 2 and tail.count(b'refresh]:') == 1 and tail.endswith((SUMMARY_PROMPT, SUMMARY_PROMPT + b'\n'))
            and (not planner or PLANNER_REVIEWED in pages[0]), 'Expected one initial installation summary')
    page = re.sub(rb'^Installation(?=1\))', b'Installation ', b' '.join(pages[1].split()))
    expected = (b'Installation 1) [x] Language settings 2) [x] Time settings '
                b'(English (United States)) (Etc/UTC timezone) '
                b'3) [x] Installation source 4) [x] Software selection (file:///run/install/repo) (Korsi on Fedora 45) '
                b'5) [!] Installation Destination 6) [ ] Network configuration '
                b'(Kickstart insufficient) (No network devices available) 7) [ ] User creation '
                b'(No user will be created) Please make a selection from the above '
                b"['b' to begin installation, 'q' to quit, 'r' to refresh]:")
    require(page == expected, 'Expected the unanswered offline summary with no destination or user configured')


def installer_startup(work):
    """Report only named events up to the first prompt, without interpreting later console input."""
    with (work / 'install.serial.log').open('rb') as log:
        start, prompt, _ = log.read(STARTUP_LIMIT + 1).partition(SUMMARY_PROMPT)
    require(len(start) + len(prompt) <= STARTUP_LIMIT, 'No initial summary within the startup log limit')
    if INSTALL_ERROR.search(serial_text(start)):
        return {'phase': 'attention'}
    # Fedora's first prompt is the only event without a terminating newline.
    complete = start[:start.rfind(b'\n') + 1]
    lines = serial_text(complete).splitlines()
    records, reason = startup_records(complete)
    if b'Kernel command line: ' not in complete:
        require(not records and not prompt, 'Missing the installer kernel command line')
        return {'phase': 'startup', 'task': 'waiting'}
    planner = planner_selected(complete)
    if prompt:
        check_initial_summary(start + prompt, with_planner=planner)
        task = 'summary'
    elif records:
        stages = {(MEDIA_VERIFIED,): 'media'}
        if planner:
            stages.update({(MEDIA_VERIFIED, PLANNER_STARTED): 'planner',
                           (MEDIA_VERIFIED, PLANNER_STARTED, PLANNER_REVIEWED): 'reviewed',
                           (MEDIA_VERIFIED, PLANNER_STARTED, PLANNER_STOPPED): 'stopped'})
        require(tuple(records) in stages, 'Unexpected installer startup messages')
        task = stages[tuple(records)]
    elif any(re.fullmatch(rb'\d\d:\d\d:\d\d Running pre-installation scripts', line) for line in lines):
        task = 'checks'
    elif b'anaconda 45.30-1.fc45 for Fedora 45 started.' in lines:
        task = 'anaconda'
    elif b'Welcome to Fedora Linux 45 (Forty Five)!' in lines:
        task = 'fedora'
    else:
        task = 'linux'
    require(INSTALLATION_VERIFIED not in start, 'Unexpected installation result before the first summary')
    if task == 'stopped' and reason:
        return {'phase': 'startup', 'task': task, 'reason': reason}
    return {'phase': 'startup', 'task': task}


def review_installation(raw, *, with_planner=None):
    """Check the initial summary and last choices in the English Anaconda transcript.

    This is a lab assertion, not an input driver. A partial redraw or different
    installer layout should stop the test rather than approve an older screen.
    """
    start, prompt, manual = raw.partition(SUMMARY_PROMPT)
    require(MEDIA_VERIFIED in start, 'Wait for Anaconda to verify the media')
    check_initial_summary(start + prompt, with_planner=with_planner)
    require(b'KORSI_MEDIA_' not in manual and b'KORSI_PLANNER_' not in manual and INSTALLATION_VERIFIED not in manual,
            'Unexpected installer record after the first prompt')
    # Anaconda prints a row of '=' characters between pages. Strip terminal
    # controls before joining wrapped lines, including the two-column summary.
    output = serial_text(manual)
    pages = [' '.join(p.decode(errors='replace').split()) for p in re.split(b'={40,}', output)]

    def latest(title):
        for i in range(len(pages) - 1, 0, -1):
            if pages[i].startswith(title):
                return i, pages[i]
        raise ValueError(f'No complete {title} page; review the installer again')

    disk_index, disks = latest('Installation Destination')
    space_index, space = latest('Partitioning Options')
    scheme_index, scheme = latest('Partition Scheme Options')
    user_index, user = latest('User creation')
    require(disk_index < space_index < scheme_index < len(pages) - 1 and user_index < len(pages) - 1,
            'Finish reviewing storage and user creation before confirmation')
    require(disks.count('DISK:') == 2 and disks.count('[x]') == 1
            and '[x] DISK: 20 GiB (vda)' in disks and '[ ] DISK: 512 MiB (vdb)' in disks
            and '1 disk selected; 20 GiB capacity; 20 GiB free' in disks,
            'Select only the empty 20 GiB disk; uncheck the 512 MiB disk')
    require(space.count('[x]') == 1 and '[x] Use Free Space' in space and '[ ] Use All Space' in space,
            'Select Use Free Space in Partitioning Options')
    require(scheme.count('[x]') == 1 and '[x] Btrfs' in scheme, 'Select Btrfs')
    require(all(page.count('refresh]:') == 1 and re.search(r'refresh\]: [cC](?: |$)', page)
                for page in (disks, space, scheme, user)),
            'Expected confirmed storage and user choices')
    account = re.search(r'\d+\) User name (\S+) \d+\) \[x\] Use password', user)
    require(account and all(s in user for s in ('[x] Create user', 'Password set.', '[x] Administrator')),
            'Create an administrator with a password')
    summary = pages[-1]
    require(re.match(r'Installation\s*1\)', summary) and summary.endswith('refresh]:') and '[!]' not in summary
            and summary.count('refresh]:') == 1
            and all(s in summary for s in ('[x] Installation source', '(file:///run/install/repo)',
                                           '[x] Software selection', '(Korsi on Fedora 45)',
                                           '[x] Installation Destination', '(Automatic partitioning',
                                           '(No network devices available)', '[x] User creation',
                                           f'(Administrator {account[1]} will be created)',
                                           "'b' to begin installation")),
            'Return to the completed offline installation summary and wait before pressing b')
    return account[1]


def check_lab(work, raw):
    log = work / 'install.serial.log'
    require(log.read_bytes() == raw, 'The installer changed during review; check the summary again')
    with qmp(work) as command:
        media = check_install_drives(command('query-block'))
        result = zero_writes(command)
    require(log.read_bytes() == raw, 'The installer changed during review; check the summary again')
    return result, media


def check_before_confirmation(work, *, forma=False):
    log = work / 'install.serial.log'
    raw = log.read_bytes() if log.is_file() else b''
    account = review_installation(raw)
    original = None

    def record():
        result, media = check_lab(work, raw)
        if original is not None:
            require(media == original, 'The ISO changed during review')
        with (work / PRECONFIRMATION).open('x', encoding='utf-8') as evidence:
            json.dump({'disks': result, 'serial_bytes': len(raw), 'serial_sha256': hashlib.sha256(raw).hexdigest()},
                      evidence, indent=2, sort_keys=True)
            evidence.write('\n')
        print('Checked: 20 GiB vda only, free space, Btrfs, local administrator and offline source.', flush=True)

    if forma:
        from review import show
        require(not (work / PRECONFIRMATION).exists(), 'This installation has already been reviewed')
        require(re.fullmatch(r'[a-zA-Z_][a-zA-Z0-9_.-]{0,30}', account),
                'The lab window requires a short ASCII login name')
        _, original = check_lab(work, raw)
        require(show(account, record), 'Review cancelled or failed. Do not start installation.')
    else:
        record()


def check_confirmation(evidence, raw, *, with_planner=None):
    require(isinstance(evidence, dict) and evidence.keys() == {'disks', 'serial_bytes', 'serial_sha256'},
            'Missing the disk counters or serial review')
    require_zero_writes(evidence['disks'])
    size = evidence['serial_bytes']
    require(type(size) is int and 0 < size < len(raw) and
            hashlib.sha256(raw[:size]).hexdigest() == evidence['serial_sha256'],
            'The serial log does not match the pre-installation review')
    review_installation(raw[:size], with_planner=with_planner)
    # Reopening even one page invalidates the review. Never send the key here.
    require(re.match(rb'\s*[bB]\s*={40,}\s*Progress\b', serial_text(raw[size:size + 4096])),
            'Expected b and installation progress immediately after the reviewed summary')


def reviewed_tail(work):
    evidence = json.loads((work / PRECONFIRMATION).read_text(encoding='utf-8'))
    raw = (work / 'install.serial.log').read_bytes()
    check_confirmation(evidence, raw)
    return raw[evidence['serial_bytes']:]


def replay_packages(work, inventory):
    """Replay the review and package sequence. Never infer the state of an installed disk."""
    raw = inventory.read_bytes()
    lines = raw.splitlines()
    require(lines and all(re.fullmatch(RPM_NAME + rb' [^\s]+', line) for line in lines),
            'Expected packages.txt from the installer build')
    names = {line.split()[0] for line in lines}
    require(len(names) == len(lines), 'Duplicate inventory package')
    text = serial_text(reviewed_tail(work))
    require(not INSTALL_ERROR.search(text), 'The saved installation log reports a failure')
    # Anaconda also prints task headings such as "Installing the software".
    entries = (line for line in text.splitlines(keepends=True) if line.startswith(b'Installing ') and b'(' in line)
    for index, line in enumerate(entries, 1):
        record = PACKAGE_RECORD.fullmatch(line)
        require(record and int(record[2]) == index and int(record[3]) == len(lines) and record[1] in names,
                f'Unexpected package or counter at record {index}')
        names.remove(record[1])
    require(not names, f'Incomplete replay: missing {len(names)} package records')
    return {'package_records': len(lines), 'inventory_sha256': hashlib.sha256(raw).hexdigest()}


def installation_progress(work):
    """Summarize a reviewed lab install. Never forward a console line or login name."""
    tail = reviewed_tail(work)
    text = serial_text(tail)
    if INSTALL_ERROR.search(text):
        return {'phase': 'attention'}
    result = {'phase': 'preparing'}
    # The local file repository also prints "Downloading". This percentage
    # describes copying RPMs, not installation progress or network use.
    if b'Configuring storage' in text:
        result['phase'] = 'storage'
    if b'Downloading packages' in text or b'Preparing transaction from installation source' in text:
        result['phase'] = 'reading'
    last_package = None
    for record in PACKAGE_RECORD.finditer(text):
        current, total = int(record[2]), int(record[3])
        package = record[1].decode('ascii')
        require(0 < current <= total and current >= result.get('current', 0) and total == result.get('total', total)
                and (current != result.get('current') or package == result['package']),
                'Inconsistent package progress')
        result.update(phase='installing', package=package, current=current, total=total)
        if current == total:
            last_package = record.end()
    # Scriptlets also run between packages. Only show the final configuration
    # phase after the last numbered record and a subsequent complete message.
    if last_package is not None:
        for line in text[last_package:].split(b'\n')[:-1]:
            line = line.removesuffix(b'\r')
            if task := SETUP_TASKS.get(line):
                result = {'phase': 'configuring', 'task': task}
            elif package := re.fullmatch(rb'Configuring ' + RPM_NAME, line):
                result = {'phase': 'configuring', 'package': package[1].decode('ascii')}
    # Require a complete %post message on its own console line. Neither the last
    # package nor a message saying that the installer is done is a host verdict.
    marker = INVENTORY_LINE.search(tail)
    if marker:
        if INVENTORY_LINE.search(tail, marker.end()):
            return {'phase': 'attention'}
        after = serial_text(tail[marker.end():])
        if b'reboot: Power down' in after:
            return {'phase': 'passed' if (work / 'install.passed').is_file() else 'poweroff'}
        if re.search(rb'Installation complete\.\s+Press ENTER to quit', after, re.I):
            return {'phase': 'finish'}
        return {'phase': 'verified'}
    if b'reboot: Power down' in tail or b'Installation complete.' in text:
        return {'phase': 'attention'}
    return result


def screenshot(work, path):
    with qmp(work) as command:
        command('screendump', filename=str(path.resolve()))


def wait_for_grub(proc, log, marker, deadline, offset=0):
    # OVMF mirrors the firmware console. The themed menu adds serial_efi0.
    while time.monotonic() < deadline and proc.poll() is None:
        if log.is_file():
            with log.open('rb') as stream:
                stream.seek(offset)
                data = stream.read()
            require(b'grub rescue>' not in data and b'error:' not in data, f'GRUB error; see {log}')
            if marker in data:
                return
        time.sleep(0.1)
    raise RuntimeError(f'Did not see {marker!r} in the GRUB menu; see {log}')


def wait_for_menu(proc, log, timeout=180):
    wait_for_grub(proc, log, SERIAL_ENTRY, time.monotonic() + timeout)


def grub_key(command, proc, log, key, deadline, expect=None):
    # A label in an old frame is not evidence that the selection changed.
    offset = log.stat().st_size
    command('send-key', keys=[{'type': 'qcode', 'data': key}], **{'hold-time': 80})
    if expect:
        wait_for_grub(proc, log, expect, deadline, offset)
    # Let the virtual key release and the display refresh before the next action.
    time.sleep(0.2)


def select_serial(work, proc, log, *, with_planner=False):
    deadline = time.monotonic() + 180
    wait_for_grub(proc, log, b'Power off' if with_planner else SERIAL_ENTRY, deadline)
    with qmp(work) as command:
        if with_planner:
            require(PLANNER_ENTRY in log.read_bytes(), 'Build the ISO with --with-planner first')
            grub_key(command, proc, log, 'end', deadline, b'*Power off')
            grub_key(command, proc, log, 'up', deadline, b'*' + PLANNER_ENTRY)
        else:
            grub_key(command, proc, log, 'down', deadline, b'*' + SERIAL_ENTRY)
        grub_key(command, proc, log, 'ret', deadline)
    print('Selected Forma review. Use the VM display for this step.' if with_planner else
          'Selected the serial GRUB entry.', flush=True)


def menu_only(work, proc, log, timeout):
    wait_for_menu(proc, log, min(timeout, 180))
    with qmp(work) as command:
        command('stop')
        zero_writes(command)
        command('screendump', filename=str((work / 'menu.ppm').resolve()))
        command('quit')
    require(proc.wait(timeout=10) == 0, 'QEMU failed to stop at GRUB')


def exercise_guide(work, proc, log, timeout, *, with_planner=False):
    deadline = time.monotonic() + timeout
    wait_for_grub(proc, log, b'Power off', deadline)
    with qmp(work) as command:
        def press(key, expect=None):
            grub_key(command, proc, log, key, deadline, expect)

        def capture(filename):
            command('screendump', filename=str(work / filename))

        capture('menu.ppm')
        press('down', b'*' + SERIAL_ENTRY)
        press('down', b'*Before you install')
        capture('selected.ppm')
        require(digest(work / 'menu.ppm') != digest(work / 'selected.ppm'),
                'The selection did not move on the display')
        press('ret', b'*Read text guide')
        capture('guide.ppm')
        press('ret', b'Press Esc again for the boot menu.')
        capture('text.ppm')
        press('esc', b'*Read text guide')
        press('esc', b'Power off')
        capture('back.ppm')
        require(digest(work / 'menu.ppm') == digest(work / 'back.ppm'),
                'Esc did not restore the original menu')
        require(len({digest(work / name) for name in ('menu.ppm', 'guide.ppm', 'text.ppm')}) == 3,
                'Expected three different screens for the menu and guides')
        press('end', b'*Power off')
        if with_planner:
            press('up', b'*' + PLANNER_ENTRY)
            capture('planner.ppm')
            require(digest(work / 'planner.ppm') not in {digest(work / n) for n in ('menu.ppm', 'selected.ppm')},
                    'The display did not show the planner selection')
            press('down', b'*Power off')
        zero_writes(command)
        press('ret')
    require(proc.wait(timeout=max(1, deadline - time.monotonic())) == 0, 'GRUB power off failed')


def preview(work, args):
    create_disk_files(work)
    before = digest(work / TARGET)
    with tempfile.TemporaryDirectory(dir=work) as scratch:
        media = preview_media(args.cache.resolve(), args.previous_media, Path(scratch), with_planner=args.with_planner)
        print(f'EFI menu preview only: {media.stat().st_size} bytes, SHA-256: {digest(media)}', flush=True)
        with guest(work, media, args.memory, 'preview', args.display, icount=args.icount,
                   file_ram=args.file_ram, accel=args.accel) as (proc, log):
            exercise_guide(work, proc, log, args.timeout, with_planner=args.with_planner)
            unchanged(work)
            require(digest(work / TARGET) == before, 'The target disk changed during the menu preview')
            print('Guide, text, return and power off passed; both disks unchanged. No installer was present.', flush=True)


def corrupt(image, altered):
    member = f'/Packages/k/korsi-{VERSION.replace("-", "~")}-1.fc{RELEASE}.{ARCH}.rpm'
    layout = sp.check_output(['xorriso', '-indev', image, '-find', member, '-exec', 'report_lba', '--'],
                             text=True, env=dict(os.environ, LC_ALL='C'))
    extents = re.findall(r'^File data lba:\s*0\s*,\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*,',
                         layout, re.M)
    require(len(extents) == 1, f'Expected an ISO file extent for {member}')
    block, blocks, size = map(int, extents[0])
    position = 30000
    require(position < size <= blocks * 2048, 'Unexpected application RPM size')
    offset = block * 2048 + position
    with image.open('rb') as source:
        require(offset < os.fstat(source.fileno()).st_size, 'RPM extent exceeds image size')
        with altered.open('xb+') as output:
            shutil.copyfileobj(source, output)
            output.seek(offset)
            byte = output.read(1)[0]
            output.seek(offset)
            output.write(bytes([byte ^ 1]))
    altered.chmod(0o444)
    print(f'Changed one byte in {member} at ISO offset {offset}; wrote {altered}')


def attach(work):
    """Forward an interactive local terminal to a running guest's serial port."""
    fd = sys.stdin.fileno()
    prev = termios.tcgetattr(fd)
    with console(work) as client:
        try:
            tty.setraw(fd)
            while True:
                ready, _, _ = select.select([fd, client], [], [])
                if fd in ready:
                    keys = os.read(fd, 1024)
                    if not keys or b'\x1d' in keys:  # Ctrl+]
                        break
                    client.sendall(keys)
                if client in ready:
                    data = client.recv(65536)
                    if not data:
                        break
                    sys.stdout.buffer.write(data)
                    sys.stdout.buffer.flush()
        finally:
            termios.tcsetattr(fd, termios.TCSADRAIN, prev)


def poweroff(proc, log, timeout):
    code = proc.wait(timeout=timeout)
    require(code == 0 and log.is_file() and b'reboot: Power down' in log.read_bytes(),
            f'Expected a clean poweroff (QEMU {code}); see {log} and the QEMU log')


def verified(log, marker):
    if not log.is_file():
        return False
    raw = log.read_bytes()
    if marker == INSTALLATION_VERIFIED:
        return len(INVENTORY_LINE.findall(raw)) == 1
    return marker in (line.strip() for line in raw.split(b'\n')[:-1])


def check_installation(work, before, evidence, *, with_planner=False):
    """Recheck the original review and both disks after a clean QEMU exit."""
    raw = (work / 'install.serial.log').read_bytes()
    check_confirmation(evidence, raw, with_planner=with_planner)
    tail = raw[evidence['serial_bytes']:]
    marker = INVENTORY_LINE.search(tail)
    require(marker and not INVENTORY_LINE.search(tail, marker.end()), 'Expected one installed inventory check')
    require(not INSTALL_ERROR.search(serial_text(tail)), 'The installer reported an error')
    require(b'reboot: Power down' in tail[marker.end():], 'Expected poweroff after inventory verification')
    unchanged(work)
    require(digest(work / TARGET) != before, 'The target disk is still empty')


def wait_for_record(proc, log, timeout, markers):
    start = time.monotonic()
    position = 0
    pending = b''
    while time.monotonic() - start < timeout and proc.poll() is None:
        if log.is_file():
            with log.open('rb') as data:
                data.seek(position)
                pending += data.read()
                position = data.tell()
            lines = pending.split(b'\n')
            pending = lines.pop()
            for line in lines:
                if line.strip() in markers:
                    return line.strip()
        time.sleep(0.5)
    raise RuntimeError(f'Did not observe the expected installer message; see {log}')


def stop_before_install(work, proc, *, image=None):
    with qmp(work) as command:
        command('stop')
        if image is not None:
            require(check_install_drives(command('query-block')) == str(image), 'Unexpected installer ISO')
        zero_writes(command)
        command('quit')
    require(proc.wait(timeout=10) == 0, 'QEMU failed to stop before installation')


def stop_at_summary(work, proc, log, timeout, before, image, *, with_planner):
    # The first prompt has no terminating newline. Stop the guest on the prompt
    # or an early failure, then judge the final log after QEMU closes it.
    deadline = time.monotonic() + timeout
    size = 0
    while time.monotonic() < deadline and proc.poll() is None:
        if log.is_file() and log.stat().st_size != size:
            raw = log.read_bytes()
            size = len(raw)
            if (size > STARTUP_LIMIT or SUMMARY_PROMPT in raw or PLANNER_STOPPED in raw.rpartition(b'\n')[0]
                    or INSTALL_ERROR.search(raw)):
                break
        time.sleep(0.5)
    else:
        raise RuntimeError(f'Did not reach the initial Anaconda prompt; see {log}')
    stop_before_install(work, proc, image=image)
    unchanged(work)
    require(digest(work / TARGET) == before, 'The target disk changed before installation')
    raw = log.read_bytes()
    if with_planner and PLANNER_STOPPED in raw:
        report_stopped_review(raw)
    check_initial_summary(raw, with_planner=with_planner)
    print('Stopped at the first Anaconda prompt. No destination or user configured. Both disks unchanged.', flush=True)


def reject(work, proc, log, timeout):
    wait_for_record(proc, log, timeout, {MEDIA_REJECTED})
    require(not verified(log, MEDIA_VERIFIED), 'Altered media passed verification')
    stop_before_install(work, proc)


def report_stopped_review(raw):
    reason = check_planner_records(raw, PLANNER_STOPPED)
    detail = f' ({reason})' if reason else ''
    raise ValueError(f'Forma review cancelled or failed{detail}. Both disks unchanged.')


def planner_review(work, proc, log, timeout, before, *, stop):
    outcome = wait_for_record(proc, log, timeout, {PLANNER_REVIEWED, PLANNER_STOPPED, MEDIA_REJECTED})
    require(outcome != MEDIA_REJECTED, 'Media rejected before Forma review')
    if stop or outcome == PLANNER_STOPPED:
        stop_before_install(work, proc)
        unchanged(work)
        require(digest(work / TARGET) == before, 'The target disk changed during the Forma review')
        raw = log.read_bytes()
        if outcome == PLANNER_STOPPED:
            report_stopped_review(raw)
        check_planner_records(raw)
        print('Forma review passed; stopped before installation. Both disks unchanged.', flush=True)
    else:
        check_planner_records(log.read_bytes())
        with qmp(work) as command:
            check_install_drives(command('query-block'))
            zero_writes(command)
        print('Forma review passed. Select storage and create a local administrator in Anaconda.', flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--memory', type=int, default=2304, help='guest RAM in MiB')
    parser.add_argument('--timeout', type=int, default=3600, help='host seconds per guest')
    parser.add_argument('--accel', choices=('kvm', 'tcg'),
                        help='install and reject require KVM unless slow software emulation is explicitly selected')
    parser.add_argument('--display', choices=('none', 'gtk', 'gtk-fit', 'sdl'), default='none',
                        help='QEMU display; gtk uses native size for the ISO, gtk-fit scales to the viewer')
    parser.add_argument('--virgl', action='store_true',
                        help='enable OpenGL for the installed guest or Forma review (gtk, gtk-fit or sdl)')
    parser.add_argument('--icount', action='store_true',
                        help='use an instruction-counted guest clock on slow emulation hosts')
    parser.add_argument('--file-ram', action='store_true',
                        help='back guest RAM with a temporary file in the VM work directory')
    actions = parser.add_subparsers(dest='action', required=True)
    install = actions.add_parser('install', help='boot the serial installer with two new disposable disks')
    install.add_argument('--with-planner', action='store_true', help='first review the lab disks on the VM display')
    stop = install.add_mutually_exclusive_group()
    stop.add_argument('--stop-after-review', action='store_true', help='end the Forma test before disk selection in Anaconda')
    stop.add_argument('--stop-at-summary', action='store_true', help='stop at the first unanswered Anaconda summary')
    menu = actions.add_parser('menu', help='stop at the UEFI GRUB menu, check both disks and save a screenshot')
    demo = actions.add_parser('preview', help='build and exercise only the UEFI menu without an installer')
    demo.add_argument('--with-planner', action='store_true', help='check the extra Forma menu row without starting it')
    demo.add_argument('--cache', type=Path, default=DEFAULT_CACHE)
    demo.add_argument('--previous-media', type=Path, help='use EFI files from the pinned 0.4 lab ISO')
    altered = actions.add_parser('reject', help='require the serial installer to reject altered media')
    corrupt_media = actions.add_parser('corrupt', help='copy the ISO and change one byte in the app RPM')
    corrupt_media.add_argument('original', type=Path)
    corrupt_media.add_argument('copy', type=Path)
    for action in (install, altered, menu):
        action.add_argument('image', type=Path)
    shot = actions.add_parser('screenshot', help='save the screen of the running test guest as PPM')
    shot.add_argument('file', type=Path)
    boot = actions.add_parser('boot', help='boot without the ISO')
    boot.add_argument('--single-thread', action='store_true',
                      help='run both virtual CPUs on one TCG thread with a normal clock (requires --accel tcg)')
    boot.add_argument('--with-sampler', action='store_true',
                      help='expose iso/measure.py read-only through QEMU firmware configuration')
    report = actions.add_parser('boot-report', help='summarize a saved Fedora startup log through the first login prompt')
    report.add_argument('log', type=Path, help='the boot serial log printed by the harness')
    review = actions.add_parser('check-writes', help='check writes before confirming installation')
    review.add_argument('--forma', action='store_true', help='review the VM plan in a bilingual Qt window')
    startup = actions.add_parser('startup', help='read installer startup through the first Anaconda prompt')
    startup.add_argument('--forma', action='store_true', help='follow startup in a read-only Qt window')
    progress = actions.add_parser('progress', help='read the latest stage of a confirmed installation')
    progress.add_argument('--forma', action='store_true', help='follow progress in a read-only Qt window')
    for action in (install, altered, menu, demo, shot, boot, review, startup, progress,
                   actions.add_parser('attach', help='open the serial port of the running test guest')):
        action.add_argument('work', type=Path)
    args = parser.parse_args()
    require(os.geteuid() != 0, 'Run the VM as a regular user')
    planner = args.action == 'install' and args.with_planner
    summary_trial = args.action == 'install' and args.stop_at_summary
    single_thread = args.action == 'boot' and args.single_thread
    if single_thread and (args.accel != 'tcg' or args.icount):
        parser.error('boot --single-thread requires --accel tcg and a normal clock (omit --icount)')
    if args.action == 'install' and args.stop_after_review and not planner:
        parser.error('--stop-after-review requires install --with-planner')
    if planner and args.display == 'none':
        parser.error('install --with-planner requires --display gtk, gtk-fit or sdl')
    if args.virgl and ((args.action != 'boot' and not planner) or args.display == 'none'):
        parser.error('--virgl requires boot or install --with-planner and --display gtk, gtk-fit or sdl')
    if args.action == 'corrupt':
        return corrupt(args.original, args.copy)
    if args.action == 'boot-report':
        try:
            with args.log.open('rb') as stream:
                print(json.dumps(boot_report(stream), sort_keys=True))
            return
        except OSError as error:
            parser.exit(1, f'Cannot read boot log: {error}\n')
    work = args.work.resolve()
    if args.action == 'attach':
        return attach(work)
    if args.action == 'screenshot':
        return screenshot(work, args.file)
    if args.action in ('startup', 'progress'):
        starting = args.action == 'startup'
        reader = installer_startup if starting else installation_progress
        try:
            if args.forma:
                from review import follow
                return follow(work, lambda: reader(work), startup=starting)
            print(json.dumps(reader(work), sort_keys=True))
            return
        except (OSError, ValueError, ImportError, RuntimeError) as error:
            parser.exit(1, f'Cannot read installation {args.action}: {error}\n')
    if args.action == 'check-writes':
        try:
            return check_before_confirmation(work, forma=args.forma)
        except (OSError, EOFError, ValueError, ImportError, RuntimeError) as error:
            parser.exit(1, f'Check failed: {error}\nDo not start installation.\n')
    try:
        args.accel = accelerator(args.action, args.accel, args.icount)
    except ValueError as error:
        parser.error(str(error))
    if args.action == 'preview':
        return preview(work, args)
    image = args.image.resolve(strict=True) if args.action in {'install', 'reject', 'menu'} else None
    before = None
    if image:
        require(image.is_file(), 'Use a local ISO file')
        if args.action == 'install':
            try:
                check_install_space(work, full=not (summary_trial or args.stop_after_review),
                                    file_ram_mib=args.memory if args.file_ram else 0)
            except (OSError, ValueError) as error:
                parser.error(str(error))
        create_disk_files(work)
        before = digest(work / TARGET)
    else:
        require((work / 'install.passed').is_file(), 'Complete the interactive installation first')
        for name in (TARGET, OTHER, VARS):
            require((work / name).is_file() and not (work / name).is_symlink(), f'Expected regular lab file: {name}')
        unchanged(work)
    start = time.monotonic()
    with_sampler = args.action == 'boot' and args.with_sampler
    with guest(work, image, args.memory, args.action, args.display, virgl=args.virgl,
               icount=args.icount, with_sampler=with_sampler, file_ram=args.file_ram, accel=args.accel,
               single_thread=single_thread) as (proc, log):
        if summary_trial or (planner and args.stop_after_review):
            print('Leave the serial console untouched. This trial stops before installation.', flush=True)
        else:
            print(f'Connect to the serial console: {sys.argv[0]} attach {work}', flush=True)
        print(f'Log: {log}', flush=True)
        if with_sampler:
            print(f'Guest sampler: /sys/firmware/qemu_fw_cfg/by_name/{SAMPLER_ITEM}/raw\n'
                  f'SHA-256: {digest(SAMPLER)}', flush=True)
        if args.action == 'menu':
            menu_only(work, proc, log, args.timeout)
            unchanged(work)
            require(digest(work / TARGET) == before, 'The target disk changed at GRUB')
            print('UEFI GRUB menu reached; both disks unchanged. Installation was not started.')
            return
        if image:
            select_serial(work, proc, log, with_planner=planner)
        if summary_trial:
            try:
                return stop_at_summary(work, proc, log, args.timeout, before, image, with_planner=planner)
            except (ValueError, RuntimeError) as error:
                parser.exit(1, f'Summary trial failed: {error}\n')
        if planner:
            deadline = time.monotonic() + args.timeout
            try:
                planner_review(work, proc, log, args.timeout, before, stop=args.stop_after_review)
            except (ValueError, RuntimeError) as error:
                parser.exit(1, f'Cannot continue: {error}\n')
            if args.stop_after_review:
                return
            poweroff(proc, log, max(1, deadline - time.monotonic()))
        elif args.action == 'reject':
            reject(work, proc, log, args.timeout)
            unchanged(work)
            require(digest(work / TARGET) == before, 'The target disk changed after early rejection')
            print('Altered media rejected; both disks unchanged', flush=True)
            return
        else:
            poweroff(proc, log, args.timeout)
        # QEMU has exited. Keep the guest lock through the final disk checks
        # and the verdict so a second boot cannot race this verification.
        if image:
            evidence = work / PRECONFIRMATION
            require(evidence.is_file(), 'Missing the pre-installation disk write check')
            check_installation(work, before, json.loads(evidence.read_text(encoding='utf-8')), with_planner=planner)
            (work / 'install.passed').touch(exist_ok=False)
        else:
            unchanged(work)
        print(f'Clean poweroff after {time.monotonic() - start:.0f}s; unselected disk unchanged', flush=True)


if __name__ == '__main__':
    main()
