"""Utilities for offline Fedora Cloud guests with disposable disks and UEFI variables."""
import json
import os
from pathlib import Path
import re
import shutil
import subprocess as sp
import time

from inputs import require


def locate_firmware():
    override = os.environ.get('OVMF_CODE'), os.environ.get('OVMF_VARS')
    if any(override):
        require(all(override), 'Set both OVMF_CODE and OVMF_VARS')
        code, vars_ = (Path(path) for path in override)
        require(code.is_file() and vars_.is_file(), 'Missing OVMF firmware files')
        return code, vars_
    for directory, code, vars_ in (
        ('/usr/share/edk2/ovmf', 'OVMF_CODE.fd', 'OVMF_VARS.fd'),
        ('/usr/share/OVMF', 'OVMF_CODE_4M.fd', 'OVMF_VARS_4M.fd'),
        ('/usr/share/OVMF', 'OVMF_CODE.fd', 'OVMF_VARS.fd'),
    ):
        code, vars_ = (Path(directory) / name for name in (code, vars_))
        if code.is_file() and vars_.is_file():
            return code, vars_
    raise ValueError('Install QEMU and OVMF or set OVMF_CODE and OVMF_VARS')


def seed_config(seed, script):
    (seed / 'meta-data').write_text('instance-id: korsi-offline-lab\nlocal-hostname: korsi-lab\n')
    (seed / 'network-config').write_text('version: 2\nethernets: {}\n')
    config = {
        'runcmd': [['bash', '-c', script]],
        'power_state': {'mode': 'poweroff', 'delay': 'now', 'timeout': 90, 'condition': True},
    }
    (seed / 'user-data').write_text('#cloud-config\n' + json.dumps(config) + '\n')


def seed_iso(work, seed):
    output = work / 'seed.iso'
    tool = shutil.which('genisoimage') or shutil.which('mkisofs')
    extra = []
    if not tool:
        tool = shutil.which('xorriso')
        require(tool, 'Install genisoimage, mkisofs or xorriso')
        extra = ['-as', 'mkisofs']
    sp.run([tool, *extra, '-quiet', '-volid', 'cidata', '-joliet', '-rock', '-o', output, seed], check=True)
    return output


def overlay(work, image):
    disk = work / 'guest.qcow2'
    sp.run(['qemu-img', 'create', '-q', '-f', 'qcow2', '-F', 'qcow2', '-b', image, disk], check=True)
    return disk


def qemu(work, log, *, disk=None, seed=None, optical=None, timeout=2400, memory=1536, marker):
    """Wait for a clean poweroff and an exact line emitted by the guest test."""
    code, vars_ = locate_firmware()
    shutil.copyfile(code, work / 'uefi-code.fd')
    shutil.copyfile(vars_, work / 'uefi-vars.fd')
    command = ['qemu-system-x86_64']
    if os.environ.get('QEMU_DATA_DIR'):
        command += ['-L', os.environ['QEMU_DATA_DIR']]
    command += [
        '-nodefaults', '-no-user-config', '-machine', 'q35', '-accel', 'tcg', '-cpu', 'max',
        '-m', str(memory), '-smp', '1', '-display', 'none', '-monitor', 'none', '-no-reboot',
        '-nic', 'none', '-serial', 'stdio', '-device', 'virtio-rng-pci',
        '-icount', 'shift=0,sleep=off', '-rtc', 'clock=vm',
        '-drive', 'if=pflash,unit=0,format=raw,readonly=on,file=uefi-code.fd',
        '-drive', 'if=pflash,unit=1,format=raw,file=uefi-vars.fd',
    ]

    def drive(path, name, fmt, device, options='', readonly=False):
        # QEMU uses a doubled comma to escape comma characters in argument values.
        file = str(path.resolve()).replace(',', ',,')
        read = ',readonly=on' if readonly else ''
        command.extend(['-drive', f'if=none,id={name},file={file},format={fmt}{read}',
                        '-device', f'{device},drive={name}{options}'])

    if disk:
        drive(disk, 'disk', 'qcow2', 'virtio-blk-pci', ',bootindex=1' if not optical else '')
    if seed:
        drive(seed, 'seed', 'raw', 'virtio-blk-pci', readonly=True)
    if optical:
        drive(optical, 'optical', 'raw', 'ide-cd', ',bus=ide.1,bootindex=1', readonly=True)
    start = time.monotonic()
    log.parent.mkdir(parents=True, exist_ok=True)
    with log.open('wb') as file:
        try:
            result = sp.run(command, cwd=work, stdout=file, stderr=sp.STDOUT, timeout=timeout, check=False)
        except sp.TimeoutExpired:
            raise RuntimeError(f'Guest exceeded {timeout} host seconds; see {log}') from None
    lines = log.read_text(errors='replace').splitlines()
    found = any(re.search(r'(?:^|cloud-init\[\d+\]:\s+)' + re.escape(marker) + r'\s*$', line)
                for line in lines)
    powered_off = any(line.rstrip().endswith('reboot: Power down') for line in lines)
    require(result.returncode == 0 and found and powered_off,
            f'Guest test failed (QEMU {result.returncode}, {marker}: {found}, poweroff: {powered_off}); see {log}')
    print(f'Guest powered off after {time.monotonic() - start:.0f}s; {log}', flush=True)
