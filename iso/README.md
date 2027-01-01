# Offline Fedora 45 installer

This experimental image targets a **disposable x86-64 UEFI VM**. It uses Fedora's Anaconda text installer and a pinned repository on the ISO. Fedora supplies the Niri session; Korsi supplies Lahaf Studio, Essentials, Software and the optional `korsi session` command with [Super+V](../docs/clipboard.md). The first [offline text installation](../docs/testing.md#offline-installation-result) used **0.6.0-dev.3** desktop RPMs. See the [0.7 roadmap](../docs/roadmap.md#07--installation) for the separate first-boot and graphical installer tests.

**Keep the ISO and RPMs local.** They use a disposable Korsi signing key. Public binary distribution is pending the [license and source review](../THIRD_PARTY.md). For your everyday desktop, use the [source launcher](../README.md#start-here).

**VM only.** The test package list omits device firmware for many Wi-Fi adapters and graphics cards. Hardware that works in the installer may stop working after the first reboot. [Check the firmware inventory](#check-installer-firmware).

**Just want to see the interface?** [Open the planner](#preview-the-storage-planner) on your desktop with `.venv/bin/python -IB iso/review.py --planner`. It uses fixed samples and works without a VM or ISO. [راهنمای فارسی](#راهنمای-نصب-آزمایشی)

## Quick installer checks

Run `./tools/check.sh installer` after changing the boot menu, Forma screens or installation checks. It uses Python and [Qt Quick Test or PySide6](../docs/testing.md#routine-checks), runs offline and has a 60-second limit. It needs no ISO, disk images or VM. Add `--windows` for the PySide6 host window tests.

To reproduce the package check from a previous VM run, keep its `before-install.json` and `install.serial.log` together in a private directory. Supply the matching build’s `packages.txt`:

```sh
./tools/check.sh installer --replay "$work" "$cache/installer-a/packages.txt"
```

Replay checks the reviewed disk and account choices, counters, confirmation and numbered package records. For a recording saved **after poweroff**, use the stricter check instead:

```sh
./tools/check.sh installer --replay-complete "$work" "$cache/installer-a/packages.txt"
```

This also checks the disk creation messages for the two-disk trial, the order of Fedora 45’s preparation and setup tasks, one inventory message, the Enter prompt and the final shutdown lines. If all package records match but the inventory message is missing, keep the recording and check the VM status. For an interrupted run, preserve the disks and repeat in a fresh work directory. [Interrupted trial](../docs/installation-plan.md#5g37-replay-the-interrupted-installation) [Replay results](../docs/testing.md#complete-installation-replay)

Anaconda’s package records show names and architectures. Verify installed versions separately. Neither replay opens the guest disks or writes `install.passed`. Use [the menu preview](#preview-the-boot-menu) for firmware changes and a [full VM test](#test-installation-on-disposable-disks) for installation and first boot. [Measured times and scope](../docs/testing.md#quick-installer-checks)

## Preview the boot menu

| Choose with ↑ / ↓ and Enter | Before you install · پیش از نصب |
| :---: | :---: |
| [![Korsi UEFI boot menu in OVMF](../docs/images/boot-menu.webp)](../docs/images/boot-menu.webp) | [![Offline guide to the virtual disks, local administrator, confirmation and first boot](../docs/images/boot-guide.webp)](../docs/images/boot-guide.webp) |

GRUB waits for a choice. **Before you install** opens the illustrated guide. **Enter** there opens the [text instructions](media.txt), also available on the serial console. **Esc** closes the text, then **Esc** returns to the main menu. **Power off** exits before Linux starts. If graphics are unavailable, use the firmware text menu. The full image’s two install choices start Anaconda on the display or serial console. There is no live desktop option yet.

For menu development, `preview` uses only the four Fedora EFI files from the verified netinst cache or the exact pinned 0.4 lab ISO. It adds the same GRUB configuration, theme, instructions and notices as the full builder. The temporary image has **no Linux kernel, Kickstart, installer runtime or RPMs**. This avoids downloading or signing packages to change the menu. Use a regular user with `xorriso`, `mkfs.fat`, `mtools` and the [VM tools](#test-installation-on-disposable-disks). Choose one of these offline commands from the repository root:

```sh
python3 -B iso/vm_test.py --memory 256 preview --cache build/fedora45 build/preview
# Or, with the original pinned lab ISO:
python3 -B iso/vm_test.py --memory 256 preview --previous-media /path/to/old.iso build/preview-old
```

The harness uses two new virtual disks and no network. It checks keyboard focus on the serial output, opens both guides, returns to the original screen, checks write and discard counters, selects **Power off** and compares both disk hashes. Review `menu.ppm`, `selected.ppm`, `guide.ppm`, `text.ppm` and `back.ppm` in the new work directory. Add `--with-planner` after `preview` to check the [optional Forma row](#review-disks-inside-the-guest) and save `planner.ppm` without opening it. The temporary image is removed. This test cannot create `install.passed`. [Results and artwork instructions](../docs/testing.md#uefi-boot-menu)

### راهنمای نصب آزمایشی

<div dir="rtl" lang="fa">

این نسخه فقط برای آزمایش در ماشین مجازی است. بسته‌های میان‌افزار بسیاری از کارت‌های وای‌فای و گرافیک در سیستم نصب‌شده وجود ندارند. ممکن است دستگاهی که در محیط نصب کار می‌کند، پس از راه‌اندازی دوباره کار نکند. [بررسی میان‌افزار](#check-installer-firmware)

پیش از ساخت دیسک‌ها، دستور `install` فضای آزاد میزبان را در مسیری که برای ماشین مجازی انتخاب کرده‌اید بررسی می‌کند. برای آزمون کامل دست‌کم ۲۵۶۰ مِبی‌بایت و برای توقف پس از بازبینی یا در نخستین صفحهٔ خلاصه ۶۴ مِبی‌بایت لازم است. با `--file-ram` اندازهٔ حافظهٔ ماشین مجازی را هم به این مقدار اضافه کنید. فضایی رزرو نمی‌شود و ممکن است بعداً به فضای بیشتری نیاز داشته باشید. [جزئیات آزمون](#test-installation-on-disposable-disks)

در منوی آغازین، گزینهٔ **Before you install** راهنمای فارسی و انگلیسی را باز می‌کند. با کلید **Esc** به منو برگردید. برای خروج بدون شروع نصب، **Power off** را انتخاب کنید.

برای دیدن [پیش‌نمایش طرح دیسک](#preview-the-storage-planner)، از پوشهٔ پروژه با پایتون مجهز به PySide6 دستور `.venv/bin/python -IB iso/review.py --planner` را اجرا کنید. در [صفحهٔ خوشامدگویی](../docs/images/planner-welcome-fa.webp) **فارسی** و سپس **ادامه** را بزنید. این پنجره فقط دو دیسک نمونه را نشان می‌دهد و به ماشین مجازی یا فایل ایزو نیازی ندارد. با **F11** وارد حالت تمام‌صفحه شوید یا به اندازهٔ قبلی برگردید.

در پنجره‌های راهنمای نصب، گزارش راه‌اندازی و بازبینی روی میزبان، با چیدمان فارسی هم می‌توانید از همان کلیدها استفاده کنید. برای تغییر زبان **Ctrl+م**، برای بستن پنجره **Ctrl+ص** و در نخستین صفحهٔ خلاصه برای دیدن راهنما یا بازگشت از آن **Ctrl+ل** را بزنید. چیدمان صفحه‌کلید عوض نمی‌شود.

در [صفحهٔ انتخاب دیسک](../docs/images/planner-disk-fa.webp) هیچ دیسکی از پیش انتخاب نشده است. دیسک نمونهٔ ۲۰ گیبی‌بایتی را برگزینید و **دیدن طرح** را بزنید. [فایل‌های راه‌اندازی و فضای مشترک سیستم و پوشهٔ خانگی](../docs/images/planner-layout-fa.webp) را بررسی کنید. **نمایش در پایانه** طرح را به صورت JSON نشان می‌دهد. دیسک‌ها تغییر نمی‌کنند و طرح به آناکوندا فرستاده نمی‌شود. با **Esc** به مرحلهٔ قبل بازگردید. بازگشت به صفحهٔ زبان، انتخاب دیسک را پاک می‌کند. با **Ctrl+W** پنجره را ببندید.

در صفحهٔ انتخاب دیسک، برای [آزمایش صفحه‌کلید](#test-typing-in-forma) کلیدهای **Ctrl+K** یا با چیدمان فارسی **Ctrl+ن** را بزنید. با چیدمان فعلی، `سلام` یا `Aa1!` را در کادر بنویسید. **هرگز گذرواژه وارد نکنید.** این آزمایش فقط ورودی همین پنجره را بررسی می‌کند. **Ctrl+L** زبان راهنما را عوض می‌کند و چیدمان صفحه‌کلید و ورودی کنسول سریال را تغییر نمی‌دهد. با **Backspace** از نو شروع کنید یا با **Esc** به دیسک‌ها برگردید.

برای [تمرین بازبینی نهایی](#review-the-disks-in-forma) با داده‌های نمونه، همان دستور را بدون `--planner` اجرا کنید. در آزمون کامل، بازبینی نهایی پس از انتخاب مقصد و ساخت حساب در آناکوندا انجام می‌شود.

برای دیدن [مراحل راه‌اندازی نصب‌کننده](#follow-installer-startup)، پس از ساخته شدن گزارش، روی میزبان دستور `python3 -B iso/vm_test.py startup --forma "$work"` را با پایتون مجهز به PySide6 اجرا کنید. **Ctrl+L** زبان را عوض می‌کند. پنجره تا نخستین صفحهٔ خلاصه یا توقف بازبینی، آخرین مرحلهٔ ثبت‌شده را نشان می‌دهد. بستن آن اثری بر ماشین مجازی ندارد. هنگام راه‌اندازی در کنسول سریال چیزی ننویسید.

پنجره‌های راه‌اندازی و روند نصب روی میزبان، تغییر مرحله و هشدارها را به [صفحه‌خوان میزبان](../docs/testing.md#installer-accessibility) اعلام می‌کنند. شمار بسته‌ها روی نوار پیشرفت در دسترس است. نام بسته‌ها و متن کنسول در این اعلان‌ها نمی‌آیند. این قابلیت صفحه‌خوان را در ماشین مجازی فعال نمی‌کند.

در [تصویر آزمایشی دارای فورما](#review-disks-inside-the-guest)، گزینهٔ **Review disks in Forma (serial install)** برای بازبینی دیسک‌های ماشین مجازی است. ممکن است پیش از باز شدن پنجره، صفحه مدتی سیاه بماند. فورما در ماشین مجازی به‌صورت تمام‌صفحه اجرا می‌شود. اگر پنجرهٔ ماشین مجازی روی نمایشگر میزبان جا نمی‌شود، هنگام آغاز آزمون از `--display gtk-fit` استفاده کنید. در [آزمون دوم](../docs/testing.md#cancelling-in-the-installer-vm)، پس از انتخاب دیسک آزمایشی **لغو** را زدیم. هر دو دیسک بدون تغییر ماندند.

در فورما زبان را انتخاب کنید و **ادامه** را بزنید. در [پنجرهٔ ۶۴۰ در ۴۸۰](../docs/images/planner-small-fa.webp) هر دو دیسک و راهنمای ایمنی هم‌زمان دیده می‌شوند. در پنجره‌های کوچک‌تر از **Page Down** و **Page Up** استفاده کنید. فقط `/dev/vda` را انتخاب کنید. دیسک `/dev/vdb` با برچسب `KORSI_KEEP` باید دست‌نخورده بماند. پیش از **پایان بازبینی**، طرح پیشنهادی را بخوانید.

پس از **پایان بازبینی** یا **لغو**، اگر تصویر عوض نشد، **دوباره کلید نزنید**. نتیجه را در [پنجرهٔ راه‌اندازی روی میزبان](#after-finish-review-or-cancel) ببینید. در آزمون کامل، منتظر نخستین صفحهٔ خلاصهٔ آناکوندا در کنسول سریال بمانید. انتخاب دیسک در فورما به آناکوندا منتقل نمی‌شود.

اگر پیام `KORSI_PLANNER_STOPPED` را دیدید، آزمایش را ادامه ندهید. [پنجرهٔ راه‌اندازی](#follow-installer-startup) با استفاده از کد خروج، مرحلهٔ توقف را به فارسی یا انگلیسی توضیح می‌دهد. پیش از آزمون بعدی، گزارش هر دو دیسک را روی میزبان بررسی کنید. برای نصب متنی از ماشین مجازی تازه استفاده کنید. با **پایان بازبینی** هیچ تنظیمی اعمال نمی‌شود. با گزینهٔ `--stop-after-review` ماشین مجازی در همین مرحله متوقف می‌شود.

برای [آزمون بازگشت به آناکوندا](#stop-at-the-first-summary)، به‌جای آن از `--stop-at-summary` استفاده کنید. **در کنسول سریال هیچ کلیدی نزنید.** آزمون در نخستین صفحهٔ خلاصه، پیش از انتخاب مقصد و ساخت حساب، متوقف می‌شود و میزبان هر دو دیسک را بررسی می‌کند. برای نصب کامل، آزمایش تازه‌ای را بدون این دو گزینه آغاز کنید و انتخاب دیسک و ساخت حساب را در آناکوندا انجام دهید.

در [آزمون سوم](../docs/testing.md#finishing-the-review-in-the-installer-vm)، [پایان بازبینی](../docs/images/installer-vm-finish-fa.webp) را زدیم. آناکوندا پیام `Starting automated install....` را نشان داد و سپس برای انتخاب مقصد و ساخت حساب منتظر ماند. هر دو دیسک دست‌نخورده ماندند. در نصب کامل هم ابتدا باید `Kickstart insufficient` و `No user will be created` را ببینید. اگر مقصد یا حساب از پیش تعیین شده بود، ادامه ندهید.

در آزمون ما هر دو دیسک از ابتدا انتخاب شده بودند، با اینکه گزینهٔ **Select all** علامت نداشت. علامت دیسک ۵۱۲ مِبی‌بایتی را بردارید و بررسی کنید که فقط دیسک مجازی خالی ۲۰ گیبی‌بایتی انتخاب شده باشد. در صفحهٔ بعد، گزینهٔ پیش‌فرض **Use All Space** را به **Use Free Space** تغییر دهید. طرح **Btrfs** را بررسی کنید و یک حساب مدیر محلی با گذرواژه بسازید.

برای مقایسهٔ سطرهای آناکوندا با [راهنمای نصب کامل](#full-install-guide)، در نخستین صفحهٔ خلاصه، در پنجرهٔ راه‌اندازی روی میزبان **Ctrl+G** را بزنید. با **Esc** به خلاصه برگردید. بدون ماشین مجازی هم می‌توانید راهنما را با دستور `.venv/bin/python -IB iso/review.py --install-guide` باز کنید. متن و انتخاب‌های نمایش‌داده‌شده نمونه‌اند. راهنما به کنسول وصل نمی‌شود و گذرواژه نمی‌گیرد.

در صفحهٔ خلاصه، پیش از زدن کلید **b**، دستور `check-writes` را طبق [راهنمای آزمون](#test-installation-on-disposable-disks) روی میزبان اجرا کنید. اگر بررسی ناموفق بود، نصب را شروع نکنید. بعد از شروع نصب می‌توانید [روند نصب](#follow-installation-progress) را با دستور `progress --forma` ببینید. نوار پیشرفت فقط تعداد بسته‌ها را نشان می‌دهد. بستن پنجره نصب را متوقف نمی‌کند. پس از پایان نصب و خاموش شدن ماشین مجازی، فایل ایزو را جدا کنید و ماشین را از دیسک نصب‌شده راه‌اندازی کنید.

پس از راه‌اندازی از روی دیسک، برای دیدن [گزارش راه‌اندازی](#check-a-boot-log) روی میزبان دستور `.venv/bin/python -IB iso/review.py --boot-report "$work/boot.serial.log"` را اجرا کنید. اگر [حالت اضطراری](../docs/images/boot-emergency-fa.webp) ثبت شده است، حتی اگر بعداً درخواست ورود دیدید، گزارش را برای بررسی نگه دارید. نمایشگر ماشین مجازی را هم جداگانه بررسی کنید. برای به‌روزرسانی گزارش، پنجره را ببندید و دوباره باز کنید.

در نصب آزمایشی تازه، پیش از تغییر سرویس‌ها، [آزمون پس از ورود](#measure-the-installed-guest) را با گزینهٔ `--check-services` و بدون `sudo` اجرا کنید. این آزمون فعال بودن سرویس ورود محلی روی `tty1`، غیرفعال بودن زمان‌سنج دریافت اطلاعات مخازن و ثبت سرویس `firewalld` در گذرگاه سیستم را بررسی می‌کند. اگر سرویس هنوز ثبت نشده است، پس از پایان راه‌اندازی آزمون را تکرار کنید. این بررسی به شبکه وصل نمی‌شود و درستی قوانین دیوارهٔ آتش را تأیید نمی‌کند.

برای باز کردن [راهنمای نخستین ورود](#first-login-guide) روی میزبان، دستور `.venv/bin/python -IB iso/review.py --first-login` را اجرا کنید. در نسخه‌های آزمایشی جدید، پیش از ورود راهنمای کوتاهی به انگلیسی می‌بینید. در کنسول ماشین مجازی با حساب محلی خود و چیدمان آمریکایی وارد شوید. با `niri-session` میزکار نیری را اجرا کنید. با **Super+D** برنامهٔ **Foot** را پیدا کنید و باز کنید. در پایانه `korsi setup` را اجرا کنید. با **Ctrl+L** زبان برنامه را تغییر دهید. در صورت نیاز حالت کم‌مصرف را فعال کنید. پنجره را ببندید و `korsi session` را اجرا کنید. در پنجرهٔ کرسی با **Alt+Shift+Space** بین تایپ فارسی و انگلیسی جابه‌جا شوید. بسته‌ها همان نسخه‌های روی ایزو هستند. زمان بررسی به‌روزرسانی را خودتان انتخاب می‌کنید.

پس از ذخیرهٔ کارتان، با **Alt+Shift+E** و کلید ورود از کرسی خارج شوید. پایانهٔ **Foot** را ببندید. با **Super+Shift+E** و کلید ورود از نیری خارج شوید. حساب شما در کنسول هنوز باز است. در کنسول `exit` را بنویسید و کلید ورود را بزنید. پیش از ترک دستگاه مطمئن شوید که صفحهٔ ورود را می‌بینید.

اگر حروف لاتین در **Foot** هم‌عرض نیستند، می‌توانید [پنجرهٔ تازه‌ای با قلم‌های همراه کرسی](#a-fixed-width-font-for-foot) باز کنید. فرمان را در پایانهٔ ماشین مجازی اجرا کنید. قلم متن لاتین جت‌برینز مونو و قلم جایگزین فارسی وزیرمتن است. این تغییر فقط برای همان پنجره است. برای بازگشت، در پنجرهٔ تازه `exit` را اجرا کنید. در آزمون ما ورودی فارسی درست بود ولی ترتیب و اتصال حروف روی صفحه همچنان مشکل داشت.

پیش از اجرای فرمانی که از یک سطر دوزبانه کپی کرده‌اید، متن را در ویرایشگر بررسی کنید. در [آزمون انتخاب متن](../docs/testing.md#persian-terminal-selection)، با دوبار کلیک روی `45` در QTerminal، واژهٔ `سلام` کپی شد. در همان آزمون Xfce Terminal عدد `45` را کپی کرد. هیچ‌یک از این دو پایانه به ایزو اضافه نشده است.

در نصب‌های تازهٔ آزمایشی، دریافت دوره‌ای اطلاعات مخزن‌های DNF غیرفعال است. این تنظیم از حالت کم‌مصرف کرسی جداست. هنگام دسترسی به اینترنت، به‌روزرسانی‌های امنیتی را بررسی کنید. [روش بررسی و فعال‌سازی زمان‌بندی](#choose-when-to-refresh-metadata)

در تصویرهای آزمایشی که با [تنظیمات جدید](#incoming-ssh-on-new-images) ساخته می‌شوند، دیوارهٔ آتش فعال است و مجوز ورود از راه `SSH` از ناحیهٔ پیش‌فرض حذف می‌شود. برای اتصال به دستگاه‌های دیگر، برنامهٔ کارخواه `SSH` همچنان در دسترس است. تنظیمات نصب‌های قبلی تغییر نمی‌کند.

پس از ورود به سیستم نصب‌شده، در [آزمون نخستین راه‌اندازی](#measure-the-installed-guest) وضعیت SELinux هم بررسی می‌شود. خروجی `getenforce` باید `Enforcing` باشد. اگر نتیجه متفاوت بود، آزمون را متوقف کنید و گزارش راه‌اندازی را نگه دارید.

</div>

## Review the disks in Forma

| Destination, after selecting the empty disk | Review · بازبینی نصب |
| :---: | :---: |
| [![Only the 20 GiB disk is selectable. The 512 MiB disk is locked.](../docs/images/review-disk-en.webp)](../docs/images/review-disk-en.webp) | [![Persian review of the disk, partitioning, preserved drive, administrator and offline source](../docs/images/review-summary-fa.webp)](../docs/images/review-summary-fa.webp) |

**Preview with sample disks.** With [PySide6 Essentials](../README.md#run-the-preview) installed, run the following as a regular user in a graphical session. No VM or installation image is needed.

```sh
.venv/bin/python -IB iso/review.py
```

Nothing is selected when the window opens. Select the empty disk, choose **Review**, then check the destination against the summary. The second disk is for existing data and cannot be selected in this window. **Finish preview** ends the exercise. The preview reads no disk inventory, collects no passwords and writes no installation record.

**Keyboard:** Tab and Shift+Tab move focus, Space activates the focused control, Page Up/Down scroll, and Ctrl+L switches English and Persian. Esc returns from the review and clears the acknowledgement. Esc again or Ctrl+W closes the window. **F11** toggles full screen in all the desktop installer windows, including the guides, progress and boot report.

**Persian keyboard:** In the host review, startup, guides, progress and boot report, use the same key positions with the [standard Persian layout](../docs/testing.md#host-shortcuts-in-persian). **Ctrl+م** changes the language and **Ctrl+ص** closes the window. At the first summary, **Ctrl+ل** opens or closes the full installation guide. Your keyboard layout stays selected. The planner inside the VM and the serial console handle input separately.

**With an installer VM:** Complete steps 1 and 2 of the [disposable disk test](#test-installation-on-disposable-disks) in Anaconda. At step 3, you can replace the terminal check with this command on the host:

```sh
.venv/bin/python -B iso/vm_test.py check-writes --forma "$work"
```

This optional window reviews the existing Anaconda choices. It supports exactly the two lab disks, the English serial installer and a short ASCII login name such as `aurora`. **Check and record** repeats the checks against the running guest and writes the same evidence as `check-writes`. Wait for **Checks recorded** and a successful exit. If the check fails or you cancel, do not press **b**. The window never sends input to the VM. Final confirmation stays in Anaconda. [Test coverage](../docs/testing.md#offline-installation-review)

## Prepare the cache and build offline

From the repository root, use a regular user account. Prepare the two unsigned release-1 RPMs using the [offline RPM build instructions](../packaging/README.md#offline-rpm-builds), then sign copies using [`sign-test`](../packaging/README.md#sign-disposable-copies). The release-2 test app is optional for ISO builds. Use the same cache for the image inputs. The input tool needs Python 3.12+ with `hawkey`, GnuPG and RPM tools. The image builder also needs `rpm2cpio`, `cpio`, `xorriso`, `createrepo_c`, `mkfs.fat` and `mtools`. For package development, use the [offline DNF5 checks](../packaging/README.md#offline-essentials-transactions) to skip the ISO and emulator.

The 0.4 lab app RPM was built from source commit `989c40664518debff16b4a105030077cdd5be319`, before the [launcher selection fix](../docs/testing.md#application-menus) and the installer sources were added. To reproduce that unsigned RPM, use the 0.4 builder and spec, make the source archive from that commit with `SOURCE_DATE_EPOCH=1798329600`, then pass it to the RPM builder with `--source`. Its SHA-256 is `058cb2d779ee97c4c56299cea2632b372c313de8b43f415552ec04cc540f62f9`.

```sh
cache=build/fedora45
a="$cache/build-a"
python3 -B iso/image_inputs.py --cache "$cache" --fetch
```

Omit `--fetch` to verify an existing cache without networking. The tool checks the Fedora netinst image against Fedora's signed checksum, resolves the installed package set against the [pinned release metadata](../packaging/fedora/inputs.json) with weak dependencies disabled, and verifies RPM signatures and digests. The [installer pins](inputs.json) record the netinst image, the requested packages and the SHA-256 of the exact package lock. The ISO uses unmodified Fedora boot and stage2 binaries and includes their notices.

If you retained the original 0.4.0-dev.3 lab ISO, you can avoid downloading the 1.26 GB netinst again. Add `--packages-only` to `image_inputs.py`, then pass `--previous-media /path/to/old.iso` to `image.py`. This option accepts only the exact [pinned lab image](inputs.json) made with this netinst. It reuses ten Fedora files, including the installer runtime, kernel, firmware boot tools and notices. The builder supplies new boot configuration, packages, verification keys and metadata, and records the previous image digest as `boot_files_from`. It never modifies the old ISO.

**Using the 0.6.0-dev.3 source archive?** Use [the matching corrected builder](https://github.com/mobjakdebug/korsi/blob/a44cd026d6718443f1f4cc56a57db95d8f32bad5/iso/image.py) for `--previous-media`. It fixes a staging permission error when extracting read-only directories. The newer builder requires the theme files from the same checkout. Keep running as a regular user.

Build twice with the same tools and **the same signed RPM copies**. Each `sign-test` run generates a fresh key and signatures. Use new output directories.

```sh
iso=korsi-0.6.0-dev.3-fedora45-x86_64-uefi-lab.iso
for run in a b; do
  python3 -B iso/image.py --cache "$cache" --signed "$cache/signed" \
    --app "$a/korsi-0.6.0~dev.3-1.fc45.x86_64.rpm" \
    --runtime "$a/korsi-quickshell-0.3.2-1.fc45.x86_64.rpm" \
    "$cache/installer-$run" || exit 1
done
for file in "$iso" SHA256SUMS packages.txt packages.tsv buildinfo.json; do
  cmp "$cache/installer-a/$file" "$cache/installer-b/$file" || exit 1
done
(cd "$cache/installer-a" && sha256sum --check SHA256SUMS)
```

`buildinfo.json` records the Fedora inputs, test key fingerprint, unsigned and signed Korsi package digests, inventory digest and ISO digest. `packages.txt` records the expected `name.arch` and epoch, version and release of each installed package. The host-side `packages.tsv` lists the source RPM and license tags, ISO path, SHA-256, RPM file size and logical installed size for each package. Use it to start a source and license review. `SHA256SUMS` covers the ISO and all three reports. The ISO has a UEFI El Torito entry and an EFI system partition. Legacy BIOS and Secure Boot are outside this test.

See the [testing record](../docs/testing.md#fedora-45-rpm-and-installer-validation) for the pinned digests and validation scope.

### Estimate terminal package sizes

With the Fedora release metadata in the same cache, run this as a regular user:

```sh
python3 -B iso/image_inputs.py --cache "$cache" --estimate-terminals
```

This offline comparison checks the Fedora baseline against the installer lock, then resolves each request separately with weak dependencies disabled. It reports additional RPM filenames, compressed bytes and logical installed bytes as JSON. It needs no RPMs, signing keys or ISO, downloads nothing and leaves the cache alone. The results [estimate package sizes](../docs/testing.md#terminal-package-estimates). They do not establish installed disk usage, signature validity or language support. Run separately from `--fetch`, `--packages-only` or `--compare-apps`.

Compare `sakura`, `lxterminal` and `xfce4-terminal` to see the cost of three VTE applications. `sakura,dejavu-sans-mono-fonts` includes the font RPM, which can [affect other applications](../docs/testing.md#terminal-font-fallback). The current trial still uses Foot.

### Preview the storage planner

**On your desktop.** With [PySide6 Essentials](../README.md#run-the-preview) installed, run this from the source tree as a regular user. No Fedora cache, ISO, VM or special permissions are needed.

```sh
.venv/bin/python -IB iso/review.py --planner
```

| English | فارسی |
| :---: | :---: |
| [![Welcome and language choices](../docs/images/planner-welcome-en.webp)](../docs/images/planner-welcome-en.webp) | [![خوشامدگویی و انتخاب زبان](../docs/images/planner-welcome-fa.webp)](../docs/images/planner-welcome-fa.webp) |
| [![No destination selected and the second disk locked](../docs/images/planner-disk-en.webp)](../docs/images/planner-disk-en.webp) | [![انتخاب دیسک آزمایشی و نمایش دیسک قفل‌شده](../docs/images/planner-disk-fa.webp)](../docs/images/planner-disk-fa.webp) |
| [![EFI, boot and shared Btrfs space on the sample disk](../docs/images/planner-layout-en.webp)](../docs/images/planner-layout-en.webp) | [![طرح پیشنهادی روی دیسک نمونه](../docs/images/planner-layout-fa.webp)](../docs/images/planner-layout-fa.webp) |

1. Choose **English** or **فارسی** and press **Continue**. The language choice leaves your keyboard layout alone. **Ctrl+L** switches language on any page.
2. Focus starts on the first sample disk. Neither disk is selected. Optionally [test typing](#test-typing-in-forma). Press **Space** on the 20 GiB disk to select it. The 512 MiB disk labeled `KORSI_KEEP` stays locked.
3. Choose **View layout** to see the EFI and boot partitions and how Btrfs shares space between `/` and `/home`. **Esc** returns to the disk list with your choice intact. Going back to Language clears it.
4. **Print plan** writes one JSON draft to the terminal (`sample: true`, `applied: false`). **Cancel**, **Ctrl+W** or **Esc** on the welcome page exits without a draft. The preview never inspects your disks or sends settings to Anaconda.

The desktop window opens at about 90% of your screen’s width and height. Use **F11** or the full-screen button to expand it. On [small displays](../docs/images/planner-small-fa.webp) the artwork moves to the top. **Page Up/Down** scroll the content while the actions stay in view. [Window and keyboard checks](../docs/testing.md#installer-window-sizes)

### Preview in the Fedora installer runtime

To check the same steps with Fedora’s Qt and Quickshell, run the planner on the **Fedora installer filesystem** using twelve existing RPMs. This route uses your Wayland display and sample disks. It needs no VM, completed ISO build or PySide6. Use the [prepared cache and signed test packages](#prepare-the-cache-and-build-offline), `xorriso`, the RPM and GnuPG tools, `squashfuse`, `fusermount3` and Bubblewrap (`bwrap`). The host must allow unprivileged user namespaces and FUSE mounts. Run as a regular user:

```sh
python3 -B iso/preview_plan.py --cache "$cache" --signed "$cache/signed" \
  --app "$a/korsi-0.6.0~dev.3-1.fc45.x86_64.rpm" \
  --runtime "$a/korsi-quickshell-0.3.2-1.fc45.x86_64.rpm"
```

Use `--previous-media /path/to/old.iso` for the pinned 0.4 image. The command verifies the boot input and RPMs, mounts the installer runtime read-only and starts the planner with a private temporary home. It shares the Wayland socket. The preview has no host disks, host home directory or external network. Use a private compositor when testing changes to the code.

**Test without a display.** Add `--check-kiosk` to the same command. This runs the planner under the installer’s own GNOME Kiosk compositor on a private 1024 × 768 virtual monitor. It needs no host Wayland session. The [test driver](../tests/KioskPlan.qml) checks both languages on the welcome page, tries the typing exercise programmatically, selects the sample disk and checks the English and mirrored Persian layouts. It only runs in the temporary preview. The command requires a single unapplied sample plan and exits after the check. [Results](../docs/testing.md#installer-compositor)

**Development entry point.** In an existing unprivileged Wayland session on the Fedora installer, use `python3 -IB /run/install/repo/planner/guest.py --sample` with a [planner image](#review-disks-inside-the-guest).

`--lab` in place of `--sample` requests read-only checks of the disposable VM before opening the window and again before printing. It requires the offline UEFI setup, read-only ISO, disk identities, unpartitioned target, preservation filesystem, no mounts on those disks and zero writes and discards. It cannot prove that an unpartitioned disk is empty. The printed draft cannot substitute for the [host check](#test-installation-on-disposable-disks) or final confirmation. [Test scope](../docs/testing.md#installer-runtime-planner)

### Test typing in Forma

| English example | نمونهٔ فارسی |
| :---: | :---: |
| [![English instructions and a complete match for Aa1!](../docs/images/planner-keyboard-en.webp)](../docs/images/planner-keyboard-en.webp) | [![تأیید تایپ نمونهٔ فارسی در فورما](../docs/images/planner-keyboard-fa.webp)](../docs/images/planner-keyboard-fa.webp) |

On the [planner’s disk screen](#preview-the-storage-planner), choose **Test keyboard** or press **Ctrl+K** (**Ctrl+ن** on a standard Persian keyboard). Type `Aa1!` or `سلام` with your current keyboard layout. **Never enter a password here.** A line grows under the example as each character matches. On a mismatch, start again from the first character. **Backspace** clears the result. If focus moves, click the box or use **Tab** to return.

**Esc** or **Back to disks** clears the exercise and restores the disk selection. **Ctrl+W** cancels the whole review. The exercise compares direct key events and keeps only progress and match status. It never reads the clipboard or adds text to the draft. [Test coverage](../docs/testing.md#typing-in-forma)

This checks only what the Forma window receives. **Ctrl+L** switches the instructions. It leaves your layout alone. The serial installer receives input separately, and the installed VM console uses the US keymap. A match here cannot verify how a password will be typed there.

### Review disks inside the guest

**Experimental, for the two disposable VM disks only.** The [first trial](../docs/testing.md#first-live-forma-trial) stopped before the window appeared. The [second trial](../docs/testing.md#cancelling-in-the-installer-vm) verified cancellation. The [third](../docs/testing.md#finishing-the-review-in-the-installer-vm) reached the first Anaconda prompt. Both short tests left the disks unchanged. The standard serial entry remains available on new disks.

| Installer VM · no disk selected | ماشین مجازی · پس از پیمایش به پایین |
| :---: | :---: |
| [![The unselected 20 GiB target and disabled View layout button](../docs/images/installer-vm-disk-en.webp)](../docs/images/installer-vm-disk-en.webp) | [![دیسک دوم قفل است و در طرح نیست](../docs/images/installer-vm-preserved-fa.webp)](../docs/images/installer-vm-preserved-fa.webp) |

These two VM screenshots predate the [new welcome and layout](#preview-the-storage-planner). The [latest image](../docs/testing.md#installer-image-with-language-selection) requests full screen on the dedicated VM display. Check the device names as well as the sizes. Only `/dev/vda` is selectable. The locked `/dev/vdb` carries `KORSI_KEEP`.

To test the review, add `--with-planner` to the [ISO build](#prepare-the-cache-and-build-offline) and use a new output directory. This adds **Review disks in Forma (serial install)** to GRUB. The standard display and serial entries still use `korsi.ks` and skip Forma. All three choices verify the planner files, repository and RPMs before the installation summary.

[![The optional Forma entry selected on the UEFI menu](../docs/images/boot-planner.webp)](../docs/images/boot-planner.webp)

[Menu and full image checks](../docs/testing.md#updated-planner-image) · [Test typing in Forma](#test-typing-in-forma)

Start with a review that stops before installation. Set `media` to the new ISO path. The host needs a [QEMU display](#boot-with-the-iso-detached) and [KVM or explicit software emulation](#test-installation-on-disposable-disks).

```sh
python3 -B iso/vm_test.py --display gtk --virgl install --with-planner \
  --stop-after-review "$media" build/korsi-disk-review
```

1. The harness selects the extra row only after seeing it gain focus. [Follow startup](#follow-installer-startup) or wait for `KORSI_MEDIA_VERIFIED` and `KORSI_PLANNER_STARTED` in `install.serial.log`. The second message means the script requested a session on virtual console 6 as `install-user`. The display can go black while loading. Wait for Forma. Choose a language and **Continue**. **Ctrl+L** changes language. On a small display use **Page Down** to see the whole second disk and **Page Up** to return.
2. Select the 20 GiB test disk, choose **View layout** and review the excluded disk. **Finish review** asks the planner to check the disks again. It sends no storage settings or account details to Anaconda. **Cancel** or closing the window ends the trial. [Wait for the result on the host](#after-finish-review-or-cancel). `KORSI_PLANNER_STOPPED` can also mean that the session failed.
3. With `--stop-after-review`, the harness stops QEMU on the review result, checks ten write and discard counters and compares both disk hashes. Only a completed review can pass. Cancellation or failure exits unsuccessfully. This command never produces `install.passed`.

**If the review stops**, run `python3 -B iso/vm_test.py startup build/korsi-disk-review` or open the same report with `startup --forma`. New images write one `KORSI_PLANNER_EXIT` number before `STOPPED`. The [startup window](#follow-installer-startup) explains the result in either language. `no-draft` includes cancellation and closing the window. `session` means the status did not identify a more specific check. `writes` means the guest’s disk check reported unexpected activity. Keep both disk images and verify the host’s independent disk report. Never continue a stopped trial. The [display fix and diagnostic tests](../docs/testing.md#anaconda-display-environment) cover the optional entry only.

| [Simulated prior write](../docs/testing.md#display-fix-image) | شبیه‌سازی نوشتن روی دیسک پیش از نصب |
| --- | --- |
| [![English warning to keep both disk images and stop the trial](../docs/images/install-stopped-en.webp)](../docs/images/install-stopped-en.webp) | [![هشدار نگهداری هر دو تصویر دیسک و توقف آزمون](../docs/images/install-stopped-fa.webp)](../docs/images/install-stopped-fa.webp) |

To test the return to Anaconda, [stop at its first summary](#stop-at-the-first-summary). For a full trial, omit both stop options and use another new work directory. After `KORSI_PLANNER_REVIEWED`, switch to the [serial console](#test-installation-on-disposable-disks). Complete **all** the normal Anaconda choices manually, including unchecking `vdb`, selecting **Use Free Space** and Btrfs, creating an administrator, checking writes on the host and pressing **b** in Anaconda. [Validation and limitations](../docs/testing.md#forma-to-anaconda)

### Stop at the first summary

Use this trial to check that a successful Forma review leaves the disk and account choices to Anaconda. It boots the full installer and skips the package installation. Use a fresh directory and [KVM or explicit software emulation](#test-installation-on-disposable-disks).

```sh
python3 -B iso/vm_test.py --display gtk --virgl install --with-planner \
  --stop-at-summary "$media" build/korsi-forma-summary
```

Select the 20 GiB disk in Forma, review the layout and choose **Finish review**. **Leave the serial console untouched.** The host waits for the first Anaconda prompt, pauses QEMU, checks the attached drives and write counters, then stops QEMU and verifies both disk hashes and the final log. A pass requires a verified local source, the Korsi software selection, no configured destination and no new account. The same check works on the standard serial entry with `python3 -B iso/vm_test.py install --stop-at-summary "$media" build/korsi-text-summary`.

| Review the layout on the VM | پایان بازبینی در ماشین مجازی |
| :---: | :---: |
| [![FAT32, ext4, Btrfs and the manual choices in Anaconda](../docs/images/installer-vm-guidance-en.webp)](../docs/images/installer-vm-guidance-en.webp) | [![دکمهٔ پایان بازبینی و راهنمای انتخاب دیسک در آناکوندا](../docs/images/installer-vm-finish-fa.webp)](../docs/images/installer-vm-finish-fa.webp) |

**What to expect:** Anaconda can print `Starting automated install....` before asking for input. In the [booted trial](../docs/testing.md#finishing-the-review-in-the-installer-vm), the first summary still said `Kickstart insufficient` and `No user will be created`. Check for both messages on a full run too. Stop if either choice is already set.

The short trial creates neither `before-install.json` nor `install.passed`. A changed screen, cancellation or a failed check requires investigation. Keep the logs private. [Replay results and limits](../docs/testing.md#first-anaconda-summary)

### Review the source RPMs

Use [sources.py](sources.py) to see which source RPMs the **installed package set** needs and how much remains to download. It reads the three local installer reports, checks Fedora rows against a digest of the verified RPM headers, and groups binaries and license tags by source package. Use the original, trusted build directories with their `buildinfo.json`, unsigned RPMs and SRPMs. If your application and runtime were built separately, pass the respective directories. Omitted directories count as missing.

```sh
reports="$cache/installer-a"
python3 -B iso/sources.py --cache "$cache" --app "$a" --runtime "$a" \
  --fetch-index "$reports" > build/source-review.json
```

The first run with `--fetch-index` can download the Fedora release source index (about 6.1 MB) and Fedora key. It needs `zstd` to read the index. The tool checks the generated `installer-sources.lock` against its [pinned digest](inputs.json). Keep that lock, the key and the `srpms/` directory in the cache for disconnected use. Check `fedora.missing_bytes` before requesting downloads.

```sh
# Download only this source RPM if missing. Repeat --fetch for more names.
python3 -B iso/sources.py --cache "$cache" --app "$a" --runtime "$a" \
  --fetch foot-1.28.0-1.fc45.src.rpm "$reports" > build/source-foot.json

# Offline check. Exit 2 means the report lists missing source packages.
python3 -B iso/sources.py --cache "$cache" --app "$a" --runtime "$a" \
  --require-complete "$reports" > build/source-status.json
```

`--fetch-all` explicitly requests all missing Fedora payload sources, about **3.74 GB** from an empty cache. Each available Fedora source must match the locked size and SHA-256 and pass `rpmkeys` with the pinned Fedora key. A local match connects the binary and source hashes in the RPM build record to the unsigned binary digest recorded by the image builder. Corrupt inputs stop the review (exit 1). Nothing is installed.

The report describes the build records. It does not recheck the ISO itself, establish a complete source offer, or cover the boot files, initramfs and Anaconda runtime. Review [what remains before distribution](../THIRD_PARTY.md#local-installer-image) and [the test results](../docs/testing.md#payload-source-review).

### Collect RPM notices offline

Use [notices.py](notices.py) with `rpm2archive`, the [image build inputs](#prepare-the-cache-and-build-offline) and the three installer reports. Run as a regular user and choose a new output directory. The tool checks signatures, matches the two Korsi packages to the original unsigned builds and checks every RPM against `packages.tsv`. It needs no network or running VM.

```sh
python3 -B iso/notices.py --cache "$cache" --signed "$cache/signed" \
  --app "$a/korsi-0.6.0~dev.3-1.fc45.x86_64.rpm" \
  --runtime "$a/korsi-quickshell-0.3.2-1.fc45.x86_64.rpm" \
  "$cache/installer-a" build/rpm-notices
(cd build/rpm-notices && sha256sum --check --quiet SHA256SUMS)
```

In `notices.json`, look up `binaries` by `name.arch`. Each notice records its original path and why it was selected: `rpm_license` means RPM marked it `%license`; `filename` identifies a possible notice in documentation, license, Korsi asset or Qt Wayland protocol directories. Read exact bytes from `files/<sha256>`. Symlink targets are recorded as text. No package scripts run.

Start manual review with `sources_without_entries`. These are source packages for which none of the included binaries yielded a notice. Also check packages with entries for missing terms and attribution. The collection excludes the boot archives and cannot establish redistribution rights. [Results and remaining work](../docs/testing.md#payload-notices)

### Check the sources for missing notices

Use the same build reports and `notices.json`, plus the [Fedora source lock and key](#review-the-source-rpms). [source_notices.py](source_notices.py) checks the pinned Fedora notice records, reconstructs the list of gaps and verifies the size, digest and Fedora signature of each required source RPM. It includes a separate build input for shim. The first run lists any missing names and their download sizes. Repeat with `--fetch NAME.src.rpm` for each source you want to download. Without that option the command stays offline.

```sh
python3 -B iso/source_notices.py --cache "$cache" \
  "$cache/installer-a" build/rpm-notices/notices.json build/source-notices
(cd build/source-notices && sha256sum --check --quiet SHA256SUMS)
```

In `source-notices.json`, look up `sources` by source RPM name. Each `findings` entry lists `filenames` and `header_hints` for the RPM itself and for each first-level upstream tarball in `archives`. The reader skips links and never runs spec files or patches. It stores regular files with names like `COPYING` or `LICENSE.txt` under `files/<sha256>`. Header hints are paths where the first 8 KiB of text contained a possible notice. The scan skips spec, patch and diff headers. Read the [results](../docs/testing.md#source-notice-review) alongside the source: a candidate can belong to a test, a different subpackage or a bundled dependency.

### Inspect the Fedora boot files

The installer uses Fedora files that never appear in the installed package list. [boot_inventory.py](boot_inventory.py) reads those ten files directly from the pinned netinst or original 0.4 lab ISO. Use the prepared installer cache, `xorriso`, `unsquashfs`, GNU `cpio`, `xz`, `zstd` and the RPM tools. The command runs as a regular user without mounting the ISO or unpacking a filesystem onto disk.

```sh
# First time: allow the missing GRUB CD package (2,222,454 bytes).
python3 -B iso/boot_inventory.py --cache "$cache" --fetch-cdboot build/boot-review
# Disconnected repeat using the original lab ISO and a new output directory:
python3 -B iso/boot_inventory.py --cache "$cache" --previous-media /path/to/old.iso build/boot-repeat
```

Either command can use either boot input. Omit `--fetch-cdboot` to forbid downloads. The tool verifies the media, each boot file’s size and digest as a set, and the two lists of archive paths and file types. Read the reports separately:

- `boot.json`: digests of all ten files, five `rpm_match` records based on file checksums in signed Fedora RPMs, and a lookup table for the candidate packages below. Fedora ships a distinct CD build of GRUB.
- `initramfs.tsv` and `stage2.tsv`: one row per regular file or symlink, with possible Fedora packages based on paths. `path` preserves the archive name. If that name has no candidates and the archive contains `lib → usr/lib`, the tool also looks under `/lib/modules` or `/lib/firmware` for the corresponding `/usr/lib` path. `rpm_path` records the spelling used. Blank rows in the candidate column and multiple matches need investigation. Even a single path match needs a content check before assigning ownership or licensing terms.

See the [boot inventory results](../docs/testing.md#fedora-boot-inputs) for the limits of the path search. You can use the same reports to check file contents and look up source RPMs.

### Compare files inside the boot archives

[boot_compare.py](boot_compare.py) reads Fedora’s SquashFS runtime and XZ-compressed initramfs as streams. It uses the prepared cache and the three reports from `boot_inventory.py`. It needs `unsquashfs` with `-pf -` support. Use a **new** output directory each time:

```sh
python3 -B iso/boot_compare.py --cache "$cache" build/boot-review build/boot-content

# Optional: request just the Anaconda text interface if it is missing.
python3 -B iso/boot_compare.py --cache "$cache" --fetch anaconda-tui-45.30-1.fc45.x86_64.rpm \
  build/boot-review build/boot-content-tui
```

Add `--previous-media /path/to/old.iso` to use the pinned lab ISO. By default the command runs offline. It checks each available candidate against the Fedora release metadata and verifies the RPM signature before reading file records. It does not install RPMs, mount the image, follow symlinks or unpack either archive onto disk.

`comparison.json` lists the missing RPMs and their download sizes in bytes. The two TSV files record every path, its SHA-256 or literal link target and four lists of candidate RPMs: `matches`, `different`, `no_digest` (no comparable signed file record) and `uncached`. Read the summary as follows:

- `file_match` or `symlink_match`: at least one signed record agrees. Multiple packages can ship identical files. Check the individual columns before attributing a file to a package.
- `incomplete`: no match yet, with at least one unavailable RPM or file record. `different` means every candidate could be checked and all differed.
- `unlisted`: no candidate from the Fedora file lists. Generated configuration and installer-specific modifications need manual review.

The firmware counts cover paths under `/usr/lib/firmware/` in each archive. The same file can appear in both. A content match covers the file bytes or symlink text; it does not establish permission to redistribute that file.

### Check installer firmware

[firmware.py](firmware.py) uses the two archive tables above, the [RPM notices](#collect-rpm-notices-offline), `zstd` and cached Fedora release metadata. It reads them offline without accessing devices, downloading packages or changing the image.

```sh
python3 -B iso/firmware.py --cache "$cache" build/boot-content build/rpm-notices > build/firmware.json
python3 -c 'import json; print(json.load(open("build/firmware.json"))["summary"])'
```

- **Hardware after reboot:** `rpms` shows which candidate RPMs are in the payload by exact digest. `summary.packages` totals compressed and logical installed bytes of the absent candidates, counting each once across both archives. This estimate excludes dependencies, media overhead and packages with no matching archive path. The VM list disables weak dependencies.
- **Origin and terms:** find a path in `archives.stage2` or `archives.initramfs`. `whence` records the line, section and any `.xz` or `.zst` suffix removed for lookup. Read the lines in `build/rpm-notices/files/<whence.sha256>`. Follow `whence.sections` to **all** the section’s license lines. `whence.references` maps companion filenames to their verified notice digests. Read inline terms too.
- **Review separately:** `listed` means the name and type agree, including the target text for a link. Investigate missing or ambiguous names, changed types or targets, compressed raw files and sections with multiple license lines. See `boot_compare.py` for actual RPM content comparisons. [Results and caveats](../docs/testing.md#installer-firmware)

If your reports predate the firmware path correction, regenerate the inventory and content tables in new directories. To check the [25 alternate paths](../docs/testing.md#firmware-outside-whence), add these three `--fetch` arguments to the **same** `boot_compare.py` command (647,170 bytes total if absent):

```sh
python3 -B iso/boot_compare.py --cache "$cache" \
  --fetch atmel-firmware-1.3-38.fc45.noarch.rpm --fetch b43-openfwwf-5.2-49.fc45.noarch.rpm \
  --fetch spacemit-firmware-20240829-6.fc45.noarch.rpm build/boot-review build/boot-content-fw
```

Check `matches` for the firmware and `/usr/share/licenses/` entries in `stage2.tsv`. The firmware report pins both spellings and the candidate names, so its results remain stable as the set of downloaded RPMs grows. Downloading candidates only changes which contents can be compared.

### Rebuild OpenFWWF offline

The installer runtime contains three generated files in `/usr/lib/firmware/b43-open/`. To [check them against source](../docs/testing.md#openfwwf-rebuild), use the preceding `boot_compare.py` directory and the existing [Fedora builder cache](../packaging/README.md#offline-rpm-builds). Run as a regular user on x86-64 Linux with Python 3.12+, `rpm`, `rpmkeys`, `rpm2cpio`, `cpio`, Bubblewrap and unprivileged user namespaces. Use a temporary filesystem that allows execution and has at least 288 MiB free.

```sh
python3 -B iso/openfwwf.py --cache "$cache" build/boot-content-fw > build/openfwwf.json
```

The command needs `fedora45.asc`, `builder.lock`, [20 cached build packages](openfwwf.py) and [three pinned RPMs](inputs.json): `b43-openfwwf` source and binary, and `b43-tools`. If needed, add **`--fetch`** to allow those three downloads only (189,161 bytes in total). Run without the flag to check offline. If the comparison predates the binary RPM, repeat `boot_compare.py` with that RPM present first.

The tool checks signatures, prepares a read-only Fedora root and runs two builds in separate disconnected namespaces. `files` gives sizes and SHA-256 values by RPM path. `archive_to_rpm` maps the recorded installer paths back to those names. This compares the supplied reports with the bytes in the signed package and both builds. It does not reread the ISO, install firmware or probe a device. Keep the matching source, build instructions and [notices](../THIRD_PARTY.md#local-installer-image) for distribution review.

### Include possible boot sources

For a conservative source estimate, add `--boot-inventory` to the [source RPM command](#review-the-source-rpms). The combined report includes **every** candidate in the pinned archive tables, including unresolved and differing files. It keeps `boot_candidates` separate from payload `binaries` and counts each shared source once. This requires the Fedora source index or a verified `installer-and-boot-sources.lock`. The original payload lock stays separate.

```sh
python3 -B iso/sources.py --cache "$cache" --app "$a" --runtime "$a" \
  --boot-inventory build/boot-review "$reports" > build/possible-sources.json

# Optional: fetch one missing signed source RPM by exact name.
python3 -B iso/sources.py --cache "$cache" --app "$a" --runtime "$a" \
  --boot-inventory build/boot-review --fetch anaconda-45.30-1.fc45.src.rpm \
  "$reports" > build/possible-sources-anaconda.json
```

Combined mode accepts individual `--fetch` requests only. `--require-complete` reports missing sources within the chosen list. A complete cache would still leave unlisted files, generated content, licenses, notices and the [distribution review](../THIRD_PARTY.md#local-installer-image) to check.

### Compare optional applications

To reproduce the [file manager and image viewer size estimates](../docs/testing.md#files-and-images), prepare the optional Fedora cache once, then compare the three selections offline:

```sh
python3 -B packaging/fedora/inputs.py --cache "$cache" --fetch candidates
python3 -B iso/image_inputs.py --cache "$cache" --compare-apps
```

The JSON lists each selection's extra RPMs, compressed bytes (`rpm_bytes`) and logical installed bytes (`logical_bytes`). Each comparison keeps the pinned installer packages, checks the additional packages against the candidate lock and verifies their signatures. Shared dependencies count once within a selection. The comparison leaves the ISO, package locks and application defaults unchanged.

## Test installation on disposable disks

Install QEMU, `qemu-img`, x86-64 OVMF, `sfdisk` and `mke2fs`. Set `OVMF_CODE` and `OVMF_VARS` together if the firmware is installed outside the usual paths. The [VM harness](vm_test.py) gives the guest two new disks and no network adapter. Use short, new work paths for the local sockets. The 20 GiB target is sparse; the second disk contains a filesystem and a preservation marker.

**Check host space.** Before creating any directories or disks, `install` checks the filesystem that will hold `work`. It requires **2,560 MiB free** for a full run or **64 MiB** with `--stop-after-review` or `--stop-at-summary`. If you use `--file-ram`, add the guest RAM in MiB (default 2,304). These are [minimums for this trial](../docs/testing.md#vm-host-space). The check reserves no space. Leave room for further writes and keep other downloads and builds off the same disk during installation.

**Use KVM for full trials.** On x86-64 hosts with read/write access to `/dev/kvm`, `install`, `reject` and `boot` select KVM and the host CPU. If that device is unavailable, `install` and `reject` stop before creating disks. `boot` can still start an existing installation under software emulation (TCG). The short `menu` and `preview` commands default to TCG. To require hardware acceleration for any guest, put `--accel kvm` before the command. QEMU errors if it cannot start KVM.

**Display size.** With an ISO attached, `--display gtk` opens the viewer at the guest’s native size. Allow space for GTK controls and your window frame. If it does not fit on your host, use `--display gtk-fit` before `install`, `menu` or `preview`. With the ISO detached, `--display gtk boot` keeps the original GTK defaults. F11 in the desktop previews controls the Qt window. The dedicated guest session uses the whole virtual screen. [Display measurements](../docs/testing.md#installer-window-sizes)

For a short boot check, stop at GRUB without choosing an installer entry:

```sh
python3 -B iso/vm_test.py --memory 1024 menu "$cache/installer-a/$iso" build/korsi-menu
```

The `menu` command checks for the serial entry, pauses the guest, requires zero writes and discards to both disks, saves `menu.ppm`, shuts QEMU down and checks both disk hashes. It creates no installation pass marker. This check covers firmware and GRUB only. Use a **different new directory** for an installation.

**Install Korsi on Fedora 45** uses the display. For `install` and `reject`, the harness moves down one row, checks that **Install Korsi on Fedora 45 (serial console)** gained focus, then presses Enter. It verifies Anaconda's output on `ttyS0`.

Software installation can take **hours**. To opt in, put `--accel tcg` before `install` or `reject`. On slow hosts where Anaconda times out starting services, `--icount` selects single-threaded TCG and an instruction-counted guest clock. It is incompatible with KVM. `--timeout` sets the wait in host seconds; the default is 3,600. Run one guest at a time on a busy host. Use the normal clock for installed guest measurements and record the accelerator and host conditions.

If the host is short on RAM and swap, `--file-ram` lets QEMU back guest RAM with a temporary file in the private VM directory. Use a local disk with enough free space for guest RAM as well as the disk images. QEMU unlinks this file after opening it; memory contents can reach host storage during the test. Use only disposable accounts and data. This option can increase disk I/O and affect timings, so record it with the test conditions.

```sh
media="$cache/installer-a/$iso"
work=build/korsi-install
python3 -B iso/vm_test.py install "$media" "$work"
```

In a second local terminal, attach to the serial console once the harness prints the socket instructions. Press **Ctrl+]** to detach. The serial log keeps the output from before you attached. You can also [follow startup on the host](#follow-installer-startup) while waiting for the first summary.

```sh
python3 -B iso/vm_test.py attach "$work"
```

1. Wait for the Anaconda summary. The Kickstart checks that the source is mounted read-only as ISO9660, compares the RPM and repository file digests, and verifies Fedora and Korsi RPM signatures in separate keyrings. `KORSI_MEDIA_VERIFIED` in `install.serial.log` records success. A failed check stops installation in `%pre`; see `/tmp/pre-anaconda-logs/korsi-verify.log` in the guest.
2. Open **Installation Destination**. **Check each disk individually.** In our Fedora 45 VM both disks started checked even though **Select all** was clear. Toggle the **512 MiB** disk off. Continue only if the sole checked disk is the empty **20 GiB** target and Anaconda reports `1 disk selected; 20 GiB capacity; 20 GiB free`. In **Partitioning Options**, change **Use All Space** to **Use Free Space**. Verify **Btrfs** on the next screen. In **User creation**, enable **Create user**, set a user name, enable **Use password**, enter the password twice and check **Administrator**. In the summary, check that the source and software selection are ready, the administrator will be created and Anaconda is waiting for **b**.
3. Before pressing **b**, run `python3 -B iso/vm_test.py check-writes "$work"` in another terminal. **Stop if the check fails.** Verify the target and summary yourself, then press **b** as the next input. If you want to change something, quit the trial and start again with a new work directory.
4. [Follow installation progress](#follow-installation-progress) or stay at the console. Anaconda compares the installed inventory with `packages.txt`, excluding RPM key records. If Anaconda shows **Installation complete. Press ENTER to quit**, press **Enter** in its console to let the Kickstart power the guest off. The harness requires the media check, the reviewed confirmation, one complete inventory message, subsequent clean poweroff, a changed target disk and an unchanged hash for the unselected disk. It writes `install.passed` after those checks. The pinned display can [redraw before the inventory message](../docs/testing.md#installation-progress). Keep the original transcript intact if verification fails.

`check-writes` first verifies the boot entry and the [unanswered first summary](../docs/testing.md#first-anaconda-summary) in the first 1 MiB of the serial log. It checks the last disk, space, scheme and user choices in the pinned English installer. It compares the administrator name with the final summary, checks the local source, the two disk images and read-only ISO, and records ten zero write and discard counters plus the serial log length and SHA-256 in `before-install.json`. After shutdown, the harness checks the requested boot entry again, matches that part of the log and requires **b** followed by installation progress. Changing the summary invalidates the test. A different language or terminal layout can also fail the check.

This check only validates the lab run. It cannot prevent someone at the console from pressing **b**. Use disposable virtual disks and a temporary password. Keep the work directory and logs private.

### Follow installer startup

Once `install.serial.log` exists, use the work directory of the running trial in a separate host terminal. The first command prints the latest startup step as JSON. The second opens a read-only [PySide6](../README.md#run-the-preview) window. Neither connects to the guest or needs a disk review file.

```sh
python3 -B iso/vm_test.py startup "$work"
.venv/bin/python -B iso/vm_test.py startup --forma "$work"
```

| Checking the ISO · بررسی رسانه | First summary · نخستین صفحهٔ خلاصه |
| :---: | :---: |
| [![Checking local files and RPM signatures](../docs/images/install-startup-en.webp)](../docs/images/install-startup-en.webp) | [![The first prompt still needs a disk and an account](../docs/images/install-summary-en.webp)](../docs/images/install-summary-en.webp) |
| [![بررسی فایل‌ها و امضای بسته‌ها](../docs/images/install-startup-fa.webp)](../docs/images/install-startup-fa.webp) | [![مقصد نصب و حساب محلی هنوز مشخص نشده‌اند](../docs/images/install-summary-fa.webp)](../docs/images/install-summary-fa.webp) |

**Ctrl+L** switches language. **Page Up / Down** scrolls. **Esc** closes the startup window. A step can remain on screen for several minutes under software emulation. The window shows the last message it recognized, even if the VM has since stopped. It ends at the first summary, a stopped review or an installer error. Reopening it on a completed installation still shows the first summary.

**Using a screen reader on the host?** Both Forma monitors send [stage changes and warnings](../docs/testing.md#installer-accessibility) to AT-SPI in the selected language. Read the progress bar for the package count. The announcements omit package names and console text. These windows leave keyboard focus in place. They do not start a screen reader in the VM.

Leave the serial console untouched in short trials. For a full installation, [choose the disk and account in Anaconda and check for writes](#test-installation-on-disposable-disks). The startup view cannot approve a selection, verify disk preservation or report installation success. [Startup tests](../docs/testing.md#installer-startup)

#### After Finish review or Cancel

If the VM display stays on the last frame, **do not press the key again**. Follow the host window or run `python3 -B iso/vm_test.py startup "$work"`. The [graphics log](../docs/testing.md#graphics-errors-as-forma-closes) looked similar on cancellation and success. The startup window uses the serial log.

| Waiting for the result · در انتظار نتیجه | Review finished · پایان بازبینی |
| :---: | :---: |
| [![Wait after choosing Finish review or Cancel](../docs/images/install-planner-en.webp)](../docs/images/install-planner-en.webp) | [![For a full install, wait for the first summary on the serial console](../docs/images/install-reviewed-en.webp)](../docs/images/install-reviewed-en.webp) |
| [![اگر تصویر تغییر نکرد، دوباره کلید نزنید](../docs/images/install-planner-fa.webp)](../docs/images/install-planner-fa.webp) | [![فورما هیچ تنظیمی را اعمال نکرد. منتظر خلاصهٔ آناکوندا بمانید.](../docs/images/install-reviewed-fa.webp)](../docs/images/install-reviewed-fa.webp) |

- `planner`: Forma was requested. The serial log has no complete result yet.
- `stopped` or an error: stop the trial. Keep both disk images for inspection.
- `reviewed`: Forma finished. `--stop-after-review` ends here. Otherwise wait for `summary`.
- `summary`: the first Anaconda prompt appeared. `--stop-at-summary` ends here. Only in a full trial, check the **current** serial prompt before following the [manual steps](#full-install-guide).

### Full install guide

**For the full trial on fresh VM disks only.** At the first summary, choose **Full install guide** or press **Ctrl+G** in the host window. Press **Esc** to go back to the summary. To read the same instructions offline without a VM or log, run:

```sh
.venv/bin/python -IB iso/review.py --install-guide
```

| Full install guide | راهنمای نصب کامل |
| :---: | :---: |
| [![Compare both disk rows, the selected capacity and the host check](../docs/images/install-guide-en.webp)](../docs/images/install-guide-en.webp) | [![انتخاب دیسک مقصد، ساخت حساب مدیر و بررسی روی میزبان پیش از شروع نصب](../docs/images/install-guide-fa.webp)](../docs/images/install-guide-fa.webp) |

The examples stay in English to match Anaconda. **Ctrl+L** changes the explanations. Scroll with **Page Up / Down**. The guide cannot read the selected disks, collect a password, run the command or send any input. Compare the two disk rows with the **actual serial console**. A clear **Select all** box can appear beside two selected disks.

Stop at the final summary and follow [the host check](#test-installation-on-disposable-disks). Use the same `work` directory as the active trial. If the result fails or the summary changes, leave the console untouched. [Guide tests](../docs/testing.md#manual-installation-guide)

### Follow installation progress

| Package count | روند نصب بسته‌ها |
| :---: | :---: |
| [![English progress window showing package 340 of 494](../docs/images/install-progress-en.webp)](../docs/images/install-progress-en.webp) | [![Persian progress window showing the same package with a right-to-left bar](../docs/images/install-progress-fa.webp)](../docs/images/install-progress-fa.webp) |

After **b** opens Anaconda’s progress page, use another host terminal. The first command prints the last recorded stage as JSON. The second follows the same log in a [PySide6](../README.md#run-the-preview) window. Both require the matching `before-install.json` from step 3.

```sh
python3 -B iso/vm_test.py progress "$work"
.venv/bin/python -B iso/vm_test.py progress --forma "$work"
```

The window follows local file changes. It never connects to the VM. **Ctrl+L** switches languages. **Page Up/Down** scroll on small displays. **Esc** or **Ctrl+W** closes the window without affecting installation. If updates stop, check Anaconda and the host terminal. A saved log can show an earlier stage even after a VM stops.

**[Preparing packages offline](../docs/testing.md#preparing-packages-offline)** (`phase: reading`) covers the local copy and the wait before the first package. Anaconda calls reading the ISO “Downloading”. This uses no internet. The console percentage covers only that copy and can stop below 100% as the next task starts.

The bar starts with the first numbered **Installing** record and counts packages. After the last package, **Configuring the system** replaces the full bar and shows the package being configured when Anaconda reports one. The heading then follows setup tasks such as bootloader installation, account creation and **Building the startup image** (`phase: configuring`, `task: initramfs`). Fedora can spend a long time preparing this image without sending another message. Wait for **Installation checks passed** (`phase: passed`) and the host command to finish successfully before [booting the installed disk](#boot-with-the-iso-detached). [Progress tests](../docs/testing.md#installation-progress)

### Reject altered media

```sh
python3 -B iso/vm_test.py corrupt "$media" "$cache/installer-altered.iso"
python3 -B iso/vm_test.py reject "$cache/installer-altered.iso" build/korsi-reject
```

The first command makes a copy and changes one byte in the Korsi RPM. The second requires the live `%pre` rejection message, zero guest writes and discards, and identical hashes for both disks. Keep `reject.serial.log` as evidence. The ISO digest is useful for comparing trusted builds and detecting changes in transit. The checks embedded in the ISO begin only after trusted boot media is selected; they do not authenticate the entire ISO.

### Boot with the ISO detached

```sh
python3 -B iso/vm_test.py --display gtk --virgl boot "$work"
```

The guest boots the installed target with no ISO or network adapter. The harness starts QEMU paused. Before releasing the CPUs it checks the two lab disk images, their sizes, formats, lack of backing files, the absence of the ISO and all ten write and discard counters. This graphics test uses QEMU's GTK and OpenGL support with VirGL. Use a QEMU build with those modules and a working OpenGL context on the host. For a console-only check, omit `--virgl`. Log in on the VGA console and verify the installed RPM inventory:

```sh
rpm -qa --qf '%{NAME}.%{ARCH} %{EVR}\n' |
  LC_ALL=C awk '!/^gpg-pubkey\./' | LC_ALL=C sort | sha256sum
```

Compare the digest with `sha256sum "$cache/installer-a/packages.txt"` on the host. For the full lab test, follow the [measurement procedure](#measure-the-installed-guest) before launching applications.

**No login on the VM display?** Check the [boot log](#check-a-boot-log) for emergency mode first. The original serial installation also left the local console inactive. On that older disposable VM, sign in on the serial console and check `systemctl status getty@tty1.service`. If the machine reached `multi-user.target`, the unit is installed but disabled and nothing else owns tty1, `sudo systemctl start getty@tty1.service` starts a local password prompt for this boot. New [Kickstarts](kickstart.ks) request a persistent tty1 login and check it before reporting success. This applies only to the lab’s console-only package set. [Test evidence](../docs/testing.md#local-console-login)

### Check a boot log

`boot` prints the current serial log path. A second boot keeps the first pair of logs and uses `boot-2.serial.log` and `boot-2.qemu.log`, then `boot-3` and so on. Keep these files private: they can contain console input, identifying details and device paths. To inspect a saved or current log without connecting to QEMU:

```sh
python3 -B iso/vm_test.py boot-report "$work/boot.serial.log"
```

For the same observations in a [bilingual host window](../docs/testing.md#boot-report-in-forma), use PySide6:

```sh
.venv/bin/python -IB iso/review.py --boot-report "$work/boot.serial.log"
```

Choose the current boot’s regular file. The window skips symlinks and refuses more than 1 MiB before a complete prompt. It shows a single snapshot. Reopen it to read new messages. **Ctrl+L** switches languages. You can also press **Tab** from **Close**, then **Space** on the language button. **Page Up/Down** scroll and **Esc** closes the report. The VM keeps running.

The JSON reports observed mount messages, device timeouts, dependency failures, failed units, emergency mode, a kernel panic and a known dracut generator error. It stops at the first Fedora serial login prompt. A prompt can appear after a [failed startup and recovery](../docs/testing.md#first-disk-boot). The report keeps those earlier errors visible. Exit 0 means the report was read successfully. Quiet boots, different locales and incomplete logs can omit messages. Check the actual login, service state and mounted filesystems separately.

`failed_units` counts console `[FAILED]` lines. `audit_start_failures` counts complete failed service starts reported by systemd in kernel audit records. Keep the counts separate: one incident may appear in both, and a later restart can succeed. The [fifth boot](../docs/testing.md#fifth-disk-boot) had one failed start visible only in audit on serial. Neither field includes service names or console input.

If a slow TCG guest times out waiting for devices, keep the log. Check the [local screen](../docs/images/guest-tty1.webp) as well as serial. When signed in, [record the unit times](#compare-device-startup) before restarting anything. After clean shutdown and a successful host disk check, compare one setting at a time. Use the same RAM, display and CPU limits. Wait for the harness to finish before reusing the guest directory.

| Installed boot | Host command | Threads running the two virtual CPUs | Guest clock |
| --- | --- | ---: | --- |
| Baseline | `python3 -B iso/vm_test.py --accel tcg --display gtk --virgl boot "$work"` | 2 | Normal |
| [Scheduling comparison](../docs/testing.md#fifth-disk-boot) | `python3 -B iso/vm_test.py --accel tcg --display gtk --virgl boot --single-thread "$work"` | 1 | Normal |
| [Clock comparison](../docs/testing.md#instruction-counted-disk-boot) | `python3 -B iso/vm_test.py --icount --display gtk --virgl boot "$work"` | 1 | Instruction-counted |

The [TCG check](../docs/testing.md#checking-tcg-threads) verifies CPU assignments before releasing the firmware. `boot --single-thread` requires explicit `--accel tcg` and rejects `--icount`. It applies only to the installed disk. Keep a normal clock for performance measurements. All three commands use software emulation.

### First login guide

| From the console to Korsi | نخستین ورود و تایپ فارسی |
| :---: | :---: |
| [![First login guide with Niri, Foot and Korsi commands](../docs/images/install-login-en.webp)](../docs/images/install-login-en.webp) | [![راهنمای نخستین ورود از کنسول و تغییر چیدمان صفحه‌کلید](../docs/images/install-login-fa.webp)](../docs/images/install-login-fa.webp) |

Fresh lab installs from either menu path show a short English guide above the login prompt. Follow it on the VM display (tty1), even if you first see it on serial. The installer preserves Fedora’s banner and any existing `/etc/issue.d/60-korsi.issue`. To hide just the Korsi hint, rename that file to `60-korsi.issue.disabled` in the same directory. [Console checks](../docs/installation-plan.md#5g36-find-the-desktop-from-the-console)

The host [progress window](#follow-installation-progress) shows the guide after the checks pass. To read it separately, even without a VM or logs, run `.venv/bin/python -IB iso/review.py --first-login` on the host. **Ctrl+L** switches the guide’s language. **Page Up/Down** scroll. The standalone guide shows instructions only. [Test coverage](../docs/testing.md#first-login-guide)

1. **VM console:** the lab uses English, a US keyboard layout and UTC. Log in with the local account you created. Run `niri-session`. This image has no display manager.
2. **Fedora Niri:** press **Super+D** to open Fuzzel. Search for **Foot**, choose **Foot** and press **Enter**. Fedora’s default **Super+T** shortcut targets Alacritty and its startup configuration calls Waybar. Both are absent from this image. Run `korsi` in Foot to try Lahaf Studio.
3. **Essentials:** run `korsi setup` in Foot. Choose low-data mode if needed. **Ctrl+L** changes the language of Essentials and Software. The system locale and keyboard stay the same. Installed packages come from the ISO. Check for updates when you have a connection and choose to use it.
4. **Korsi:** close setup, run `korsi session` in Foot and focus the new window. **Alt+Shift+Space** switches English and Persian input inside that desktop. Try typing `سلام` in a text field.
5. Save your work. Leave Korsi with **Alt+Shift+E** and **Enter**. Exit Foot, then quit Niri with **Super+Shift+E** and **Enter**. **The console is still signed in**, including after a [Niri crash](https://niri-wm.github.io/niri/Getting-Started.html). At the console prompt, type `exit` and press **Enter**. Check that the login prompt returns. Log out of any separate serial session too, or shut down the VM with `systemctl poweroff` before leaving it.

To capture the display from the host, run `python3 -B iso/vm_test.py screenshot "$work" "$work/screen.ppm"`. With GTK and VirGL, QEMU can report `no surface` after the GPU driver loads. Use a screenshot of the guest window in that case. Keep console and account details private.

### A fixed-width font for Foot

The 494-package trial can show a spacing warning in Foot. Run `fc-match monospace` in the installed VM. If it reports proportional Noto Sans, try a new terminal with Korsi’s JetBrains Mono for Latin text and Vazirmatn as the Persian fallback. In Foot, run:

```sh
env XDG_DATA_HOME=/usr/libexec/korsi/assets \
    foot --font='JetBrains Mono:size=10,Vazirmatn:size=10' \
    env XDG_DATA_HOME="${XDG_DATA_HOME:-$HOME/.local/share}" "$SHELL"
```

Only that Foot process looks in Korsi’s private font directory. Its shell gets your usual data directory back. Try `printf 'iiii\nWWWW\n'` to compare the widths. Use `exit` in the new window to return. This works offline and leaves your font settings alone. **Persian display remains limited:** in our [terminal tests](../docs/testing.md#terminal-fonts) the shell received the correct word, but the letters appeared in the wrong order and did not join correctly.

Check text copied from mixed-direction lines in an editor before executing commands. In [a separate selection test](../docs/testing.md#persian-terminal-selection), double-clicking `45` copied `سلام` in QTerminal. Xfce Terminal copied `45` correctly. In Bash, the previous character in a Persian word can appear to the right of the cursor. [Try the editing exercise](../docs/testing.md#editing-persian-in-bash) with sample text. Neither terminal has been added to the ISO.

### Incoming SSH on new images

The [two installation paths](kickstart.ks) now enable firewalld and remove the `ssh` service exception from the default zone. The offline image includes the OpenSSH client and omits the server. The client remains available for outgoing connections. The VM has no network adapter.

Before reporting success, the installer checks the installed unit, validates the offline firewall configuration and requires an explicit `no` for that exception. These [offline checks](../docs/testing.md#incoming-ssh-on-fresh-installations) cover the saved default zone. The running firewall, other zones and any custom rules need separate verification. Previously built images, including the compact Forma trial, retain Fedora’s original exception. Existing installations stay unchanged.

### Choose when to refresh metadata

Both new VM [Kickstarts](kickstart.ks) disable Fedora’s `dnf-makecache.timer` on the target. The [original installation](../docs/testing.md#offline-metadata-refresh) still has the Fedora preset. On a new installation, `systemctl is-enabled dnf-makecache.timer` should print `disabled` and return status 1. Check the canonical name: `dnf5-makecache.timer` is an alias.

When connected, review security updates promptly. `sudo dnf5 makecache` downloads repository metadata on demand. `sudo dnf5 upgrade --refresh` refreshes it and proposes package updates; review the transaction before confirming. The disconnected VM has no network adapter. These commands require a working connection to the configured repositories.

To opt into periodic metadata downloads, run `sudo systemctl enable --now dnf-makecache.timer`. To stop scheduling them, use `sudo systemctl disable --now dnf-makecache.timer`. An already running refresh can finish. This timer does not install updates. Other DNF commands may still fetch metadata. Korsi’s low-data preference controls its own tools independently. Launching Korsi on an existing desktop leaves the timer alone.

### Measure the installed guest

For a measurement run, add `--with-sampler` **after** `boot` on the host:

```sh
python3 -B iso/vm_test.py --display gtk --virgl boot --with-sampler "$work"
```

This exposes only [`measure.py`](measure.py) through a read-only QEMU firmware entry and prints its SHA-256. The guest still has two disks, no ISO and no network adapter. The script runs only when you start it. Inside the guest, copy it to a private runtime directory and compare its digest with the host output before running it:

```sh
sudo modprobe qemu_fw_cfg
lab=$(mktemp -d "$XDG_RUNTIME_DIR/korsi-lab.XXXXXXXX")
sudo cat /sys/firmware/qemu_fw_cfg/by_name/opt/org.korsi/measure.py/raw > "$lab/measure.py"
sha256sum "$lab/measure.py"
```

**Check the installation.** On the host, run `sha256sum "$cache/installer-a/packages.txt"` for the exact installer you used. In the guest, supply those 64 hexadecimal characters at the prompt. Run this as the administrator you created, without `sudo`:

```sh
read -r -p 'Host inventory SHA-256: ' inventory
python3 -IB "$lab/measure.py" --first-boot "$inventory"
```

The check expects a non-root member of `wheel`, UEFI, loopback only, no optical drive and the two lab disk identifiers in the expected order. It requires `getenforce` to report [SELinux enforcing](../docs/testing.md#selinux-after-login). Stop and keep the boot log if the mode differs.

It compares the running RPM inventory with the host digest, including epochs and duplicate rows. Before any updates, the [running kernel](../docs/testing.md#running-kernel) must match the single installed x86-64 build of `kernel-core`, `kernel-modules-core`, `kernel-modules` and `kernel-modules-extra`. This check is specific to the fresh lab image.

It requires Fedora’s `root` and `home` Btrfs subvolumes mounted at `/` and `/home`, the ext4 filesystem at `/boot` and FAT at `/boot/efi`. A missing [home mount](../docs/testing.md#verifying-the-home-mount) fails even when `/home` is accessible on the parent filesystem. The JSON includes the kernel, SELinux mode, inventory count and disk allocation. Run the graphical checks separately. [Validation scope](../docs/testing.md#installed-guest-checks)

**Leave the second disk unmounted.** The `preservation` result checks the [unselected disk](../docs/testing.md#unselected-disk-after-login), its single `KORSI_KEEP` ext4 partition and the current boot’s write and discard counters. It reads sysfs, udev and mount information. If a check fails, keep both disk images and the boot log for inspection. A busy disk can include a pending read. The host still checks the entire second disk against its original hash after shutdown.

**New installation policy.** For a trial with the revised Kickstarts, check the services as the local administrator before making any manual changes:

```sh
python3 -IB "$lab/measure.py" --first-boot "$inventory" --check-services
```

After the first-boot checks, the sampler requires both `getty@tty1.service` and `firewalld.service` to be persistently enabled and running. It also requires `dnf-makecache.timer` to be disabled and inactive. The [original guest](../docs/testing.md#checking-services-after-login) still uses Fedora’s enabled timer. Omit this option on that installation or after opting into scheduled refresh.

`owns bus name` means the system bus identified the same [firewalld process](../docs/testing.md#firewalld-after-login) as systemd. If registration is still pending, repeat the check after startup without restarting services. The check requires no network or password prompt. It cannot confirm daemon health or filtering rules. Verify the actual login prompt and [startup log](#check-a-boot-log) separately.

**Optional recovery test.** Add `--check-recovery` to either `--first-boot` command above. After all requested read-only checks succeed, the installed Korsi tools create a sample design, a named copy and a dock pin in a separate temporary home. The test simulates three truncated files there, restores all three and compares the results and backups before removing the temporary home. It leaves your own settings alone. This checks application settings; system or bootloader recovery needs separate testing.

#### Compare device startup

After login, use the [verified sampler](#measure-the-installed-guest) in the guest, without `sudo`. Run this command separately, before restarting any services:

```sh
python3 -IB "$lab/measure.py" --boot-timing
```

The snapshot reads 18 fixed systemd units. For each it shows the load state, current activity and the last times it left inactive and entered active, in guest monotonic microseconds. `null` means no timestamp was available. `device_minus_udevd_us` subtracts the udev service’s active timestamp from each device’s. For example, `24128236` means systemd recorded the device as active about 24.13 seconds after udev. A restart can make this difference negative. The difference is `null` unless both units are loaded, active and have timestamps.

These are [device node times](../docs/testing.md#device-startup-after-switching-root). The kernel can see a disk earlier, and a mount can complete much later. The report omits filesystem UUIDs, account names and the journal. Keep the [host log report](#check-a-boot-log) for earlier failures: a unit can be active after a timeout and manual recovery. Verify the actual mounts and services with `--first-boot` and `--check-services`. Guest times under `--icount` are unsuitable for performance comparisons.

#### Storage and idle measurements

After first login, record the installed filesystems and startup phases. Count each distinct filesystem once; Fedora's Btrfs `/` and `/home` can share the same storage. Keep these numbers separate from [ISO and RPM sizes](../docs/testing.md#image-and-package-measurements).

```sh
lsblk -o NAME,SIZE,FSTYPE,UUID,MOUNTPOINTS
findmnt -n -o SOURCE,UUID,FSTYPE -T /home
df -B1 --output=source,fstype,size,used,avail,target / /home /boot /boot/efi
python3 -IB "$lab/measure.py" --storage
systemd-analyze time
```

`--storage` reports the first `findmnt` reading for each device across those four paths, omitting Btrfs subvolume suffixes. Compare the devices with `lsblk` and the byte counts with `df`. This check assumes the lab's single installation disk and a mounted EFI system partition. The total includes other data on the same filesystems.

For an idle Niri session, dismiss the help overlay and close application windows. In a separate guest serial login as the same user, set `lab` to the private directory printed by `echo "$lab"` in the original shell. Identify the compositor, allow 30 seconds to settle and take 31 readings one second apart. Use `--pid` once per process; omit it to sample only whole-system counters. For a nested Korsi test record the outer session separately and select the inner Niri, private Quickshell and `korsi-core` processes.

```sh
ps -u "$USER" -o pid,comm,args | grep -E 'niri|quickshell|korsi-core'
pid=$(systemctl --user show niri.service -p MainPID --value)
sleep 30
python3 -IB "$lab/measure.py" --pid "$pid" > "$lab/idle-niri.json"
```

Record the QEMU version, CPU and clock mode, RAM, renderer, output size and scale, open windows, PIDs, sample interval and host load. Whole-guest CPU includes the sampler. Process CPU is relative to one CPU. `summary.processes` reports each PID, and `summary.selected_processes` sums the selected processes at each reading before computing the medians. An incomplete total is excluded for that metric. Check the sample counts and the actual elapsed time before using any result. See [measurement definitions and limitations](../docs/testing.md#image-and-package-measurements). Save any results before powering off; the runtime directory is temporary.
