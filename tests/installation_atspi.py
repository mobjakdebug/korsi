"""Observe the optional host windows on an isolated AT-SPI bus with disposable logs."""
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parent))
from accessibility import Atspi, drain, expect, launch, registry, xdo
from installer import POST_LINE, PROGRESS, counters, initial_summary, install_summary, installer


# Use Xvfb key positions so xdotool cannot supply a missing Latin symbol itself.
LANGUAGE = 'ctrl+46'  # L / م
GUIDE = 'ctrl+42'     # G / ل
CLOSE = 'ctrl+25'     # W / ص


@contextmanager
def window(mode, work, title, initial):
    python = Path('.venv/bin/python')
    with launch(str(python) if python.is_file() else sys.executable, '-B', 'iso/vm_test.py', mode,
                '--forma', str(work)) as process:
        win = xdo('search', '--sync', '--onlyvisible', '--name', '^Korsi · ' + title + '$').splitlines()[0]
        xdo('windowfocus', win)
        expect('Close', Atspi.Role.PUSH_BUTTON)
        expect(initial, Atspi.Role.HEADING, focused=False)
        yield
        xdo('key', CLOSE)
        assert process.wait(timeout=6) == 0


def check(work, events):
    log = work / 'install.serial.log'

    def append(record):
        with log.open('ab') as out:
            out.write(record)

    def heard(heading, *, detail='', urgent=False):
        expect(heading, Atspi.Role.HEADING, focused=False)
        expected = (2 if urgent else 1, heading + (' ' + detail if detail else ''))
        deadline = time.monotonic() + 4
        while not events and time.monotonic() < deadline:
            drain()
            time.sleep(0.03)
        # Include queued events from the same file update or language change.
        time.sleep(0.25)
        drain()
        assert events == [expected], (expected, events)
        events.clear()

    def quiet():
        time.sleep(0.5)
        drain()
        assert not events, events

    planner = ('Wait for Forma on the VM display. After Finish review or Cancel, wait for the result here. '
               'If the screen stays the same, do not press the key again.')
    reviewed = ('Forma applied no settings. A short trial may end here. For a full install, '
                'wait for Anaconda’s first summary on the serial console.')
    log.write_bytes(initial_summary(True).split(installer.MEDIA_VERIFIED)[0])
    with window('startup', work, 'Installer startup', 'Starting Linux'):
        quiet()
        expect('Serial console', Atspi.Role.LABEL, focused=False)
        expect('Leave the serial console untouched during startup. This window cannot select a disk or start installation.',
               Atspi.Role.LABEL, focused=False)
        append(b'private console text\nKORSI_MEDIA_VERIFIED\n')
        heard('Media checks finished')
        append(b'KORSI_PLANNER_STARTED\n')
        heard('Disk review in Forma', detail=planner)
        xdo('key', LANGUAGE)
        heard('بازبینی دیسک‌ها در فورما', detail='منتظر نمایش فورما در ماشین مجازی بمانید. پس از «پایان بازبینی» یا «لغو»، '
              'نتیجه را اینجا ببینید. اگر تصویر تغییر نکرد، دوباره کلید نزنید.')
        append(b'KORSI_PLANNER_EXIT=69\nKORSI_PLANNER_STOPPED\r')
        quiet()
        append(b'\n')
        heard('بازبینی دیسک‌ها متوقف شد', urgent=True,
               detail='در بررسی دیسک، نوشتن یا آزادسازی غیرمنتظرهٔ بلوک‌ها دیده شد. هر دو تصویر دیسک را برای بررسی نگه دارید. '
               'این آزمون را ادامه ندهید.')
        xdo('key', LANGUAGE)
        heard('Disk review stopped', urgent=True,
              detail='The disk check found unexpected writes or discards. Keep both disk images for inspection. '
              'Do not continue this trial.')
        append(b'private later text\nKernel panic\n')
        quiet()
        expect('Close', Atspi.Role.PUSH_BUTTON)
    assert list(work.iterdir()) == [log]

    summary = initial_summary(True)
    before, rest = summary.split(installer.PLANNER_REVIEWED)
    log.write_bytes(before)
    with window('startup', work, 'Installer startup', 'Disk review in Forma'):
        heard('Disk review in Forma', detail=planner)
        append(installer.PLANNER_REVIEWED)
        quiet()
        append(b'\n')
        heard('Disk review finished', detail=reviewed)
        xdo('key', LANGUAGE)
        heard('بازبینی دیسک‌ها پایان یافت', detail='فورما هیچ تنظیمی را اعمال نکرد. آزمون کوتاه ممکن است همین‌جا پایان یابد. '
              'برای نصب کامل، منتظر نخستین صفحهٔ خلاصهٔ آناکوندا در کنسول سریال بمانید.')
        expect('بستن', Atspi.Role.PUSH_BUTTON)
    with window('startup', work, 'Installer startup', 'Disk review finished'):
        heard('Disk review finished', detail=reviewed)
        append(rest.removeprefix(b'\n'))
        heard('Anaconda reached the first summary', detail='Leave short trials untouched. For a full install, '
              'review both disks in Anaconda and check for writes on the host before confirming.')
        append(b'private account entry\nKernel panic\n')
        quiet()
        expect('Full install guide', Atspi.Role.PUSH_BUTTON, 'Ctrl+G', focused=False)
        xdo('key', GUIDE)
        heard('Anaconda on the serial console', detail='Examples for fresh VM disks only. Leave short trials untouched. '
              'This guide cannot see the VM.')
        for label in ('[x] DISK: 20 GiB (vda)', '[ ] DISK: 512 MiB (vdb)', '1 disk selected; 20 GiB capacity; 20 GiB free',
                      'python3 -B iso/vm_test.py check-writes "$work"'):
            expect(label, Atspi.Role.LABEL, focused=False)
        xdo('key', LANGUAGE)
        heard('آناکوندا در کنسول سریال', detail='نمونه برای دیسک‌های مجازی تازه است. در آزمون کوتاه هیچ کلیدی نزنید. '
              'راهنما به ماشین مجازی وصل نیست.')
        expect('بازگشت به خلاصه', Atspi.Role.PUSH_BUTTON, 'Ctrl+G', focused=False)
        expect('بستن', Atspi.Role.PUSH_BUTTON)
        xdo('key', 'Escape')
        heard('آناکوندا به نخستین صفحهٔ خلاصه رسید', detail='در آزمون کوتاه هیچ کلیدی نزنید. برای نصب کامل، هر دو دیسک را '
              'در آناکوندا بازبینی کنید و پیش از تأیید، روی میزبان بررسی کنید که چیزی روی دیسک‌ها نوشته نشده باشد.')
        expect('راهنمای نصب کامل', Atspi.Role.PUSH_BUTTON, 'Ctrl+G', focused=False)
        expect('بستن', Atspi.Role.PUSH_BUTTON)
    assert list(work.iterdir()) == [log]

    raw = install_summary().replace(b'aurora', b'private-user')
    log.write_bytes(raw + PROGRESS)
    proof = work / installer.PRECONFIRMATION
    proof.write_text(json.dumps({'disks': counters(), 'serial_bytes': len(raw),
                                 'serial_sha256': hashlib.sha256(raw).hexdigest()}))
    with window('progress', work, 'Installation progress', 'Preparing the installation'):
        quiet()
        copying = ('Anaconda calls the ISO copy “Downloading”. No internet is needed. The percentage tracks the copy only. '
                   'The package count may take a while to appear.')
        append(b'Downloading packages\r\n')
        heard('Preparing packages offline', detail=copying)
        append(b'Downloading 494 RPMs, 454.48 MiB / 487.56 MiB (93%) done.\r\n')
        quiet()
        xdo('key', LANGUAGE)
        heard('آماده‌سازی آفلاین بسته‌ها', detail='آناکوندا هنگام کپی از فایل ایزو «\u2066Downloading\u2069» می‌نویسد. اینترنت لازم نیست. '
              'درصد فقط مربوط به کپی است. نمایش شمارندهٔ بسته‌ها ممکن است کمی طول بکشد.')
        append(b'Preparing transaction from installation source\r\nConfiguring private-package.noarch\r\n')
        quiet()
        xdo('key', LANGUAGE)
        heard('Preparing packages offline', detail=copying)
        append(b'Installing first.x86_64 (1/494)\r\n')
        heard('Installing packages')
        for i in range(2, 495):
            append(f'Installing package-{i}.noarch ({i}/494)\r\n'.encode())
        expect('Package 494 of 494', Atspi.Role.PROGRESS_BAR, focused=False)
        quiet()
        append(b'Configuring package-494.noarch\r\n')
        heard('Configuring the system')
        append(b'Configuring private-package.noarch\r\n')
        quiet()
        append(b'Generating initramfs\r\n')
        heard('Building the startup image')
        xdo('key', LANGUAGE)
        heard('ساخت تصویر راه‌اندازی')
        xdo('key', LANGUAGE)
        heard('Building the startup image')
        append(POST_LINE)
        heard('Package list verified')
        append(b'Installation complete. Press ENTER to quit\n')
        heard('Finish in Anaconda', detail='The package list matches. If Anaconda is asking you to press Enter to quit, '
              'do so in its console. Wait for the host to check the second disk.')
        append(b'reboot: Power down\n')
        heard('Waiting for the disk check')
        (work / 'install.passed').touch()
        heard('Installation checks passed')
        for command in ['niri-session', 'Super+D', 'korsi setup', 'korsi session']:
            expect(command, Atspi.Role.HEADING, focused=False)
        expect('Sign in on the VM console with your local account. Use the US keyboard layout. '
               'Type this command and press Enter to start Niri.', Atspi.Role.LABEL, focused=False)
        expect('Save your work. Leave Korsi with Alt+Shift+E and Enter. Close Foot. Leave Niri with Super+Shift+E and Enter. '
               'The console stays signed in. Type exit there and press Enter to log out.', Atspi.Role.LABEL, focused=False)
        xdo('key', LANGUAGE)
        heard('بررسی‌های نصب موفق بود')
        expect('در کنسول ماشین مجازی با حساب محلی خود وارد شوید. چیدمان صفحه‌کلید آمریکایی است. '
               'برای اجرای نیری این دستور را بنویسید و کلید ورود را بزنید.', Atspi.Role.LABEL, focused=False)
        xdo('key', LANGUAGE)
        heard('Installation checks passed')
        expect('Close', Atspi.Role.PUSH_BUTTON)
        log.unlink()
        heard('Progress unavailable', urgent=True,
              detail='Check the VM and host terminal for details. This window cannot resume or stop installation.')

    boot = work / 'private-boot.serial.log'
    snapshot = (b'[ TIME ] Timed out waiting for device private.\r\n[DEPEND] Dependency failed for private.\n'
                b'You are in emergency mode.\r\n[  OK  ] Mounted home.mount - /home.\r\n'
                b'private-host login: private-user\r\nKernel panic - not syncing: private session\n')
    boot.write_bytes(snapshot)
    python = Path('.venv/bin/python')
    with launch(str(python) if python.is_file() else sys.executable, '-IB', 'iso/review.py', '--boot-report', str(boot)) as proc:
        win = xdo('search', '--sync', '--onlyvisible', '--name', '^Korsi · Boot report$').splitlines()[0]
        xdo('windowfocus', win)
        expect('Close', Atspi.Role.PUSH_BUTTON)
        heard('Emergency mode recorded', urgent=True, detail='A serial login prompt appeared later. '
              'Keep this boot marked as interrupted. Check local login on the VM display separately.')
        expect('Login prompt: seen', Atspi.Role.LABEL, focused=False)
        expect('Device timeouts: 1', Atspi.Role.LABEL, focused=False)
        expect('Mount messages: \u2066/home\u2069', Atspi.Role.LABEL, focused=False)
        with boot.open('ab') as out:
            out.write(b'private session update\n')
        quiet()
        xdo('key', LANGUAGE)
        heard('حالت اضطراری ثبت شد', urgent=True, detail='کنسول سریال پس از وقفه در راه‌اندازی، درخواست ورود داد. '
              'ورود محلی را جداگانه روی نمایشگر ماشین مجازی بررسی کنید.')
        expect('بستن', Atspi.Role.PUSH_BUTTON)
        expect('خطاهای وابستگی: ۱', Atspi.Role.LABEL, focused=False)
        expect('پیام‌های اتصال: \u2066/home\u2069', Atspi.Role.LABEL, focused=False)
        xdo('key', CLOSE)
        assert proc.wait(timeout=6) == 0
    assert boot.read_bytes() == snapshot + b'private session update\n'


if __name__ == '__main__':
    if not __debug__ or os.environ.get('KORSI_TEST_BUS') != '1' or str(Path.home()) != os.getenv('XDG_RUNTIME_DIR'):
        sys.exit('Use tools/services-check.sh --installer-atspi')
    os.environ['DBUS_SYSTEM_BUS_ADDRESS'] = os.environ['DBUS_SESSION_BUS_ADDRESS']
    with registry(), tempfile.TemporaryDirectory(dir=Path.home()) as folder:
        events = []
        listener = Atspi.EventListener.new(lambda event, *_: events.append((event.detail1, event.any_data)))
        assert listener.register('object:announcement')
        try:
            check(Path(folder), events)
        finally:
            listener.deregister('object:announcement')
    print('Installer AT-SPI: bilingual stages, stop warning, package silence, host verdict and boot report passed.')
