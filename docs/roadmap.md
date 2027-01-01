# Korsi Linux roadmap

**Aurora** is the codename for Korsi Linux 1.0. Fedora 45 on x86-64 UEFI remains the distribution target. You can try Korsi in a window or a nested Wayland session while keeping your existing desktop and login choices.

## 0.7 · Installation

**In progress.** The [latest source release](https://github.com/mobjakdebug/korsi/releases/tag/v0.6.0-dev.3) includes Super+V. Work on `main` now focuses on an offline installation that leaves the other disk alone. The first test uses the same desktop packages as the last release.

[Installation plan, checks and decisions](installation-plan.md)

| [UEFI menu](../iso/README.md#preview-the-boot-menu) | [Before you install · پیش از نصب](../iso/README.md#راهنمای-نصب-آزمایشی) |
| :---: | :---: |
| [![Korsi waiting for a boot choice](images/boot-menu.webp)](images/boot-menu.webp) | [![English and Persian guidance on selecting the destination and removing the ISO](images/boot-guide.webp)](images/boot-guide.webp) |
| [![English and Persian language choices in the new planner](images/planner-welcome-en.webp)](../iso/README.md#preview-the-storage-planner) | [![مقصد نصب و دیسک قفل‌شده در فورما](images/planner-disk-fa.webp)](images/planner-disk-fa.webp) |

- [x] **Boot menu.** Wait for explicit input, explain the disk choices in English and Persian, keep the serial and text paths, and allow power off. [UEFI test results](testing.md#uefi-boot-menu)
- [x] **Review the destination.** [Try the Forma window](../iso/README.md#review-the-disks-in-forma) with sample disks in [English](images/review-disk-en.webp) or [Persian](images/review-summary-fa.webp). The optional host check compares the last choices in Anaconda with the expected lab disks. [Review tests](testing.md#offline-installation-review)
- [x] **Explain the wait.** [Follow installer startup](../iso/README.md#follow-installer-startup) from the host through media checks and the first unanswered prompt. [English](images/install-startup-en.webp) · [فارسی](images/install-startup-fa.webp) · [Replay results](testing.md#installer-startup)
- [x] **Follow the installation.** Show [package progress in English and Persian](../iso/README.md#follow-installation-progress) and distinguish it from inventory verification, poweroff and the host disk check. [Progress tests](testing.md#installation-progress) · [Full themed image](testing.md#full-image-with-the-themed-menu)
- [x] **Announce stage changes.** Send [English and Persian updates](testing.md#installer-accessibility) to the host’s accessibility bus. Keep the package count available on the bar and the first-login steps readable without moving keyboard focus on each update.
- [x] **Use a Persian keyboard on the host.** Check the [language, guide and close shortcuts](testing.md#host-shortcuts-in-persian) with Persian as the only layout and with US and Persian together.
- [x] **Preview the layout.** Run the [read-only Forma planner](../iso/README.md#preview-the-storage-planner) on the desktop or [in Fedora’s installer filesystem](../iso/README.md#preview-in-the-fedora-installer-runtime). Review the UEFI, boot and Btrfs layout on sample disks. [English](images/planner-layout-en.webp) · [فارسی](images/planner-layout-fa.webp)
- [x] **Use the available screen.** Add the bilingual welcome, larger disk choices, full-screen desktop option and native-size VM viewer. [Check both languages at six sizes](testing.md#installer-window-sizes) and [rebuild the image twice](testing.md#installer-image-with-language-selection).
- [ ] **Recheck the larger guest display.** Verify the new welcome, keyboard and manual handoff with the booted image. Check both disks again at the unanswered summary.
- [ ] **Read the entire plan with assistive tools.** Check the headings, both disk identities, partitions and handoff with AT-SPI. Test screen-reader speech separately.
- [x] **Check the installer compositor.** Exercise both languages in [Fedora’s GNOME Kiosk](testing.md#installer-compositor) using an isolated virtual monitor, without starting a VM or sharing the host display.
- [x] **Try typing before account creation.** [Test keyboard](../iso/README.md#test-typing-in-forma) checks a fixed example in Forma with the current layout. [English](images/planner-keyboard-en.webp) · [فارسی](images/planner-keyboard-fa.webp) · [Wayland results](testing.md#typing-in-forma)
- [x] **Shorten routine tests.** [Run installer checks and replay package progress](testing.md#quick-installer-checks) without a VM. Require an explicit choice before starting a full installation under software emulation.
- [x] **Replay through poweroff.** Check [storage, packages, setup, completion and shutdown](testing.md#complete-installation-replay) from a saved recording. Keep the independent host disk checks separate.
- [x] **Check host disk space.** Before `install` creates files, [check the work filesystem](testing.md#vm-host-space) for the chosen trial and any file-backed RAM.
- [x] **Explain first login.** [Open the offline guide](../iso/README.md#first-login-guide) in [English](images/install-login-en.webp) or [Persian](images/install-login-fa.webp). Check the launcher, terminal and Persian typing with the [packaged desktop in isolation](testing.md#first-login-guide).
- [x] **Rebuild the optional installer.** [Check the five-row menu](images/boot-planner.webp), both [complete image builds](testing.md#updated-planner-image), the two Kickstarts and rejection of a changed keyboard file.
- [x] **Check the first Anaconda screen.** [Replay the untouched summary](testing.md#first-anaconda-summary) and add an optional [stop before disk and account selection](../iso/README.md#stop-at-the-first-summary).
- [x] **Diagnose the stopped review.** [Reproduce the display conflict](testing.md#anaconda-display-environment) in Fedora’s installer runtime. Report stopped reviews in English and Persian without copying the guest journal.
- [x] **Cancel inside the VM.** On the [second booted review](testing.md#cancelling-in-the-installer-vm), switch languages, test typing, select the target and [cancel](images/installer-vm-cancel-en.webp). Verify zero writes and discards and both original disk hashes.
- [x] **See both disks at 640 × 480.** Check the [compact preview](testing.md#compact-disk-review) in Fedora’s installer environment, including the layout and safety instructions in [English](images/installer-compact-layout-en.webp) and [Persian](images/installer-compact-layout-fa.webp).
- [x] **Finish the review.** In the [third booted trial](testing.md#finishing-the-review-in-the-installer-vm), select the target, review the layout in both languages and choose [پایان بازبینی](images/installer-vm-finish-fa.webp). Verify the first unanswered Anaconda prompt, zero writes and discards and both original disk hashes.
- [x] **Follow the return to Anaconda.** [Explain when to wait](../iso/README.md#after-finish-review-or-cancel) in both languages. Check cancellation and both successful reviews against the [serial recordings and QEMU errors](testing.md#graphics-errors-as-forma-closes).
- [x] **Check both summaries.** Require the [initial prompt](testing.md#first-anaconda-summary) and the final manual choices for either boot path. Reject missing, preconfigured and late reviews before recording approval.
- [x] **Explain the manual choices.** Open the [offline guide](../iso/README.md#full-install-guide) in [English](images/install-guide-en.webp) or [Persian](images/install-guide-fa.webp) at the first summary. Show both disk rows and where to stop for the host check.
- [x] **Rebuild the compact planner.** Verify [two identical images](testing.md#compact-planner-image), both Kickstarts and rejection of a changed disk selector.
- [x] **Confirm after Forma.** [Check the booted compact layout and manual choices](testing.md#confirming-the-compact-planner-installation). Verify both disks’ hashes and zero writes and discards before pressing **b**.
- [x] **Explain the offline wait.** Show what Anaconda means by [“Downloading” on a disconnected VM](testing.md#preparing-packages-offline). Test both languages and both installation paths before the first package.
- [ ] **Install after Forma.** The [interrupted trial](installation-plan.md#5g37-replay-the-interrupted-installation) matched all 494 package records and preserved the second disk’s contents. Repeat on fresh disks to verify the final inventory, shutdown and disk counters.
- [x] **Install offline.** The [text installer completed the disconnected trial](testing.md#offline-installation-result). All 494 packages matched and the second disk stayed byte-identical. The host check passed on replay after a serial parser fix.
- [x] **Check the installed system.** After [recovering from device timeouts](testing.md#first-disk-boot), the VM passed offline serial login, inventory, filesystem and settings recovery checks with the ISO removed.
- [x] **Launch applications from the installed desktop.** On the recovered guest, start Niri, open Foot and Lahaf Studio and switch Essentials to Persian. [Guest screenshots and warnings](testing.md#installed-desktop)
- [x] **Use a fixed-width terminal offline.** Check the [one-window Foot command](../iso/README.md#a-fixed-width-font-for-foot) with the packaged fonts in [isolated Fedora](testing.md#terminal-fonts). Keep manual font settings intact.
- [x] **Compare Persian terminals.** [Check rendering, selection and copying](testing.md#persian-terminal-selection) in Foot, Xfce Terminal and QTerminal. [Estimate the additional RPMs offline](../iso/README.md#estimate-terminal-package-sizes).
- [x] **Edit Persian in Bash.** In isolated Fedora, [check the cursor, copy and final line](testing.md#editing-persian-in-bash) in Xfce Terminal, including a word split over two rows.
- [x] **Test a smaller terminal.** Compare [Sakura with three font choices](testing.md#sakura-in-niri) in Niri. Check new tabs, settings, background processes and mixed-direction editing in both languages.
- [ ] **Choose a terminal.** Check editing, wrapped lines and font fallback in the installed desktop. Keep the current terminal and users’ settings until a replacement passes.
- [x] **Test the nested desktop on disk.** [Check Persian input, exit both sessions, log out and power off](testing.md#nested-korsi-in-the-installed-vm). Measure the [whole guest at idle](testing.md#installed-idle-measurements) and recheck the second disk.
- [x] **Check a different guest clock.** The [third boot](testing.md#instruction-counted-disk-boot) reached [tty1](images/guest-tty1.webp) and serial login without input under instruction-counted emulation. Both earlier normal-clock starts needed recovery.
- [x] **Repeat normal-clock startup.** The [fourth boot](testing.md#fourth-disk-boot) reproduced three device timeouts without competing builds. Both logins returned after manual recovery.
- [x] **Check the home mount.** Reject [missing or incorrect subvolumes](testing.md#verifying-the-home-mount) on first boot. Count the shared Btrfs disk space once.
- [x] **Check SELinux after login.** Require [enforcing mode](testing.md#selinux-after-login) in the first-boot check. Test the signed Fedora tool and replay five earlier responses.
- [x] **Check the running kernel.** Match the [kernel and three module packages](testing.md#running-kernel) against the running version. Test the Fedora RPM database and replay all five saved releases.
- [x] **Check the unselected disk after login.** Reject [unexpected partitions, mounts, writes and discards](testing.md#unselected-disk-after-login) in the first-boot check. Replay the fifth boot and test simulated devices with Fedora’s `lsblk`.
- [x] **Isolate TCG scheduling.** The [fifth boot](testing.md#fifth-disk-boot) used a single worker with a normal clock. All three UUID devices and zram timed out. Recovery and the stricter first-boot checks passed.
- [x] **Read the boot log.** Show [serial login and earlier failures together](testing.md#boot-report-in-forma) in English and Persian. Compare the host report with all five recorded starts.
- [x] **Locate the device timeouts.** [Compare the five boots](testing.md#device-startup-after-switching-root) and add a [read-only timing check](../iso/README.md#compare-device-startup) for the next login. Two starts timed out before udev was ready. Two more timed out after it started.
- [ ] **Unattended startup and local login.** Check the [tty1 change](testing.md#local-console-login) on a new installation. Reach the console without emergency mode or manual service changes. [Track each boot separately](../iso/README.md#check-a-boot-log) and test hardware acceleration separately.
- [x] **Make periodic DNF downloads optional.** [Test both installer scripts](testing.md#offline-metadata-refresh) on temporary Fedora targets and explain [manual refresh and scheduling](../iso/README.md#choose-when-to-refresh-metadata).
- [x] **Keep shared documents open.** [Check the parent portal and a temporary export](testing.md#nested-document-portals) before, during and after a nested Korsi session on two portal versions.
- [x] **Check firewall registration.** [Compare the system bus owner with the running service](testing.md#firewalld-after-login) in isolated Fedora without requesting authorization or starting firewalld.
- [x] **Keep incoming SSH optional.** [Test the default zone](testing.md#incoming-ssh-on-fresh-installations) on disposable Fedora targets for both new Kickstarts. Keep the client and require the firewall check before reporting success.
- [ ] **After login.** Run the [tty1, firewalld and DNF checks](testing.md#checking-services-after-login) on a new installation and verify the packaged portal fix. Check persistent document permissions, sandboxed applications and service failures after logout.
- [ ] **Try and install.** Prototype a live desktop and a boot splash. Extend the Forma review into an installer that runs inside the guest. Test cancellation, partition choices and recovery on disposable disks before considering dual boot or physical machines.
- [x] **Identify payload sources.** [Map 494 binary RPMs to 366 source RPMs](testing.md#payload-source-review), show missing bytes and support [selective downloads](../iso/README.md#review-the-source-rpms) for limited connections.
- [x] **Inventory the boot media.** [Check the ten Fedora inputs](testing.md#fedora-boot-inputs), compare five files with signed RPMs and list possible source packages for files in the installer runtime and initramfs.
- [x] **Check archive contents.** [Compare files and symlink targets](../iso/README.md#compare-files-inside-the-boot-archives) with signed Fedora RPM headers. [List possible boot sources](../iso/README.md#include-possible-boot-sources) separately from installed binaries.
- [x] **Collect payload notices offline.** [Verify the notice files](testing.md#payload-notices) and identify source packages needing a separate search.
- [x] **Search the sources for notices.** Check the [21 groups and shim build input](testing.md#source-notice-review). Keep filename candidates, header hints and unresolved cases separate.
- [x] **Compare installer and payload firmware.** [Look up firmware names and vendor notices](../iso/README.md#check-installer-firmware), verify [alternate paths](testing.md#firmware-outside-whence) and compare [four offline package selections](testing.md#offline-firmware-options).
- [x] **Rebuild OpenFWWF.** Verify [three generated firmware files](testing.md#openfwwf-rebuild), both notices and the module configuration against the signed Fedora inputs and installer archives.
- [ ] **Test hardware support after reboot.** Choose and test an offline way to supply [missing Wi-Fi, graphics and other firmware](testing.md#installer-firmware). Keep the current image limited to disposable VMs.
- [ ] **Finish the distribution review.** Verify the remaining 338 Fedora payload source RPMs, review notices and firmware terms, resolve outstanding archive paths and prepare the corresponding source offer.
- [ ] **Experimental download.** Publish a pre-1.0 ISO only after installation, boot and recovery pass and the [license, matching sources, firmware, notices, trademarks and signing review](../THIRD_PARTY.md#local-installer-image) is complete.

### Toward Aurora

| Milestone | Planned work |
| --- | --- |
| 0.8 · Desktop | Offer a full desktop session alongside existing login choices. Connect first-run setup, default applications, language, accessibility and hardware controls. |
| 0.9 · Stability | Measure startup, memory, CPU, storage and update sizes on installed systems. Test low-memory operation, interrupted upgrades and recovery. |
| 1.0 · Aurora | Test release candidates on supported hardware, verify reproducible builds and publish signed images, sources, notices and recovery instructions. |

Proposed size and idle targets: an ISO under 2 GB, a fresh install under 3 GB, less than 600 MB of RAM in use and under 1% total CPU at idle. Test 2 GB and 4 GB machines before setting a minimum or recommendation. [Nested desktop readings](testing.md#nested-idle-measurements) cover only selected processes; the [installed guest procedure](../iso/README.md#measure-the-installed-guest) measures the whole system.

## 0.6 · Software catalog

**Development build: `0.6.0-dev.3`.** Try [Clipboard and emoji](clipboard.md) with **Super+V** in the nested desktop. [Software](software.md#browse-fedora) opens on the offline catalog. [Illustrated Persian guides](essentials-fa.md) · [Validation and measurements](testing.md#fedora-software-catalog)

| Step | Delivered | Verification |
| --- | --- | --- |
| 1 · Discover | [62 bilingual entries](images/catalog-en.webp), including a [programming collection](images/catalog-en-development.webp). File installation remains available. | Keyboard, [RTL](images/catalog-fa.webp) and [398 × 380](images/catalog-fa-small.webp) on private Wayland. |
| 2 · Browse | All 67,222 eligible Fedora 45 release names offline. Add descriptions, versions and updates from Fedora mirrors. | [68,642 names](images/catalog-en-all.webp) matched an independent DNF5 query over a release and updates snapshot. |
| 3 · Install | Resolve required dependencies in the same DNF5 transaction. Offer optional compatibility tools from inside Software. | [Grouped review](images/catalog-ubuntu-estimate.webp), preserved file path and fresh approval. [Rust, Thunar and Ristretto](testing.md#dependency-reuse) installed in isolation. |
| 4 · Keep it light | A 299,399-byte name list, pages of 24 repository rows and a local search process that exits after six idle seconds. | [Cache and transaction tests](../tests/catalog.py), [keyboard and stale reply checks](../tests/tst_software.qml), interrupted HTTPS and low-data operation. |
| 5 · Version selection | Compare RPM versions when a package changes architecture between release and updates. | [Independent snapshot check](testing.md#version-selection) matched all 68,642 records after correcting two older builds. |

Next: measure first launch and search on a low-memory workstation, test fresh and stale mirrors from Iranian networks, and repeat setup under normal workstation authentication. Keep broader application compatibility and the [physical desktop checks](testing.md#workstation-validation) open before Aurora.

### Clipboard and test images

- [x] **Super+V** opens [text and image history](images/live-clipboard-history.webp), pins, [offline emoji](images/live-clipboard-fa.webp) and symbols. Keep recording opt-in, retain only pinned copies across restarts and provide pause and clear controls. [English](clipboard.md) · [فارسی](clipboard-fa.md)
- [x] Check [copy and paste](testing.md#clipboard-history) across real nested clients and fresh sessions, including image pixels, marked-sensitive offers, simulated lock and sleep, safe mode and Persian half-space.
- [x] Add a [short UEFI menu check](../iso/README.md#test-installation-on-disposable-disks) for local builds and allow reuse of verified Fedora boot files from the original lab image.
- [ ] Test more applications, real host shortcuts, screen readers and physical suspend. Complete a disposable offline installation and first boot, and check recovery before distributing a test image.
- [ ] Before a public pre-1.0 ISO, decide the project license, collect corresponding sources and notices, review firmware and Fedora trademarks, and replace disposable signing keys with a release process.

## 0.5 · Korsi Essentials

**Source milestone complete: [0.5.0-dev.4](https://github.com/mobjakdebug/korsi/releases/tag/v0.5.0-dev.4).** [Korsi Software](software.md) and [Korsi Essentials](../README.md#korsi-essentials) can estimate dependencies before asking for authorization. Both windows run on demand in English and Persian and share Forma and the existing Quickshell runtime. The first two builds introduced [Essentials](essentials.md) and the [Software installer](software.md#delivery-plan). The [third](https://github.com/mobjakdebug/korsi/releases/tag/v0.5.0-dev.3) added upgrade safeguards.

| In this source build | Further validation |
| --- | --- |
| [Welcome](images/essentials-welcome.webp), Persian navigation, Jalali dates and low-data mode | Review the [Persian guide](essentials-fa.md) with native speakers using different keyboards and screen readers. |
| Read-only Connection status and [Iranian and international mirrors](images/essentials-mirrors.webp) with [per-repository fallback and offline cache tests](testing.md#mirrors-packages-and-updates) | Test from Iranian networks, including metered connections, slow links and captive portals. |
| Offline Apps catalog, exact-name lookups, selected updates and [signed local RPMs](images/essentials-local.webp). [Test results](testing.md#download-estimates-with-dependencies) compare individual package sizes with full DNF5 downloads. | [Cancellation and self-upgrade passed in Fedora Cloud](testing.md#fedora-cloud-under-uefi). Verify a password prompt and cancellation under normal workstation `sudo` policy. |
| [Software](software.md) for RPM, AppImage, DEB, EXE, MSI and Flatpak references | Repeat with public app sources, physical graphics and more applications. [Current coverage](testing.md#software-validation) |
| [Storage](../storage/README.md) with recoverable batches of old thumbnails, [tested with Tumbler, Thunar, a full cache and a user quota](testing.md#thumbnail-recovery-with-tumbler) | Check workstation filesystems, inode limits and network home directories. |
| [Launcher and package measurements](testing.md#launcher-comparison) | Repeat with physical graphics and installed-system memory and power readings. |

### Upgrades and compatibility

| Step | Acceptance check | Status |
| --- | --- | --- |
| 1 · Rebuild | Build the [published Software source](https://github.com/mobjakdebug/korsi/releases/tag/v0.5.0-dev.2) and the dev.3 implementation twice in independent offline Fedora roots. Compare the unsigned RPM, SRPM and build records. | [All three matched for each version](testing.md#reproducing-the-software-rpm) |
| 2 · Recover | Upgrade a signed 0.4 package, apply a selected 0.5 update, cancel and then complete a downgrade to 0.4, return to 0.5 offline and remove Korsi. Check profiles, pins, a user shortcut and file associations throughout. | [Passed in a disconnected Fedora root](testing.md#deliberate-recovery-and-accidental-downgrade-prevention). [Original ISO packages](testing.md#recovery-from-the-original-04-media) also passed separate key, upgrade and rollback checks. |
| 3 · Launch | Run the installed desktop entries, existing desktop configuration and nested Niri. Update while editing a design and reviewing a package. | [Three apps and both Quickshell runtimes passed](testing.md#installed-desktop-after-recovery). [Studio kept the edits and Software refused the stale review](testing.md#updating-with-studio-and-software-open). |
| 4 · Test installers | Record the runtime, prompts, downloads and removal steps for each application. | [Flatpak](testing.md#flatpak-installation-and-cleanup) and [three 7-Zip installers](testing.md#windows-installers) passed in isolation. [GNU Hello](testing.md#ubuntu-on-rootless-podman) ran and was removed twice in the same rootless Ubuntu container, with the Fedora inventory unchanged. |
| 5 · Preserve shortcuts | Launch a managed AppImage before and after the update. Check a source rollback and remove the managed copy. | [Source folder swaps](testing.md#source-upgrade-and-appimage-shortcuts) and a [signed RPM upgrade](testing.md#installed-appimage-across-an-upgrade) preserved the shortcut and user data. [FUSE and removal passed in Fedora Cloud](testing.md#appimage-with-fuse). [Quota tests](testing.md#interrupted-saves-at-the-home-quota) left no partial shortcuts. |

Keep the [workstation checks](testing.md#workstation-validation) open. System network profiles and broader desktop translation remain planned separately.

### Download estimates in the review window

The [Wine example](software.md#estimate-total) illustrates the gap between a package and its dependencies: an 11.6 KiB package required 452.8 MiB of RPMs on the test desktop. [Validation results](testing.md#estimates-in-the-review-window)

- [x] Ask DNF5 to resolve the reviewed version from the local cache as the current user, without refreshing a mirror or opening Foot.
- [x] Show incoming packages, rounded RPM sizes and net disk use in English and Persian, including in low-data mode. Keep installation separate.
- [x] Check cancellation, stale reviews, missing caches, limited connectivity and keyboard access. Compare Mousepad, Wine and a selected update with DNF5.

## 0.4 · Daily use

**Development build: `0.4.0-dev.3`.** The first development build added session controls, display trials, portal dialogs and assistive access. The second brought [Settings](../README.md#korsi-settings) to nested Niri. The third adds [Fedora 45 RPM build and lifecycle tools](../packaging/README.md), including a private Quickshell runtime. The [automated checks](testing.md) cover virtual displays and services. Physical workstation validation is still open.

| Area | In this build | What still needs a workstation |
| --- | --- | --- |
| [Settings](images/live-preferences.webp) | Seven pages, launcher search, English and Persian selection, Studio links, shared draft history, keyboard and assistive controls | Verify shortcuts with host key bindings, input methods and screen readers |
| [Sound](images/live-preferred-sound.webp) | Preferred and current PipeWire outputs, volume, mute, explicit reset and unconfirmed-change warnings | Check physical speakers, headsets and USB hotplug with the host’s audio policy |
| [Session](images/live-session.webp) | Private startup and cleanup, confirmed shell restart, return to the running app and a way out if startup fails | Repeated starts, exits and interruptions under different host desktops |
| Lock and sleep | Opt-in host lock request, separate lock hint, timeout warning, panel and draft handling over sleep and wake | Verify the host’s authentication screen, failed lock requests, lid switches and real suspend cycles |
| [Displays](images/live-displays.webp) | Output map, monitor focus, moving the active window, [guarded scale changes](images/live-try-scale.webp) and panel migration | Mixed-DPI monitors, docking and unplug during a trial on Niri’s hardware backend |
| Design exchange | XDG FileChooser, editable path, explicit confirmation and manual entry when unavailable | Portal activation and focus return under Fedora desktop backends |
| Input and access | [Opt-in host AT-SPI](architecture.md#keyboard-and-assistive-technology), launcher announcements, accessible control actions, keyboard navigation in Studio and shell panels, Persian composition with Fcitx 5 | Host input method configuration, screen reader announcements, magnification and keyboard-only day-to-day use |
| Device recovery | Bounded requests, manual refresh, private PipeWire reconnection and a restart prompt for replaced device services | Physical radios, batteries, audio routes, backlights, permissions and power profiles |
| [Fedora 45 packages](../packaging/README.md) | Pinned inputs, reproducible unsigned RPMs and SRPMs, signed-package lifecycle under UEFI, and [repeatable ISO builds](testing.md#fedora-45-rpm-and-installer-validation) from fixed signed inputs | Verify launch and updates under real Fedora desktops with existing user profiles, session choices and hardware |

Before declaring 0.4 ready, record [workstation results](testing.md#workstation-validation) with the host, versions, devices, expected behavior and any recovery needed. Keep access to the host’s own lock and login controls throughout. Korsi does not install a login entry or provide its own authentication screen in this build.

## Earlier milestones

### 0.3 · Lahaf

| Step | What you can do | How to verify it |
| --- | --- | --- |
| 1. Live editing | Open [Lahaf Studio](images/lahaf.webp) beside a miniature of the draft. Change theme, accent, wallpaper, font, scale, effects, shortcuts and gestures. | Change the draft, select **Compare**, then **Show draft**. In Niri, try the new launcher shortcut before applying. |
| 2. Arrangement | Drag the bar and dock, reorder six [bar modules](images/bar.webp) and move or resize [widgets](images/widgets.webp). | Choose Canvas. Place both widgets near the same corner, resize the window and check that both stay reachable. Try the sliders and keyboard controls too. |
| 3. Profiles | Save up to twelve [named copies](images/profiles.webp) and exchange validated designs. | Make a copy, edit the original and reopen the copy. Import a version 1 design and check that the source is unchanged. |
| 4. Undo and recovery | Jump through [edit history](images/history.webp), recover a failed draft in Redo and start with temporary defaults. | Run the [host checks](testing.md#quickshell-preview) for stale saves, interrupted writes, safe mode and confirmed repair. |
| 5. Measurement | Compare local CPU and memory readings or time a transition. | Set a baseline, change one option and wait for fresh samples. See the [measurement limits](architecture.md#performance-readings). |
| 6. Integration | Use both preview hosts and nested Niri, with a portable source archive. | Run the [test matrix](testing.md) with software and OpenGL rendering, virtual services and Xwayland. Build twice and compare the archives. |

### 0.2 · Working shell

| Step | Goal | How to verify it |
| --- | --- | --- |
| 1. Session | Start Niri with its own configuration and D-Bus session. Keep applications alive across a shell crash. | `./korsi session` starts a nested desktop. The [session test](../tests/session.py) restarts Quickshell and types into the surviving terminal. |
| 2. Bar | Follow real workspaces, window focus, keyboard layouts, the clock and system tray. | Change workspaces from the bar and Niri, switch between English and Persian and activate a tray menu item. |
| 3. Launcher and dock | Discover installed apps, open local recent documents on demand and persist favorites separately. | Launch Foot, move it to another workspace, pin it and focus it from the dock. Check an X11 window with `--xwayland`. |
| 4. Notifications | Accept D-Bus messages, group by app and support actions, replacements, expiration and Do not disturb. | The session test sends real notifications and verifies the action returned to the sender. |
| 5. Quick settings | Keep device access opt-in. Reflect actual service state and disable missing capabilities. | `--services` checks a private audio sink, simulated radios and battery, and backlight and power command fixtures. |
| 6. Integration | Share a validated design with the preview. Document reproducible checks and a portable source archive. | Exercise Studio, recovery, scaling and the [test matrix](testing.md). Compare two source builds with the same timestamp. |

### 0.1 · Design foundation

- [x] Original Korsi identity, bundled typography, application artwork and six wallpaper pairs.
- [x] Forma controls and the Eclipse, Porcelain, Tide and Contrast palettes.
- [x] Flow, Edge, Focus and Canvas in a windowed QML desktop, with live editing in Lahaf Studio.
- [x] Keyboard navigation, simulated workspaces and applications, in-memory drafts and optional local Rust profile storage.
- [x] Automated asset, control, interaction and recovery checks; screenshots from the running preview.

## Remaining gates toward 1.0

1. **Personalization and settings.** Validate the shared editor and device controls with a workstation. Keep designs data-only and versioned, with migration, conflict and rollback tests for every schema change.
2. **Distribution and hardware.** Validate package availability on Fedora 45. Establish provenance, upgrade and rollback tests, and a repeatable x86-64 UEFI image build. Boot and install on disposable virtual disks before any physical machine work.
3. **Release readiness.** Resolve project-wide licensing, review upstream notices, complete keyboard and assistive-technology testing and document supported hardware. Measure startup, idle resource use, power and interaction latency under recorded conditions before publishing comparisons.

The [offline installer experiment](../iso/README.md) uses Fedora's Anaconda and Niri. The [desktop trials](testing.md#optional-desktop-workflows) cover both application menus, [dragging a picture into the viewer](images/trial-drop.webp) and [six wallpaper thumbnails](images/trial-wallpapers.webp). Thunar copied files across filesystems, undid a move and offered **Copy Here** after a rapid right-button drag. Ctrl-drag moved the file in the lab, so we recommend Ctrl+C and Ctrl+V for copying. Thunar, Ristretto and Tumbler stay optional. Together they would add 65 RPMs and 84.6 MiB of logical files to the pinned package set.

The source preserves keyboard selection after an unchanged launcher refresh. The original 0.4 installer image was built before that fix. The [timing](testing.md#nested-timing-observations) and [idle resource readings](testing.md#nested-idle-measurements) cover nested processes with software graphics. Whole-system and workstation measurements remain separate checks.

Keep the desktop usable offline, without telemetry, advertising, mandatory accounts or bundled AI. Require explicit user action for system changes. No milestone should silently install software, replace another desktop or perform disk maintenance.
