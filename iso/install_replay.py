"""Read a saved Fedora 45 installation through shutdown, without opening the VM or its disks."""
import re

import vm_test as vm
from image_inputs import require


PREPARATION = (
    b'Setting up the installation environment', b'Configuring storage',
    b'Running pre-installation scripts', b'Running pre-installation tasks',
    b'Installing the software', b'Downloading packages', b'Preparing transaction from installation source',
)
STORAGE = (
    b'Creating disklabel on /dev/vda', b'Creating ext4 on /dev/vda2',
    # Both pinned trials printed this Btrfs line four times for the same partition.
    *([b'Creating btrfs on /dev/vda3'] * 4), b'Creating efi on /dev/vda1',
)
FINISH = (
    b'Finalizing installation', b'Complete!', b'Installation complete. Press ENTER to quit: ',
    b'[terminated]', b'[  OK  ] Reached target poweroff.target - System Power Off.',
)
# The serial console may close a systemd OSC 3008 context just before the kernel timestamp.
POWER_DOWN = re.compile(rb'^(?:\x1b\]3008;end=[0-9a-f]{32}\x1b\\)?\[ *\d+\.\d+\] reboot: Power down\r?\n\Z', re.M)


def check_stages(tail, count):
    """Check the position of the numbered RPM sequence and each complete task line."""
    text = vm.serial_text(tail)
    require(re.match(rb'\s*[bB]\s*={40,}\s*Progress\r?\n', text) and text.count(b'Progress') == 1,
            'Expected one complete installation progress page')
    require(not re.search(rb'\[ *(?:FAILED|DEPEND) *\]', text), 'The console reports a failed unit or dependency')
    require(b'KORSI_' in text,
            f'Incomplete replay: {count} package records matched, but the installed inventory '
            'was never confirmed. Do not boot this disk.')
    require(len(vm.INVENTORY_LINE.findall(tail)) == 1 and text.count(b'KORSI_') == 1,
            'Expected one complete inventory result and no other installer markers after confirmation')

    def position(label):
        # A copied or partially redrawn heading must not replace a missing line.
        # systemd on ttyS0 sent three carriage returns. Anaconda sends at most one.
        ending = rb'\r{0,3}\n' if label == FINISH[-1] else rb'\r?\n'
        line = re.search(rb'^' + re.escape(label) + ending, text, re.M)
        require(line and text.count(label) == 1, f'Expected one complete line: {label.decode()}')
        return line.start()

    prepare = [position(label) for label in PREPARATION]
    setup = [position(label) for label in vm.SETUP_TASKS]
    finish = [position(label) for label in FINISH]
    verified = text.index(vm.INSTALLATION_VERIFIED)
    stages = [*prepare, *setup, verified, *finish]
    require(stages == sorted(stages), 'Installer stages out of order')

    creation = list(re.finditer(rb'^Creating [^\n]* on /dev/[^\n]*$', text, re.M))
    require(tuple(row[0].removesuffix(b'\r') for row in creation) == STORAGE
            and prepare[1] < creation[0].start() and creation[-1].end() < prepare[2],
            'Unexpected storage operations on the lab disks')
    records = list(vm.PACKAGE_RECORD.finditer(text))
    # The other two "Installing" headings are the software and boot loader tasks.
    require(len(records) == count and len(re.findall(rb'^Installing ', text, re.M)) == count + 2
            and prepare[-1] < records[0].start() and records[-1].end() <= setup[0],
            'Expected every package between transaction preparation and boot loader setup')
    require(text.count(b'reboot: Power down') == 1 and POWER_DOWN.search(text),
            'Expected one final kernel poweroff line')


def replay_complete(work, inventory):
    """Extend the existing package replay. Never infer a disk verdict from serial output."""
    # Both readers must see the same saved recording, even if a live work directory was supplied.
    paths = (work / 'install.serial.log', work / vm.PRECONFIRMATION, inventory)

    def revisions():
        return [(s.st_dev, s.st_ino, s.st_ctime_ns, s.st_size) for s in (p.stat() for p in paths)]

    before = revisions()
    result = vm.replay_packages(work, inventory)
    check_stages(vm.reviewed_tail(work), result['package_records'])
    require(revisions() == before, 'The recording changed during replay')
    return result
