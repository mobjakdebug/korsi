#!/usr/bin/env python3
"""Capture a real VM framebuffer; visual inspection is still required."""
import glob
import os
import pathlib
import socket
import subprocess
import sys
import time

from PIL import Image

images = glob.glob(os.path.join(sys.argv[1], '*.iso'))
if len(images) != 1:
    raise SystemExit('Expected exactly one ISO')
out = pathlib.Path('boot-test-output').resolve()
out.mkdir(exist_ok=True)
monitor = str(out / 'monitor.sock')
accel = 'kvm:tcg' if os.access('/dev/kvm', os.R_OK | os.W_OK) else 'tcg'
cmd = ['qemu-system-x86_64', '-machine', f'pc,accel={accel}', '-m', '4096',
       '-smp', '2', '-vga', 'virtio', '-display', 'none', '-boot', 'd',
       '-cdrom', os.path.abspath(images[0]), '-monitor', f'unix:{monitor},server=on,wait=off',
       '-serial', f'file:{out / "serial.log"}', '-no-reboot']
with open(out / 'qemu.log', 'w') as log:
    vm = subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT)
    try:
        for _ in range(60):
            if os.path.exists(monitor):
                break
            if vm.poll() is not None:
                raise RuntimeError('QEMU exited before opening monitor')
            time.sleep(1)
        sock = socket.socket(socket.AF_UNIX)
        sock.settimeout(10)
        sock.connect(monitor)
        sock.recv(4096)
        def command(text):
            sock.sendall((text + '\n').encode())
            time.sleep(1)
            return sock.recv(8192)
        for delay, label in [(90, 'boot'), (210, 'desktop')]:
            time.sleep(delay)
            ppm = out / f'{label}.ppm'
            command(f'screendump {ppm}')
            Image.open(ppm).save(out / f'{label}.png')
            ppm.unlink()
        # Open the launcher using the documented shortcut.
        command('sendkey meta_l-d')
        time.sleep(15)
        ppm = out / 'launcher.ppm'
        command(f'screendump {ppm}')
        Image.open(ppm).save(out / 'launcher.png')
        ppm.unlink()
        sock.close()
    finally:
        vm.terminate()
        try:
            vm.wait(timeout=10)
        except subprocess.TimeoutExpired:
            vm.kill()
