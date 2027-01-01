# Testing and rebuilding Korsi 0.6

Run these commands from the repository root. The checks use disposable configuration paths. There is no requirement to replace your session or change real device settings.

[UEFI boot menu](#uefi-boot-menu) · [Clipboard history](#clipboard-history) · [Fedora software catalog](#fedora-software-catalog) · [Software validation](#software-validation) · [Upgrades and rollback](#signed-upgrades-and-rollback) · [Essentials validation](#essentials-validation) · [Launcher comparison](#launcher-comparison) · [Nested desktop](#nested-niri-session) · [0.4 installer evidence](#fedora-45-rpm-and-installer-validation) · [Workstation checklist](#workstation-validation) · [Source archive](#source-archive)

## Routine checks

```sh
./tools/check.sh
./tools/build.sh
```

- `check.sh` compares the generated QML catalog with the JSON and terminal art, runs Python launcher, installer and Essentials checks, checks Bash syntax and runs ShellCheck when installed. Use Python 3.11+ for the tests. The Rust checks require Cargo, rustfmt and Clippy. The Qt checks default to the `offscreen` platform and software renderer. For just one side, run `./tools/check.sh qml` or `./tools/check.sh rust`.
- For Qt Quick tests use Qt 6.8+ with Qt Test, Quick Test, Quick Controls Basic, Templates, Layouts, SVG and WebP. The script looks for `qmltestrunner` on the path, in the optional local prefix and in common Linux Qt 6 directories. It can also run via PySide6 Essentials installed in `.venv` as described in the [quick start](../README.md#start-here).
- `qmllint` runs with a zero-warning limit when available. For `shell.qml`, `essentials.qml` and `session.qml` it also needs Quickshell type metadata. Set `QS_QML_IMPORT_PATH` to the directory **containing** `Quickshell/qmldir` if the metadata lives outside `build/qt/qml`. The script detects each optional service module separately. `Process.onExited` handlers and `PanelWindow` declarations have local suppressions for Quickshell 0.3.1’s incomplete type metadata. The integration checks exercise these types at runtime.
- `build.sh` checks the catalog and builds the Rust helper with the locked dependencies. It is required for the Wayland shell and optional for the preview. Cargo can download the crates on first build. Set `CARGO_NET_OFFLINE=true` when they are cached. The launcher uses the installed helper if present. In a source checkout it selects the most recently built matching helper under `CARGO_TARGET_DIR` or `target/`.

| Suite | Coverage |
| --- | --- |
| [`tst_assets.qml`](../tests/tst_assets.qml) | Identity and app imagery, all 24 wallpaper files and sizes, palette and accent contrast |
| [`tst_forma.qml`](../tests/tst_forma.qml) | Font loading and pointer/keyboard control interaction |
| [`tst_clipboard.qml`](../tests/tst_clipboard.qml) | Consent, text and image previews, search, pinning, deletion, pause, clear confirmation, RTL, compact sizing, high contrast, selection and stale replies |
| [`tst_models.qml`](../tests/tst_models.qml) | Catalog, strict JSON, schema migration, grouped edits, bounded history, widget fitting, library limits, rollback, measurement lifecycle, notifications, tasks and calculator grammar |
| [`tst_desktop.qml`](../tests/tst_desktop.qml) | Preview comparison, dragging, keyboard alternatives, returning to open profile editors, Settings search and conflicts, history, measurement, modal focus, launcher, apps, notes, workspaces, dock positions and compact Studio |
| [`tst_live.qml`](../tests/tst_live.qml) | Compositor state, gestures, bar and dock, launcher position and focus, catalog refresh during selection, recent documents, notification and device focus, Settings and Studio confirmations, audio preference and hotplug, portal handoff, session actions, lock hints, interrupted scale changes, keyboard navigation and screen removal |
| [`tst_essentials.qml`](../tests/tst_essentials.qml) | Welcome, RTL keyboard navigation, small windows, mirror selection and reset, local search, update pagination, explicit reviews, held files, cancellation and safe mode |
| [`tests/essentials.py`](../tests/essentials.py) | Offline fixtures for preferences, dates, NetworkManager, mirror routing, DNF5 arguments, RPM version comparisons, architecture changes, local copies and stale requests |
| [`tests/catalog.py`](../tests/catalog.py) | Release names, curated IDs and icons, local paging and ranking, refreshed metadata, architecture changes, cache replacement and corruption, stale preferences, restricted mode and two-package setup |
| [`tst_software.qml`](../tests/tst_software.qml) | File picker and drop handling, bilingual downgrade warnings, Persian filenames, review, missing tools, RTL, restricted sessions, AppImage library and removal |
| [`tests/software.py`](../tests/software.py) | Local formats, approval and checksum changes, desktop entries, managed copies, Wine prefixes, Ubuntu handoff and Flatpak sources with subprocess fixtures |
| [`core/tests/storage.rs`](../core/tests/storage.rs) | Disposable user caches, links, batch limits, file replacement, recovery collisions, permanent deletion and read-only sessions |
| [`core/tests/profiles.rs`](../core/tests/profiles.rs) | CLI round trips, version 1 migration, invalid JSON, size limits, permissions, no-overwrite exports, concurrent writers, stale confirmations, staging failures and recovery diagnostics |
| [`core/tests/session.rs`](../core/tests/session.rs) | XDG app discovery, GIO arguments, dock recovery, XBEL privacy filters, Niri event stream, actions, large IDs, output filtering, scale guard isolation and rollback, accent and shortcut KDL generation |
| [`core/src/performance.rs`](../core/src/performance.rs) | Linux CPU tick and proportional memory parsing, including missing fields |
| [`tests/launcher.py`](../tests/launcher.py) | Symlinked installs, private runtime precedence, fallback to Qt, incompatible helpers and Quickshell version checks |
| [`tests/installer.py`](../tests/installer.py) | Package inventory, optional app costs, GRUB confirmation flags, Kickstart checksums and key selection, serial markers, disk write and discard counters, rejection order, offline boot, guest clock, file-backed RAM, shared Btrfs storage and Linux resource counters |
| [`tst_installreview.qml`](../tests/tst_installreview.qml) | No default destination, protected second disk, explicit acknowledgement, keyboard, RTL, cancellation, short windows and failure messages |

For a scaling check, try `QT_SCALE_FACTOR=1.5 ./tools/check.sh qml`. To run Qt’s graphics path under X11, use `xvfb-run -a -s '-screen 0 1536x1000x24 -nolisten tcp' qmltestrunner -input tests` with the Qt 6 tools on `PATH`. A virtual display may use software OpenGL. Use a physical workstation for hardware measurements.

## Quick installer checks

Use [the quick command](../iso/README.md#quick-installer-checks) while developing the installer. GNU `timeout` limits the whole run to 60 seconds, with three seconds for processes to exit. The optional GRUB syntax checks use `grub2-script-check` or `grub-script-check`. Qt runs offscreen with software rendering.

On the two-CPU development host without KVM, `./tools/check.sh installer --replay` with the [saved package log](#installation-progress) and matching manifest took **3.8 seconds**. It checked both GRUB menus, ran 90 Python and 18 Qt tests, and replayed 494 consecutive records against the expected names and architectures. Changing the final package in a disposable copy failed at record 494. With `--windows`, the run took **14.5 seconds** and also exercised preview, cancellation, changed evidence, acceptance and progress updates in PySide6. These are individual elapsed times during an ongoing software-emulated installation.

The quick tests use disposable fixtures for VM interactions. Both `install` and `reject` stopped before creating a work directory on this host. Tests covered KVM selection and QEMU arguments with simulated device access. Actual KVM acceleration, installation, poweroff and detached boot require [separate guest checks](../iso/README.md#test-installation-on-disposable-disks).

## Clipboard history

The [Super+V guide](clipboard.md) describes what the picker stores. For a source checkout, use the [native build requirements](clipboard.md#building-from-source) and [nested session dependencies](#nested-niri-session). The separate clipboard flow needs PySide6 with Qt Widgets and Wayland. It uses `.venv/bin/python` when available; set `KORSI_TEST_PYSIDE` to choose another interpreter. Add `--services` for the private login fixture.

```sh
./tools/clipboard.sh --test
./tools/session-check.sh --clipboard
./tools/session-check.sh --clipboard --services --capture build/clipboard
.venv/bin/python tools/screenshots.py --clipboard build/clipboard
```

- The [native test](../tests/clipboard_history.cpp) uses a temporary state directory without a display. It checks opt-in, duplicate promotion, pin and byte limits, restarts, whitespace, invalid text, oversized inputs, PNG, JPEG, WebP when available, clearing, exclusive ownership, failed saves, replacement files, permissions, links and damaged JSON. The minimal Fedora builder lacks the WebP plugin. The Qt 6.9.3 development installation exercised all three formats.
- The [Wayland test](../tests/clipboard_session.py) uses synthetic copies, isolated XDG directories, Niri 26.04 and Quickshell 0.3.2. A [separate Qt app](../tests/clipboard_client.py) offers text, a 512 × 288 picture and a password-marked copy, then exits. A new instance receives **Ctrl+V**. We checked text and all RGBA pixels, both shortcuts, launcher access, the rocket emoji and U+200C. The seven screenshots show the disposable nested display cropped around the panel.
- Pre-consent, marked-sensitive and paused copies stayed out of search. The state file and directory had modes `0600` and `0700`. Safe mode pasted an emoji and left the file byte-identical. A new session restored the preference and both pins, discarded an unpinned copy and removed the saved text on request. Simulated `LockedHint` and `PrepareForSleep` events dismissed the panel and excluded new copies until wake. These are virtual service checks. Verify host keyboard grabs, real lock and suspend behavior, screen readers and additional apps on a workstation.
- The Qt suite also exercises a 398 × 464 host, Persian navigation and a change of selection while pinning. In Essentials, a separate expanded file-list test could send Page Down before the layout caught up. The test now waits for expansion and window polish before measuring the round trip. Twelve focused repeats passed on Qt 6.9.3.

## Fedora software catalog

The [0.6 catalog](software.md#browse-fedora) covers distinct available package names for Fedora 45 `x86_64` and `noarch`, including libraries, command-line utilities and development files. It uses the `fedora` and `updates` repositories. The count excludes older builds of the same name, source RPMs, third-party repositories and packages for other architectures.

| Input or result | Measurement |
| --- | ---: |
| Pinned release names, independently regenerated from primary XML | 67,222 |
| Compressed list shipped with Software | 299,399 bytes |
| Curated entries with English and Persian descriptions | 62 |
| Distinct names with the December 28, 2026 updates snapshot | 68,642 |
| Names added by updates | 1,420 |
| Per-user compressed index after a cache-only rebuild in dev.2 | 1,627,222 bytes |

**Reproduce the release check.** Use the [Fedora input commands](../packaging/README.md#verify-the-inputs). The SHA-256 of the uncompressed, newline-separated names is `1e1555bf482465c79e784a492dc035afa9c6378c3c410f914b6df6c372dda920`. The application uses Python’s standard library. Only the development tools need `hawkey` and `zstd` to check the list against Fedora.

**Refresh and coverage.** We verified the updates index from 23M against Fedora’s HTTPS Metalink (`repomd.xml` SHA-256 `0eda90ce49943de8b5ae45752d1a4cb408255052fc924bb930e04178a321e678`). We checked the primary and filelists digests before loading the snapshots into isolated file repositories. The two primary files alone totaled 21,194,824 compressed bytes. DNF5 also keeps separate solver data. Actual traffic depends on the cache, enabled metadata types and repository changes.

In the disconnected Fedora 45 environment an ordinary account indexed both repositories. An independent `dnf5 repoquery --available --arch=x86_64,noarch` returned exactly the same set of names. The index contained every pinned release name. We compared the first, second, intermediate and last pages with the sorted list, then the Rust and Firefox versions, repository IDs and download sizes with fresh DNF5 reviews. A cache-only rebuild reproduced every row. The read-only database still contained 506 packages and the test home contained no RPM downloads.

### Version selection

The first 0.6 preview found every name, but picked the older `noarch` build for two packages that had moved to `x86_64`. DNF5’s `--latest-limit=1` returned one candidate per architecture. In **0.6.0-dev.2**, refresh and package reviews use RPM to compare their versions. The two corrections in this snapshot were `python3-wcwidth` (0.7.0-6.fc45 → 0.9.2-1.fc45) and `systemd-import-keys` (262-3.fc45 → 262.2-1.fc45). Both came from `updates`. The other 68,640 rows were byte-identical.

We independently selected the latest builds with Hawkey. The checker rejected the old index. All 68,642 names, summaries, versions, architectures, repository IDs and download sizes matched the rebuilt index. We read every field across 2,801 bundled and 2,861 refreshed pages. Both corrected packages opened reviews and produced one-package estimates in the disconnected Fedora environment. Submitting either old record for an estimate or installation failed before confirmation. The 506 installed packages and preferences stayed unchanged.

To repeat this [development check](../tests/catalog_snapshot.py), supply the two verified `repodata` directories used **at the time of refresh**. Each must contain `repomd.xml` and the referenced primary file. The test checks the primary checksums and works offline. It needs the same `hawkey` bindings as the packaging tools.

```sh
python3 -B tests/catalog_snapshot.py "${XDG_CACHE_HOME:-$HOME/.cache}/korsi/fedora45-v1.tsv.gz" \
  /path/to/fedora/repodata /path/to/updates/repodata
```

### Catalog on Wayland

**Limited connections.** An isolated HTTPS fixture served different metadata for each simulated mirror. The preferred source matched only updates, so DNF5 used the default base and the verified updates route. Searches, rebuilding from cache and four estimates added zero HTTP requests. With an empty cache the release search worked and the offline rebuild declined. We interrupted a stalled HTTPS refresh, compared the previous catalog, checked for temporary Metalinks and repeated the update query successfully. System repository files stayed unchanged. On December 28, 2026 the development host reached matching release metadata on all four public mirrors. IUT, 23M and Princeton also matched the updates checksum. The kernel.org updates endpoint was unreachable. These results cannot establish connectivity inside Iran.

**Wayland and accessibility.** A private Sway display with Fedora Qt 6.11.2 and Quickshell 0.3.2 ran the new source on the installed development runtime. AT-SPI selected [Development](images/catalog-en-development.webp) and [Rust](images/catalog-en-rust.webp), opened [All packages](images/catalog-en-all.webp), paged by button and keyboard, typed `python` and opened a matching RPM. English allowed a separate continuation; Persian low-data mode disabled it. The test also cancelled refresh, rebuilt the index with the query intact and checked both languages at 398 × 380. No terminal opened. We captured the [Persian compact layout](images/catalog-fa-small.webp) and the [English and Persian storefronts](../README.md#korsi-software) from those windows. The namespace lacked a FUSE document portal. File arguments and review controls worked there; chooser coverage is separate.

In a separate dev.1 run we started with an empty cache and [searched for LazyGit](software.md#find-a-newly-published-tool). A refresh added the result without changing the query or opening another window. Both LazyGit and Zig opened reviews from ordinary repository rows. We requested estimates and cancelled. No terminal opened and no RPMs downloaded. The nested Niri run passed Persian input, AT-SPI navigation, both utility launches, workspace switching and recovery on a full rerun. Earlier runs had timed out during a preference change and a workspace swipe.

**Dependency reviews.** On the same 506-package inventory with the pinned release and one local test update, Python was already installed. Rust required 15 incoming RPMs (172 MiB). Distrobox and Podman together required 24 (27 MiB), and Wine required 188 (453 MiB). With the public updates snapshot the [grouped review](images/catalog-ubuntu-estimate.webp) instead showed 28 MiB of RPMs and 88 MiB of extra disk usage. We separately opened the missing Wine, Flatpak and Ubuntu setup reviews, cancelled and inspected the original file again. The totals cover Fedora RPMs only.

**Installation.** We verified Fedora signatures and SHA-256 for the 24 release RPMs (28,588,636 bytes) and served them from a disconnected file repository. Software requested the exact reviewed versions of Distrobox and Podman together. Answering **N** kept the 506-package inventory intact. Answering **Y** added precisely the expected 24 packages to a disposable install root. Both executables appeared and a second attempt with the old approval was rejected. The original database was unchanged. This test supplied DNF5’s answers directly and skipped package scripts and triggers. It covered the transaction and payload. [Running an Ubuntu application](#ubuntu-on-rootless-podman) and [interactive authorization](#fedora-cloud-under-uefi) have separate guest tests.

We also resolved each of the 62 curated packages against the same pinned 492-package Fedora baseline with weak dependencies disabled. Every plan retained the baseline. One plan, Bottles, included two `i686` dependencies. Fedora can require 32-bit libraries for a 64-bit app. These are dependency plans. Running every app remains unverified.

### Dependency reuse

In a disconnected copy of the 506-package Fedora desktop we used dev.1 to review, estimate, cancel and then approve each of three transactions. We compared the resulting inventory with 80 signed Fedora release RPMs. DNF5 added exactly those packages and removed none. Korsi refused to reuse a stale approval. The harness supplied the confirmation answers. Normal workstation authentication still needs testing.

| In installation order | RPMs if installed alone | Additional RPMs | Additional RPM bytes |
| --- | ---: | ---: | ---: |
| Rust | 15 | 15 | 180,271,123 |
| Thunar | 64 | 64 | 20,620,602 |
| Ristretto | 30 | 1 | 329,725 |

Thunar supplied all 29 of Ristretto’s prerequisites. All 54 recorded RPM callbacks returned zero. Rust compiled and ran a Persian greeting. Thunar and Ristretto opened windows under headless Sway. The original test filesystem already had an unpacked Thunar executable outside its RPM inventory. We verified the new package ownership and matched all three executable digests to signed RPMs. The original desktop database, manual repositories, file associations and test document stayed unchanged.

### Local search measurements

The [reader](../essentials/catalog.py) starts when you search or open **All packages**. On a private Wayland display we observed no reader at launch, one during typing and paging, and none after its six-second idle timer. The results stayed visible. Page Down started a new reader, Page Up restored the first results, and typing `firefox` replaced the `python` results. Closing the window left no reader. DNF5 stayed stopped throughout.

We timed 220 requests in dev.1 over the same JSON pipe used by Software, with Python 3.15 on a disconnected Fedora 45 filesystem. The shared machine had two virtual CPUs and competing workloads. Each column uses five new readers. The first `python` request includes process startup and decompression. Each subsequent row is the median of 15 requests to running readers. Times include the pipe and parsing the reply. The UI adds an 85 ms pause after typing before dispatch and takes additional time to draw results.

| Operation | Release names | Names and descriptions |
| --- | ---: | ---: |
| First `python` | 301 ms | 516 ms |
| `python` with two cards excluded | 33 ms | 60 ms |
| `rust` with two cards excluded | 96 ms | 138 ms |
| `gcc-c++` | 4 ms | 18 ms |
| `firefox` with its card excluded | 5 ms | 23 ms |
| `a` | 153 ms | 378 ms |
| Second alphabetical page | 2 ms | 2 ms |
| Peak reader memory, highest observed | 15.8 MiB | 26.6 MiB |

Median CPU time per 22-request run was 420 ms and 793 ms respectively. The reader reused its expanded list without writing the cache. The contents of `essentials/`, the two launch views and the shared host totaled 28 files and 498,000 bytes including the compressed list. This excludes icons, shared controls, the runtime and DNF5’s own caches. These measurements cover the search process only. Whole-window response and memory on a workstation still need measurement.

We also measured three dev.1 Software windows under headless Sway at 946 × 778 using Qt 6.11.2, Quickshell 0.3.2, software rendering and AT-SPI. Median combined proportional memory (PSS) of the window and any active search reader was **79.6 MiB** on Discover, **103.0 MiB** in All packages, **105.2 MiB** during a Python search and **82.7 MiB** with the same results after the reader exited. No window CPU ticks accrued during three idle samples of about three seconds each. The sample excludes the compositor, portals and test clients. Longer-term power use remains unmeasured.

### Reproducing the first catalog build

For [0.6.0-dev.1](https://github.com/mobjakdebug/korsi/releases/tag/v0.6.0-dev.1) we checked all 491 files against the published tag. The source archive SHA-256 was `54b9ab26b70a6c4c4e1958002bf071bfd0dc9a8aeef0cce595798e1382d367f7`. The [RPM build input](../packaging/README.md#offline-rpm-builds) used `SOURCE_DATE_EPOCH=1798329600` and had SHA-256 `82388f4c7f97b398fb0269ef43ee83ad47a95e9cdbb44e370da7eb6b72a91a67`. Two independent offline builds with 533 Fedora RPMs and two jobs produced byte-identical outputs.

| Unsigned local file | Bytes | SHA-256 |
| --- | ---: | --- |
| `korsi-0.6.0~dev.1-1.fc45.x86_64.rpm` | 4,454,322 | `bfc00099abb56a40c88813e4a9616333cb03d14cb9fdd296fe569c8d55952afe` |
| `korsi-0.6.0~dev.1-1.fc45.src.rpm` | 13,923,134 | `58c779796e4018a5c080c948164ec14b9738fb493eb9ec690dd069afdd4213b3` |
| `buildinfo.json` | 769 | `62982ca91bb6686e4ed20f3a5e3163e6f2dce4faace89d8f72cf157be7f5f26f` |

The application RPM grew by 367,822 bytes from 0.5.0-dev.4 with identical required and suggested dependencies. We matched 309 packaged files to the source. GIO opened Catalog without a file and Install with a DEB. Both Qt 6.9.3 and Fedora Qt 6.11.2 passed 133 checks. One dev.1 Qt 6.9.3 run failed on a timer warning in Studio recovery. Five focused repeats and the full rerun passed. The underlying cause remains open.

## Software validation

The `0.5.0-dev.3` implementation passed **125 Qt checks** on Qt 6.9.3 and Fedora 45’s Qt 6.11.2, **38 Rust tests**, **13 Software tests**, **22 Essentials tests**, **21 installer tests** and the launcher checks. The tests used temporary homes. No host login session, system package or default app was replaced.

We repeated the full Qt 6.9.3 suite at 125% scaling with Xvfb and Mesa llvmpipe software OpenGL. On Fedora the eight Software and thirteen Essentials checks also passed at 150%. The first Fedora run reported `QUnifiedTimer::stopAnimationDriver: driver is not running` in the desktop workspace and editor focus test while several other jobs were running. It failed that run. With the same source and warning policy, the focus test passed five consecutive runs and the full suite passed. The cause of the intermittent warning is still open.

On December 28, 2026, the published `0.5.0-dev.2` source passed **122 Qt checks** on both Qt 6.9.3 and Fedora 45’s Qt 6.11.2, **38 Rust release tests**, **12 Software tests**, **18 Essentials tests**, **21 installer tests** and the launcher checks. On Fedora we repeated the six Software and twelve Essentials Qt checks at 150% scale. ShellCheck, QML lint and validation of all three desktop entries passed.

```sh
python3 -IB tests/software.py
QT_QPA_PLATFORM=offscreen QT_QUICK_BACKEND=software qmltestrunner -input tests/tst_software.qml
./tools/services-check.sh
./tools/services-check.sh --gtk
```

| Path | Evidence and limits |
| --- | --- |
| Software window | Quickshell 0.3.2 under headless Sway opened the [English](images/software.webp) and [Persian](images/software-fa.webp) windows. GIO launched the source desktop entry with a local file. We cancelled the first review and confirmed the next. A separate GTK portal test selected JSON, RPM and AppImage files. See [dragging from Thunar](#dragging-from-thunar) for file manager integration. |
| AppImage | We combined an upstream [Type 2 x86-64 runtime](https://github.com/AppImage/type2-runtime) (SHA-256 `617aa77314d57c8b8e4fae9c3f0b35af7b30d5529cb69e98f64f92510ed98a46`) with a local SquashFS test app. Adding it created a [library entry](images/software-library.webp) without executing it. We validated and launched the shortcut through GIO with no FUSE device, verified the app’s output, removed it through the GUI and compared the original bytes. We also tested [a guest kernel with FUSE](#appimage-with-fuse). The runtime and fixtures are excluded from the source archive. |
| Wine | In a disconnected Ubuntu 24.04 namespace with Xvfb, Wine 9.0 ran its x86-64 `hostname.exe` and installed a locally built `wixl` MSI through the bridge. We verified separate prefixes and the MSI payload. The test supplied an extracted `wine64` path and logged OLE and missing 32-bit component warnings. See [7-Zip on Fedora Wine](#windows-installers) for the separate third-party tests. |
| Ubuntu | Real `dpkg-deb` fixtures used gzip, XZ and Zstandard. The built-in reader also handled all three: Fedora 45’s Python 3.15.0 identified `hello` 2.10-3build1 (amd64) in `سلام دنیا.deb` without `dpkg-deb`. See [Ubuntu on rootless Podman](#ubuntu-on-rootless-podman) for installation, reuse and removal. |
| Flatpak and Fedora | [A signed Flatpak test app and runtime](#flatpak-installation-and-cleanup) were installed per user, launched and removed. See [signed upgrades and rollback](#signed-upgrades-and-rollback) for actual RPM transactions. |

### Dragging from Thunar

We ran Thunar 4.20.10 and Korsi Software under Fedora 45’s Sway 1.12 with a virtual pointer on a private Wayland display. The [English window](images/software-drop.webp) received `سلام دنیا.deb` and the [Persian window](images/software-drop-fa.webp) received `نسخه پیشین.rpm`. Both drops transferred `text/uri-list` with the Wayland copy action. The destination showed the path. Only a separate **Review file** action opened the [package details](images/software-drop-deb.webp). We pressed **Esc** and checked the original bytes, directory listing, default-app configuration and absence of a Foot window.

In a separate Shift-drag trial the drop was cancelled. The source file stayed in place. The [Qt tests](../tests/tst_software.qml) also offer move-only and mixed actions, multiple local URLs and a remote URL. They check that a valid drop requests copy and starts no worker. A physical mouse, other file managers and dragging from a portal remain untested.

### AppImage with FUSE

After the [Fedora Cloud lifecycle](#fedora-cloud-under-uefi), we reinstalled the signed dev.3 application and its runtime. As UID 1000 we added `برنامهٔ نمونه.AppImage` (948,728 bytes), validated the new desktop entry and launched it through GIO. The app reported its own UID, managed path and mount point. `findmnt` identified `fuse.app.AppImage` at exactly `$APPDIR`. The guest used FUSE 3.18.3 with `APPIMAGE_EXTRACT_AND_RUN` unset.

We waited for the mount to disappear from the guest’s mount table, then removed the app through the installed Software bridge. The library was empty, the copy and shortcut were gone, and the original still had SHA-256 `45892867266bdfacf9155d7928895e53fdd5653d94c5b8fadace314a45259d51`. This was a small command-line fixture. The [signed upgrade test](#installed-appimage-across-an-upgrade) used extraction mode.

### Ubuntu on rootless Podman

We used Fedora Cloud Base 45 in a disposable UEFI guest without a network card. The guest had Podman 6.1.3 and Distrobox 1.8.2.5. Podman reported a local, rootless engine. In the first test, the `fedora` user ran the installed dev.2 Software bridge, which opened Foot on a private Sway display. Distrobox created `korsi-ubuntu` and APT installed the reviewed `سلام دنیا.deb` there. We checked the package version with `dpkg-query`, ran `hello` as `fedora` in the shared home, verified `Hello, world!` and removed the package. We repeated the install, launch and removal with the same container ID. The guest powered off cleanly.

**Guard checks in dev.3.** In a fresh guest, we checked a Podman connection override, a separate Distrobox home prefix, an unrelated container named `korsi-ubuntu` and a Distrobox with a custom home. The bridge refused all four before opening Foot. Both pre-existing containers retained their IDs, stopped states and start timestamps. A file in the separate home stayed intact. We then cancelled [the DEB review](images/software-ubuntu.webp) in the installed Software window. No container, temporary copy or terminal remained.

**Approval in dev.3.** We opened the same file again and selected **Continue to Ubuntu** with the keyboard. Foot first showed [Distrobox creation](images/software-ubuntu-create.webp). Closing that terminal started [container setup and APT](images/software-ubuntu-apt.webp). We compared the private copy with the original before closing each terminal. Software kept the same window and returned to Install after the second terminal closed. Quickshell loaded its configuration once. The installed version was `2.10-3build1` and `distrobox enter --name korsi-ubuntu --no-workdir -- hello` printed `Hello, world!`.

**Reuse and removal.** We removed `hello` inside Ubuntu, then submitted the same reviewed file through the installed bridge. Only the APT terminal opened. The container ID matched. We verified the version, user and working directory, ran `hello` again and removed it a second time. Both launches printed `Hello, world!`. After both removals `/usr/bin/hello` was absent inside the box. The dev.3 guest kept all **646 Fedora RPMs** unchanged, with neither `apt` nor `hello` in Fedora’s `/usr/bin`. The original DEB and separate home file stayed intact. Software removed the temporary directories. Distrobox added its own menu entry for the box. The guest powered off cleanly.

Distrobox could not fetch an icon offline. APT reported that `_apt` could not read the private copy and used the container’s root account to read it. The message concerns APT’s file access inside Ubuntu. Distrobox shares the user’s home, so maintainer scripts can still change personal files.

**Inputs and limits.** We verified Canonical’s signed checksum for `ubuntu-noble-oci-amd64-root.tar.gz` (SHA-256 `32bdec01a056b31109105be46d5c3b98f9f5e4b88eed27024b26c8ce10907171`). We substituted a signed local APT repository containing 67 packages for first-run setup, then imported the resulting filesystem under the Ubuntu 24.04 image name. GNU Hello came separately from Ubuntu’s package index (26,006 bytes, SHA-256 `e68cf4365b7aa9c4e2af4af6eee1710d6f967059b7b4af62786e8870d7366333`). This covers one command-line program and a prepared image. Pulling from Docker Hub, downloading dependencies from public mirrors, graphical applications and exporting their launchers need separate checks. The release excludes the image, repository and DEB.

### Flatpak installation and cleanup

In a disconnected Ubuntu 24.04 namespace we used Flatpak 1.14.6, OSTree 2024.5, Foot 1.16.2, Quickshell 0.3.2 and headless Sway. We built `org.korsi.LocalDemo` and `org.korsi.LocalPlatform` for x86-64, signed their commits with a disposable key and served the repository over loopback HTTPS with a private test certificate. The reference included both `Url` and `RuntimeRepo`. The app requested the Wayland socket.

1. We opened [Review](images/software-flatpak.webp) with a Persian filename and cancelled. Neither action contacted the server or opened a terminal. We then continued and declined in Foot. No app or runtime was installed, but Flatpak left a `localdemo-origin` user remote.
2. After confirmation in the [real Foot terminal](images/software-flatpak-foot.webp), both installed commits matched the repository and the sample command matched the original bytes. The Korsi launcher discovered the exported desktop entry. `korsi-core apps launch org.korsi.LocalDemo` displayed Weston’s `simple-shm` test client on Sway. A separate `flatpak run --user` printed the expected message.
3. Removing the app and test runtime left `korsi-test` and `localdemo-origin`. We removed each with `flatpak remote-delete --user NAME` and verified an empty user list and no user remotes. The system installation remained empty. [How to check your sources](software.md#flatpak)

The exported shortcut uses `flatpak run` without `--user`. In this minimal filesystem it needed an initialized, empty system OSTree repository for discovery. The test supplied the user export path in `XDG_DATA_DIRS`. It did not exercise a public store, external downloads, document portals or screen reader access inside Flatpak.

### Windows installers

We compared [7-Zip 26.06](https://github.com/ip7z/7zip/releases/tag/26.06) installers with the upstream asset digests and the [WinGet manifest](https://github.com/microsoft/winget-pkgs/blob/master/manifests/7/7zip/7zip/26.06/7zip.7zip.installer.yaml). Korsi’s local review identified the EXE architectures and the MSI database format. It does not verify Authenticode or infer the MSI payload architecture.

| Installer | SHA-256 |
| --- | --- |
| x86 `7z2606.exe` | `5e38f80c3752de43887e7a99ad10668c14bf64dcc929a636510b54616ea7dec7` |
| x64 `7z2606-x64.exe` | `9b697f65ecc2d9b0152f5ee96d72dde522a7827690349d9307935dacf40f42ec` |
| x64 `7z2606-x64.msi` | `6dc822569e777d9a3ecd5ffcbc22b55600af87e6c5d9810a64e8566cf5a4af9f` |

The Software bridge called `/usr/bin/wine` in an isolated Fedora 45 filesystem with Xvfb. The 418 verified Fedora RPMs included Wine Staging 11.0 (`wine-core-11.0-3.fc44.x86_64`) with WoW64. The fixture used the package’s alternatives setup, disabled Mono, Gecko and the Wine menu builder and exposed only the disposable home, test files and source modules. The graphical installers ran with no external network. All three installed the expected executables, opened the file manager and appeared in the correct Wine **Add/Remove Programs** window. The installed `7z.exe` created, tested and extracted an archive containing English and Persian text with byte-identical results. The MSI wizard displayed some clipped text and placeholder copy. This checks one product on a virtual X11 display. Native Wayland, desktop menu integration, other apps and hardware acceleration remain separate checks. The installers and Wine components are excluded from the release.

We repeated the whole sequence in one disposable home. All three prefixes remained distinct. For both EXEs the **Remove** action opened the 7-Zip uninstaller. For the MSI it opened a setup wizard. Each removal deleted `7z.exe` and `7zFM.exe`. The corresponding prefix, its Wine registry and its Software library record remained, so an entry in **My apps** alone cannot establish that the program is still installed.

## Signed upgrades and rollback

### Source upgrade and AppImage shortcuts

We extracted the published `0.5.0-dev.2` archive and the [dev.3 implementation](https://github.com/mobjakdebug/korsi/commit/da09f5441e23db9f779dcdd7f4902aaacaf894da) in a disconnected namespace with a temporary home and no FUSE device. From a directory named `کرسی Desktop`, the older launcher added `نمونهٔ من.AppImage` using the official Type 2 runtime and a local test app. We moved each version into that same directory in turn: **dev.2 → dev.3 → dev.2 → dev.3**. All four GIO launches through the original menu entry produced the expected output.

The original installer, managed copy, library record, desktop entry, Persian low-data preferences and `mimeapps.list` retained their contents, inode numbers, ownership, modes and modification times. Removing the managed entry in dev.3 left the installer and preferences in place. [How to update a source installation](software.md#updating-a-source-installation)

### Reproducing the Software RPM

For [0.5.0-dev.4](https://github.com/mobjakdebug/korsi/releases/tag/v0.5.0-dev.4) we verified all 428 files against tree `ba9ee5336a7a8cb152afa45ab08cc3debd917456`. Repacking at `SOURCE_DATE_EPOCH=1798329600` yielded SHA-256 `9d4aa987dfe7643b938495db2d177adde8060d7bb467222f8ce13216c0cfb365`. Independent offline Fedora builds with 533 packages and two jobs each passed all 38 Rust tests and produced byte-identical unsigned RPMs and build records.

| Unsigned dev.4 artifact | Bytes | SHA-256 |
| --- | ---: | --- |
| `korsi-0.5.0~dev.4-1.fc45.x86_64.rpm` | 4,086,500 | `5678c2bc572064a7c4da895e6c718a1dc68214b957b0e3ff2854c00de09c7df5` |
| `korsi-0.5.0~dev.4-1.fc45.src.rpm` | 13,115,303 | `a0157ffd5e6f5a40b0dddad7771132dbe410781840ebdf2ade5f489ee802b577` |
| Application `buildinfo.json` | 769 | `6f851bc1e99d48ddd807322bfb2df428e928f08e4c3ae858c6703c984e8160c7` |

#### Upgrade safeguards in dev.3

The [dev.3 implementation commit](https://github.com/mobjakdebug/korsi/commit/da09f5441e23db9f779dcdd7f4902aaacaf894da) has tree `ae56241c132934d2d637059c86f03ebd0ecf63a9`. A clean Git export reproduced the 405-file RPM input archive at `SOURCE_DATE_EPOCH=1798329600`, SHA-256 `08838c53e142a595dfc3811ff0939e4a14bf12c906c0de4dc7634573580b5d02`. We checked all 22 crate checksums against `Cargo.lock` and 1,120 vendored files against their manifests. The [offline builder](../packaging/README.md#offline-rpm-builds) used two jobs and 533 verified Fedora 45 RPMs per root. Both independent builds matched byte for byte. Each build, including a separate release-2 test build, passed all 38 Rust release tests.

| Unsigned dev.3 artifact | Bytes | SHA-256 |
| --- | ---: | --- |
| `korsi-0.5.0~dev.3-1.fc45.x86_64.rpm` | 4,084,743 | `513284076ac236aa8f70245f3195324fc5df6b36d61e48197099fb9317503022` |
| `korsi-0.5.0~dev.3-1.fc45.src.rpm` | 12,168,265 | `a9bf73ecfa4b2885a189bccb9199043c566a8ad3915f1463a0095aee1de53b73` |
| Application `buildinfo.json` | 769 | `e1801d3e177a92bb1fb307952ada3be914650b4a0e67a0a0debe16cb707179d6` |

The installed payload has 365 entries and 6,134,053 logical bytes. The application RPM grew by **2,486 bytes** from dev.2. Its requirements exclude Podman, Distrobox, Wine and Flatpak. It adds three application entries and icons, with no login entry, system service, default-app configuration or package scriptlets. We compared 260 installed files with the source, allowing Fedora’s Bash interpreter path change in four scripts. All three desktop entries passed `desktop-file-validate`. The icons, packaged README and notices matched, including 44 license files from all 22 crates. The release archive uses timestamp zero and includes the subsequent documentation and screenshots. For the RPM figures above, start from the implementation commit.

#### Previous build for comparison

On December 28, 2026, we compared all 396 files in the [published `v0.5.0-dev.2` source](https://github.com/mobjakdebug/korsi/releases/tag/v0.5.0-dev.2) with Git tree `9b9e3e0444d5101b042b8ed2bb30255fe5e7c142`. We repacked the same files at the [RPM build timestamp](../packaging/README.md#offline-rpm-builds) and ran two independent offline builds with two jobs each. Each root used 533 verified Fedora 45 RPMs. Both builds passed all 38 Rust release tests. These are the SHA-256 digests **before** adding any disposable signatures.

| Artifact | Bytes | SHA-256 |
| --- | ---: | --- |
| Public source, timestamp 0 | 8,656,686 | `fec74f480a464839b19448a6669a9b12e2fa5fb74c677d26897db8d9232388e5` |
| `korsi-0.5.0~dev.2-1.fc45.x86_64.rpm` | 4,082,257 | `348bf18d2ce263d21f84b9ca3144a63f1314c6d0ea2b8a7b723ac87472942b40` |
| `korsi-0.5.0~dev.2-1.fc45.src.rpm` | 11,945,082 | `e88b8d0f0cf0f54f5d94bee49e95981bb429120970dbaff4e5fff2a6a5c405dd` |
| Application `buildinfo.json` | 769 | `b58d2bf30831effbe271e2cb9fd054be39f7d18f76fa531950e62d70f1d693f2` |

The RPM input archive at `SOURCE_DATE_EPOCH=1798329600` had SHA-256 `fb327dabebff1c772b88b67d53634231205cea57711c74ca1cad8a7f1eba2a7f`. The binary RPM, source RPM and build record each matched byte for byte across both builds. The application payload contains 365 entries totaling 6,125,910 logical bytes. The compressed package grew by 13,257 bytes from `dev.1`. This excludes the unchanged private Quickshell runtime and optional installers. The application supplies three desktop entries and icons. It contains no login entry, system service, package scriptlet or `mimeapps.list`.

### Deliberate recovery and accidental downgrade prevention

**Why the change:** In a disconnected Fedora 45 test root, DNF5 5.4.6.0 accepted an older local RPM with `install --no-allow-downgrade`. Its summary showed a downgrade and the test answered **Y**. The installed application went from `0.5.0~dev.2-1.fc45` to `0.4.0~dev.3-1.fc45`. The flag alone did not prevent that replacement.

The `dev.3` bridge now checks installed versions before opening Foot. The [transaction test](../tests/dnf5.py) exercises RPM 6.1’s own ordering, including epochs, numeric components, equivalent versions, `~` prereleases and `^` snapshots. It submitted the older, trusted file with a conflicting request to upgrade. The bridge returned `downgrade` without asking for authorization and removed the temporary copy. Both English and Persian Qt checks verify a disabled confirmation button and focus on **Cancel**. The check covers the reviewed package at handoff. DNF5 still decides the complete transaction. [User recovery procedure](software.md#rolling-back-a-korsi-test-upgrade)

An additional Fedora run checked 3,250 comparisons with mixed results and one full batch of 64 pairs of 256-byte version strings. Review considers both `noarch` and `x86_64` builds of the same package. A successful installation requires the exact requested architecture and version to appear in the RPM database.

Six signed test packages, each containing one text file, exercised this check with RPM 6.1.0 and DNF5 5.4.6.0 in a disposable install root. The installed package went from `noarch` (`1:1.2-1.fc45`) to `x86_64` (`1:1.2^git-1.fc45`) and back to `noarch` (`2:0.1-1.fc45`). Each transaction downloaded zero bytes. The bridge rejected a numerically equivalent `1:1.02`, an earlier epoch with version `9999`, and three saved reviews whose installed versions had changed. We checked the inventory, architecture, file contents and `rpm -V` after each install.

On a private Fedora Wayland display, the [AT-SPI client](../tests/accessibility.py) read the focused **Cancel** button in English and Persian for three signed RPMs. The older and installed versions each exposed the reason for blocking the action, and **Continue to DNF5** was disabled. The newer release enabled the action. Cancelling all six reviews left the RPM inventory and user preferences unchanged and opened no terminal. The first check used the revised Software files over the dev.2 package. We repeated all six reviews with installed dev.3 after adding the missing `DBus-1.0.typelib` from Fedora’s `gobject-introspection` to the test environment. Testing with a screen reader and a physical keyboard is still open.

We tested the revised source bridge twice: first with both application releases of `0.5.0-dev.2`, then with both releases of `0.5.0-dev.3`. Each test used separately signed copies of the previous 0.4 lab package and the unchanged `korsi-quickshell-0.3.2-1` runtime. The [disconnected harness](../packaging/README.md#recovery-and-installed-desktop) supplied answers directly to DNF5. The original ISO and its signatures stayed unchanged.

| Step | Verified result |
| --- | --- |
| Install 0.4 and update to 0.5 | The signed update preserved the active Edge design, the named Canvas design `کرسی۱` and dock pins. The launcher discovered Studio, Essentials and Software. |
| Select release 2 and return to release 1 | The exact RPM inventory changed as expected and the selected update disappeared from the results. Package verification passed after each change. |
| Cancel a deliberate `dnf5 downgrade`, then confirm it | Cancellation left release 1 installed. After confirmation the 0.4 inventory returned, including just the Studio application entry. |
| Upgrade from 0.4 again with repositories disabled | DNF5 reported zero download bytes. All three application entries returned. The Software library recognized the preserved AppImage entry. |
| Remove Korsi and its private runtime | The starting RPM inventory was restored. Manual Niri, Sway and Quickshell files, login entries, repositories, user documents, a local shortcut and preferences remained intact. GIO still resolved the chosen default for PNG, RPM, DEB, Windows executables and Flatpak references. |

The AppImage original, managed copy, metadata and shortcut were compared after every subsequent transaction. This recovery test used an inert header fixture. The [separate AppImage launch](#software-validation) used a real Type 2 runtime. While 0.4 is installed the Software launch command is unavailable.

### Recovery from the original 0.4 media

On December 28 we repeated the [isolated package installation](#fedora-45-rpm-and-installer-validation) from the unchanged 0.4 ISO. We mounted the image and installer runtime read-only, ran the Kickstart checks and installed all 494 RPMs into a fresh directory. This test used the original signed 0.4 RPM from the ISO. The new dev.3 packages had a **different disposable signing key**.

1. With just the Fedora and original ISO keys, `rpmkeys` rejected the new package. Even after a **Y** response, DNF5 refused the upgrade at signature verification. Both the installed package and the trusted keys stayed unchanged.
2. We added the new public key **only inside the temporary installation**, verified all three RPMs and cancelled the first upgrade. We then upgraded from 0.4 to `0.5.0~dev.3-1.fc45` and on to `0.5.0~dev.3-2.fc45`.
3. We cancelled a downgrade, completed it with the original 0.4 RPM, then returned to dev.3 release 1. All four completed transactions reported **0 B** to download. Each version had the expected menu entries. On dev.3 we also checked Software’s classification of the three packages.

At each step `rpm -V` passed for Korsi and its private runtime. Only the expected version in the 494-package inventory changed. We compared **116 files and links** across the test home, repositories, systemd configuration, session entries and private runtime. The saved designs, Persian low-data preference, dock pins, custom Niri and Quickshell files, personal document and PNG association survived. The session list still contained only `niri.desktop`. This checks package recovery. See the separate [installation trial](#offline-installation-result) for partitioning and bootloader setup. The short-lived keys are for isolated testing only.

### Installed AppImage across an upgrade

The signed `0.5.0-dev.2` application added a real Type 2 test image named `یک برنامهٔ آزمایشی.AppImage` to a test user’s menu. GIO launched the managed copy from its shortcut. We upgraded just Korsi to the signed `0.5.0-dev.3` application with repositories disabled. DNF5 reported zero bytes to download. Package verification passed, and GIO launched the same shortcut again with the expected output. The test used extraction mode without `/dev/fuse`.

We compared **24 paths** before and after DNF5, including the installer, managed images, library metadata, shortcuts, default associations, dock pins, designs, Persian low-data settings, manual Sway, Niri and Quickshell configuration, a repository file, two login entries and a personal document. File contents, ownership, modes and modification times matched. Removing the test app from Software deleted its copy and shortcut and kept the original download and the other library entry.

### Installed desktop after recovery

The optional `--desktop` check added ten verified packages to the 492-RPM Fedora installer set. After recovery and removal we reinstalled the signed pair, mounted the test system read-only with a writable disposable home and started a fresh Wayland session as UID 1000. Fedora Sway 1.12 and system Quickshell 0.2.1 opened the existing manual configuration. GIO opened all three installed desktop entries with private Quickshell 0.3.2. Nested Niri 26.04 reported the saved design and one profile, opened Settings, launched Foot and cleaned up its socket and temporary configuration while outer Sway remained usable. The test reopened preferences, pins, both designs, the signed local package and AppImage entry before and after each phase. The namespace had no FUSE device and logged document portal warnings. It exercised installed files without a boot or a physical display.

We also replaced a private copy of `UtilityHost.qml` twice while a signed update review was waiting for Foot. The namespace denied authorization both times. Each time the same Software window returned to Install, removed the private RPM copy and reported the original installed version. Quickshell logged one configuration load. The [preview checks](#quickshell-preview) cover unsaved Studio edits.

### Updating with Studio and Software open

We ran both installed windows as a regular user on a private Fedora 45 Wayland display. In Studio we changed Eclipse and Fold to **Tide and Depth** without applying the changes. In Software we opened the signed release-2 RPM from Downloads. A separate DNF5 process then upgraded the same disposable installation from dev.3 release 1 to release 2 with repositories disabled. We checked that the on-disk copies of both `shell.qml` and `UtilityHost.qml` had new inode numbers.

[![Lahaf Studio after the upgrade: Tide and Depth selected, Edge layout, two pending changes](images/upgrade-studio.webp)](images/upgrade-studio.webp)

- **Software** kept the original review window. Selecting **Continue to DNF5** announced [that the package or source had changed](images/software-changed.webp) through AT-SPI. No terminal opened and no temporary RPM copy remained. Reviewing the same file again showed [the new version already installed](images/software-installed.webp) with confirmation disabled. We also verified the [Persian announcement](images/software-changed-fa.webp) and [updated review](images/software-installed-fa.webp) using `به‌روزرسانی کرسی.rpm`.
- **Studio** still showed two edits. The saved profile was unchanged until we pressed **Ctrl+S**. We checked the exported design, selected Orbit, downgraded to release 1 and saved that edit in the original window. `korsi profile restore` recovered Tide and Depth. In both language runs all pixels outside the two clock labels matched before and after the upgrade.

Both transactions reported zero download bytes. We checked the exact RPM inventory and ran `rpm -V` after each. We monitored 16 persistent paths in each language run. The named Canvas profile, pins, preferences, manual configuration, AppImage files and original RPM remained intact. Quickshell logged one configuration load per window. These tests covered replacement of a running dev.3 application with the same private runtime. Closing a process can still lose unsaved work.

**Nested Niri.** In another disposable installation we opened Studio above a running Foot terminal. A separate DNF5 process repeated the signed upgrade and downgrade. The [1536 × 1000 capture after upgrading](images/upgrade-niri.webp) matched the frame before it pixel for pixel. Studio kept both edits and Niri’s generated appearance file stayed unchanged. We saved with **Ctrl+S**, selected Orbit and saved again after the downgrade. The same terminal application received `before`, `upgraded` and `returned` from a virtual keyboard on the private outer display. We verified the same shell process and window, 15 persistent paths, profile recovery and removal of the nested socket and temporary settings on exit. Foot displayed the [known font warning](#application-menus) in this minimal installation.

### Fedora Cloud under UEFI

We verified the [Fedora Cloud Base 45 image](../packaging/fedora/inputs.json) against Fedora’s signed checksum and booted a new disposable disk layer using OVMF, QEMU software emulation, one virtual CPU, 1,536 MiB of RAM and no network adapter. The [guest test](../packaging/fedora/guest-lifecycle.sh) started with the expected 448 packages. It verified Fedora and Korsi packages in separate trust databases, checked the package locks and recorded the original login defaults. Installation from Korsi’s experimental ISO remains a [separate test](#fedora-45-rpm-and-installer-validation).

1. We started Sway and Fedora’s Quickshell using a hand-written configuration. After installing Korsi and its private runtime, we launched Studio, Essentials and Software through their desktop entries. All three launched again after upgrading dev.3 from release 1 to release 2 and after downgrading to release 1.
2. Removing Korsi and its runtime removed their menu entries. The original Sway and Quickshell configuration still worked. We checked the RPM inventory, session entries, manual configurations, user document, application shortcut and saved Korsi files.
3. We installed Fedora’s Niri separately and reinstalled Korsi. The nested session opened Settings and a Wayland terminal, then closed without leaving its socket or generated configuration behind. The original Sway session was still available.
4. With low-data mode enabled, we reviewed a signed local update in **Software**. The [graphical test](../packaging/fedora/guest-graphical.py) used `wtype` on the private Sway display. Choosing **Continue to DNF5** opened Foot 1.28.0. We answered **N** to the DNF5 prompt and checked that the entire package inventory matched. On the second review we answered **Y**. The application upgraded itself to release 2. Both times the same review window stayed open until Foot closed, then returned to Install and cleared the temporary copy. Quickshell logged one configuration load.
5. We submitted the signed release-1 package to the installed bridge. It returned `downgrade` before opening Foot. The inventory still matched release 2. Package verification and profile comparisons passed before removal. After removing both Korsi packages, the inventory matched the Cloud baseline plus the pinned desktop and test tools. Login defaults and personal files still matched.

The guest used Fedora Cloud’s existing `sudo` policy. No password was supplied and the test made no changes to that policy. A workstation password prompt is still a [manual check](#workstation-validation). A first run with a shorter host timeout ended during cleanup. The full run finished in 4,022 host seconds with a 7,200-second limit, including the [AppImage](#appimage-with-fuse) and [Ubuntu](#ubuntu-on-rootless-podman) checks after the lifecycle test. This is elapsed time under software emulation.

## Essentials validation

The [0.5 plan](essentials.md) covers six pages in one on-demand window. The following checks ran on December 28, 2026. They use separate levels of access: simulated inputs, an ordinary user on an isolated Fedora filesystem, and signed DNF5 transactions in a disposable install root. The [older ISO](#fedora-45-rpm-and-installer-validation) was kept intact.

### Offline, language and recovery checks

```sh
python3 -IB tests/essentials.py
cargo test --locked --test storage
QT_QPA_PLATFORM=offscreen QT_QUICK_BACKEND=software qmltestrunner -input tests/tst_essentials.qml
```

- **Preferences and access.** The offline fixtures block unexpected network and subprocess calls. They check first use without a write, the Persian locale, restricted sessions, conflicts between two windows and preservation of malformed files. In a Fedora Wayland window we verified that startup and catalog typing created no DNF cache. Closing Essentials after the checks left no Korsi, Quickshell, Foot, RPM or DNF5 process in the isolated desktop. Safe mode opened with a deliberately damaged preferences file and left its bytes unchanged.
- **Persian.** We compared every day from January 1, 1922 through December 31, 2056 with Qt’s `QCalendar.System.Jalali`: all 49,309 dates agreed. Outside that range the UI retains the Gregorian date. We checked [right-to-left navigation](images/essentials-welcome-fa.webp), searching for [فایل](images/essentials-search-fa.webp), alternate Arabic letter forms, Persian half-spaces in filenames and keyboard access down to 398 × 380 logical pixels. The [input tests](../tests/input.py) check that a composition in progress keeps its keystrokes. A separate [nested check](#nested-niri-session) uses Fcitx 5 and reads back the actual text through AT-SPI.
- **Storage.** The Rust tests cover six disposable cache scenarios. They verify limits of 128 files and 30 days, altered files, unrelated data, hard links, symlinks, permissions, recovery filenames and collisions with regenerated thumbnails. A Quickshell AT-SPI test moved real fixtures to recovery, read the permanent-delete warning with **Cancel** focused, cancelled and restored the originals. The long-review Qt test expands all 128 names, pages down and back up, and leaves with Escape. [Recovery rules](../storage/README.md)

### Thumbnail recovery with Tumbler

On Fedora 45’s Sway 1.12 we ran the installed `0.5.0-dev.3` Storage window with Xfce Tumbler 4.20.2 in a disconnected namespace. Tumbler’s D-Bus service generated normal, large, x-large and xx-large thumbnails for three PNG copies of Korsi wallpapers. One had a Persian filename. We matched each thumbnail’s URI to its source. We aged eleven of the twelve thumbnails by 32 days. The helper ignored the fresh one and unrelated files, refused a stale scan after a timestamp change, then moved and restored all eleven with their original bytes and inodes.

1. We used AT-SPI to [review the 11 files](images/essentials-recovery.webp), moved them to recovery and closed Storage. Tumbler then recreated two of them.
2. We reopened Storage, cancelled permanent deletion and chose **Restore files**. Storage [restored nine and skipped two](images/essentials-restore.webp). The two regenerated files and their older copies were intact.
3. We reviewed deletion again and confirmed it for the two held copies. All twelve current thumbnails, the source images and unrelated files survived. We repeated the sequence [in Persian](images/essentials-restore-fa.webp) and checked the focused **Cancel** descriptions for each action.

**Full cache.** The Persian run used a separate 16 MiB tmpfs with **zero bytes available** at the move, relaunch, cancellation and restore steps. We made space temporarily for Tumbler between the two launches. Deleting the two held copies freed 32,768 bytes. The System and Home bars in the screenshots refer to the backing disk; the thumbnail cache was on the separate tmpfs.

**Home quota.** We repeated the Persian sequence with Thunar 4.20.10 open on the Pictures folder. A private 24 MiB tmpfs held the entire test home, including the cache. We set an 8 MiB hard limit for the user. Linux refused an additional 4 KiB allocation with `EDQUOT` while `statvfs` and Korsi still reported 16 MiB available on the filesystem. A preferences save returned `unavailable`. Its original file, metadata and contents stayed intact and no pending file remained. At the quota limit Storage could hold the thumbnails, reopen, cancel deletion and restore nine. Deleting the two held copies freed 32,768 bytes. Saving preferences then succeeded. [How to check your quota](essentials.md#diagnostics-and-recovery)

Both checks used existing recovery directories. Glycin reported that its own nested sandbox was unavailable, so we used only local test pictures. The document portal could not mount its FUSE directory and the namespace lacked a PipeWire server. The tests used local files and direct thumbnail requests on a private D-Bus. Workstation filesystems, per-user inode limits and network home directories need separate checks.

In a separate 1 MiB tmpfs, the release helper moved and restored a Qt-generated thumbnail with zero bytes free. After a second move, confirmed deletion freed 16,384 bytes and preserved an unrelated file. A second 96-pixel preview at the original path also survived deletion of the older 128-pixel copy.

### Interrupted saves at the home quota

Using another temporary home with the same 8 MiB limit, we tried six operations with zero bytes left and again with only 4 KiB left: apply a design, restore the previous design, save a named copy, rename a copy, pin an app and unpin an app. All twelve attempts returned `Disk quota exceeded`. We could still read the active Edge design, the named copies `کرسی۱` and `کرسی۲`, the original pins and the Persian preferences. The saved files, including recovery copies, retained their bytes, inode numbers, permissions and modification times. With space available, applying and restoring a design, creating and removing a copy and changing pins succeeded.

Adding `سلام دنیا.AppImage` failed at five different levels of available space, including enough for the image alone. Each failure left no managed copy, temporary file or shortcut. With room for the copy, metadata and shortcut, the add succeeded and consumed the last available block. The desktop entry passed validation. We removed the managed copy at the limit, reclaimed its space and compared the original download and all other files. Adding the image never launched it. [Recovery advice](software.md#appimage)

### Mirrors, packages and updates

We ran Fedora 45’s `nmcli` 1.58.1 against a private NetworkManager D-Bus fixture. `./korsi network status` reported full connectivity, a metered network with a sign-in portal and a disconnected device. The fixture recorded no `CheckConnectivity` or Wi-Fi `RequestScan` call. A separate Wayland check substituted a stalled reader for DNF5. **Esc** stopped the reader and allowed a new query. Closing the window stopped the second reader and exited. The Python cancellation test also verifies removal of the temporary Metalink.

`./korsi mirrors test` makes explicit HTTPS requests. In one run, all four mirrors matched the release pin; kernel.org, 23M and Princeton matched the current updates checksum. Isfahan University of Technology’s updates index differed. It matched in the [later window capture](images/essentials-mirrors.webp). The time displayed is the slower verified metadata request for each mirror, or the only verified request when just one matched. These observations are specific to the test connection. Availability and throughput inside Iran remain unmeasured.

The 0.5 catalog check found all 12 original suggestions in Fedora 45’s pinned release index. The [current check](../packaging/README.md#verify-the-inputs) compares the entire name list. The read-only queries below use the prepared cache. The second command verifies the 492 Fedora RPMs without downloading the installer.

```sh
python3 -B packaging/fedora/inputs.py --cache build/fedora45 catalog
python3 -B iso/image_inputs.py --cache build/fedora45 --packages-only
```

For the [offline transaction test](../packaging/README.md#offline-essentials-transactions), use disposable signatures and run as a regular user. Bubblewrap gives the harness a private network namespace. The two repositories use `file://`. A first run exposed an issue with cache-only queries after a mixed refresh: DNF5 keys metadata by the Metalink URI. Restoring the same per-repository URIs made those queries succeed without writing XML files or probing the network. The test also rejects an incorrect `repomd.xml` digest and checks cleanup and reset to defaults.

**Low-data mode over loopback HTTPS.** We redirected the five URLs in a test copy of the installed dev.3 mirror module to a local HTTPS server in a namespace with just the loopback interface. The release checksum stayed pinned. The test used Fedora’s DNF5, a temporary certificate and the signed update fixture. An empty cache, a blocked mirror test and a local signed RPM review made zero requests. With network checks enabled, the probes distinguished mismatched metadata, an unavailable reference checksum, a redirect to a sign-in page and an oversized response. They did not follow the redirect. DNF5 used its configured base repository and fetched metadata from the selected updates mirror. Switching back to low-data mode returned the same [available update](images/essentials-update.webp) and package details without more requests. Cancelling a stalled HTTPS check allowed a new query immediately. No RPM was downloaded, no temporary XML remained and the repository files were unchanged.

On headless Sway we opened a [Fuzzel package review](images/essentials-review.webp), cancelled it and verified that Foot stayed closed. Continuing on a second attempt opened Foot, where authorization was unavailable in the unprivileged namespace. Fuzzel remained uninstalled. We exercised cache-only reviews, a [signed local RPM](images/essentials-local.webp), an update with both versions visible, [Storage](images/essentials-storage.webp) and a Persian relaunch. The Fedora namespace lacked `/dev/fuse` and a PipeWire server; the portal logged warnings. The separate GTK and private service tests cover real dialogs, local RPM and JSON selection and Escape cancellation. Successful interactive `sudo` authorization still needs a disposable workstation.

### Download estimates with dependencies

How much data does the **whole** install need? In the pinned Fedora 45 release, `wine` is an 11,885-byte package that pulls in other packages. Its own installed file size is zero. With dependencies, the plan for our minimal desktop came to **452.8 MiB of RPMs**. The initial review shows one package. Use [Estimate total](software.md#estimate-total) for the rest. Check the full DNF5 summary before proceeding, especially on a metered connection.

We used the [installer dependency solver](../iso/image_inputs.py) with the pinned `primary` and `filelists` indexes and checked the starting set against the 492-package Fedora lock. Each row starts from that same set, with weak dependencies disabled. We counted only additional packages. `foot` and `fuzzel` were already present. Distrobox pulled in Podman on this system. The last row counts shared dependencies once.

We then checked **18 proposals** with Fedora’s DNF5 5.4.6.0 and `--assumeno` against a copy of the 494-package database with dev.3 installed. The fixture exposed only the pinned release metadata and an empty updates repository. The package counts and whole-MiB download totals agreed. Neither of the two installed tools needed extra packages. The installed Software bridge returned matching versions, architectures, download sizes and installed sizes for the twelve catalog entries and four optional packages, including when we repeated the queries with low-data mode enabled. The RPM inventory stayed unchanged.

The fourteen single-package requests for missing tools gave the same totals when we specified the exact version and architecture. We also used AT-SPI to select **Find wine**, **Find distrobox** and **Find flatpak** in the installed Software window. In English and Persian we followed [the exact-name lookup](images/software-query.webp) to the review and cancelled. With low-data mode on, the focused Cancel button explained the [disabled installation](images/software-cost-fa.webp). With it off, the confirmation button was enabled. All twelve reviews left preferences and the package inventory unchanged. No terminal opened and no RPM was fetched.

**Without system privileges:** With a read-only RPM database and an empty user cache, `dnf5 --cacheonly --assumeno` reported that the Fedora cache was missing. We populated the cache from the local indexes with a single Software package lookup. The [terminal example](software.md#check-the-total-offline) then reported 189 packages and 453 MiB for Wine, followed by the expected cancellation. We repeated all 18 proposals as UID 1000 and checked a signed local Korsi upgrade with repositories disabled. The inventory stayed unchanged and no RPMs appeared in the test home.

| Request | New RPMs | RPMs (MiB) | Logical files (MiB) |
| --- | ---: | ---: | ---: |
| `Thunar` | 64 | 19.7 | 83.5 |
| `ristretto` | 30 | 11.4 | 45.3 |
| `mousepad` | 12 | 3.0 | 12.7 |
| `firefox` | 9 | 94.0 | 302.1 |
| `evince` | 56 | 30.6 | 116.0 |
| `mpv` | 109 | 61.1 | 147.3 |
| `tumbler` | 24 | 9.5 | 36.5 |
| `foot` or `fuzzel` | 0 | 0 | 0 |
| `gnome-disk-utility` | 41 | 9.0 | 31.8 |
| `file-roller` | 10 | 10.5 | 42.3 |
| `git` | 66 | 15.7 | 68.9 |
| `podman` | 23 | 27.0 | 85.3 |
| `distrobox` and `podman` | 24 | 27.3 | 85.7 |
| `wine` | 189 | 452.8 | 2,066.2 |
| `flatpak` | 31 | 11.0 | 38.1 |
| All four optional tools together | 235 | 488.1 | 2,180.3 |

These are estimates from release metadata. The table excludes updates, repository metadata, Ubuntu images and APT packages, Windows applications and Wine prefixes, Flatpak apps and runtimes, and filesystem overhead. Cached RPMs and existing packages can reduce the download. Other desktop configurations and newer repositories may give different results. We kept the optional tools outside the base image.

### Estimates in the review window

We ran the dev.4 Software and Essentials source on the installed dev.3 runtime under private Sway. The test used UID 1000, Fedora 45 DNF5 5.4.6.0, the pinned base index, one local Korsi update, and a read-only copy of a 494-package RPM database. The fixture had no network interface beyond loopback. These figures describe that installation.

| Selection | Incoming RPMs | Rounded size | Net disk change |
| --- | ---: | ---: | ---: |
| [Mousepad](images/essentials-estimate.webp) | 12 | 3 MiB | +13 MiB |
| [Wine](images/software-estimate.webp) | 189 | 453 MiB | +2 GiB |
| [Korsi release 1 → 2](images/essentials-estimate-update.webp) | 1 | 4 MiB | 0 B |

An isolated HTTPS test used Fedora defaults for the base and a selected mirror for updates. All four estimates (catalog and selected update, with low-data mode off and on) used cached metadata. The server received no extra requests. An empty cache produced no estimate in either mode. No temporary Metalink, repository edit or RPM download remained.

Fourteen Wayland reviews covered both languages, both connectivity settings, keyboard navigation, accessibility announcements and a separate confirmation step. The result scrolls into view at 398 × 380 in [English](images/software-estimate-small.webp) and [Persian](images/software-estimate-small-fa.webp). Stopping a calculation preserved the review. No terminal opened, no RPM was fetched and the preferences and RPM database stayed unchanged. The dev.4 suite passed 129 Qt checks on Qt 6.9.3, 38 Rust tests, 21 installer tests, 29 Essentials tests and 13 Software tests.

### Source and package checks

These earlier results cover the first Essentials release. See [Software validation](#software-validation) for the current suite and [signed upgrades and rollback](#signed-upgrades-and-rollback) for the dev.3 packages.

- Fedora 45’s Qt 6.11.2 passed **116 checks**, including **12 Essentials checks** repeated at 150% scale. The host passed **38 Rust tests**, **21 installer tests**, **18 offline Essentials tests**, launcher checks, Clippy, ShellCheck and QML lint. The X11 and Wayland preview checks passed, including recovery of saved designs.
- The nested Wayland suite covered Xwayland Satellite, private desktop services, the GTK portal, AT-SPI and Persian input. After synchronizing the test with Fcitx’s actual text commit, five consecutive focused runs preserved `کرسی۱` and exercised launcher composition and cancellation. We also verified `فایل` in the nested Essentials search.
- In `0.5.0-dev.1`, the 19 files in `essentials/` and `essentials.qml` totaled **101,558 bytes**. The final offline application RPM from the implementation commit below was 4,069,000 bytes, up from 4,023,027 in 0.4. Its logical payload grew from 5,919,941 to 6,073,249 bytes. The private runtime was unchanged. These are development package measurements; the [installer measurements](#image-and-package-measurements) cover 0.4.
- The Software and Essentials sources grew from **148,394 bytes** in `0.5.0-dev.2` to **155,183 bytes** in `0.5.0-dev.3`. Each count covers 25 files: the contents of `essentials/`, `essentials.qml`, `software.qml` and `UtilityHost.qml`. It excludes shared controls, Rust code, documentation and screenshots.
- We reproduced the [RPM source snapshot](https://github.com/mobjakdebug/korsi/commit/e141269599e99371817194a16b9f6dfcc3b680a1) at `SOURCE_DATE_EPOCH=1798329600` from a clean Git export. Its SHA-256 is `8e18a6622c94000d7a197698a8493c6f894f9e8f6227e1893dd16823c1bce2c7`. Repacking the locked crates offline also reproduced the digest in the [spec](../packaging/fedora/korsi.spec). The [public source archive](#source-archive) includes this report and uses epoch zero.
- In the disconnected DNF5 test, cancelling and a missing dependency left the package inventory intact. Installing Foot brought in `fcft`; installing a signed local `tzdata` RPM required zero download. Altered, unsigned and untrusted RPMs were rejected. The selected upgrade, downgrade and removal used signed 0.4 fixtures. The [extended harness](../packaging/README.md#offline-essentials-transactions) adds a 0.4-to-0.5 upgrade check. Keep final signed 0.5 lifecycle, first boot and workstation results separate from these checks.

### Launcher comparison

The nested launcher now maps at its final size and opacity. It builds application search keys on the first query, reuses those keys until the catalog changes and updates equal-length result lists in place. The [Qt test](../tests/tst_live.qml) checks selection, new results, application launches and on-demand utility commands. **Opening was faster in both nested comparisons. Moving the highlight was slower in one run and faster in the other.**

**Qt Quick, offscreen.** Run the [benchmark](../tests/launcher_bench.py) with PySide6 in a Git checkout. Use a new directory for the old tree:

```sh
mkdir -p build/bench
mkdir build/bench/previous
git archive v0.4.0-dev.3 | tar -x -C build/bench/previous
.venv/bin/python -IB tests/launcher_bench.py build/bench/previous > build/bench/launcher.json
```

We ran twice on Qt 6.9.3 with software rendering, a 1280 × 800 window and 512 synthetic applications. Both trees ran in one process, alternating order, with two warm-ups and 12 measured samples per tree and motion setting. Each cell is **0.4.0-dev.3 → 0.5.0-dev.1**, median milliseconds. Opening includes focus, any entrance animation and a window capture. The first query is `jo`; the next six edits end at `journals` with the same 16 matches. Every edit includes a capture. CPU time covers the six edits in the test process. There is no compositor, IPC or directory scan in these figures.

| Run | Open | First query | Six edits | Six edits, CPU |
| --- | ---: | ---: | ---: | ---: |
| 1 · default | 261.69 → 49.85 | 39.46 → 28.44 | 78.90 → 38.76 | 60.87 → 32.77 |
| 2 · default | 270.63 → 59.58 | 50.09 → 32.08 | 90.59 → 43.19 | 58.24 → 31.42 |
| 1 · reduced motion | 46.24 → 44.60 | 31.04 → 25.26 | 63.49 → 35.07 | 59.16 → 33.60 |
| 2 · reduced motion | 68.10 → 61.84 | 41.16 → 37.17 | 94.14 → 53.73 | 58.47 → 33.94 |

**Nested Wayland, visible frames.** We ran Fedora 45, Qt 6.11.2, private Quickshell 0.3.2 and Niri 26.04 with software graphics on the same two virtual CPUs. Each version used its own temporary home. The 0.4 launcher files matched the published tag; 0.5 used the new launcher over the development RPM. Each series sent ten **Alt+Space → ↓ → Esc** sequences at 1280 × 800, 60 Hz, scale 1. The [pixel probes](#nested-timing-observations) checked labeled rows, their highlight and the restored desktop. The longest observation gap was 73.04 ms. Medians below are host milliseconds, shown in version order even when we reversed execution order.

| Run order | Open | Highlight second row | Close |
| --- | ---: | ---: | ---: |
| 0.4 first | 1,106.03 → 946.17 | 300.54 → 314.44 | 84.37 → 79.05 |
| 0.5 first | 1,150.65 → 791.08 | 345.60 → 294.79 | 83.75 → 81.78 |

**Idle after closing the launcher.** In the second pair we allowed 30 seconds to settle and took 31 one-second [samples](../iso/measure.py) of Niri, Quickshell and `korsi-core`. The summed process medians were 184,350 → 206,237 KiB PSS and 57,448 → 0 KiB SwapPss. CPU use over the interval was 0.07% → 0.03% of one CPU. Swap pressure differed substantially. These samples cannot establish a memory saving. The earlier installer-era runs below had different loads; keep them separate. Whole-system RAM, power and physical input latency remain open.

## Input, accessibility and desktop services

```sh
.venv/bin/python -I tests/input.py
./tools/services-check.sh
./tools/services-check.sh --gtk
./tools/services-check.sh --atspi
KORSI_HOST=qs ./tools/services-check.sh --atspi
./tools/services-check.sh --installer-atspi
```

- [Input](../tests/input.py) uses PySide6 Essentials offscreen. It sends Qt input method events to both launchers, checks Persian preedit and commit, verifies arrow and Escape handling even after a cursor-only update, and queries the editable role, accessible name and changing result description. It requests a native close with an editor on another workspace, a draft and a temporary applied design. It checks cancellation, the preserved cursor and explicit exit. To exercise a real input method, use the [nested test](#nested-niri-session) with `--ime`.
- [Service checks](../tests/services.py) use a private D-Bus session in place of both host buses. The base check needs Python 3 with PyGObject, `dbus-run-session`, `gdbus` and dbus-python for the [fixtures](../tests/desktop_bus.py). `KORSI_DBUS_PYTHON` may specify a separate interpreter for fixtures. The production helper runs with `python3 -I` and must be able to import `gi.repository.Gio` and `GLib` in isolated mode.
- The logind fixture verifies the calling PID, user, local graphical session, inactive and locked states, denied requests, separate lock hints, sleep and service replacement. FileChooser cases include a response before the method returns, mismatched requests, cancellation, service loss, remote paths, invalid encoding and multiple selections. A separate fixture checks AT-SPI bus discovery, explicit addresses, stalled sockets and missing registries. They run without contacting a real login manager or choosing a file on the host.
- `--gtk` uses a separate Xvfb display, `xdotool`, `xauth`, `xdg-desktop-portal`, its GTK backend and `xdg-permission-store`. It selects an existing input and a new output path through real dialogs and tests Escape cancellation, then checks the files were untouched. Set `KORSI_TEST_PORTAL_DIR` if the binaries live outside `/usr/libexec`.
- `--atspi` requires the same virtual display and input tools, `dbus-daemon`, AT-SPI’s registry and its `Atspi-2.0` GObject introspection data. Override `KORSI_TEST_ATSPI` for another `at-spi2-registryd` path. It uses the standalone Qt preview by default. Set `KORSI_HOST=qs` for Quickshell **0.3.2+**; see the [0.3.1 limitation](architecture.md#keyboard-and-assistive-technology). Both preview runs use temporary in-memory designs.
- `--installer-atspi` uses the same private display and registry. It needs PySide6 Essentials in `.venv` or the system interpreter. [Installer accessibility](#installer-accessibility) covers the two host windows without starting a VM.

The [AT-SPI client](../tests/accessibility.py) checks the search role, result counts, clear button and actual announcement events. It toggles Do not disturb and verifies its state in the other panel. In Settings it navigates the page list, changes contrast and checks the interface scale buttons. In Studio it checks announcements for a reserved design name and a saved copy, initial **Cancel** focus before removing a copy, keyboard navigation, the JSON editor, **Press** on a page tab, **Toggle** on a theme and the consequences read from all three draft confirmation buttons. It changes the window gap by setting an exact value and by invoking **Increase**, then checks that Undo reverses each edit. In both preview hosts it tries to change the theme through retained controls behind a confirmation in each editor. In Niri it verifies that the bar’s **Overview** button respects a pending Settings draft and cannot interrupt a restart confirmation.

With `KORSI_HOST=qs` the same client toggles low-data mode in Essentials and then opens a Persian-named Flatpak reference in Software. It checks that the focused **Cancel** control describes the file, requested action and reason for blocking installation in both languages. It cancels with **Esc** in English and with the AT-SPI **Press** action in Persian. The file remains unchanged. These checks inspect the accessibility interface. Testing the spoken result with a screen reader is still a workstation task.

## Quickshell preview

```sh
./tools/host-check.sh x11
./tools/host-check.sh wayland
```

These tests require Linux, Cargo, Quickshell, Python 3, `dbus-run-session`, Xvfb, `xvfb-run`, `xauth` and `xdotool`. Wayland additionally needs Weston with the X11 backend, Pixman renderer and kiosk shell (tested with Weston 13) and Qt’s Wayland plugin. Each run creates a private X server and D-Bus session. The Wayland test starts a nested compositor on that display. Use the wrapper so synthetic events stay on the private display.

The test waits for Quickshell to load, then drives the preview at 1440 × 900. It changes the theme to **Tide** and the wallpaper to **Depth**, then atomically replaces a private copy of `shell.qml` before saving. With the default file watcher, Quickshell reloaded and both edits were lost. With automatic reloading disabled, the X11 and Weston runs both saved the two edits and recorded one configuration load per process.

The test also saves a named copy, exports to a new file and imports the file as a preview. It changes the library and active design from another process, checks the stale confirmations, obstructs a staging file, retries with Redo and checks safe mode. It damages the desktop and library separately, changes a backup during confirmation and verifies recovery of each store. Finally it starts directly in Settings, attempts to save against a newer design and recovers the original draft with Redo. Its coordinates assume the default font metrics and scale. Review them if the Studio layout changes.

## Nested Niri session

```sh
./tools/session-check.sh
./tools/session-check.sh --wayland
./tools/session-check.sh --audio
./tools/session-check.sh --ime
./tools/session-check.sh --documents --wayland
./tools/session-check.sh --gtk --atspi --wayland
./tools/session-check.sh --services --xwayland --wayland --ime --gtk --atspi --capture build/session
KORSI_TEST_RENDERER=opengl ./tools/session-check.sh --services --xwayland --wayland
```

Run the [wrapper](../tools/session-check.sh) as a regular user. It builds the backend and creates a disposable home, XDG directories, X server and session bus. [The test](../tests/session.py) starts the same `./korsi session` entry point as a user. Niri creates the inner Wayland display. The shell gets its own notification bus; the disposable outer bus stands in for the system bus. Input stays on the test display. The wrapper removes the working directories on exit. A capture directory is kept only when requested.

The base test needs the X11 preview tools above, Niri with a nested backend, Quickshell with Wayland and Notifications support, Qt Wayland, `setsid`, `dbus-update-activation-environment`, GIO (`gio` and `gdbus`), shared MIME data, Foot, Grim and a recent `notify-send` with actions and replacement IDs. It assumes the default 1280 × 800 Niri `winit` output and US keyboard at startup. The 0.4.0-dev.3 suite passed with Niri 26.04, Quickshell 0.3.2 and Qt 6.11.2 on Fedora 45 x86-64, including a run using the private Quickshell extracted from its RPM. The 0.3.1 fallback is covered separately and does not support Essentials or the nested `--atspi` check.

Development machines can supply local tools under `build/qt/bin/` and `build/wayland/bin/`. For `session`, `doctor` and `apps`, the launcher appends an existing `build/wayland/bin/` to `PATH` and includes that prefix’s application directory in the XDG search when present. Installed programs and desktop IDs take precedence. These local runtimes are excluded from Git and the source archive.

| Option | Additional dependencies and coverage |
| --- | --- |
| `--wayland` | Weston 13 with its X11 backend, kiosk shell and Pixman. Niri runs as a Wayland client inside Weston. The default direct X11 host also tests resizing. |
| `--ime` | Fcitx 5 with its Wayland, D-Bus, keyboard, m17n and Unicode modules, `fcitx5-remote` and the m17n database with `fa-isiri`. The test creates a separate input method profile, types `کرسی۱`, verifies the saved name with the CLI, then cancels and commits preedit in the launcher. With `--atspi` it also types `فایل` into Apps. The disposable engine’s Wayland trace synchronizes synthetic input and is deleted on exit. Tested with Fcitx 5.1.7. |
| `--gtk` | PyGObject and the GTK portal tools [above](#input-accessibility-and-desktop-services), with GTK Wayland. Checks activation on the inner bus, transfer of keyboard focus, Escape with a typed path, explicit export, import preview, Undo and preservation of the source file. |
| `--documents` | Run the [document mount test](#nested-document-portals) separately, optionally with `--wayland`. Requires user access to `/dev/fuse`, `fusermount3`, `xdg-document-portal` and `xdg-permission-store`. Set `KORSI_TEST_PORTAL_DIR` if the last two live outside `/usr/libexec`. |
| `--atspi` | Quickshell 0.3.2+, PyGObject, dbus-python and the AT-SPI tools above. Starts `./korsi session --accessibility` against a private host fixture and a separate registry. Tests launcher announcements, notification focus, tray controls where available, restart warnings, monitor selection, scale rollback, Studio actions and saved-design controls. |
| `--audio` | PipeWire, `pw-metadata`, `wpctl` and the Quickshell PipeWire module. A private server provides two null sinks for speakers and headphones. Temporary stand-ins record brightness and power requests, deny changes, return malformed data and simulate a stalled utility. |
| `--services` | Includes `--audio`. Add the Networking, Bluetooth, UPower and SystemTray modules, Python D-Bus, PyGObject and python-dbusmock. `KORSI_DBUS_PYTHON` selects the fixture interpreter. Tests private activation, login and portal integration, radio changes, battery state and service loss. When `/usr/bin/nmcli` is installed, it also checks Connection against the private bus. A [StatusNotifier client](../tests/tray.py) exercises the tray and its nested menu. |
| `--xwayland` | Xwayland, Xwayland Satellite (tested with 0.8.3) and `xmessage`. Checks that the X11 window appears inside Niri. |
| `--clipboard` | Run the dedicated [clipboard test](#clipboard-history) instead of the general session flow. Optionally combine with `--services` and `--capture DIR`. |
| `--capture DIR` | Save PNGs from the nested Wayland output, including the last visible state on failure. Choose a directory under `build/`. |

The default Qt Quick renderer for this test is software. `KORSI_TEST_RENDERER=opengl` selects the OpenGL path using Mesa software rendering. Neither mode measures graphics hardware performance.

Use `--services --atspi` together to verify the tray and device controls by keyboard and AT-SPI. The test moves through submenus, skips disabled items and separators, checks a selected option and returns to the previous row. It switches a simulated radio, removes a capability while its switch has focus, then checks a denied and a successful backlight write. It verifies that a lock timeout warning is announced after closing the Session menu. App banners announce the app and title, except during Do not disturb, sleep or review in Notifications. Waking up leaves those messages in history without replaying them.

In **Sound** the test selects the virtual headphones while the speakers remain active. It waits for the preference warning, changes the default through the private policy fixture and verifies that the slider follows each output’s volume. It clears the preference, withdraws a second request before a switch and tries an accessible action during simulated sleep. It also checks the live Bluetooth and English/Persian controls through AT-SPI. These checks inspect PipeWire state; physical playback still needs workstation testing.

### Nested document portals

After the [installed guest lost its document mount](#nested-korsi-in-the-installed-vm), we reproduced the failure in a disposable home. Two private session buses started Fedora’s `xdg-document-portal` 1.22.1 with the same `XDG_RUNTIME_DIR`. The second portal replaced the first mount. When the second bus closed, the first mount was gone. The kernel even reused the mount ID during this experiment.

The [launcher](../session/run.sh) now gives bus-activated services their own runtime from startup. Cleanup uses `rm --one-file-system` and allows time for the inner mount to disappear. It never walks an active document filesystem. The [regression test](../tests/session.py) uses two actual FUSE mounts and the same temporary home and data directory. It exports a test file through the outer portal with `persistent=false`, starts Korsi, activates Documents on the inner bus and closes Korsi. Before, during and after the session it checks the original process, mount ID, device, `GetMountPoint` reply and contents of the exported file. The inner portal cannot see that temporary export in its own mount. Both mounts disappear on their respective shutdowns.

This passed on a Wayland host with the development portal (1.18.4) and on X11 and Wayland with Fedora’s portal (1.22.1). We compared the two Fedora executables and both D-Bus service files with the signed `xdg-desktop-portal-1.22.1-2.fc45` RPM. The tests used temporary service entries for activation. Running two graphics tests concurrently on the busy emulator host exceeded the eight-second startup limit. Both passed separately with the same limit. The test covers temporary exports. Concurrent changes to persistent permissions, Flatpak sandboxes and the installed desktop after a package rebuild still need testing.

### What the session test verifies

Before testing the live interface, the wrapper checks conflicting flags, simulates a failed activation environment update and makes the shell exit repeatedly. It verifies the restart limit, confirms Niri’s exit prompt with Enter and checks for leftover sockets and session files. It also verifies that an inherited host accessibility address stays out of a default safe-mode launch.

1. Query Niri’s layer and workspace state. Click the bar, switch English/Persian layouts and enter and leave overview. Open Settings from its shortcut, Quick settings and launcher queries. Choose each layout, check live contrast and motion in generated KDL, undo the draft, apply it, introduce a concurrent CLI edit and recover through Redo. Verify the original exported design is restored. Wait for keyboard focus and the opening transition before interacting with each panel.
2. Open Session by keyboard and enter Displays. Try 125%, revert with Escape and then keep the scale with Tab and Space. With `--services`, also let the 15-second deadline expire and interrupt a separate trial with a simulated sleep event. Check the compositor’s actual scale throughout.
3. With `--services`, inspect the display environment of a D-Bus activated process, simulate an ignored lock request and a host lock hint, resume with an unsaved draft and check keyboard handoff during portal cancellation and export. Verify the output file appears only after Studio confirmation.
4. Open Studio from the wallpaper. Change the focus-ring accent, adjust interface scale independently of the output and edit both shortcuts. Swipe between workspaces, invoke the new shortcuts and undo the draft. Run the frame test while animations are enabled.
5. Open an XBEL document via a private MIME association and launch Foot through a desktop entry. Pin, unpin, switch workspaces and cycle between two windows in a group. Reveal the dock on three edges. Confirm **Restart shell** and verify the same terminal regains focus.
6. Check notification grouping, unread state, Do not disturb, expiration, replacement IDs, banner and center actions, and transient messages. Verify missing controls stay disabled. With `--services`, stop the private PipeWire server during a pending output switch, check keyboard recovery and verify reconnection without a new preference write. Replace the simulated NetworkManager, BlueZ and UPower processes and check explicit recovery from Quick settings. Confirm the new service state and surviving terminal.
7. Exercise the four layouts and generated KDL. Drag a widget, undo the drag, save a named copy and compare it with the active profile. Collect a measurement baseline, hide Notes, wait for five new samples and undo the change. Leave Studio and verify that sampling stops. Test Apply and Discard, clock and Notes. Obstruct a staging file and verify rollback.
8. Stop only the test shell during an unconfirmed scale trial. Verify rollback, the new process, saved design, pins and terminal keyboard input. Compare a wallpaper sample at 100% and 125%, change scale halfway through a launcher search and verify that Escape releases the keyboard grab.
9. Start with `--safe-mode` and check that edits, copies and pins leave the normal stores untouched. Damage a disposable profile, boot with defaults and confirm recovery. Signal only the test launcher and check the compositor and temporary directory go away. Verify a separate manually maintained Niri configuration survives.

## Mixed-scale hotplug

```sh
./tools/hotplug-check.sh
```

Nested Niri’s `winit` backend supplies a single output. Both modes of the [hotplug test](../tests/hotplug.py) use two private Wayland outputs: 1280 × 800 at 100% and 1600 × 1000 at 125%. Run as a regular user with Cargo, Quickshell with Wayland and Notifications, Python 3, `dbus-run-session` and `wtype`.

**Sway and pixel checks.** The default mode uses Sway, `swaymsg`, Pixman and Grim. A read-only fixture translates Sway geometry into Niri IPC snapshots. The test compares pixels on each output, removes the launcher’s screen during a search and reconnects it. Completing the query opens Notes. It then disconnects the other screen with Displays open, checks the map count and dismisses the panel with Escape. It types a design name across an unplug, verifies the reserved name is rejected, reconnects the display and finishes saving an in-memory copy by keyboard. In Settings, it disconnects the active screen with **Reduce motion** focused and reconnects it during confirmation. It checks the surviving screen, draft, control and page after each change.

**Niri and window actions.** The optional [Niri test binary](../tests/niri-headless.rs) uses Niri 26.04’s internal headless backend. Build it alongside Niri in a disposable checkout with [Niri’s build dependencies](https://github.com/niri-wm/niri/wiki/Building), then use the matching `niri` command and Foot. This example assumes Cargo’s default target directory:

```sh
git clone --depth 1 --branch v26.04 https://github.com/niri-wm/niri.git build/niri-test
mkdir -p build/niri-test/src/bin
cp tests/niri-headless.rs build/niri-test/src/bin/korsi-headless.rs
cargo build --locked --release --manifest-path build/niri-test/Cargo.toml \
  --no-default-features --features dbus,xdp-gnome-screencast --bin niri --bin korsi-headless
PATH="$PWD/build/niri-test/target/release:$PATH" ./tools/hotplug-check.sh --niri korsi-headless
```

This mode drives **Focus display**, **Move window here** and the scale controls by keyboard and checks the result through Niri’s IPC. It disconnects the second output during a trial and verifies that its previous scale returns after a quick reconnection. The test binary accepts output changes over a private pipe. It creates no login session and the backend does not render screenshots. Use both modes for coverage of the compositor’s state and the visible results. [Rust IPC fixtures](../core/tests/session.rs) cover additional failures, including replaced displays and lost replies.

## UEFI boot menu

On December 30, 2026 we used the [menu preview](../iso/README.md#preview-the-boot-menu) to test the first 0.7 installer changes under QEMU 8.2.2, OVMF and Fedora’s GRUB 2.12. The guest had two emulated CPUs, 192 MiB of RAM, VirtIO graphics, two new virtual disks and no network adapter. This memory figure covers firmware and the menu alone. The preview omits Linux, Anaconda and the installed packages.

| Check | Result |
| --- | --- |
| [Main menu](images/boot-menu.webp), 1280 × 800 | Four choices. Moving to the serial option and then to the guide changed the focus on screen and on the serial terminal. No automatic selection. |
| [English and Persian guide](images/boot-guide.webp) | Enter opened the text instructions. Two presses of Esc returned to a pixel-identical main menu. Power off exited QEMU successfully. Both disks recorded zero writes and discards and retained their original hashes. |
| Small display and fallback | A separate preview forced 640 × 480. The inner 488 × 400 pixels of both panels matched the larger display exactly. With the theme directory omitted, the firmware menu, text instructions and return path worked. |
| Reproduction | Two previews from the pinned 0.4 lab ISO with umasks `077` and `022` produced the same 26,085,376-byte temporary image (SHA-256 `c5cb690a81c53c64fc3fd4929e7c896f1b9e206f27159552e64d57cb1bcf02f7`). A separate readback matched all 25 files on the FAT partition against the staging tree. |

An early version painted the panel over the menu entries. GRUB paints the first canvas component last. The [theme](../iso/theme/menu.txt) now places the menu first. The guide uses a native submenu so Esc returns to its parent. The [harness](../iso/vm_test.py) checks fresh focus changes before pressing Enter and compares screenshots. A serial transcript by itself can miss a blank display.

The two theme definitions and 17 generated files total 295,686 bytes. To regenerate the artwork, install Pillow with libraqm, CairoSVG (see [versions](../tools/requirements-art.txt)) and `grub-mkfont`, then run `python3 tools/boot_art.py`. Pillow 13.0.0, libraqm 0.11.0, CairoSVG 2.9.1 and `grub-mkfont` 2.12-1ubuntu7.3 reproduced all 17 files byte for byte. `grub-mkfont` warned about unsupported font feature parameters; all 95 printable ASCII glyphs were present. The Persian guidance uses pre-rendered Vazirmatn. The console and text page use Fedora’s Unifont.

### Full image with the themed menu

With the same signed inputs as the [installation trial](#offline-installation-review), two builds with umasks `077` and `022` produced identical **1,769,549,824-byte** ISO streams (SHA-256 `889079dc7aa78bb8da8caa79c237316ea5c0ae6f8d30c5f8ad38d47bf2a40b11`). The menu and notices added 368,640 bytes. `packages.txt` and `packages.tsv` stayed identical to the trial. The two builds also matched each other on `buildinfo.json` and `SHA256SUMS`.

To leave space for the running guest, the lab used a read-only copy of the pinned image’s `images/` directory via `xorriso -graft-points` and streamed the output. A control build with the old menu reproduced the trial ISO byte for byte. For each themed build we saved a local VCDIFF against the retained dev.3 build and reconstructed the entire stream, checking its length and digest. A separate readback used `xorriso` to locate the files, then checked all 541 file contents, including the 494 signed RPMs, the 504 Kickstart checksums and all ten Fedora boot inputs. The GPT EFI partition and El Torito entry pointed to the same FAT image. All 25 files on that partition matched their ISO copies. The firmware tests above used the EFI preview; the running installation used the older menu.

### VM host space

The [first full installation](#offline-installation-result) allocated 2,145,165,312 bytes for its sparse target at shutdown. A [short review](#first-live-forma-trial) allocated 200,704 bytes for the target, 17,076,224 for the preservation image and 540,672 for UEFI variables. We set the [host check](../iso/README.md#test-installation-on-disposable-disks) at 2,560 MiB for a full trial and 64 MiB for either short trial, plus any file-backed RAM. These include room for the fixture and logs. QEMU 8.2.2 reported 21,478,375,424 bytes for a **fully allocated** target with `qemu-img measure --output=json -O qcow2 --size 20G`. Actual allocation depends on writes and the filesystem. The minimum cannot guarantee completion.

The regression first reached disk creation with too little space. We then checked the exact minimum and one byte below for both modes, with and without file-backed RAM, including a missing parent directory and an unreadable filesystem. With 1,925 MiB available on the actual work filesystem and no QEMU tools in `PATH`, both full commands and both short commands with 4,096 MiB of file-backed RAM returned status 2. No new work path appeared. The same filesystem passed the short check without file-backed RAM.

### Offline installation review

The first 0.7 installation trial used a separate, locally signed **0.6.0-dev.3** image, with the previous text boot menu. It contained 492 Fedora RPMs and two Korsi RPMs (511,248,545 compressed bytes). The 1,769,181,184-byte ISO had SHA-256 `e2bda4135a4296dd9f2e9c7d191b1cd547bca2d099a373b3c0ad04b983c6cb35`. Its 494-line inventory matched the earlier dev.3 rebuild (`da5047afb899502ad034f75f193d66563137f79c36889de2c826c309e23f6896`). The disposable signature changes with each new test key.

The offline QEMU TCG guest had two virtual CPUs, 2,304 MiB of RAM and an instruction-counted clock. Anaconda 45.30 reported `KORSI_MEDIA_VERIFIED` and stopped at the summary with no destination configured. On opening **Installation Destination**, **both** disks were checked while **Select all** was clear. The next page defaulted to **Use All Space**. We unchecked the 512 MiB disk, confirmed that all 20 GiB of `vda` were free, chose **Use Free Space** and Btrfs, and created a local administrator with a password.

Before pressing **b** we reviewed the recorded pages, active devices and summary and ran [the disk write check](../iso/README.md#test-installation-on-disposable-disks). Both disks had unchanged hashes and all ten counters were zero. The first writes we observed after confirmation went to `vda` alone. We then added the automatic page and device checks and replayed them against the saved QEMU device list, the 125,151 bytes of serial output up to the summary, the original counters and the subsequent confirmation. See [the completed trial](#offline-installation-result) for the subsequent checks.

**Forma on the host.** The [review window](../iso/README.md#review-the-disks-in-forma) came after the manual confirmation above. We used simulated QEMU replies to check the window separately. The 35 Python installer tests include changed media, stale serial output, an unexpected write, cancelled review and a single successful record. With PySide6 Essentials 6.9.3, `.venv/bin/python -IB tests/installation_window.py` exercises the [window and Python callback](../tests/installation_window.py) together by keyboard. Only the successful case writes a record in the temporary test directory. The changed-summary case intentionally reports a failed review.

The first Fedora 45 compact-window test could focus the acknowledgement below the visible area while the column was still laying out. The view now scrolls to the focused control after layout. All seven Qt checks then passed on Fedora Qt 6.11.2 at 100%, 125%, 150% and 200% scale in a read-only, disconnected desktop root. These tests include a 380 × 370 Persian view. The original [destination](images/install-destination.webp) and [review](images/install-review-fa.webp) used sample mode at 780 × 630 on Qt 6.9.3. See the [larger version](#installer-window-sizes) below.

### First Anaconda summary

The [summary trial](../iso/README.md#stop-at-the-first-summary) checks the first English Fedora 45 prompt **before** the destination page opens. Anaconda prints `Starting automated install....` even when it still needs choices. The [harness](../iso/vm_test.py) checks the kernel’s Kickstart path, strict text mode and pause option, the media verification line and, when requested, the ordered Forma messages. It compares the entire first screen, including `Kickstart insufficient`, `No user will be created` and the unanswered prompt. It never sends input to Anaconda.

**Original serial capture.** The 116,015-byte prefix ending in the first prompt passed (SHA-256 `6895a7584b5fa1fec70d3d9027a17d88a529e2f06f2463c4c224264cc1576880`). So did the 116,068-byte prefix through the terminal redraw just before the first key. All ten incomplete endings of `refresh]: ` failed, as did the first answer and the complete installation log. The test expects the pinned wording and screen order. A change in the installer may require another capture.

**Forma simulation.** We combined the [new image’s](#updated-planner-image) actual kernel command line with the planner script’s success messages and the original text screen. The combined record passed. Replacing the result with cancellation or moving the review after the summary failed. Tests with simulated QEMU replies covered split output, timeout, late input during shutdown, an unexpected ISO, writes and changes to either disk. The [third booted trial](#finishing-the-review-in-the-installer-vm) later supplied the actual first screen.

**Full-trial regression.** A valid final summary could previously pass even if the first one was absent. Both entries now need a complete first prompt within the first 1 MiB. The observer, short trial and full review accepted a prompt ending at the limit and rejected it one byte later. The post-shutdown check refused a valid transcript from the other boot entry in both directions. Standalone checks identify the entry from the kernel command line.

The [tests](../tests/installer.py) cover nine invalid Forma histories and seven invalid text histories, including a configured destination, missing pause, unexpected Kickstart, late review and additional stop or media records. None reached the host disk query or wrote `before-install.json`. The original text recording still passed. In a separate replay we joined the complete third trial with the original installation’s manual steps at their matching terminal redraw and recalculated the test receipt in a temporary directory. The review, explicit **b**, all 494 package records and poweroff passed. This combined recording cannot establish an installation through Forma.

### Installer startup

The [startup window](../iso/README.md#follow-installer-startup) follows the pinned English serial installer. We replayed the untouched installation log one event at a time. The Linux command line, Fedora banner, Anaconda start, pre-installation scripts and media verification first appeared as complete messages at bytes 13,638, 67,919, 114,447, 114,850 and 114,871. Withholding each newline kept the previous stage. The [first prompt](#first-anaconda-summary) became visible at byte 116,015, including the trailing space. Later account entry, package installation and shutdown left that result unchanged.

The [first live Forma trial](#first-live-forma-trial) supplied a different trace. The last four transitions were `checks`, `media`, `planner` and `stopped` at bytes 113,465, 113,486, 113,508 and 113,606. We checked the incomplete and complete records. A successful review was simulated. The observer checks the Kickstart path and expected order of review messages. Unknown paths, unexpected review records, a malformed summary or a missing first prompt beyond the 1 MiB limit fail. Errors such as a rejected ISO produce `attention`. Output contains no raw log lines.

We appended all six text trial events to a temporary log twice. The Qt window followed the file, then removed the file and directory watches at the summary. Neither run connected to the VM, recorded a review or created a pass file. All four 720 × 520 captures of the media checks and summary repeated exactly, including the lossless WebP files. Tests also exercised the 380 × 350 window, scrolling and mirrored text. Disconnected Fedora ran all three Qt suites at 100%, 125%, 150% and 200% scale.

### Manual installation guide

The [full install guide](../iso/README.md#full-install-guide) addresses a hazard in our first installation. Anaconda marked both disks `[x]` and still showed `[ ] Select all`. The pinned [text installer](https://github.com/rhinstaller/anaconda/blob/9be834bf2500afddedee3f8f4b3496a474241c32/pyanaconda/ui/tui/spokes/storage.py#L224-L255) draws that last box from a separate flag. The guide shows the two desired rows, the exact capacity and the host command. We matched 13 English strings to the original serial recording, including both individual disk rows and the free-space count. The Persian version keeps the console examples and command in left-to-right text.

We replayed the text installation and the [Forma handoff](#finishing-the-review-in-the-installer-vm) through the byte before the first prompt ended. One final byte made the guide available. The file watches stopped. The summary, top and bottom of the guide at 720 × 520 produced the same six lossless WebPs from both paths. The current summary screenshots include the new button. **Ctrl+G** opened the guide, **Page Down** reached the final instruction and **Esc** restored the original summary. The saved log stayed unchanged. A stopped review offers no guide.

The first 720 × 840 Persian draft needed a small scroll to finish reading the warning. After editing the text and spacing, both complete guides fit. Two standalone runs reproduced all six views: the full guide and the top and bottom at 380 × 350 in both languages. The [window tests](../tests/installation_window.py) exercise the standalone guide without a watcher, guest console or monitor. Neither path creates an installation receipt or pass file.

### Installer accessibility

Run `./tools/services-check.sh --installer-atspi` as a regular user. The [test](../tests/installation_atspi.py) opens the startup window at three points, the progress window and the boot report using temporary logs. Qt 6.9.3 initially exposed two unnamed headings and an empty bar on the startup page. Giving the current heading an explicit name and ignoring hidden controls left one named heading. The console hint, first-login explanations and logout reminder now have text labels. The **Close** button kept focus through updates.

We checked **30** `object:announcement` events, including the stopped review, [instructions after Forma](#graphics-errors-as-forma-closes), **Ctrl+L**, the instruction to finish in Anaconda, poweroff, the host verdict, a lost log and the boot report. [Qt’s AT-SPI bridge](https://github.com/qt/qtbase/blob/v6.9.3/src/gui/accessible/linux/atspiadaptor.cpp#L956-L960) reported priority 1 for ordinary changes and 2 for warnings. Incomplete review and stop messages and later messages after the first prompt were silent. Advancing a simulated package list from 1 to 494 produced no further announcements. The bar still exposed `Package 494 of 494`. Two configuration packages shared one heading. No announcement contained a package name, account or console text.

These checks observe the accessibility bus. [Orca handles announcements](https://github.com/GNOME/orca/blob/638075ccb6081d685632492432d9934377356f0a/src/orca/scripts/default.py#L701-L707) and [bar updates](https://github.com/GNOME/orca/blob/638075ccb6081d685632492432d9934377356f0a/src/orca/scripts/default.py#L1222-L1234) separately. A reader can still report changes to the bar. Actual speech, braille and guest support remain unverified.

Opening the new manual guide initially produced no announcement. The view now announces its heading and scope on opening, repeats them once in Persian after **Ctrl+L** and announces the first summary when returning with **Esc**. The expanded test observed all 22 events. The two disk rows, selected capacity and host command were accessible as literal labels. **Close** kept focus. Appending simulated private account text after the summary produced no announcement.

### Host shortcuts in Persian

The [host windows](../iso/README.md#review-the-disks-in-forma) use the same keys with the default US and Persian layouts. When only `ir` was loaded, Qt received `م` instead of L. Registering both shortcuts caused an ambiguous match with `ir,us`. [HostShortcuts.qml](../iso/HostShortcuts.qml) lets Qt match the usual Ctrl+L, Ctrl+G and Ctrl+W first. If a Persian key reaches the window with Ctrl alone, it handles `م`, `ل` or `ص` respectively. The guide shortcut is active only at the first summary. Repeated key events leave the language and guide state alone.

To check actual announcements with another layout, install `setxkbmap` and run the accessibility test with `ir`, `ir,us`, `us,ir` or `us`. The command applies the map only inside Xvfb. It sends the key positions so the test cannot supply missing Latin letters through xdotool.

```sh
./tools/services-check.sh --installer-atspi ir
./tools/services-check.sh --installer-atspi ir,us
```

On Qt 6.9.3 all four layouts and the default each passed 27 AT-SPI announcement checks. On private X11 and Weston 13 Wayland displays we also tried four windows with each of the four layouts: boot report, first summary, standalone install guide and disk review. The 32 cases preserved the keyboard map. Switching language kept focus and left the target unselected. Tab and Space worked in the report. The boot report captures still matched in both locales. These checks used simulated keys. Custom layouts, physical keyboards, speech and the planner inside the VM need separate checks.

### Preparing packages offline

Anaconda 45.30 printed `Downloading packages` on both disconnected trials. We compared its download task, progress calculation and transaction manager with the signed `anaconda-45.30-1.fc45.src.rpm`. The percentage covers bytes copied from the local file repository. The last reported value was 99% on the text path and 93% after Forma. Both then printed `Preparing transaction from installation source` and five package configuration lines before `Installing libgcc.x86_64 (1/494)`.

| English · 380 × 350 | فارسی · ۳۸۰ × ۳۵۰ |
| :---: | :---: |
| ![Offline preparation and the local copy percentage explained](images/install-copy-en.webp) | ![توضیح کپی بسته‌ها از ایزو و انتظار برای نمایش شمارنده](images/install-copy-fa.webp) |

We replayed both paths in temporary directories with the matching reviews. We disabled QEMU and serial connections in the test. The heading, all nine copy updates, transaction preparation, five configuration lines and two cuts before the first complete record kept the same `reading` phase. The bar appeared at byte 128,019 in the original log and byte 127,979 in the Forma log. We checked all four English and Persian views at 380 × 350 and 720 × 520. Each view matched pixel for pixel between the two paths and between the copy and preparation headings. Both compact explanations fit without scrolling. Closing the window left only the two input files in each directory.

The [accessibility test](#installer-accessibility) now checks 25 announcements. The offline explanation was announced on entering this stage and on each language switch. The copy percentage and following configuration messages produced no announcement. The running guest’s image and VM harness were unchanged.

### Installation progress

We replayed the first 165,897 bytes of the offline trial with the matching review reconstructed above. All 340 numbered installation messages were consecutive, each named a distinct package from `packages.txt`, and each reported a total of 494. The [English](images/install-progress-en.webp) and [Persian](images/install-progress-fa.webp) screenshots show that replay at `selinux-policy-targeted.noarch` on Qt 6.9.3. The original trial started with the older harness; its counters-only file stayed untouched.

We repeated the check at the final package. Anaconda printed all **494** package names and architectures from the host inventory exactly once, in consecutive positions. Quickshell appeared at 443, Korsi at 450 and `rootfiles.noarch` at 494. The 188,791-byte transcript through that record had SHA-256 `b4fbf7fc949bb56d19be68c0744c239ce3caf5bf6000f648c4dcbda00c082241`. The progress command still reported `installing`. Only the later RPM database check can confirm the installed versions.

**After Forma.** All 494 names and positions matched the text trial. The line ending for `gnutls.x86_64` at 198 changed from LF to CRLF. The last record ended at byte 188,756 (SHA-256 `d54f267e2aab652e363ecaab44246c7b9a451f3f93177d07df493b9d72a8ba2f`). Cutting one byte earlier left the bar at 493 and failed package replay. At 188,863 bytes the bar had given way to `Configuring filesystem.x86_64`. The seven storage messages also matched. These are progress checks only.

Anaconda ran configuration scripts between packages and continued after the final package. On replay, the first subsequent complete `Configuring` record replaced the full bar with the system setup phase. We verified the updates for `filesystem`, `grub2-common`, `ca-certificates`, `fontconfig`, `authselect-libs` and `systemd`. The display clears the package name when Anaconda moves to bootloader setup or post-installation scripts.

We replayed **192,437 bytes** through `Generating initramfs` (SHA-256 `de62984b0e2391d6e9d80aee36b3904ecb6c6269782abd3ac4411e4eec654484`). After the final `man-db` message we checked each of eight headings twice: immediately before and after the line feed. The task stayed on the previous complete line until the terminator arrived. The new sequence was `bootloader`, `system`, `certificates`, `system`, `network`, `users`, `addons`, `initramfs`. The real `Running post-installation scripts` line changed the task to `scripts` at byte 192,538. [Tests](../tests/installer.py) also supplied unrelated console text, a task before the final RPM and an installation failure. The task field contains only a fixed identifier. A package count or task can never issue a pass.

**Serial redraw.** The original checker expected a bare verification line. On the 80 × 24 console Anaconda redrew the screen immediately before `%post` wrote `KORSI_INSTALLATION_VERIFIED`. The [updated checker](../iso/vm_test.py) allows the exact observed prefix before a complete marker, leaving the original transcript untouched. A replay at all 58 cut points in the 57-byte line stayed on `scripts` until byte 192,595, then reported `verified`. The completion prompt at 192,819 bytes gave `finish`. A first regression run counted marker substrings inside unrelated output as duplicates. Counting complete lines fixed it. Two real markers, added text, partial lines, a different cursor position and control bytes inside a marker all fail the check.

The [progress command](../iso/README.md#follow-installation-progress) checks the reviewed prefix and confirmation first. The 47 installer tests include partial writes, conflicting package positions, changed totals, stale reviews, failure messages, an incomplete final marker and shutdown before verification. A simulated run through [both Qt windows](../tests/installation_window.py) checked file notifications, the complete package bar, inventory verification, the console prompt, shutdown, host verdict and replacement of the log. The test driver supplied the final messages and pass file. The progress window made no monitor calls and wrote no evidence.

At 125% scale Page Up once left a 0.2-pixel offset in the compact review. Page navigation now snaps to an edge within one logical pixel. The seven review checks and four [progress checks](../tests/tst_installprogress.qml) passed in an isolated Fedora 45 root on Qt 6.11.2 at 100%, 125%, 150% and 200%. The PySide6 progress test also passed at those scales, including Persian at 380 × 350.

### Complete installation replay

**31 December 2026.** The [complete replay command](../iso/README.md#quick-installer-checks) accepted the 205,630-byte [original recording](#offline-installation-result) and its reconstructed review. The shorter package check already passes at the last RPM. The complete check refused the 192,819-byte recording that stopped at the prompt to press Enter.

The [reader](../iso/install_replay.py) checks the same saved review, counters and explicit confirmation as the package replay. It then verifies seven preparation headings and the disk label, ext4, Btrfs and EFI lines for `vda`. Both recorded layouts had four identical Btrfs messages on `vda3`. The package records must follow transaction preparation and end before the bootloader task. All nine setup headings must appear once in order, followed by one complete inventory result, finalization, `Complete!`, the prompt, console termination, systemd’s poweroff target and the last kernel line. The systemd lines include color controls. The kernel timestamp can follow a terminal context marker.

We also tested two **combined recordings** in temporary directories. We joined the third review’s initial summary to the old text installation, then separately joined the new 125,117-byte review to the old progress log. All 494 records passed in each case. Both use the same original shutdown and provide no new installation result.

We rejected 100 copies with a missing, duplicated, prefixed or suffixed message and 21 copies changing the seven disk operations. Dropping the last line feed failed the CLI check. The [automated tests](../tests/installer.py) also cover swapped stages, stale or replaced inputs, interrupted verification, failure reports and an unrelated `install.passed` file. Replay leaves the evidence alone. The serial output cannot verify actual disk contents, exact installed versions, a successful QEMU exit or the next boot.

### Offline installation result

**30 December 2026 · passed on recheck.** The disconnected text installer completed the [two-disk trial](#offline-installation-review). The [Kickstart](../iso/kickstart.ks) compared all installed names, architectures, epochs, versions and releases with the 494-package inventory. Only RPM key records were excluded. The inventory marker appeared once, followed by `Finalizing installation` and the prompt to press Enter. At that prompt the target had received 68,422 writes totaling 2,433,661,440 bytes. All five write and discard counters on the other disk were still zero.

After Enter, systemd unmounted the installed filesystems and the kernel reported `reboot: Power down` at 21:57 UTC. QEMU exited successfully. The [original host program](https://github.com/mobjakdebug/korsi/blob/bf1b239618344ab391b1654292b2ac8c62e62494/iso/vm_test.py) checked the shutdown and the second disk, then exited **1** because it missed the [serial redraw](#installation-progress). We preserved the failure and the original log. The check below was a separate replay of that installation, with no second install or edits to the transcript.

| Rechecked before first boot | Evidence (SHA-256) |
| --- | --- |
| Reviewed prefix, followed immediately by `b` and the progress screen | `00405fd17ce2493ee29350d266fce31fde0e85632f9ce44608e55d4fe7ec354d` |
| Complete 205,630-byte transcript, including 494 consecutive package records, one inventory result, completion prompt and shutdown | `30b0f1e48280c44bfb4172fa151b1f0b8ab451ddfcc27e5c9974793b76b17997` |
| Target qcow2 before installation | `693313d3d5af9d7c4b7f145b141bb3342d439bfa1a445b5ffd1f1cdef5716476` |
| Target qcow2 after shutdown | `8245240dd6f70f13581fed63af5330d2cdaf26e5ef99f8bfaf81c7f7332d506c` |
| Unselected 512 MiB disk, before and after | `8b3200410e204c1ea1438cde57140da94ae121d2476bc92dabb266fa546a95be` |

With the guest stopped and its lock held, we compared the original counters with the reconstructed review, checked the precise verification line and message order, rehashed the ISO and both disks, and ran `qemu-img check`. No corruption, check errors or leaked clusters were reported. The host allocated 2,145,165,312 bytes for the qcow2 file. The replay reported `poweroff` before the independent verdict and `passed` with it. The lab recorded `install.passed` only after these checks. The original counters-only file remains intact.

The 22,107 seconds of host time included manual review and an instruction-counted clock on software emulation. Neither this time nor the host file allocation predicts workstation installation time or [guest filesystem usage](#installed-guest-checks). This test used the older boot menu and manual serial path. The [in-guest graphical review](#forma-to-anaconda) needs its own test.

### Installer runtime planner

The [storage planner](../iso/README.md#preview-the-storage-planner) ran inside the pinned Fedora 45 Everything installer filesystem, mounted read-only from the original lab ISO. We used an unprivileged Bubblewrap namespace with a private home, a temporary runtime directory and a single Wayland socket from headless Sway 1.9. The window used Fedora’s Python 3.15, RPM 6.1.0 and Qt 6.11.2, Korsi’s Quickshell 0.3.2 and software rendering. The host supplied the kernel and compositor. No virtual machine, host disk devices or external network were available to the window.

The ten Fedora and two Korsi RPMs used by the preview already belong to the 494-package image. They total 36,642,204 compressed bytes. The planner checked the package digests, read the headers with separate in-memory keyrings and compared 63 regular files with their RPM file digests. Those files totaled 70,570,896 bytes in temporary storage. In separate tests, an altered application RPM, a missing manifest row, the Fedora key in place of the Korsi key, a missing display and a lab request without the VM devices each failed with no JSON output. The temporary runtime directory was empty after each failure.

We used the keyboard to select the sample test disk, inspect the [English layout](images/install-layout-en.webp), switch to [Persian](images/install-layout-fa.webp) and print the draft. Standard output contained one JSON object with `sample: true`, `applied: false`, `/dev/vda` as the destination and `/dev/vdb` excluded. Returning to disk selection and cancelling produced no draft. Closing the window through the compositor also produced no draft. Each run removed its temporary directory and mount.

We ran the installer’s `lsblk` 2.42.4 against a simulated sysfs tree and device properties. It returned `[]` for an unmounted device; the planner now accepts that and `[null]`. The initial test VM’s boot log also showed `zram0`, so the planner permits compressed swap alongside the two lab disks. The [58 installer tests](../tests/installer.py) include extra disks, missing partitions, changed identities, unexpected mounts, disk writes and discards, a writable ISO, an extra network interface and changes during review. They passed on the host and in a disconnected Fedora 45 root. All 16 planner, review and progress Qt checks passed at 100%, 125%, 150% and 200% on Fedora. The development host passed 158 Qt checks.

The optional planner added **26 files** (61,353 bytes) to the [themed image](#full-image-with-the-themed-menu). Two builds with umasks `077` and `022` produced identical ISO streams and reports. The image grew by 135,168 bytes to **1,769,684,992 bytes**, SHA-256 `0e410d8da8a75c9eecc97a90bb9b5e2f9a269497710abe2bbf537b139d62782a`. We reconstructed the stream from a local delta, verified all 567 files, checked all 530 Kickstart checksums and compared the EFI partition’s 25 files with the ISO copies. The desktop inventory remained identical.

We read back the 84,838-byte Kickstart, planner files, repository metadata, keys and `rpmkeys` from that image and supplied the matching 494 RPMs in a read-only directory. Inside the disconnected installer filesystem, Fedora’s F45 Kickstart parser recognized the Korsi environment, two scripts and no automatic partition or user directives. We ran only the checksum and signature section of `%pre` after the mount test. All 494 RPMs passed. Appending one newline to a private copy of `InstallPlan.qml` made the checksum step fail before RPM verification. This isolated test omitted the ISO mount check and never ran `%post`.

This first planner build established sample mode in the installer filesystem. The [subsequent image](#forma-to-anaconda) adds a separate boot choice. The text path keeps its manual storage and account steps.

### Typing in Forma

The [optional exercise](../iso/README.md#test-typing-in-forma) accepts direct character events in the focused box. Its [comparison code](../iso/InstallKeyboard.qml) retains the example index, match count and mismatch flag. The [Qt tests](../tests/tst_installplan.qml) covered partial matches, Ctrl+V, mismatches, reset, both example strings, language switching, focus, compact scrolling, disabled progression, cancellation and returning to the original disk selection. The Persian unit test called the comparison function directly.

**Wayland input.** We ran the planner in the [isolated Fedora installer](#installer-runtime-planner) and sent `Aa1!` and `سلام` with `wtype` through Sway. Both produced the expected match. An incorrect key displayed a warning, Backspace restored the ready state and Ctrl+L translated the instructions. Esc returned to the chosen disk. Printing the plan produced the exact same bytes as the earlier sample. Ctrl+W during the exercise exited with empty output. Neither example appeared in the captured output or diagnostics. At 380 × 370 the Persian examples, warning against passwords, match result and both exit controls were visible together. The longer explanation scrolls. This checks character delivery through a virtual keyboard. Physical keys, input methods, screen readers and the serial console need separate checks.

**Screenshots.** The first run exceeded the startup deadline on a busy host. One comparison found 35 banner pixels differing by one color level; another captured the disk selection before the English layout frame was ready. We waited for the requested view and repeated the test. The layout contents below the banner matched both earlier layouts exactly. The two 780 × 640 exercise captures repeated pixel for pixel. We verified the [English](images/install-keyboard-en.webp) and [Persian](images/install-keyboard-fa.webp) WebP files against those captures.

### Installer compositor

We ran the [headless planner check](../iso/README.md#preview-the-storage-planner) with GNOME Kiosk and Mutter 51.0 from the same Fedora installer filesystem. A private Bubblewrap namespace supplied temporary filesystems, a random machine ID, two local D-Bus instances and the installer’s unprivileged `install-user` identity. No host display, home directory, system bus, disk devices, GPU or external network were available. Mutter used its software renderer and a 1024 × 768 virtual monitor. It warned about the missing Adwaita background and color service. The Forma window filled the monitor.

The [test component](../tests/KioskPlan.qml) advances on rendered frames. It requires an initially unselected disk and disabled layout button. It opens the keyboard exercise, checks the Persian example programmatically, returns to disk selection and verifies that the exercise cleared and the disk stayed unselected. It then opens the English layout, switches language and checks the Persian text, excluded disk and right-to-left button order before requesting a draft. The host accepts only the expected unapplied sample JSON. The test component stays out of the installer image. This test uses the host kernel and exercises the compositor without testing a virtual console, a real login session or live storage.

### Forma to Anaconda

The [optional boot entry](../iso/README.md#review-disks-inside-the-guest) uses a separate `forma.ks`. It retains the verification script, package selection and installed inventory check from `korsi.ks`. A [second pre-installation script](../iso/planner.ks) asks Fedora to start an unprivileged session on virtual console 6. The planner checks the lab disks before starting GNOME Kiosk, around the review window and after the compositor exits. Only an exact, unapplied lab draft and unchanged disks return the review status. Anaconda receives no draft and still requires manual storage and account choices and an explicit **b**.

The 80 [installer tests](../tests/installer.py) passed on the host and in the disconnected Fedora 45 root. We checked activation of the extra GRUB row, the separate Kickstart, cancellation, an unexpected session identity or console, changed devices, empty or duplicate output and out-of-order serial messages. Simulated QEMU replies covered the short review, cancellation, a discard and changes to either disk. All 18 installer window checks passed at 100%, 125%, 150% and 200% scale on Fedora, including the instructions for continuing on the serial console in both languages.

Two builds with umasks `077` and `022` produced identical reports and **1,769,781,248-byte** ISO streams (SHA-256 `a73e5a9ae17ab5cd32664dbc2d7fa94b07d6fa763f28dc1aa2f69d70307ff6e7`). To conserve space, the lab linked the 492 read-only Fedora RPMs with matching timestamps into temporary staging and copied the two local RPMs. The two 1,082,860-byte deltas also matched. A separate readback checked all 568 files, both GRUB configurations, all 530 Kickstart checksums and the EFI partition’s 25 files. The 494-package inventory matched the text installer. The 26 planner files totaled 66,169 bytes. `grub-script-check` accepted the extra boot choice.

Fedora’s F45 parser read both Kickstart files from the reconstructed stream. It found the same media and inventory checks, one extra `%pre` script in `forma.ks` and no automatic storage or user configuration. All scripts required success. In the isolated installer filesystem the verification section accepted all 494 RPMs and rejected a one-newline change to `InstallPlan.qml` before checking a signature.

We also ran the extra script in a disconnected simulation using the ISO’s planner, a temporary QML driver and the installer’s Python, `lsblk`, `findmnt`, session helper argument parser and headless GNOME Kiosk. We substituted a test mount table, simulated sysfs and device properties, private D-Bus instances and an unprivileged process in place of the PAM login and console switch. Only **Finish review** with four matching disk checks produced `KORSI_PLANNER_REVIEWED`. Cancelling, changing the preservation disk identity during the review or reporting a prior write all produced `KORSI_PLANNER_STOPPED`. A prior write blocked the window from opening. Every run removed its private runtime files.

The [second booted trial](#cancelling-in-the-installer-vm) later exercised the session, VT6 and the disk checks before the window opened. The [third](#finishing-the-review-in-the-installer-vm) completed the review and reached Anaconda. A completed installation through the optional path remains unverified. The earlier text trial used a separate image.

### Updated planner image

**30 December 2026.** The [five-row menu preview](images/boot-planner.webp) was 26,089,472 bytes, SHA-256 `737b2ed1d36138031d0111f997065ea620b9102484923e15283732f27c81fc29`. With 768 MiB and TCG, GRUB opened the guide and text fallback, returned to the original screen, highlighted the Forma entry and powered off. Both virtual disk hashes matched. We checked the screenshot against the original 1280 × 800 firmware pixels. This preview contains no installer.

The complete builds with umasks `077` and `022` added [keyboard testing](#typing-in-forma), the [tty1 check](#local-console-login) and [manual DNF refresh](#offline-metadata-refresh). Both produced **1,769,789,440 bytes**, SHA-256 `98579888742abf9a49869d08e33e7fb786fc818d047d1ad524a2a72f7fd2c1a0`. The reports and 1,086,275-byte VCDIFF files matched. We reconstructed both streams against the same dev.3 ISO. An independent readback checked all 569 files by extent, 25 files in the EFI partition, GPT and UEFI boot locations, both GRUB configurations and all 531 checksums. The 27 planner files totaled 73,527 bytes. The 494-package inventory stayed identical, including the earlier Korsi desktop RPM.

From that stream we recovered both Kickstarts, the planner, keys, repository metadata, package list and `rpmkeys`. The disconnected F45 parser found a locked root, US console, enabled tty1, disabled `dnf-makecache.timer` and no preset user or storage choices in either file. All scripts passed `bash -n`. As in the previous [runtime check](#installer-runtime-planner), we ran the verification section with the matching RPMs in a temporary read-only directory. All 494 RPMs passed. Adding a newline to `InstallKeyboard.qml` in a separate test caused exactly one checksum failure before any RPM checks. This test omits the initial ISO mount check, real login session and installation.

**Booting with limited host space.** The lab reused matching extents from the retained read-only dev.3 image. The first comparison detected different bytes in the two locally signed Korsi packages. We stored those separately with the other changed regions. The extra files and mapping totaled 34,184,890 bytes. We read the entire image through a private read-only QEMU storage daemon export, checked its size and SHA-256 against both builds and confirmed the EFI boot entry and 569 files with `xorriso`. QEMU attached it as a read-only CD with fresh disposable disks. All ten disk counters were zero at the first check. The new entry reached Linux with `/forma.ks`, `inst.ksstrict`, `inst.text` and `inst.pauseatsummary` on the kernel command line.

### First live Forma trial

**30 December 2026 · launch failed.** The [revised ISO](#updated-planner-image) ran on two new virtual disks with no network, 2,304 MiB of guest RAM, GTK, VirGL and two virtual CPUs sharing one instruction-counted TCG worker. The harness selected the Forma entry and requested `--stop-after-review`. Host times in UTC:

| Time | Observed event |
| --- | --- |
| 23:24:10 | Started the trial after reading back the ISO |
| 23:26:04 | Linux command line selected `forma.ks` |
| 23:32:56 | Fedora banner |
| 23:50:46 | Anaconda started its pre-installation scripts |
| 23:52:17 | `KORSI_MEDIA_VERIFIED` |
| 23:52:22 | `KORSI_PLANNER_STARTED` |
| 23:53:11 | Host finished after `KORSI_PLANNER_STOPPED` |

We sent no input after the boot menu. Both 640 × 480 captures after the start marker showed the same startup messages. No interactive review was observed. The serial log contains no cause, successful review or Anaconda summary. The script prints `STARTED` before running Fedora’s session helper. Its child output goes to the guest journal, which was lost when the trial ended. The cause remains open. This run cannot count as a cancellation or a test of the graphical handoff.

**Disk checks passed.** Both sets of five QEMU counters were zero at preflight, at the start marker and when the trial stopped. After QEMU exited we reacquired the lock. Both SHA-256 values matched preflight. `qemu-img check` found no errors and `qemu-img map` showed one unallocated, zero-filled extent covering the entire 20 GiB target. Neither `before-install.json` nor `install.passed` existed. The host returned failure as required.

| Record | SHA-256 |
| --- | --- |
| Serial through the start marker, 113,508 bytes | `96708ff69049acbd14d77bedbaa49ea2222a596af7b58a849302bbc3d5ec1c66` |
| Complete serial log, 113,693 bytes | `de27848fc66bc749e503c6a0f3a8e9e8129608952a725aaf44bb1f58c0c29a25` |
| Empty target image | `693313d3d5af9d7c4b7f145b141bb3342d439bfa1a445b5ffd1f1cdef5716476` |
| Preservation disk | `de43087e867c1aecb36bff4868ee56e7e45adc27335b78cdb53089862bc8a759` |

### Anaconda display environment

**31 December 2026 · reproduced in isolation.** The [first live attempt](#first-live-forma-trial) had no surviving guest journal. We compared the environment with Fedora's helper and tested the original files again. The copy of [Anaconda 45.30](https://github.com/rhinstaller/anaconda/blob/9be834bf2500afddedee3f8f4b3496a474241c32/anaconda.py#L136-L148) on the ISO sets `WAYLAND_DISPLAY=wl-sysinstall-0` and `DISPLAY=:1` even in text mode. It does this [before running the pre-installation scripts](https://github.com/rhinstaller/anaconda/blob/9be834bf2500afddedee3f8f4b3496a474241c32/anaconda.py#L301-L401). The [script runner](https://github.com/rhinstaller/anaconda/blob/9be834bf2500afddedee3f8f4b3496a474241c32/pyanaconda/core/kickstart/scripts.py#L72-L75) uses [a copy of that environment](https://github.com/rhinstaller/anaconda/blob/9be834bf2500afddedee3f8f4b3496a474241c32/pyanaconda/core/util.py#L77-L82). The [session helper](https://github.com/rhinstaller/anaconda/blob/9be834bf2500afddedee3f8f4b3496a474241c32/scripts/run-in-new-session#L78-L139) adds PAM variables and redirects output to the journal. The six relevant files in stage2 matched the pinned sources by SHA-256.

Our previous simulation started in an empty display environment. This time we ran the installer’s `setup_environment()` and `run_script()` in disconnected stage2. Both names reached the test script. Running the original `forma.ks` review with a simulated direct session, `install-user`, fake terminal and synthetic disks stopped before `lsblk`. The planner had detected an inherited display. All 207 console bytes from the start marker matched the end of the real failed run. This identifies a reproducible defect. We cannot establish which check stopped the first VM from those bytes alone.

**Disk comparison.** The [fifth installed boot](#fifth-disk-boot) had the same `lsblk`, `findmnt` and `60-persistent-storage.rules` file hashes as stage2. The actual virtio serials and sequence numbers matched sysfs. The preservation partition appeared as a 256 MiB ext4 filesystem labeled `KORSI_KEEP` with no mounts, writes or discards. The planner rejected the installed target. Substituting a simulated blank target alongside the recorded preservation disk and zram passed. In the isolated test we also removed `ID_SERIAL_SHORT` from the fixtures: the [virtio rule](https://github.com/systemd/systemd/blob/v262/rules.d/60-persistent-storage.rules.in) sets `ID_SERIAL`, which [util-linux reads](https://github.com/util-linux/util-linux/blob/v2.42.4/misc-utils/lsblk-properties.c#L130-L139).

**Change and checks.** Only the optional `%pre` script clears the exact pair of default names and the associated X authority path. Different display names and inherited Wayland sockets remain subject to refusal. Both the direct session and transient-unit branches were tested with a substitute helper. The planner still requires `install-user`, VT6 and the original offline disk checks. [GNOME Kiosk](https://github.com/GNOME/gnome-kiosk/blob/2205210f61c515bf142620d73d2f0dff5f2e1633/compositor/main.c#L21-L40) collapses a nonzero child exit to failure. The planner can pass a fixed category over its private output pipe on that failure path. A failed compositor cannot return a successful review, even with a valid draft on stdout.

The [host](../iso/README.md#review-disks-inside-the-guest) accepts a single numeric diagnostic after `STARTED` only for a stopped review. A partial line shows no reason. Unknown codes give a generic session message. Duplicates, a diagnostic for status 42, extra media messages and success after a failure diagnostic failed validation. The old trace still shows a generic stop. Tests covered both languages at 380 × 350 and verified that unknown text is never shown. Short trials check the final log after the VM stops and both disk checks finish.

### Display fix image

**31 December 2026.** The two builds with umasks `077` and `022` produced **1,769,791,488 bytes** each, SHA-256 `07592a44df7fa7f23088f38ed82117604dbe52eca157735689a60e764056c6c3`. The 1,087,547-byte VCDIFF files and build reports matched. We reconstructed both streams and checked all 569 files independently, including the 531 entries covered by the Kickstart checks. GPT, UEFI boot locations and all 25 EFI files passed. The read-only projection needed 34,186,938 additional bytes and matched the entire ISO hash. The 27 planner files total 75,995 bytes.

Only `planner/guest.py`, `forma.ks` and `korsi.ks` changed from the [previous build](#updated-planner-image). The standard Kickstart changed only to check the new planner digest. The 494-package inventory stayed identical. The disconnected F45 parser accepted both Kickstarts, including the tty1, root account, keyboard and DNF timer settings. The verification script accepted all 494 signed RPMs and rejected a one-newline change to `guest.py` with exactly one checksum failure before checking packages.

We repeated the [isolated Anaconda test](#anaconda-display-environment) with the files read back from this build. **Finish review** completed with four inspections and status 42. Closing without a draft returned 0, changing the preservation disk after the window returned 67, and simulating a prior write returned 69. All three stopped the trial. The host reports `no-draft`, `preservation` and `writes` respectively. These are diagnostics from the guest. The host still checks actual writes, discards and hashes separately.

**Serial boundaries.** A bare carriage return previously separated two markers, and the summary trial could stop between CR and LF. Both tests failed before the fix. We appended 18 representative exit codes and a stop to the original prefix, with LF and CRLF endings. Across 1,654 cut points, the startup view stayed at the planner until the final newline and the final check rejected every incomplete stop. The original failed log and text installation still gave the expected results. In a real Qt window the partial message kept the watcher active, and the complete stop removed both watches. Two captures of the [simulated prior-write warning](../iso/README.md#review-disks-inside-the-guest) in each language matched pixel for pixel at 720 × 520.

**Failure reports.** In 17 disconnected sessions with injected failures we observed all 15 expected codes (60–74). These included a missing account, an inherited display, a wrong console, a changed disk at the fourth inspection, package and window errors and an invalid draft. We checked the numeric console record and the corresponding host explanation for each. The test used simulated PAM and virtual console setup.

### Cancelling in the installer VM

**31 December 2026 · cancellation passed.** The [display fix image](#display-fix-image) booted on a fresh pair of disposable disks with `--with-planner --stop-after-review`. We used 2,304 MiB, two vCPUs on one instruction-counted TCG worker, GTK and VirGL, UEFI and no network adapter. These are host times in UTC under software emulation:

| Time | Observation |
| --- | --- |
| 00:22:54 | Verified the entire read-only ISO projection and started the trial |
| 00:24:46 | Linux selected `/forma.ks` with strict checking, text mode and the manual summary |
| 00:51:52 | Anaconda started the pre-installation scripts |
| 00:53:34 / 00:53:39 | Media verified, then `KORSI_PLANNER_STARTED` |
| 00:53:58 / 00:54:33 | The display still showed startup messages, then a black screen |
| 00:57:01 | First detected Forma frame on the VM’s display |
| 01:01:51 | Pressed Space with [Cancel focused and the target checked](images/installer-vm-cancel-en.webp) |
| 01:02:11 / 01:02:14 | Received `KORSI_PLANNER_EXIT=0` and `KORSI_PLANNER_STOPPED`, then the host exited with status 1 |

We used the VM keyboard only. The [disk screen](../iso/README.md#review-disks-inside-the-guest) opened with no target selected. **Ctrl+L** changed the language, **Page Down** showed the locked 512 MiB `KORSI_KEEP` disk and **Ctrl+K** opened the keyboard exercise. We typed the fixed Latin example under Persian instructions, then switched back to English. The match remained. **Backspace** reset it. **Esc** returned to the unselected target. **Space**, **Tab**, **Space** selected the 20 GiB disk, focused Cancel and activated it.

| Before switching back to English | Same match after Ctrl+L |
| :---: | :---: |
| [![تأیید نمونهٔ لاتین در ماشین مجازی با راهنمای فارسی](images/installer-vm-match-fa.webp)](images/installer-vm-match-fa.webp) | [![The same Aa1! match in English](images/installer-vm-match-en.webp)](images/installer-vm-match-en.webp) |

All ten input actions used an unchanged, freshly checked display and the same 112,639-byte serial prefix. The five published 640 × 480 images match independent captures pixel for pixel. Reaching this window exercised Fedora’s session helper and the unprivileged VT6, read-only media and lab-disk checks before review. This trial did not type Persian in the guest or request the final draft checks.

**Independent result.** The host reported `stopped` with reason `no-draft`. The explicit Cancel action distinguishes this case from another close without a draft. All ten write and discard counters were zero at preflight, session start, during input and at shutdown. After QEMU exited we reacquired the lock, checked the final log and both hashes, verified the `Keep` partition, and checked the target with `qemu-img check` and `map`. It contained one unallocated 20 GiB extent. No `REVIEWED` record, summary, `before-install.json` or `install.passed` appeared. The first review, original installation, UEFI variables, disks and all five boot logs still matched their saved hashes.

| Record | SHA-256 |
| --- | --- |
| Serial through the start marker, 112,563 bytes | `66b068a10c032e3d3a5eb72769c0f8b5e57fe3e67093a24000da131bdfc81294` |
| Complete serial log, 112,769 bytes | `299cbf0c99e2f202cbc67b347b683a84c1ee8f98463251d0935d70774fb5f4fa` |
| Empty target image | `693313d3d5af9d7c4b7f145b141bb3342d439bfa1a445b5ffd1f1cdef5716476` |
| Preservation disk | `241c1366f473a0ddb810b3831f28ffc1c444f62c87ec928b439905adc2528755` |

### Finishing the review in the installer VM

**31 December 2026 · handoff passed.** We booted the same [display fix image](#display-fix-image) with the [cancellation trial’s](#cancelling-in-the-installer-vm) VM settings and new disks. We used `--with-planner --stop-at-summary`. The serial console received no input. Times below are UTC on the host under instruction-counted software emulation, including manual review time.

| Time | Observation |
| --- | --- |
| 01:03:52 | Verified the read-only ISO and launched the VM |
| 01:06:03 | Checked `/forma.ks`, strict text mode, pause at summary, both drives and ten zero counters |
| 01:35:00 / 01:35:07 | Media verified, then `KORSI_PLANNER_STARTED` |
| 01:38:42 | First detected Forma frame, 215 seconds after the start record |
| 01:57:34 / 01:57:48 | Pressed Space on **پایان بازبینی**, then received `KORSI_PLANNER_REVIEWED` |
| 02:01:20 / 02:01:29 | Anaconda printed `Starting automated install....`, then waited at the first summary |
| 02:01:33 | Host exited with status 0 after the disk and log checks |

| Selected disk and locked second disk | Proposed layout before scrolling |
| :---: | :---: |
| [![Only vda selected with vdb excluded](images/installer-vm-selected-en.webp)](images/installer-vm-selected-en.webp) | [![The 20 GiB target and proposed filesystems](images/installer-vm-layout-en.webp)](images/installer-vm-layout-en.webp) |

We used **Page Down** to read both disk identities, selected `vda` and opened **View layout**. After reading the [English and Persian instructions](../iso/README.md#stop-at-the-first-summary), we finished in Persian. One stale screenshot failed the input check, so we took and inspected a fresh one. All ten delivered actions used matching captures and the same 113,303-byte serial prefix. The four published 640 × 480 WebPs match their second captures pixel for pixel.

**What passed.** The [guest](../iso/guest.py) checks the disks before and after both the window and its compositor. The [script](../iso/planner.ks) printed the review marker, which requires status 42. We counted the four inspections directly in the isolated test. The VM reports the result without logging each inspection. The first summary showed the file repository and Korsi software, `Kickstart insufficient`, no network devices and `No user will be created`. Its normalized text matched the original text installation. The prompt ended at byte 114,555. The remaining 30 bytes were terminal display controls.

**Independent checks.** With QEMU closed and the guest lock reacquired, we confirmed all three markers in order, ten zero write and discard counters and both original disk hashes. `qemu-img check` and `map` found a single unallocated 20 GiB extent. `sfdisk` found the original GPT `Keep` partition on the 512 MiB disk. No installation marker, `before-install.json` or `install.passed` existed. We repeated the cancellation checks separately and rechecked the original guest, its UEFI variables and all five boot logs.

**Host window.** An initial replay used the first partial kernel line, which correctly left the window waiting. We replayed eight complete events through the [startup window](../iso/README.md#follow-installer-startup), checking each boundary one byte earlier too. The last four event boundaries were 113,205, 113,227, 113,326 and 114,555. The six English and Persian views of the review, its completion and the summary fit at 720 × 520. Both final captures matched the published summary files byte for byte. The file watches ended at the first prompt.

| Record | SHA-256 |
| --- | --- |
| Serial through the start marker, 113,227 bytes | `37863397f8a3d4e52636ccd938f6d3aa2bf2be24f2da59eacdfa123672ee4803` |
| Serial through the prompt, 114,555 bytes | `ade6f4cf2c8fa7f9b490e546ac7f0aff532f00e776389f586a2bae5237f2c34c` |
| Final serial log, 114,585 bytes | `26dc71166f39f032f7f94fc5cbd30bfc771eb681fc9b9e9d68948835805d54ad` |
| Empty target image | `693313d3d5af9d7c4b7f145b141bb3342d439bfa1a445b5ffd1f1cdef5716476` |
| Preservation disk | `d57ab4395b3610d786944e137ef1b68f678cf4b9e66b394a976d509ada424096` |

### Installer window sizes

**1 January 2027.** The [desktop planner](../iso/README.md#preview-the-storage-planner) opens on two samples. The destination, summary, guides, progress and boot report use the same window sizing. At 1024 × 768 the requested client area is 921 × 691. F11 and the button toggled full screen in the PySide6 preview and preserved the language choice. In the dedicated kiosk the full-screen control is hidden.

| Page | English | فارسی |
| --- | --- | --- |
| Language | [1280 × 800](images/planner-welcome-en.webp) | [۱۲۸۰ × ۸۰۰](images/planner-welcome-fa.webp) |
| Disk choice | [1280 × 800](images/planner-disk-en.webp) | [۱۲۸۰ × ۸۰۰](images/planner-disk-fa.webp) · [۶۴۰ × ۴۸۰](images/planner-small-fa.webp) |
| Keyboard | [1280 × 800](images/planner-keyboard-en.webp) | [۱۲۸۰ × ۸۰۰](images/planner-keyboard-fa.webp) |
| Layout | [1024 × 768](images/planner-layout-en.webp) · [1920 × 1080](images/planner-large-en.webp) | [۱۰۲۴ × ۷۶۸](images/planner-layout-fa.webp) |
| Host review | [Destination](images/review-disk-en.webp) | [بازبینی نصب](images/review-summary-fa.webp) |

These are sample screens from PySide6 6.9.3. All four pages fit without scrolling in both languages at 640 × 480, 921 × 691, 1024 × 768, 1280 × 800 and 1920 × 1080. We checked the content height on all 40 frames and compared the ten published images with the original pixels. [QML tests](../tests/tst_installplan.qml) used the longer VM instructions, also checked 1152 × 720 and exercised scrolling and cancellation at 380 × 370. At 921 × 691 the Persian handoff had overflowed. Shortening the partition descriptions brought the entire note into view.

To regenerate the ten planner pictures and the two 1280 × 800 host review pictures, run `.venv/bin/python -IB tools/screenshots.py --installer` in the checkout. It uses the [two sample windows](../tools/screenshots.py) and replaces those images in `docs/images/`. A second rendering of the planner matched eight originals exactly. One pixel on the English layout and 55 on the compact Persian banner differed by one color level.

The [extended quick check](../iso/README.md#quick-installer-checks) passed both menus, 158 Python tests, 8 review, 21 planner and 18 progress/report QML checks, 12 PySide6 window cases and complete text replay in **38.1 seconds**. The sample planner produced exactly the expected JSON and cancellation produced none. The [Fedora kiosk check](../iso/README.md#preview-in-the-fedora-installer-runtime) passed twice on its private monitor. The background and colord warnings did not prevent the run.

**VM viewer.** On a private 1600 × 1000 X display, QEMU’s GTK viewer measured 640 × 505 with the original defaults and 1280 × 825 with `zoom-to-fit=off`. Both include a 25-pixel menu. We repeated with VirGL off and on. All four firmware screenshots measured 1280 × 800, so a firmware screenshot alone cannot show what the user sees. Each test exercised the keyboard menu and both guides, powered off and preserved both disks and ten zero counters. `--display gtk` now selects native size with media attached. Use `--display gtk-fit` to scale the viewer. [Why the size changed](installation-plan.md#5g38-give-the-installer-more-room)

### Installer image with language selection

Using the same two locally signed 0.6.0-dev.3 RPMs, the two optional planner images were byte-identical at **1,769,820,160 bytes**, SHA-256 `19ab5fc0d20f9ea2ce742dc10bfb5d736d59812060cf2ceda8aaf40dae25abbb`. Both sets of reports matched. The inventory SHA-256 stayed `da5047afb899502ad034f75f193d66563137f79c36889de2c826c309e23f6896`. These are local VM images with disposable keys.

Readback covered 573 non-overlapping files, ten pinned Fedora inputs, the two GRUB configurations, 25 EFI copies, 31 planner files (92,928 bytes), 535 checksums per Kickstart and 492 Fedora plus two Korsi RPMs. The EFI image started at LBA 855812. `sgdisk -v` reported no problems and a partition-three alignment caution. Fedora 45 parsed both extracted Kickstarts, including the tty1, DNF timer and SSH policies. Each disconnected verification script accepted all 494 packages. Each stopped at `planner/iso/InstallWelcome.qml` after altering a disposable copy, before checking any RPM signatures.

The planner now takes 67 regular files (70,572,881 bytes) from the same twelve RPMs. The four additional Lucide icons total 1,985 bytes. All 14 asset digests matched the checkout. No package was added.

### Compact disk review

**31 December 2026 · revised source in the isolated installer environment.** On the [earlier booted image](#cancelling-in-the-installer-vm), a 640 × 480 screen required scrolling to check the second disk. The [new planner](../iso/InstallPlan.qml) fits both identities, the warning about unpartitioned disks and the controls on the first screen. This change applies to the guest planner. The host confirmation window keeps its existing spacing.

| English | فارسی |
| :---: | :---: |
| [![Both disks visible with no selection and View layout disabled](images/installer-compact-disk-en.webp)](images/installer-compact-disk-en.webp) | [![هر دو دیسک پیش از انتخاب، با مشخصات کامل و نماد قفل دیسک دوم](images/installer-compact-disk-fa.webp)](images/installer-compact-disk-fa.webp) |
| [![All mount points and the instructions for Anaconda above the footer](images/installer-compact-layout-en.webp)](images/installer-compact-layout-en.webp) | [![طرح پیشنهادی و روش انتخاب دیسک و فضای آزاد در آناکوندا](images/installer-compact-layout-fa.webp)](images/installer-compact-layout-fa.webp) |

**Regression.** Before the fix the protected disk extended 21 pixels below the visible area in English and 69 in Persian in [Qt Quick Test](../tests/tst_installplan.qml). Reducing padding exposed a second issue: the Persian layout still needed almost 13 pixels of scrolling in GNOME Kiosk. We adjusted compact line spacing and split the Persian instructions between disk selection and partitioning. The tests now check the whole page, including the keyboard exercise, both languages, focus on return and zero scroll range at 640 × 480. The 380 × 370 test still checks both page keys.

**Fedora check.** We staged 27 planner files against the [display fix image](#display-fix-image). Only `InstallPlan.qml` and `InstallDisks.qml` differed. We used the same disconnected Anaconda environment, simulated disks, PAM session and console, and a headless GNOME Kiosk monitor. The center pane offered 346 pixels. The tallest content measured 327 pixels on the Persian layout page. All ten views, including returning to the selected disk and matching a programmatically entered `سلام`, reproduced pixel for pixel. The four published images are lossless. At 1024 × 768 nine of ten views matched the previous image exactly. Only the two lines of revised Persian instructions changed.

**Decisions still held.** Cancellation stopped with no draft. A completed review passed all four simulated disk checks. Changing the preservation disk and simulating a prior write stopped with statuses 67 and 69. Both GRUB menus, 129 Python tests, 28 Qt checks, all eight host window cases and the 494-package replay passed in 23.3 seconds. A concurrent low-priority run had hit the 60-second limit before the last window. The repeat kept the same limit. The host accessibility check passed. Disconnected Fedora repeated the Python tests and all 28 Qt checks at four scales from 100% to 200%. The booted handoff trial used the previous spacing.

### Compact planner image

**31 December 2026.** Builds with umasks `077` and `022` produced the same **1,769,793,536 bytes**, SHA-256 `4567b2fd0ffe9fddd75e4cd1a89c50653bb33f92702edfc4559b32a266db8594`. The build reports and 1,087,697-byte deltas matched. We reconstructed both streams and independently checked GPT, UEFI, all 569 files by extent, the 25 EFI files and 531 checksums. A seven-extent read-only projection used 34,188,986 additional bytes. Its entire SHA-256 matched and `xorriso` found all 569 files and the EFI entry.

Compared with the [image that returned to Anaconda](#finishing-the-review-in-the-installer-vm), only `InstallDisks.qml`, `InstallPlan.qml` and their digests in `forma.ks` and `korsi.ks` changed. The 27 planner files total 76,333 bytes. The [494-package inventory](#offline-installation-review) stayed identical. Fedora’s F45 parser accepted both Kickstarts, including locked root, US console, tty1 and the manual metadata policy. The isolated installer verification script accepted the 494 signed RPMs and rejected a changed `InstallDisks.qml` with exactly one checksum failure before checking packages.

We repeated the [disconnected session test](#anaconda-display-environment) with the files recovered from this image. Finishing with four matching inspections returned 42. Cancellation, a changed preservation disk and an earlier write returned 0, 67 and 69 respectively and stopped the session. This simulation uses an isolated compositor and test devices. The earlier VM results cover the previous layout.

### Confirming the compact planner installation

**31 December 2026 · through confirmation.** We booted the [compact image](#compact-planner-image) with fresh disks in a disconnected UEFI VM. These lossless screenshots show the actual 640 × 480 display. The 512 MiB disk is locked in Forma. Anaconda still selected it by default.

| انتخاب دیسک آزمایشی | Before returning to the serial console |
| :---: | :---: |
| [![فقط دیسک ۲۰ گیبی‌بایتی انتخاب شده است](images/installer-full-disk-fa.webp)](images/installer-full-disk-fa.webp) | [![Proposed FAT32, ext4 and Btrfs layout with Finish review focused](images/installer-full-finish-en.webp)](images/installer-full-finish-en.webp) |

The two initial views and Persian layout matched the [isolated examples](#compact-disk-review) pixel for pixel. The English layout differed only at the keyboard focus ring on **Back**. We verified eight actions against screenshots and the same serial prefix. QEMU logged [graphics errors](#graphics-errors-as-forma-closes) during the graphical trial. The cause is unresolved.

The first prompt arrived with both destination and user unanswered. The 114,980-byte recording, including the trailing display controls, had SHA-256 `5c9525327224aedd103a32730fb303ade2e83d0c2101224609cbc007029dec6b`. All ten write and discard counters were zero. We deselected `vdb`, checked **1 disk selected; 20 GiB capacity; 20 GiB free**, switched from **Use All Space** to **Use Free Space** and verified **Btrfs**.

**Serial handling.** A connection that did not read while Anaconda printed a long page stalled the output. One later intermediate summary contained `installl` and `createdd`. The helper stopped. We retained the bytes and checked a complete refresh before entering account details. For subsequent choices we disconnected the helper on the first reply, then checked the full page in QEMU’s log. Differences in separator wrapping were harmless. We did not treat repeated letters in a label as a match.

The account page showed **Use password**, **Password set.**, **Administrator** and `wheel`. We verified the [guide’s 13 labels](#manual-installation-guide), the final summary and both original disk hashes. `check-writes` recorded all ten counters at zero and the exact 125,117-byte prefix, SHA-256 `49a7f2856268a0c2967ac284c7029cf763e0d238352600ed7aaafc06a84d6eeb`. The next input was **b**, followed immediately by the progress screen. Package installation, shutdown, disk preservation and detached boot require separate results.

### Graphics errors as Forma closes

**31 December 2026.** Each VM that displayed Forma logged pairs of `qemu: egl: eglMakeCurrent failed: EGL_BAD_ACCESS` and `make_current: Error switching context: -1`. These were the only lines in the three QEMU logs at inspection. The text installation, five installed boots and the review that stopped before displaying Forma had empty QEMU logs.

| Last graphical action | Key recorded (UTC) | Last QEMU log change (UTC) | Pairs | Independent serial result |
| --- | --- | --- | ---: | --- |
| [Cancel](images/installer-vm-cancel-en.webp) | 01:01:51.633 | 01:01:53.231 | 127 | Exit 0 from the session, `STOPPED`, no summary. Host trial exited 1. |
| [پایان بازبینی](images/installer-vm-finish-fa.webp) | 01:57:34.510 | 01:57:35.550 | 125 | `REVIEWED` at 01:57:48, first summary at 02:01:29. Host trial exited 0. |
| [Finish review](images/installer-full-finish-en.webp) | 03:31:28.259 | 03:31:29.259 | 122 | `REVIEWED`, first summary recorded at 03:35:28, saved at 03:35:35. Full installation in progress at inspection. |

Times compare host file modification times for the last pre-key record and QEMU log. They cannot date individual errors or show which thread emitted them. Each of the 28 input records matched its screenshot, the second capture just before the key and its serial prefix. All three final frames matched the linked WebPs. Both short trials retained ten zero counters and the original disk hashes. The full trial still had ten zero counters at the first prompt and again before confirmation.

**Host stack.** The full trial used Ubuntu’s QEMU `1:8.2.2+ds-0ubuntu1.20`, GTK on Xvfb, VirGL, virglrenderer `1.0.0-1ubuntu2` and Mesa 25.2.8 with software rendering. [GTK’s callback](https://github.com/qemu/qemu/blob/v8.2.2/ui/gtk-egl.c#L389-L399) reports the EGL error and returns −1. [QEMU’s VirGL bridge](https://github.com/qemu/qemu/blob/v8.2.2/hw/display/virtio-gpu-virgl.c#L556-L571) forwards the result and [virglrenderer](https://gitlab.freedesktop.org/virgl/virglrenderer/-/blob/1.0.0/src/virglrenderer.c#L623-635) logs it. The loaded libraries contained both message templates.

**Isolated test.** We opened two X11 windows and two OpenGL contexts on a separate 640 × 480 Xvfb display, using the same X11, EGL, Mesa EGL and Gallium libraries. With one pair current on the main thread, a worker received `EGL_BAD_ACCESS` for the same context, the same surface or both. The independent pair worked. After release, all four worker combinations worked. This reproduced [one documented cause](https://github.com/KhronosGroup/EGL-Registry/blob/8e1e2d106daf2245dfa3217722b173a5532ead54/sdk/docs/man/eglMakeCurrent.xml#L187-L205) without QEMU. The VM logs cannot identify a context owner. [QEMU 8.2.2](https://github.com/qemu/qemu/blob/v8.2.2/hw/display/virtio-gpu.c#L1466-L1470) and [11.0.0](https://github.com/qemu/qemu/blob/v11.0.0/hw/display/virtio-gpu.c#L1561-L1564) schedule GPU callbacks differently. A controlled comparison remains open.

**What to do.** [Wait for the host’s startup report](../iso/README.md#after-finish-review-or-cancel). The [Kickstart](../iso/planner.ks) requires status 42 to report a completed review. On replay, 109 incomplete prefixes across the three recordings kept the prior step visible. The first unanswered prompts ended at bytes 114,555 and 114,950. The results were identical with and without QEMU’s error log. A 380 × 350 window previously kept an old scroll offset and could hide the new heading. The [window check](../tests/installation_window.py) now exercises scrolling across partial and complete records. A new stage shows its heading and leaves keyboard focus on **Close**.

### Terminal fonts

The [installed guest](#installed-desktop) warned about proportional text. We checked `config.c:4197` from the pinned Foot 1.28.0 source RPM. It compares the advances of `a`, `i`, `l`, `M` and `W`. An empty `fc-list :spacing=100` alone is inconclusive: Fedora Fontconfig classified the bundled JetBrains Mono as spacing 90. Our earlier [test with a font link](#application-menus) checked `sans-serif`. Extending the comparison showed that `serif` also changed, from Noto Sans to JetBrains Mono in English.

The [documented command](../iso/README.md#a-fixed-width-font-for-foot) sets `XDG_DATA_HOME` for a single Foot process, requests both font families and passes the original data directory or its usual default to the new shell. We used the command directly from this README in a private Wayland session. The disconnected Fedora fixture used the same Foot binary and both font files from the signed trial packages. Its temporary Niri configuration enabled US and Persian input for this test.

| Scenario | Ordinary Foot, before and after | One window |
| --- | --- | --- |
| English, default data directory | Noto Sans spacing warning | No spacing warning |
| Persian, data path containing a space | Noto Sans Arabic spacing warning | No spacing warning |
| English, explicit `foot.ini` | Open Sans spacing warning | No spacing warning |

In all nine windows `sghl` on the Persian layout produced exactly `سلام`. We checked the shell’s effective data directory, and the user’s `foot.ini` remained byte-identical. Fontconfig matched JetBrains Mono and found Vazirmatn for all six tested Persian characters, including `ی` and `ک`. After closing each window the original 13 queries per scenario matched again. The test made no account font links.

**Display limitation.** The two 1280 × 800 captures with the private fonts matched pixel for pixel across locales. They show the Persian letters from left to right with incorrect joining. The ordinary English window had the same problem. Correct input bytes and matching font coverage do not establish correct rendering. Foot’s `render.c:950–974` draws individual graphemes or characters. We tested alternatives below. The installed VM still needs a separate check.

### Persian terminal selection

**31 December 2026 · isolated Fedora 45 Wayland session.** In the same mixed line, double-clicking the visible **45** copied `45` in Xfce Terminal and Foot, and `سلام` in QTerminal. Foot displayed the Persian letters in the wrong order. Xfce Terminal with VTE gave the best result of these three for this example. The ISO still contains Foot.

| With DejaVu Sans Mono | Before clicking | After double-clicking the visible 45 |
| --- | --- | --- |
| Xfce Terminal 1.2.0 | ![The number appears to the left of the Persian word](images/terminal-xfce-before.webp) | ![Only 45 is highlighted](images/terminal-xfce-after.webp) |
| QTerminal 2.4.0 | ![The number appears to the left of the Persian word](images/terminal-qterminal-before.webp) | ![The Persian word is highlighted and has moved left of the number](images/terminal-qterminal-after.webp) |
| Foot 1.28.0 | ![The Persian letters appear separately and in the wrong order](images/terminal-foot-before.webp) | ![Only 45 is highlighted, with the Persian rendering unchanged](images/terminal-foot-after.webp) |

**Repeat the check.** Use a disposable session and a blank document for pasting. Print these five lines and wait for `read`. Switch to the Persian keyboard and type `سلام` (the physical US keys `sghl`) on the sixth line. Press Enter and return to the US layout. Start each selection from an unselected screen. Use **Ctrl+Shift+C** in the terminal and **Ctrl+V** in the document. Inspect the pasted text before using it anywhere else.

```sh
printf '%s\n' 'سلام' 'Korsi | سلام | 45' 'پرونده /home/aurora/ 123' 'کرسی ۱۲۳ | Linux | فارسی' 'نسخه 0.7 (Fedora 45)'
IFS= read -r example
```

We used the [private Niri fixture](#first-login-guide) with a temporary home, US and Persian input, a private clipboard and a test program that recorded its own input bytes. Each terminal received `سلام` exactly. For each target we started a fresh terminal, checked the pixels at the click location against the original capture, double-clicked, and pasted into a [separate Qt client](../tests/clipboard_client.py). We also pasted back into the waiting test program using **Ctrl+Shift+V**. Both recipients agreed. The six English screenshots above are crops enlarged 2× with nearest-neighbor scaling. Each crop also matched a separate run with successive selections.

| Terminal and font set | Locale | Double-click `سلام` on line 2 | Double-click `45` on line 2 |
| --- | --- | --- | --- |
| Xfce Terminal, DejaVu Sans Mono | `en_US`, `fa_IR` | `سلام` | `45` |
| QTerminal, original fonts | `en_US` | Vertical bar | `سلام` |
| QTerminal, DejaVu Sans Mono | `en_US`, `fa_IR` | One space | `سلام` |
| Foot, DejaVu Sans Mono | `en_US` | `سلام` | `45` |

All four English configurations copied the isolated word on line 1 correctly. Xfce Terminal’s **Select All** copied all six lines in logical order, including blank rows around them. Some runs logged an `xfconfd` warning when its private bus closed. QTerminal's Persian-locale text started 14 pixels lower. Reusing the English coordinates selected a newline; those results were discarded. The table uses coordinates checked against the visible text in each locale. Both selections in Xfce Terminal were also repeated without **Select All** first.

**Rendering controls.** We toggled bidirectional rendering and Arabic shaping independently in VTE 0.76.0 on the host under Xvfb and 0.84.1 on Fedora under Wayland. Each of the four combinations produced a distinct display on each system. The default rendering repeated exactly. The selection and clipboard matched the same 124 UTF-8 bytes including the final newline in all ten trials. VTE [maps visual columns to logical cells](https://github.com/GNOME/vte/blob/0.84.1/src/vte.cc#L6055-L6070) and [deliberately skips Arabic ligatures](https://github.com/GNOME/vte/blob/0.84.1/src/bidi.cc#L19-L56). QTermWidget 2.4.0 uses Qt to [draw bidirectional text](https://github.com/lxqt/qtermwidget/blob/2.4.0/lib/TerminalDisplay.cpp#L861-L882) and [derives a selection column from horizontal position](https://github.com/lxqt/qtermwidget/blob/2.4.0/lib/TerminalDisplay.cpp#L2588-L2673). These observations cover this line, font set and versions. Cursor motion, editing, wrapped lines and other scripts need separate checks.

### Editing Persian in Bash

**31 December 2026 · private Fedora 45 Wayland session.** Xfce Terminal 1.2.0 with VTE 0.84.1 and DejaVu Sans Mono passed the following test under both `en_US.UTF-8` and `fa_IR.UTF-8`. These are crops from the terminal, enlarged 3×. Read the steps in order. On the second **Left**, the block moved one cell to the **right** on screen, to the previous character in the text.

| Step | Visible cursor in Xfce Terminal | Result in logical order |
| --- | --- | --- |
| Type the word | ![Cursor after four letters](images/terminal-edit-typed.webp) | `سلام` |
| Left | ![Block over the last letter, mim](images/terminal-edit-left-1.webp) | Before `م` |
| Left again | ![Block over alef](images/terminal-edit-left-2.webp) | Before `ا` |
| Backspace | ![Lam is gone, the cursor remains on alef](images/terminal-edit-backspace.webp) | `سام` |

**Repeat with a disposable terminal.** Start Bash with its default Emacs editing keys. Use a fresh terminal for each case. The example below reads a string as data. Change `wrapped=no` to `wrapped=yes` to put the first two Persian letters at the right edge. Wait until the window has its final size before starting.

```bash
(
    wrapped=no
    IFS=' ' read -r rows cols < <(stty size)
    (( cols >= 36 )) || exit 1
    prefix='Korsi | '
    if [[ $wrapped == yes ]]; then
        printf -v filler '%*s' "$((cols - 10))" ''
        prefix="Korsi${filler// /.} | "
    fi
    printf '%s\n' "${prefix}سلام 45"
    IFS= read -e -r -i "$prefix" line || exit 1
    [[ $(stty size) == "$rows $cols" && $line == "${prefix}سلام 45" ]] || exit 1
    printf 'Input matched.\n'
)
```

1. In the waiting `read` prompt, type `سلام` using physical US keys `sghl` on the Persian layout. Press **Left**, **Left**, **Backspace**. Verify `سام` by copying to a separate blank document.
2. Insert `ل` (physical `g`), press **Right** and **Delete**. Copy again and check for `سلا`.
3. Insert `م` (physical `l`), switch to US input, then type a space and `45`. Press **Ctrl+A**, **Ctrl+E**. Compare both lines in a separate document before pressing **Enter** in the terminal.

We used Fedora Bash 5.3.15, Readline 8.3 and the signed packages in the [selection test](#persian-terminal-selection). An early run read 80 columns before the compositor tiled the window. The longer line fit, so we excluded that run. Both repeats checked **107 columns × 36 rows** before and after the edit. The two rows of wrapped input copied as a single line. The separate Qt recipient matched all 24 selections after removing surrounding blank lines. Bash received the expected 19 or 116 UTF-8 bytes in all eight cases. We checked 12 cursor positions per case and compared the edited line with the printed reference. Only the cursor differed. Six private buses logged an `xfconfd` warning at shutdown. We did not test resizing during editing, other line editors or the installed VM here.

### Terminal font fallback

Adding Fedora’s Xfce Terminal also adds `dejavu-sans-mono-fonts` 2.37-30.fc45. We verified the dependency in the 1.2.0-2.fc45 RPM. The four installed typefaces are sufficient to change generic `serif` requests. An application can be affected even if it never opens a terminal.

We started fresh processes with the unchanged Fedora root, only the package’s Fontconfig rules, only its font files, both together and the original root again. All changes were temporary read-only mounts in an isolated environment. Each of two runs used separate caches and 19 `fc-match` queries per case in each locale. Rules alone changed none. The fonts alone and the full overlay produced the same changes to 12 queries per locale, covering `serif` and `monospace`, language variants and Persian character coverage. All 38 original matches returned after removing the overlay.

| Pango 1.58.2 request at 18 pt | Original match | With the font RPM |
| --- | --- | --- |
| `Serif` or `Monospace`, `Korsi Linux 45` | Noto Sans, 179 × 54 px | DejaVu Sans Mono, 216 × 49 px |
| `Serif` or `Monospace`, `سلام کرسی ۱۲۳` | Noto Sans Arabic, 175 × 71 px | DejaVu Sans Mono, 188 × 49 px |
| `Sans` or `Open Sans` | Latin and Persian samples | Same fonts and pixels as before |

The dimensions include the margins of `pango-view`. We compared serialized font runs and all 160 images. The small Fedora root has no dedicated serif family. These results do not predict the fallback on a full workstation. In a separate Qt 6.11.2 test, [Forma’s font loaders](../forma/Style.qml) resolved Inter, Vazirmatn and JetBrains Mono. The 580 × 138 image of a Latin label, a Persian label and a command matched across all 20 renders. This check covers those labels only.

### Terminal package estimates

The [offline command](../iso/README.md#estimate-terminal-package-sizes) uses the same 492 Fedora packages for each comparison. The two local Korsi RPMs stay fixed. The counts below include required dependencies. Logical sizes come from metadata; they exclude filesystem and repository overhead.

| Additional request | New RPMs | Compressed bytes | Logical installed bytes |
| --- | ---: | ---: | ---: |
| Foot (already present) | 0 | 0 | 0 |
| DejaVu Sans Mono | 1 | 480,394 | 1,283,592 |
| Sakura | 4 | 805,058 | 2,136,557 |
| LXTerminal | 4 | 857,583 | 2,336,769 |
| QTerminal | 6 | 1,243,676 | 3,315,059 |
| Sakura and DejaVu Sans Mono | 5 | 1,285,452 | 3,420,149 |
| QTerminal and DejaVu Sans Mono | 7 | 1,724,070 | 4,598,651 |
| Xfce Terminal (includes DejaVu Sans Mono) | 11 | 2,653,127 | 9,425,090 |
| Alacritty | 1 | 2,655,980 | 7,792,484 |
| GNOME Terminal | 5 | 2,733,803 | 12,273,070 |
| Ptyxis | 16 | 11,789,056 | 45,173,899 |
| Konsole | 149 | 88,795,605 | 302,820,786 |

**Reproduction.** Two runs with only read-only Fedora metadata and loopback produced identical 11,845-byte JSON, SHA-256 `8a27bc17225b5fd76a78c336f104cb6d441646a94075907a9298a02bd3468f39`. The nine earlier results matched the original 10,835-byte report. Sakura and LXTerminal each add the application, `simdutf`, `vte291` and `vte-profile`. We checked the twelve file lists and sizes against separate dependency calculations. The two terminal-and-font requests each matched the union of the separate lists. A dropped base package, a changed lock and incompatible command options failed the [tests](../tests/installer.py). The installer and candidate locks, package inventory and input pins remained unchanged.

Separately, we checked digests and Fedora signatures for the original 20 comparison RPMs totaling 5,358,162 bytes, including 4,450,703 new bytes. We extracted the test applications and dependencies into temporary directories. The Fedora fixture's RPM database stayed unchanged. The Sakura experiment below used the same VTE dependencies. LXTerminal remains a size estimate only.

### Sakura in Niri

**31 December 2026 · private Fedora 45 session.** Sakura 3.8.9 and VTE 0.84.1 could select the Persian word and the adjacent digits correctly. The font affected whether the letters joined. In `سلام`, the first three letters should connect. The break between `ا` and `م` is expected.

| Font request · Persian locale | Same two lines in Sakura, enlarged 3× |
| --- | --- |
| Launcher default: `Ubuntu Mono,monospace 13` | ![Wide gaps between the letters of سلام](images/terminal-sakura-launcher.webp) |
| Private JetBrains Mono and Vazirmatn, 11 pt | ![More compact letters, with gaps within the word](images/terminal-sakura-bundled.webp) |
| Private DejaVu Sans Mono, 11 pt | ![The first three Persian letters join](images/terminal-sakura-mono.webp) |
| DejaVu Sans Mono, double-click on the number | ![Only 45 highlighted and copied](images/terminal-sakura-digits.webp) |

We used the [private Wayland display](#first-login-guide), a temporary home with Fedora’s Bash startup files, and the four Fedora RPMs checked against the metadata and signing key. We copied no files into the account or package database of the installed VM. An early fixture omitted VTE’s `/usr/libexec/vte-urlencode-cwd` helper and lost the window while opening a second tab. We repeated with the helper at the packaged path. The development root also contained unowned GVfs files that started `gvfsd` and `gvfsd-metadata`. We hid those executables, GIO modules and D-Bus activation files for this comparison. GVfs is absent from the installer lock. The process names and counts returned to their starting values after closing the terminal in the corrected fixture.

**New tabs.** We used **Super+D** to launch Sakura, then tried a private data directory for the bundled fonts. Restoring `XDG_DATA_HOME` in the initial `-e` command worked only in that tab. **Ctrl+Shift+T** opened another Bash with `/usr/libexec/korsi/assets` as its data directory. Twelve of 19 `fc-match` results changed in each language. This could direct other applications’ files to a location the user cannot write.

For the remaining experiments, a private `FONTCONFIG_FILE` included Fedora’s configuration and one extra font directory. A temporary `SHELL` script cleared that override and started the usual Bash on both tabs. All 19 matches returned in both shells, and the first six sample lines matched across tabs for each font and locale. The saved `Open Sans 15` preference, Niri configuration and RPM database retained their digests. This is a test setup. It assumes Bash and an initially unset `FONTCONFIG_FILE`. A custom `shell_path` or login shell needs separate handling.

**Selection and editing.** We ran the [selection exercise](#persian-terminal-selection) twice in each locale with each font request. The isolated word, mixed-line word and digits matched all 36 times in a separate Qt client and again when pasted back into the waiting terminal. With the bundled fonts, selecting the word changed pixels up to two pixels beyond the last cell. The digits stayed within the two expected cells for every font. We repeated the [Bash edits](#editing-persian-in-bash) with private DejaVu Sans Mono at 121 columns × 40 rows. We verified eight inputs of 19 or 130 UTF-8 bytes, 24 copies and 96 cursor positions. The edited and reference images differed only at the cursor. The wrapped word copied as part of one logical line.

We verified the signatures of the four Sakura packages and the separate DejaVu Sans Mono RPM, then checked 147 staged regular files against their digests. The pictures show a test with those font files in a private directory. Installing the font RPM system-wide has [different consequences](#terminal-font-fallback). This test had no system bus; Niri reported the absent login and locale services. It did not test an installed session, accessibility tools or other shells. Foot remains the default.

### First login guide

The [host guide](../iso/README.md#first-login-guide) uses local text. The [window tests](../tests/installation_window.py) confirmed that the standalone mode opened without a file watcher or VM connection. During progress monitoring it appeared only after the simulated host verdict and disappeared when we replaced the log with another guest's output. The [Qt tests](../tests/tst_installprogress.qml) cover literal commands, mirrored alignment, both languages and reaching the exit instructions at 380 × 350. The first scroll test ran before the Persian layout settled; waiting for Qt's layout pass fixed the test. All 21 installer Qt checks passed on Fedora Qt 6.11.2 at 100%, 125%, 150% and 200%. Both guide images are captures of the 720 × 760 standalone window on Qt 6.9.3.

**Working through the instructions.** We verified the ISO manifest digests for eight RPMs: Korsi, its Quickshell runtime, Niri, Fuzzel, Foot, XKB data, the Persian language pack and time zone data. We compared the relevant files with the Fedora test root, overlaid the signed dev.3 Korsi files read-only and used a temporary home with no external network. The outer Niri ran inside a private Weston display. We set `mod-key-nested "Super"` in a disposable copy of Fedora’s default configuration to reproduce the console session’s modifier. This test starts Niri directly and skips firmware, login, `niri-session`, logind and the installed system's graphics stack.

**Super+D**, `foot` and **Enter** opened Foot. `korsi` opened Lahaf Studio. `korsi setup` opened Welcome; **Ctrl+L** saved the Persian preference and changed the window title to `ابزارهای کرسی · خوش آمدید`. We then started `korsi session` from the same terminal, checked the shell connection and opened a test terminal on the inner compositor. After **Alt+Shift+Space**, Niri reported Persian. The US key positions **S G H L** produced `سلام` in a file read back from that terminal. We restored English, confirmed **Alt+Shift+E** and **Super+Shift+E** with **Enter** in their respective sessions, and checked that the temporary Korsi session directory was removed. The outer configuration and RPM database kept their original digests.

### Installed guest checks

The [first-boot procedure](../iso/README.md#measure-the-installed-guest) covers two separate boundaries. The host checks the drives QEMU actually opened while the guest CPUs are stopped. After login the guest compares the RPM database with the inventory from the build and checks the account, firmware, network interfaces, disk identities and mounted filesystems. The standalone storage sampler also works with other layouts.

The 38 installer tests passed on the development host and in an isolated Fedora 45 root. The new tests include an extra ISO, a missing disk, a discard, a reversed disk identity, an extra interface, an unexpected mount, a changed RPM epoch and duplicate package records. Against the read-only Fedora desktop test root, the inventory check matched an independent sort of 504 RPM records, rejected the installer’s 494-package digest and left the RPM database unchanged. See the [first disk boot](#first-disk-boot) for the actual installed guest.

**Settings recovery in isolation.** We overlaid the trial’s signed dev.3 application and runtime files read-only in that disconnected Fedora root. We called the [optional recovery check](../iso/README.md#measure-the-installed-guest) directly, separately from the UEFI test. Both runs restored Canvas, the named copy `کرسی۱` and the Lahaf Studio dock pin after truncating only the temporary test files. Each restored file and its recovery point matched the original backup byte for byte. We checked the three results through Korsi’s command line as well. The separate home’s original settings, Niri configuration, personal file and the RPM database were unchanged. Both temporary test homes were removed.

### SELinux after login

The [Kickstart](../iso/kickstart.ks) requests `selinux --enforcing`. Fedora’s [release test](https://fedoraproject.org/wiki/QA:Testcase_base_selinux) also checks the mode after boot. The [3.11 utility](https://github.com/SELinuxProject/selinux/blob/3.11/libselinux/utils/getenforce.c) can exit successfully with `Disabled`, `Permissive` or `Enforcing`. Our original `--first-boot` never queried the mode. We now require a successful `/usr/bin/getenforce` and exactly one complete `Enforcing` line before checking packages, storage, services or settings recovery. The check changes no policy.

We verified the Fedora signatures and media digests of `libselinux-utils` and `libselinux` 3.11-5.fc45 and matched the executable and library in the disconnected Fedora root to their RPM file digests. Without a mounted SELinux filesystem, the actual tool returned `Disabled` with exit status 0. The revised sampler rejected it on simulated VM devices, before the inventory or storage queries. The RPM database stayed unchanged. Tests also cover permissive mode, incomplete, repeated and conflicting lines, a missing utility, a timeout and a failed command that printed `Enforcing`.

We checked the original five saved boot logs and replayed one `Enforcing` result per boot through the new check with simulated devices. All passed. Four of those boots needed manual recovery. This tests the mode after login only. A fresh boot with the revised sampler remains a separate test.

### Running kernel

**31 December 2026 · inventory check and replay.** The [first-boot check](../iso/README.md#measure-the-installed-guest) used to print any running kernel release even when it differed from the installed kernel. It now compares the release with the RPM rows after verifying their digest. We checked the five locked Fedora kernel RPMs against their signatures and the installer inventory. `kernel` is the metapackage. The other four packages each provide a corresponding `*-uname-r` value of `7.2.11-300.fc45.x86_64`. The installer kernel has the same release. The optical-drive check and the [installed mounts](#verifying-the-home-mount) remain necessary.

We replayed the version from each of the five earlier boot logs with the 494-package list and simulated lab devices. All matched. An incorrect running release failed before the storage query. Tests also reject missing, duplicate, renamed, wrong-architecture and mismatched module records even when the test digest matches those records. RPM epochs remain part of the digest; the kernel release contains only the version, release and architecture.

In the disconnected 504-package Fedora test root we checked `rpm -q --provides` for each of the four packages. The actual RPM 6.1.0 inventory matched the independently sorted digest twice with the recorded release. The previous kernel version and the 494-package digest each failed. The RPM database stayed byte-identical. This was a read-only test with a supplied version. First boot of the fresh installation is still pending.

### Verifying the home mount

When `/home` is missing, [`findmnt --target /home`](https://github.com/util-linux/util-linux/blob/v2.42.4/misc-utils/findmnt.8.adoc#L176-L177) can return the parent `/`. Both subvolumes in this installation use `/dev/vda3`. The previous first-boot check allowed either mountpoint for `/home`, so the device and type could match even after a mount failure. All four recovered or unattended boots had separate evidence of a mounted `/home`.

The [first-boot check](../iso/measure.py) now requires the precise mountpoint and `FSROOT` for each path. It still uses `--nofsroot` to keep subvolume suffixes out of the device name for size accounting. On the installed guest the filesystem roots were `/root` at `/` and `/home` at `/home`. The ext4 and FAT mounts must each expose the whole filesystem.

We matched Fedora’s `findmnt` and `libmount` against the verified `util-linux-core` and `libmount` 2.42.4 RPMs. In the disconnected Fedora root we supplied seven synthetic kernel mount tables to `findmnt --kernel --tab-file`. The original check accepted all seven. The revised check accepted the measured layout and rejected a missing home mount, the root subvolume mounted twice, swapped subvolumes and a subtree at each of `/boot`, `/home` and `/boot/efi`. Standalone `--storage` still permitted all seven. These tests check parsing. Separately, replaying the captured mount identities with the first reading’s byte counts reproduced **1,019,899,904 bytes**. A live rerun of the new sampler is pending.

### Unselected disk after login

**31 December 2026 · saved boot and simulated devices.** Previously, the guest accepted the right disk serial even when we simulated an additional mount and earlier writes. The [first-boot check](../iso/measure.py) now requires the 512 MiB GPT disk `vdb` and just one 256 MiB ext4 partition at sector 2048, `vdb1`, labeled `KORSI_KEEP`. Neither may be mounted. The disk sequence number must match both records and remain stable during the check. We request [all mountpoints](https://github.com/util-linux/util-linux/blob/v2.42.4/misc-utils/lsblk.8.adoc#L32) and restrict property lookup to udev. The sampler never mounts the volume or reads its files.

The [kernel statistics](https://docs.kernel.org/block/stat.html) must contain all 17 counters. For both writes and discards we check requests, merges, sectors and wait time. An outstanding I/O request stops the check because it may finish after the sample. Ordinary completed reads are expected. This snapshot covers the current disk instance and the mounts visible to the sampler. Only the host can verify the original image’s entire contents after shutdown.

We replayed the [fifth boot](#fifth-disk-boot) with its recorded `lsblk` tree, disk sequence and counters, including 113 reads. The earlier capture omitted the partition offset. We obtained that separately from the stopped guest’s hash-verified GPT. We supplied the recorded kernel, inventory and storage readings on simulated sysfs. The original passed, 39 changes failed, and restoring the inputs passed again.

We verified Fedora’s `util-linux`, `util-linux-core` 2.42.4 and `systemd-udev` 262 RPMs. The signed `lsblk`, `findmnt` and persistent storage rules matched both the isolated root and the earlier guest. In a private namespace without VM devices, the real `lsblk` read synthetic sysfs, filesystem properties and mount tables via `--sysroot` and `--properties-by file`. Three valid cases passed. Seventeen changes failed, including single and multiple mounts on the disk or partition, a shifted partition and nonzero counters. The production `udev` command rejected absent properties. The Fedora RPM database stayed unchanged. Running the new check inside the freshly installed VM remains pending.

### First disk boot

**30 December 2026 · recovered after emergency mode.** QEMU 8.2.2 started the installed disk with its saved UEFI variables, two virtual CPUs, 2,048 MiB, multi-threaded TCG, a normal clock and GTK with VirGL on private Xvfb. The two-CPU host had no KVM and limited the guest scope to 128% of one CPU. Before firmware execution we checked both disk attachments, the absence of the ISO and all ten zero write and discard counters. Linux `7.2.11-300.fc45.x86_64` booted from the target, mounted its Btrfs root and loaded SELinux policy.

**Device timeouts.** The guest journal showed four device timeouts at 184.8–185.7 seconds and emergency mode at 188.0 seconds. `/home`, `/boot`, `/boot/efi` and zram were affected. The root account was locked. At the explicit **Press Enter to continue** prompt we pressed Enter once. The installed system’s udev service started at 293.6 seconds. All three mounts succeeded by 327.7 seconds; zram activated too. We changed no UUID, mount option, boot parameter or account. Systemd reported a 45-second default device timeout. Its 418.493-second total included recovery and manual input. This is a failed unattended startup. The cause still needs a controlled repeat.

**Checking the record.** The [boot report](../iso/README.md#check-a-boot-log) found four timeouts, nine dependency failures and emergency mode both before continuing and at the first serial login prompt. Only the second report showed all three mounts and the prompt. An initial parser missed two mount messages after a cursor redraw. We checked the corrected counts against the original escape sequences. The reports were unchanged after sign-in. SHA-256 of the 98,676-byte prefix before continuing: `08bd266116d6cf959a11e90e8764ec2a598f9b2e63a268d98797eb4832161d86`. Through the first login prompt: 112,143 bytes, `75b299e06e5a56c3088d3417b9b3904deed64dcad5e9a3a20ca5360b37648d47`.

**Separate early warning.** `dracut-crypt-generator` exited with status 2 before the root mount. We compared the generator, libraries and utility with signed `dracut-111-4.fc45` records. In a disconnected namespace with Fedora’s shell and the guest kernel command line, the generator failed on the top-level `return` at line 28 when `/etc/crypttab` was absent and succeeded with an empty file. A temporary copy with [the upstream change](https://github.com/dracut-ng/dracut/commit/fbb7270edcf9fbc1c60959dc35e532dfe5c382b8) succeeded in both cases. See [the Arch report](https://github.com/dracut-ng/dracut/issues/2490). The guest and RPMs remain unchanged. This reproduction does not explain the later device timeouts or test encrypted storage.

**After serial login.** We signed in as the local administrator, loaded `qemu_fw_cfg` with `sudo`, and compared the sampler with the host (`c4bd0830e625e22c804b3764ed2a74ae4feef5d8bba466143139e82f1a59a06c`). Running `--first-boot` with `--check-recovery` as the regular user verified UEFI, wheel membership, loopback only, no optical drive, both disk identities, all 494 installed RPM records and their inventory digest. The installed Korsi tools restored Canvas, `کرسی۱` and the dock pins in a temporary home. The user’s own Korsi configuration directory remained absent. SELinux was enforcing. `systemctl is-system-running` reported `running` after recovery.

| Filesystem | Mounts | Used bytes, first reading |
| --- | --- | ---: |
| `/dev/vda3` Btrfs | `/`, `/home` | 917,868,544 |
| `/dev/vda2` ext4 | `/boot` | 93,736,960 |
| `/dev/vda1` FAT | `/boot/efi` | 8,294,400 |
| **Count each device once** | | **1,019,899,904** |

`df -B1` and `lsblk` confirmed the allocation and mount layout. The preservation disk was unmounted. Btrfs uses zstd compression. These figures describe this installed VM before desktop use. Compare with the distinct [package and image sizes](#image-and-package-measurements).

### Repeat disk boot

**Second detached start · recovered again.** We checked the saved disk and UEFI hashes and repeated the [first configuration](#first-disk-boot) with a CPU quota of 188% instead of 128%. Both disks had zero writes and discards at the firmware check. No input preceded emergency mode. The same early dracut warning appeared. The [boot report](../iso/README.md#check-a-boot-log) counted three timeouts and seven dependency failures. The installed udev service became active at 151.7 seconds and zram at 156.1. The journal reported emergency mode at 167.2 seconds.

| UUID-backed device | Timeout in journal | Active by systemd monotonic timestamp | Mount after recovery |
| --- | ---: | ---: | ---: |
| `vda1` | 166.005 s | 181.430 s | `/boot/efi` at 259.294 s |
| `vda2` | 166.245 s | 179.648 s | `/boot` at 256.960 s |
| `vda3` | 166.213 s | 186.231 s | `/home` at 249.884 s |

We compared `ActiveEnterTimestampMonotonic` for each `/dev/disk/by-uuid` unit with its underlying device unit. All three pairs agreed within one millisecond. `JobRunningTimeoutUSec` was 45 seconds for each. The devices became active before the emergency shell exited at 245.7 seconds following one Enter. The serial stream lacked the usual systemd mount messages after continuing, so `mounts_seen` was empty. The journal, `findmnt`, `lsblk` and the active mount units agreed on all three mounts. The [local getty](#local-console-login) started at 284.0 seconds, the multi-user target at 297.7. Both VGA and serial showed a login prompt. No manual service start was needed this time.

After signing in on serial we checked the original Niri configuration, SELinux enforcing, loopback only and the 494-package inventory digest. One diagnostic mistyped RPM’s format string with double percent signs. We discarded those errors and repeated the [inventory command](../iso/README.md#boot-with-the-iso-detached) successfully. The system reported `running`. The serial helper lost the connection during shutdown before it could confirm another prompt. The independent harness confirmed a clean poweroff after 532 host seconds. The kernel reported power down, QEMU exited successfully, `qemu-img check` passed and the preservation disk was unchanged.

SHA-256: first emergency prompt `8f67f30fffa7df766fe0bf98d1b82838e81579727b74bdccb4fa432e2ca27fa1`, first serial login `51725132d53826dccc2c0e6900c2610a37d2055ce0ee25b03264118e7ef6a6a8`, full 146,780-byte second log `55c806a8b3526ac72ef5eb8c90bb32952cc5cba7db07e6dbe86ef0ad855c76e1`. Both earlier prefixes matched the complete log.

### Instruction-counted disk boot

**Third detached start · reached login without input.** We verified the second boot’s saved disks and UEFI variables, kept both virtual CPUs, 2,048 MiB, GTK/VirGL and the 188% quota, and selected `--icount`. QEMU 8.2.2 used single-threaded TCG, `shift=0,align=off,sleep=on` and `-rtc clock=vm`. The ISO was detached, all ten initial counters were zero and the kernel command line matched the second boot. Fedora’s device timeout remained 45 seconds. The local login had been [enabled manually on the first boot](#local-console-login).

Before sending any key we saved the [local login screen](images/guest-tty1.webp) and the first serial login prompt. The serial report showed `/boot`, `/home` and `/boot/efi`, zero device timeouts, zero dependency failures, no failed units and no emergency mode. The early dracut generator error remained. The first 93,348 bytes of the full log matched the saved prefix, SHA-256 `8b0bd03b9ef9a99dff359c5aac0d032a1bec33f205bef2727fc91ed8c2fe85d1`.

| Event | Guest monotonic seconds |
| --- | ---: |
| Installed udev started, zram device found | 16.855, 17.209 |
| `vda2`, `vda1`, `vda3` device units active | 18.419, 18.803, 18.925 |
| `/boot`, `/home`, `/boot/efi` mounted | 18.821, 19.034, 19.461 |
| tty1 and serial logins started | 23.996, 24.015 |
| Multi-user target reached | 24.021 |

The [instruction counter](https://github.com/qemu/qemu/blob/v8.2.2/docs/devel/tcg-icount.rst) changes both timekeeping and CPU scheduling. These are guest timestamps only. After serial authentication we verified UEFI, both disk identities, the mount layout, loopback only, SELinux enforcing, active zram, the 494-package digest, `rpm -V` for both Korsi packages and the original Niri configuration. The system reported `running` with no failed system or user units at that check. The original DNF timer remained enabled.

At the last counter check before poweroff, the target had 534 writes totaling 10,044,928 bytes. The other disk had zero writes and discards. The kernel powered down and QEMU exited successfully. The whole run, including login and checks, took 910 host seconds. The preservation hash matched and `qemu-img check` reported no errors, corruption or leaks. SHA-256 of the full 116,378-byte log: `5eaaec33d031e445e26081622e3c43d9953d2e072788205315356fb3ef139ec7`.

**Host check ordering.** An independent verifier acquired the guest lock before the harness printed the disk verdict. It refused the incomplete evidence. Repeating it after the harness exited passed. A regression using a real second lock handle reproduced the gap with a simulated QEMU exit. The [harness](../iso/vm_test.py) now holds the lock until the final disk checks and flushed verdict are complete. The regression checks both points and subsequent lock release.

### Fourth disk boot

**Normal-clock startup failed again.** We compared the complete launch command with the [second boot](#repeat-disk-boot), verified the saved third-boot disks and UEFI variables and kept builds, graphical tests and other guests off this host until the first prompt. QEMU started with no ISO, no network and zero write and discard counters. The same three devices timed out. The seven dependency failures also matched. The early dracut warning remained. The VGA screen showed kernel messages while the serial console asked for Enter. We saved both before sending any input.

| UUID device | Job timed out | Device active | Mount verified after recovery |
| --- | ---: | ---: | ---: |
| `vda1` | 164.288 s | 174.036 s | `/boot/efi` at 260.709 s |
| `vda2` | 164.345 s | 175.451 s | `/boot` at 259.108 s |
| `vda3` | 164.008 s | 183.170 s | `/home` at 255.659 s |

Guest monotonic times: systemd switched root at 95.939 s. The installed udev service started at 149.909 s; the zram device appeared at 154.397 s. All three UUID units had a 45-second timeout and became active within one millisecond of their underlying devices. Emergency mode began at 165.342 s. The journal’s `Startup finished` at 182.569 s was **during emergency mode**. One Enter at the recovery prompt led to the emergency shell stopping at 252.724 s. The two login services started at 285.803 and 286.623 s and the multi-user target was reached at 305.708 s.

The [boot report](../iso/README.md#check-a-boot-log) preserved the errors through login. As on attempt two, there were no standard mount status lines on serial. We verified the mounts separately with the journal, `findmnt`, `lsblk` and active systemd units. The recovered [tty1 image](images/guest-tty1.webp) was byte-identical to the third run’s unattended screen. The system reported `running`, no failed system or user units, SELinux enforcing, active zram, only loopback and the original Niri configuration. The inventory digest of 494 packages and both Korsi RPMs passed verification.

At the last counter check before shutdown the target had received 2,390 writes totaling 23,803,392 bytes. The preservation disk had no writes or discards. The guest powered down cleanly after 566 host seconds including recovery and testing. After QEMU exited, the preservation hash, previous serial logs and `qemu-img check` passed. Both saved prefixes matched the complete log.

| Fourth serial record | Bytes | SHA-256 |
| --- | ---: | --- |
| Before continuing | 97,554 | `8b0baab15bdcfb18ae26faabaea4dbc0f22a447c56e61e31434d676689178699` |
| First login prompt | 99,947 | `b14d0bc4bef0f815bfec088171b552b57a31736ed0941e48187c34b45290f1da` |
| Complete | 129,654 | `7af92147715328789bfc78644c93a0f31fb6166573d9a956aa3cb07e1feed274` |

### Checking TCG threads

The [third boot](#instruction-counted-disk-boot) changed both scheduling and timekeeping. The [comparison command](../iso/README.md#check-a-boot-log) can now change just `tcg,thread=multi` to `tcg,thread=single`. We compared the generated QEMU arguments for the fourth boot’s settings, including two virtual CPUs, unchanged RTC defaults, detached ISO, sampler, GTK and VirGL. This was the only argument that changed. All twelve previous launch combinations we checked (live or installed, VirGL on or off, three acceleration and clock combinations) kept their exact arguments.

For TCG disk boots the host asks QEMU for [`query-cpus-fast`](https://github.com/qemu/qemu/blob/v8.2.2/qapi/machine.json#L74-L129) while the VM is paused. Each CPU’s top-level `thread-id` identifies its host worker. The nested `props.thread-id` describes the guest topology. In a real instruction-counted QEMU 8.2.2 installer session, CPUs 0 and 1 shared one positive host thread ID and both nested IDs were zero. We replayed that reply against the new check. It passed for one worker and failed for two. Simulated prelaunch tests covered both modes, missing and duplicate CPUs, invalid IDs and the wrong number of threads. None of the rejected replies led to `cont`. Booting the installed disk under this check is a separate test.

### Fifth disk boot

**31 December 2026 · single-threaded TCG, normal clock.** QEMU confirmed two virtual CPUs on one host worker before firmware started. We kept the [fourth boot](#fourth-disk-boot) settings, including the 188% CPU quota, 2,048 MiB, GTK/VirGL, no network or ISO, and the kernel command line. The current read-only sampler replaced the previous version. Neither instruction counting nor a VM clock override was present. All initial disk counters were zero. We saved both consoles before input.

| Device | Job timed out | Device unit active | After recovery |
| --- | ---: | ---: | --- |
| `vda1` UUID | 212.508 s | 329.129 s | `/boot/efi` mounted at 353.540 s |
| `vda2` UUID | 213.147 s | 328.639 s | `/boot` mounted at 347.743 s |
| `vda3` UUID | 213.079 s | 343.298 s | `/home` mounted at 350.038 s |
| `zram0` | 212.960 s | 313.128 s | Swap added at 324.095 s |

These are guest monotonic timestamps. Systemd switched root at 138.748 s. Emergency mode began at 215.473 s with four device timeouts and nine dependency failures. The installed udev service became active at 250.366 s, after the timeouts. The UUID device units had a 45-second timeout and became active 115.492–130.220 seconds late. The early dracut warning remained. The journal reported `Startup finished` at 312.632 s while still in emergency mode. After one Enter, the emergency shell stopped at 313.969 s. The tty1 and serial login services started at 420.990 and 422.944 s; multi-user followed at 455.156 s.

The journal also showed `systemd-resolved` timing out and failing to start at 247.570 s. It restarted once and reached running at 267.144 s. Serial showed the failed start in a kernel audit record and had no `[FAILED]` line. Kernel messages obscured the first password prompt. We let that login expire and authenticated at a clean prompt. No system or user units remained failed at inspection. The original DNF timer was still enabled and waiting.

Serial omitted the usual mount messages. The journal, active units, `lsblk`, `findmnt` and the [stricter first-boot check](#verifying-the-home-mount) agreed. The sampler digest matched the host. The shared Btrfs filesystem used 920,592,384 bytes, ext4 93,736,960 and FAT 8,294,400, totaling **1,022,623,744 bytes** on this previously used guest. We verified UEFI, the local administrator, loopback only, SELinux enforcing, active zram, the original Niri configuration, the exact 494 packages and both Korsi RPMs.

The final pre-shutdown check recorded 3,357 target writes totaling 30,672,384 bytes. The other disk had zero writes and discards. Poweroff was clean after 886 host seconds including recovery and testing. After lock release we checked the original installation record, all five boot logs, both new prefixes, the preservation hash and `qemu-img check`. No corruption, leaks or check errors were reported.

| Fifth serial record | Bytes | SHA-256 |
| --- | ---: | --- |
| Before continuing | 101,235 | `cfac9aea4bda23fe7bb1e3458ec22ce012fc758e912f6c3e6fea821e4eae26ae` |
| First login prompt | 104,166 | `78a9cc960e496a0846cdb73ad068d2e117c43e298f45edac2112eb993f740a79` |
| Complete | 144,353 | `157bae56a0615c2bf95aff946174210daa8dc82018c360026c8ccffcab85aa58` |

### Device startup after switching root

**31 December 2026 · five recorded boots of the original guest.** Linux saw `vda1`, `vda2` and `vda3` and mounted Btrfs before switching root on all five starts. On four of them, systemd later timed out waiting for devices on that same drive. We verified the five full log digests, matched eight saved excerpts to the logs and checked the order of kernel, systemd and journal messages. Times below are seconds on each guest’s monotonic clock.

| Boot | Kernel lists partitions | First Btrfs mount | `initrd-switch-root.service` stopped | Installed udev started | First device timeout | Emergency target | Disk units active | Swap added |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [1](#first-disk-boot) | 7.126 | 106.821 | 139.142 | 293.615 | 184.807 | 187.987 | unrecorded | 303.550 |
| [2](#repeat-disk-boot) | 4.564 | 84.107 | 120.362 | 151.700 | 166.005 | 167.243 | 179.648–186.231 | 161.060 |
| [3 · instruction-counted](#instruction-counted-disk-boot) | 1.491 | 9.685 | 14.041 | 16.855 | none | none | 18.419–18.925 | 17.704 |
| [4](#fourth-disk-boot) | 6.664 | 87.725 | 118.411 | 149.909 | 164.008 | 165.342 | 174.036–183.170 | 158.629 |
| [5 · one TCG worker](#fifth-disk-boot) | 7.726 | 128.623 | 166.803 | 250.366 | 212.508 | 215.473 | 328.639–343.298 | 324.095 |

The switch column is the serial **stopped** message, later than the journal’s **Switching root**. The next three columns come from the journal; we distinguished the earlier udev in the initramfs from the installed service. The ranges use `ActiveEnterTimestampMonotonic` for the three UUID units on boots 2, 4 and 5, and the three `dev-vda*.device` units on boot 3. On boots 4 and 5 we compared both sets: the largest difference was 3,946 µs. See the individual boot records for the later mount and login times. Boot 3 used a different clock and tests only functionality.

**Where the wait occurred.** The first timeout followed the stopped message by 45.597–45.705 seconds. All five guests reported a 45-second default. Systemd [times the running job](https://github.com/systemd/systemd/blob/v262/src/core/job.c#L1152-L1165); the console message does not give its start time. The [installed system can reprocess devices](https://github.com/systemd/systemd/blob/v262/src/core/device.c#L285-L309) that worked in the initramfs.

- On boots 1 and 5 the first timeout preceded the installed udev start by 108.808 and 37.858 seconds. On boot 1 the emergency target was reached before the console reported completion of static device nodes and the hardware database. The udev service started after manual intervention. Boots 2, 4 and 5 explicitly skipped the database rebuild under `ConditionNeedsUpdate=/etc` and still failed.
- On boots 2 and 4 udev started 14.305 and 14.100 seconds **before** the first timeout. Swap became available in that interval. All three UUID units became active too late. On boot 4, the underlying disk units entered active 24.128, 25.543 and 33.263 seconds after udev, respectively.

**Ordering.** We checked the signed Fedora `systemd` and `systemd-udev` 262-3 RPMs against the isolated root, including `systemctl`, eight service files and the trigger drop-in. `systemd-udevd` follows sysusers, hardware database update and static device node preparation. The [trigger service](https://github.com/systemd/systemd/blob/v262/units/systemd-udev-trigger.service#L13-L25) orders itself after the sockets and already prioritizes block devices. It can finish before udev is ready. On boots 4 and 5 it finished at 147.950 and 246.155 seconds. This sequence alone cannot tell how long a particular rule or worker took.

**Reproduction.** The new [guest timing command](../iso/README.md#compare-device-startup) queries five properties in one `systemctl show` invocation. Unit transitions can change during collection. It omits journal content and additional unit properties. We checked the real host manager (systemd 255), then used Fedora’s `systemctl` 262 with a simulated manager on a private D-Bus in an isolated Fedora root. Each case read all 18 units. Recorded node times from boots 3, 4 and 5, a simulated restart and an absent device produced the expected signed differences or `null`. An unexpected unit and a future timestamp each gave exit 1 and empty stdout. The root’s package database stayed unchanged. The new command still needs a live guest test.

### Boot report in Forma

Both examples show a serial login prompt. The [third boot](#instruction-counted-disk-boot) reached it without input. The [fifth](#fifth-disk-boot) required recovery. The [host window](../iso/README.md#check-a-boot-log) keeps the earlier interruption in the heading. The dracut warning appeared on every boot. Check the VM display for a local login prompt separately.

| Third boot · English | راه‌اندازی سوم · فارسی |
| :---: | :---: |
| [![Serial prompt, three mount messages and the dracut warning](images/boot-prompt-en.webp)](images/boot-prompt-en.webp) | [![درخواست ورود در کنسول سریال و سه پیام اتصال](images/boot-prompt-fa.webp)](images/boot-prompt-fa.webp) |
| **Fifth boot · English** | **راه‌اندازی پنجم · فارسی** |
| [![Emergency mode, four device timeouts, one failed start in audit and a later serial prompt](images/boot-emergency-en.webp)](images/boot-emergency-en.webp) | [![حالت اضطراری، پایان مهلت انتظار برای چهار دستگاه و درخواست ورود پس از وقفه](images/boot-emergency-fa.webp)](images/boot-emergency-fa.webp) |

We verified the five saved log hashes before and after replay. The window input matched the CLI for every log. The last byte of the first prompt fell at 112,143, 101,273, 93,348, 99,947 and 104,166 respectively. Withholding that byte cleared just the prompt flag. Appending a simulated username, a kernel panic and 1 MiB of session text after each prompt left the result unchanged. Empty and incomplete logs showed no success message. Tests also covered a prompt exactly at the limit, excess input, missing files, directories, FIFOs and symlinks.

We checked each report at 680 × 680, 640 × 480 and 380 × 350 in both languages, starting once in each locale. All five fit at 680 × 680. In the smaller windows the heading and instructions stayed in view and Page Down reached the final note. The [AT-SPI check](#installer-accessibility) now verifies 27 announcements, including the English emergency warning on opening and its Persian translation after **Ctrl+L**. The focus stayed on **Close**. A later log write produced no announcement. These tests cover the host UI; screen-reader speech and the guest’s accessibility remain unverified.

### Local console login

**A serial prompt masked a missing local login.** On the recovered VM, `serial-getty@ttyS0.service` was active and enabled at runtime. The [systemd generator](https://github.com/systemd/systemd/blob/v262/man/systemd-getty-generator.xml) can provide this from `console=ttyS0`. `getty@tty1.service` was installed but inactive and disabled. Fedora’s `90-default.preset` enables `kmsconvt@.service` and disables `getty@.service`. The 494-package VM has no `kmsconvt@tty1.service`, `autovt@tty2.service` or display manager. The guest’s preset, system manager configuration, getty target and both getty templates matched signed `redhat-systemd-presets-common-102-3.fc45` and `systemd-262-3.fc45` file digests.

**Test on the installed machine.** Starting `getty@tty1.service` once produced a local password prompt. We authenticated and `loginctl` showed a user session on seat0, tty1, alongside the serial login. We then enabled the same instance on this disposable guest for the next boot. `systemctl is-enabled` returned `enabled`. Both `/etc/systemd/system/getty.target.wants/getty@tty1.service` and `/etc/systemd/system/autovt@tty1.service` pointed to `/usr/lib/systemd/system/getty@.service`. The signed Fedora presets remained untouched.

**Test of future installations.** Both [Kickstart choices](../iso/kickstart.ks) now request the instance through `services --enabled=getty@tty1.service`. Anaconda configures services before `%post`. After comparing the RPM inventory, the script requires successful [offline `systemctl is-enabled`](https://github.com/systemd/systemd/blob/v262/man/systemctl.xml) output of exactly `enabled` from the target root. Tests rejected a disabled or missing unit, a runtime-only link, a static unit and a failed command even when it printed `enabled`. This check says how the target will start a login. It cannot establish that the boot will reach it.

**Fedora installer runtime.** We generated both variants with a reduced repository fixture. In the pinned, disconnected stage2, Fedora’s F45 parser found the same single enabled service, locked root, no preset user or partition and two scripts for `korsi.ks` or three for `forma.ks`. Bash parsed all scripts. Anaconda’s `ConfigureServicesTask` called systemd 262 twice per temporary root with the parsed service list. Both roots gained exactly the same two links as the running VM, and the new check passed twice. The check failed on the original disabled root and after disabling the service. The isolated runtime lacked a system bus; `systemctl --root` uses files directly.

Two assumptions in the initial test were wrong. Enabling this instance created `autovt@tty1.service`, not the uninstantiated alias. Applying Fedora’s preset to the instance left the links enabled; applying it to the **template** `getty@.service` removed both. We repeated the test including the signed `getty.target` file. A complete new installation using the updated Kickstart is still pending.

### Offline metadata refresh

The [first guest](#nested-korsi-in-the-installed-vm) showed why a disconnected install needs a check after login. Fedora’s signed `90-default.preset` enables `dnf-makecache.timer`. We compared the running timer and service, and their two `dnf5-` aliases, with the signed `dnf5-5.4.6.0-3.fc45` RPM. All four matched. The timer specifies 10 minutes from boot, three hours from service inactivity and up to 60 minutes of random delay. The service requires AC power, orders itself after `network-online.target` and runs [`dnf5 makecache`](https://github.com/rpm-software-management/dnf5/blob/main/doc/commands/makecache.8.rst). The [systemd target](https://github.com/systemd/systemd/blob/v262/man/systemd.special.xml#L568-L598) does not track connectivity after startup.

**New installs.** Both generated [Kickstarts](../iso/kickstart.ks) disable just that timer and enable tty1. They leave the Fedora preset, package signatures, repositories and manual commands alone. Anaconda tolerates a failed disable operation, so the post-install script requires the target to report `disabled` with status 1 before it prints the inventory marker. A masked unit also returns 1. Checking the output separately catches that case. A missing unit returned `not-found` and 4. Querying the alias returned `alias` and 0.

**Reproduction.** With the same signed Fedora unit files in two disposable roots, we applied the preset to enable the timer. Fedora’s disconnected installer parsed both Kickstarts. Its `ConfigureServicesTask` ran twice per root and left only the two [local login links](#local-console-login) each time. The actual post-install service checks passed. Enabling, masking, reapplying the preset or removing the timer blocked verification. Disabling it again restored the expected result. See [how to opt in](../iso/README.md#choose-when-to-refresh-metadata). A complete installation and timed observation on a new guest remain open.

### Checking services after login

The [optional `--check-services` test](../iso/README.md#measure-the-installed-guest) reads [systemd’s installation and runtime properties](https://github.com/systemd/systemd/blob/v262/man/org.freedesktop.systemd1.xml#L2735-L2768) in one `systemctl show` call. All three units must be loaded. The tty1 instance and firewalld must be `enabled, active, running` and the DNF timer `disabled, inactive, dead`. A disabled timer can still be running. A successful query can also report a missing unit. Neither case passes.

We captured the original two-unit output on the [fourth boot](#fourth-disk-boot) with systemd 262. That earlier check accepted the tty1 state and rejected the original timer (`enabled, active, waiting`). On the development host systemd 255 returned status zero for a missing timer. A separate disabled timer showed the expected inactive properties. Substituting only its name in a copy of that output exercised the positive parser case. No services were changed. [Unit tests](../tests/installer.py) covered reordered records, missing and repeated fields, incorrect unit names, runtime-only enablement, masked units, failed commands and stopping before settings recovery. A positive check with the new Kickstarts still requires a fresh installation.

### Firewalld after login

Only boots one and three showed a firewalld start message before the serial prompt. Fedora’s `firewalld-2.5.2-1.fc45` unit runs with `--nofork`. The service can be active while the daemon is [still starting up](https://github.com/firewalld/firewalld/blob/v2.5.2/src/firewall/server/firewalld.py#L65-L99). We checked 11 signed RPMs and matched 23 files, including the unit, preset, bus clients, authorization code and Fedora’s basic release identity.

**Why avoid the state query?** On a private system bus in disconnected Fedora, we used the packaged `Get` method with an offline object and a simulated PolicyKit authority. The authority allowed general information and refused configuration access. `busctl` sent `Properties.Get` with auto-start and interactive authorization both off. The [implicit permission check](https://github.com/firewalld/firewalld/blob/v2.5.2/src/firewall/server/dbus.py#L20-L34) still requested `org.fedoraproject.FirewallD1.config` with [interaction allowed](https://github.com/firewalld/firewalld/blob/v2.5.2/src/firewall/server/decorators.py#L230-L243). `firewall-cmd --state` requested the same permission and returned 253. This experiment recorded authorization requests. It did not run a real firewall or display a password prompt.

**What the sampler checks.** After matching all three units, it asks the [bus itself for the owner’s process ID](https://dbus.freedesktop.org/doc/dbus-specification.html#bus-messages-get-connection-unix-process-id) and compares it with [systemd’s `MainPID`](https://github.com/systemd/systemd/blob/v262/man/org.freedesktop.systemd1.xml#L5140-L5146). The IDs stay out of the report. Fedora’s `systemctl` and `busctl` passed twice with simulated units and a real private bus registration. Both runs rejected a different owner, missing owner, zero PID, disabled or failed firewalld, active timer and wrong unit name. The sampler sent no calls to the test firewall or authorization service. This checks registration only. A daemon with a [failed configuration](https://github.com/firewalld/firewalld/blob/v2.5.2/src/firewall/core/fw.py#L720-L750) may still own its name. Live filtering and the new guest’s first login remain unverified.

### Incoming SSH on fresh installations

The 494 packages include `openssh` and `openssh-clients` 10.5p1-1.fc45. The image omits `openssh-server`. Allowing a service through a firewall and running a server are separate choices. We tested the configuration that the [installer](../iso/kickstart.ks) writes to a fresh target. The trial VM has no network adapter.

**Default behavior.** We checked 423 files against seven signed RPMs and used the installer’s own F45 parser, `FirewallModule` and `ConfigureFirewallTask`. Fedora’s basic release has no `VARIANT_ID`. The `firewalld` 2.5.2 post-transaction script selected the standard configuration and server authorization policy. The `public` zone already listed `ssh`, `mdns` and `dhcpv6-client`. [Anaconda explicitly requests SSH](https://github.com/rhinstaller/anaconda/blob/9be834bf2500afddedee3f8f4b3496a474241c32/pyanaconda/modules/network/firewall/installation.py#L80-L96) unless the Kickstart removes it.

**Temporary targets.** We applied the preset, disabled the unit and ran the installer task twice on each disconnected target. The original `korsi.ks` and `forma.ks` both left all three services allowed. Changing only the firewall directive to `firewall --enabled --remove-service=ssh` in temporary copies removed exactly the `ssh` XML line. Both retained forwarding, mDNS, the DHCPv6 client, an empty explicit port list and the two firewalld enablement links. We then generated both new Kickstarts with the complete package list. Their media checks matched the original scripts byte for byte.

**Failure checks.** Each generated post-install script now requires persistent firewalld enablement, successful `firewall-offline-cmd --check-config` and an SSH query that prints `no` and exits 1 in the default zone. An error can also return 1. We ran the service checks on both targets, restored the original zone, broke a zone file and disabled the unit in separate runs. Each change blocked `KORSI_INSTALLATION_VERIFIED`. Restoring the expected files and unit let both scripts pass again. The [regression tests](../tests/installer.py) also reject contradictory command output and exit status.

**With the RPM inventory.** We repeated the checksum and two signature checks from each generated `%pre` and built two temporary RPM databases from the same 494 RPMs. Both passed `rpmdb --verifydb`. For each `%post`, only the console path was redirected. Both clean targets passed before and after the three negative tests. Removing Korsi from each temporary database separately stopped verification at the inventory comparison. The original fixture’s database kept its SHA-256. This test uses [RPM’s database-only mode](https://rpm.org/docs/latest/man/rpm.8.html) and exercises the comparison without installing the payload.

The isolated installer logged an unavailable system bus. We verified the saved configuration directly. The [first-login check](#firewalld-after-login) covers a running unit and bus registration. Live packet filtering and a full installation of the revised image remain open. [Comparison with Parch, openSUSE and Ubuntu](installation-plan.md#5g34-decide-whether-to-allow-incoming-ssh)

### Installed desktop

We tested the [first-login instructions](../iso/README.md#first-login-guide) on the [recovered VM](#first-disk-boot), with the ISO detached, SELinux enforcing, a serial shell for measurements and the local login on tty1. These are captures of the installed **0.6.0-dev.3** desktop RPMs. Lahaf Studio shows a simulated desktop inside its window. The guest still had only loopback and no physical battery.

| **Super+D** in Fedora Niri | **Lahaf Studio** after `korsi` in Foot |
| :---: | :---: |
| [![Fuzzel listing Foot and Korsi apps on the installed guest](images/guest-fuzzel.webp)](images/guest-fuzzel.webp) | [![Lahaf Studio appearance, wallpaper and layout controls inside Niri](images/guest-studio.webp)](images/guest-studio.webp) |
| **Essentials** after `korsi setup` | **Ctrl+L** · خوش آمدید |
| [![English Essentials setup on the installed guest](images/guest-essentials-en.webp)](images/guest-essentials-en.webp) | [![خوش‌آمدگویی فارسی و گزینه‌های مصرف داده در ماشین مجازی](images/guest-essentials-fa.webp)](images/guest-essentials-fa.webp) |

**Compositor.** `niri-session` started Fedora’s Niri 26.04 on `/dev/dri/card1` and `/dev/dri/renderD128`. It advertised Wayland and X11 sockets. We changed `Virtual-1` from the preferred 640 × 480 to 1024 × 768 at 60.004 Hz, scale 1, for the running session. The display used VirGL and software OpenGL on the host. QEMU’s monitor reported `no surface` after the driver took over. We captured just the guest display from the private GTK window and compared the decoded lossless WebP pixels with the original PNGs.

**Launch and language.** After dismissing Niri’s help, **Super+D** opened Fuzzel. We searched for `foot`, selected **Foot** with Enter and checked the focused app ID. Both `korsi` and `korsi setup` started from that terminal. We used **Super+F** to maximize each column and **Super+Q** to close it. Niri reported `org.korsi.Preview` and `org.korsi.Essentials`. **Ctrl+L** changed the same Essentials window to `ابزارهای کرسی · خوش آمدید` and the saved language to `fa`. The outer compositor still reported English (US), the console keymap stayed `us` and the system locale remained `en_US.UTF-8`. Both closes returned to the original Foot window. No mirror check or update was requested.

**Warnings.** Niri reported a denied power-key inhibitor. Foot used proportional Noto Sans and warned about the spacing. `fc-list :spacing=100 family` returned no fonts; the bundled JetBrains Mono was private to Korsi. See the [isolated font comparison](#application-menus). Qt reported a portal connection already associated with an application ID when opening Studio. The windows rendered; power controls, file choosers and a system font change remain untested here.

#### Nested Korsi in the installed VM

`korsi session` in Foot opened a second Niri compositor. At scale 1, its maximized window provided a 984 × 704 Wayland output at 60 Hz inside Fedora Niri. The inner compositor reported `korsi-wallpaper`, `korsi-dock` and `korsi-bar`. Quickshell reported `connected: true`. This is the installed VM’s live nested session. The terminal launching it remained open behind the window.

[![Korsi’s Fold wallpaper, bar, workspaces and dock in the installed guest](images/guest-korsi.webp)](images/guest-korsi.webp)

**Input.** We opened a test Foot process through the inner Niri socket and checked its focus. **Alt+Shift+Space** changed the layout index to 1 (Persian) and the bar showed FA. The outer compositor still reported only English (US). The physical US key positions **S G H L**, then Enter, produced exactly `سلام` in the temporary runtime directory. We checked the UTF-8 bytes against a separate host calculation. **Alt+Shift+Space** returned to layout 0 and EN. No changes to the outer keyboard configuration were needed.

**Leaving the session.** **Alt+Shift+E**, then **Enter**, closed the inner session. Its socket, temporary configuration, Quickshell and core process disappeared. The original Foot regained focus. We typed `exit` in Foot and used **Super+Shift+E**, then **Enter**, to close Fedora Niri. Its service exited successfully. The local console showed the signed-in shell. Typing `exit` there restored the login prompt. `loginctl` confirmed that the tty1 user session was gone. The Niri configuration still matched its original SHA-256, `993aa205ed47eada18b0ed85a8d4c7b31480c56c9d182840121943dd286ad080`.

**Failures after login.** The earlier `running` result described the system just after manual recovery. Checking both `systemctl --failed` and `systemctl --user --failed` before poweroff found three later failures:

- Fedora’s enabled `dnf-makecache.timer` triggered a metadata download at 22:29:46 UTC, after both idle samples. `dnf5 makecache` failed resolving Fedora’s metalinks on the disconnected guest. The timer runs independently of Essentials preferences. No package update was attempted.
- The user’s `xdg-document-portal.service` exited with status 21 during the nested launch. [Document portal 1.22.1](https://github.com/flatpak/xdg-desktop-portal/blob/1.22.1/document-portal/document-portal.c#L1748-L1760) uses 21 for an external FUSE unmount. Its [startup code](https://github.com/flatpak/xdg-desktop-portal/blob/1.22.1/document-portal/document-portal-fuse.c#L3644-L3664) can unmount an existing FUSE filesystem at `$XDG_RUNTIME_DIR/doc`. The two session buses shared that runtime directory. The journal alone cannot identify which process unmounted it.
- `xdg-desktop-portal-gtk.service` reported a broken display connection and exited with status 1 when we closed the outer compositor. This happened separately from the document mount failure. The desktop portal also logged a timeout contacting the secret service earlier in the session.

**Poweroff.** The last monitor check before shutdown showed 6,759 target writes (95,102,976 bytes), zero target discards and zero writes or discards on the preservation disk. We powered off from the authenticated serial session. QEMU exited successfully after 2,303 host seconds, including the earlier manual recovery and all desktop tests. The complete 249,882-byte log ended in `reboot: Power down` (SHA-256 `a3d4edb857ba49122efc148900bcde78e12099af859acab0250c6de9e3e0d66f`). The [preservation disk](#offline-installation-result) still matched its initial digest. `qemu-img check` found no errors, corruption or leaks. We recorded the new target and UEFI variable digests for the repeat boot.

#### Installed idle measurements

One [measurement run](../iso/README.md#measure-the-installed-guest) per state on the same recovered boot. Each had 30 seconds to settle and 31 readings at one-second intervals. The serial shell ran the sampler as a regular user. The first sample had no application windows or help overlay. The second followed the application tests and included the outer desktop and Foot with no windows inside Korsi. Whole-guest RAM is `MemTotal − MemAvailable`. CPU is the active fraction of aggregate ticks across both virtual CPUs, including sampling overhead. Both readings had zero guest swap, I/O wait and steal.

| Guest state | Median RAM | Active ticks / total | Guest CPU | Selected processes, median PSS | % of one CPU |
| --- | ---: | ---: | ---: | ---: | ---: |
| Fedora Niri | 494,596 KiB (483.0 MiB) | 192 / 5,986 | 3.21% | Niri: 77,328 KiB | 0.40% |
| Fedora Niri, Foot and nested Korsi | 651,232 KiB (636.0 MiB) | 510 / 5,904 | 8.64% | Inner Niri, Quickshell and core: 155,410 KiB | 3.17% |

The inner compositor used 42,512 KiB median PSS and 65 CPU ticks, Quickshell 111,877 KiB and 30 ticks, `korsi-core` 1,021 KiB and zero ticks. Each reading had all selected processes. We recomputed the medians and tick differences from the raw samples using 100 ticks/second; the intervals spanned 30.0005 and 30.0003 seconds. The two reports have SHA-256 `2106b7cca5849c7dee0190cb8e8e357ba79b727c1f28c22cd5e00d4a5773f295` and `45aa1fb0b12aa27b8a8db90b1691d33a7c5dd4d27ffa8244ca4497bb4800e4b7`.

**Limits.** The [first boot conditions](#first-disk-boot) included software CPU emulation and software OpenGL on a two-CPU host. Host one-minute load around the readings was about 0.9–1.35. The guest scope had experienced CPU throttling and used host swap. The nested result exceeds both proposed whole-system idle targets. The difference between the two runs includes other processes, previous application use and caches. Measure a native Korsi login on hardware before drawing conclusions about Aurora. Keep [earlier process-only samples](#nested-idle-measurements) separate.

### Payload source review

For the 0.6.0-dev.3 trial ISO, the [source review](../iso/README.md#review-the-source-rpms) linked all **494 binary packages** to **366 distinct source RPM names**. We checked the 492 signed Fedora RPMs again and reconstructed their rows in `packages.tsv` from the cached packages and pinned binary lock. The Fedora rows alone, without a header, had SHA-256 `f19099311c00ff95cbe642f07fc77700b6e4c70562e80d6be0e8d2d16ed44537`.

Fedora’s main site and the 23M and Princeton mirrors returned identical `Everything/source/tree/repodata/repomd.xml` files. The kernel.org path returned HTTP 404. We matched every requested Fedora source filename to one of 23,237 entries in the release index. The 364 matching SRPMs total **3,741,955,754 bytes**. The 41,682-byte source lock matched a separate extraction, SHA-256 `eed23316dc0157cec6c5b19198a588a290f99db1b6e8b2f68c630bcdda5c8658`.

| Source in the local test | Result |
| --- | --- |
| `korsi-0.6.0~dev.3-1.fc45.src.rpm` | 14,421,774 bytes, SHA-256 `103716af2b34e4618e5b25c9b6123ea92e8d8f3e791cfd631310fbd969cb4bc4` |
| `korsi-quickshell-0.3.2-1.fc45.src.rpm` | 514,532 bytes, SHA-256 `a14a7a40e29a4b80cb165d39c756ae71829e549c6770aeccba84ed4636843d13` |
| Fedora `foot`, `libxcvt`, `rootfiles`, `emacs-filesystem` | Four size, checksum and signature checks passed. A targeted fetch added only `emacs-filesystem`. The offline repeat produced identical JSON. |
| Remaining Fedora SRPMs | 360 missing, 3,740,662,344 bytes. The required-completeness check returned 2 for a partial cache. |

Both local SRPMs matched the build records for the unsigned binaries used in the trial. All 43 installer tests passed locally and in the read-only Fedora root. Coverage includes duplicate index entries, modified source names, a changed inventory, changed binaries, unexpected download names, insufficient space and signature failure. The [distribution review](../THIRD_PARTY.md#local-installer-image) remains open, including the separate installer runtime and both firmware packages from `linux-firmware-20260916-1.fc45.src.rpm`.

### Fedora boot inputs

The [boot inventory](../iso/README.md#inspect-the-fedora-boot-files) read **1,238,581,090 bytes** in ten files from the pinned 0.4 ISO. We checked them against the separate extent review of the themed image. The installer identifies itself as Fedora 45 Everything, Lorax 45.4-1, compose `202610281941.x86_64`. The ten files comprise the five below, `images/install.img`, `images/pxeboot/initrd.img`, `.discinfo`, `LICENSE` and `Fedora-Legal-README.txt`.

| Media files | File digests matched in signed RPM | Source RPM |
| --- | --- | --- |
| `vmlinuz` | `kernel-core` | `kernel-7.2.11-300.fc45.src.rpm` |
| `BOOTX64.EFI`, `mmx64.efi` | `shim-x64` | `shim-16.1-7.src.rpm` |
| `grubx64.efi`, `fonts/unicode.pf2` | `grub2-efi-x64-cdboot` (`gcdx64.efi` on disk) | `grub2-2.12-81.fc45.src.rpm` |

We fetched and verified the GRUB and shim sources and `rpm-6.1.0-1.fc45.src.rpm` for the separate `rpmkeys` binary. This added 19,120,287 bytes to the [payload cache](#payload-source-review). The offline repeat verified seven Fedora sources and returned 2 with **357 still missing** (3,721,542,057 bytes).

The SquashFS runtime lacks an installed RPM database. We compared regular files and symlinks in both archives with Fedora 45 release file lists. The initial inventory below used alternate lookups under `/lib/modules` only where the archive has `lib → usr/lib`. The last column is a subset of the matched paths. See [the revised inventory](#firmware-outside-whence) for the additional firmware matches and current digests.

| Archive | Paths | One candidate | Multiple candidates | No candidate | Via `/lib` |
| --- | ---: | ---: | ---: | ---: | ---: |
| Installer runtime | 32,466 | 31,325 | 187 | 954 | 2,340 |
| Initramfs | 5,837 | 5,368 | 43 | 426 | 1,162 |

The 966 candidate RPMs refer to 526 distinct source names. A name match cannot establish whether Lorax or dracut modified a file. For example, both `anaconda-core` and `anaconda-gui` list `/usr/share/anaconda/gtk-4.0/settings.ini`. The runtime has 4,297 firmware paths and the initramfs has 1,587, with overlaps. Individual content, notices and redistribution terms still need review.

The three reports matched byte for byte across two offline runs with umasks `077` and `022`. SHA-256: `boot.json` `aa67c36dc1b80d7cfb5ef44fc04976e9fbb7ebbc8cfb796410debce9a0627203`, `stage2.tsv` `afd66cfcf93db08c8eb3811afc3cb2e77fe031d642f7a8aa91744626d00b6aba`, `initramfs.tsv` `f0afe863da3115f9d860e913ee56dfc4a65fec5894055ade3df5f63003dd69f3`. All 52 installer checks passed on the host and in a disconnected Fedora 45 root, including split or truncated files, missing signatures, wrong file digests, unexpected symlinks and ambiguous package matches.

### Boot archive contents

The first [content comparison](../iso/README.md#compare-files-inside-the-boot-archives) used 452 candidate RPMs from the local Fedora cache. A second check reused twelve verified packages from the container tests and fetched thirteen named RPMs totaling 6,048,425 bytes. These included Anaconda, GNOME Kiosk, Plymouth and the Kickstart parser. All **477 RPMs** (498,237,051 bytes) matched the release metadata and passed the Fedora signature check. The remaining 489 candidates would take 736,511,874 bytes.

We read both archives directly from the pinned lab ISO. SquashFS file data came from `unsquashfs -pf -` with one worker and 8 MiB data and fragment queues. The reader handles escaped spaces in firmware names and literal backslashes in systemd unit names. The initramfs reader processes the first XZ stream and shares each file’s digest across its hard links. Neither reader follows symlinks.

| Archive | File digest matched | Link target matched | All candidates differed | Incomplete | Unlisted |
| --- | ---: | ---: | ---: | ---: | ---: |
| Installer runtime | 19,345 | 2,392 | 19 | 9,756 | 954 |
| Initramfs | 3,461 | 248 | 28 | 1,674 | 426 |

In these runs **25,446 of 38,303** entries matched at least one signed header. A path present in both archives counts once per archive. Three runtime paths matched multiple packages, including the Anaconda `settings.ini` file above. `/usr/bin/anaconda` matched `anaconda-core`; the runtime had 19 matches for `anaconda-tui` and the initramfs had four for `anaconda-dracut`. Differences included `/etc/lvm/lvm.conf` in the runtime and `/etc/mtab` in the initramfs. They need review against the image build process. For firmware, 1,289 runtime paths and 176 initramfs paths matched. No licensing conclusion follows from these counts.

We cross-checked all 38,303 entries using a read-only `squashfuse` mount, libarchive’s cpio reader and the Fedora installer’s RPM Python bindings. Every comparison agreed. Across the archives, 475 distinct RPMs from 334 sources had at least one match. Two offline runs with different umasks produced identical reports. SHA-256: `comparison.json` `42c82abadd01e9a38b754c36eee42d0b2ed02365878d256ec1a274a0f156eb43`, `stage2.tsv` `adeec6245d48ee8e43e0cc066b2005c530b9f0ffa7b218cd49b6da6569379e9b`, `initramfs.tsv` `e7ea6f25a32e426493dc52ac184bb6676ad4a477395870347bdaede10a64f735`.

All 65 installer checks passed locally and in an isolated Fedora 45 root. The tests include incomplete data, hard links, symlinks, escaped names, overlapping package candidates, invalid source records, incorrect RPM signatures, unrequested downloads and changed inventory tables.

### Possible sources for the boot archives

The [combined source review](../iso/README.md#include-possible-boot-sources) listed 526 possible Fedora source packages for the archives. Of those, 290 also supply payload packages. The additional 236 candidates total 910,307,094 bytes. The combined lock contains **600 Fedora SRPMs** (4,652,262,848 bytes), SHA-256 `f57166f64d8166af0cf6fe488486241d1f87285d3a5caddf7b7360173c5d84c5`. We independently combined the payload and archive lists and checked every candidate’s source and license fields.

We verified five more signed SRPMs: Anaconda, dracut, GNOME Kiosk, Plymouth and pykickstart. An offline repeat returned identical JSON and `--require-complete` returned 2. The combined list has twelve verified Fedora sources and **588 missing** (4,623,014,773 bytes). The payload alone now has eight verified and **356 missing** (3,720,786,033 bytes). The two local source RPMs remain separate. The combined list includes all candidates from the file lists, even when a specific file differed. It cannot establish the origins of unlisted paths or the completeness of a source offer.

### Payload notices

The [offline notice collection](../iso/README.md#collect-rpm-notices-offline) for the [Forma image](#forma-to-anaconda) checked all 494 RPMs. RPM 6.1 on Fedora 45 requires signatures by default and calls the payload digest `PAYLOADSHA256`. The builder now selects the available tag, verifies the unsigned reference by digest and requires a signature on the staged copy. Both header and payload must match the reference. RPM 4.18.2 rejected an unsigned staged copy, a changed reference and the wrong original RPM. All 86 installer tests passed locally and in the isolated Fedora root.

With RPM 4.18.2 and umask `077`, and again in a disconnected Fedora 45 root with RPM 6.1 and umask `022`, the collection produced identical files. The installer runtime’s Python RPM bindings independently confirmed 731 regular file records and one symlink. The 664 `%license` entries and 68 filename matches came from 386 RPMs. Identical file contents share one copy: **488 files, 4,074,307 bytes**. SHA-256 of `notices.json`: `2c9f35ebbadd6d06b39e6c147a87f99c5729064cc4fe56867c8e83e057a526b4`.

For 21 of 366 source packages, none of their 25 included binaries yielded a notice. We already had three of those source RPMs and verified the other 18 by size, checksum and Fedora signature (37,482,866 bytes). The payload list now has **338 missing** Fedora SRPMs (3,683,303,167 bytes); the combined list has **570 missing** (4,585,531,907 bytes). The two local SRPMs still match. Both offline checks returned 2 with `--require-complete`.

Review the source contents too. For example, `shim-16.1-7.src.rpm` contains prebuilt EFI files. Its build requirements name `shim-unsigned-x64 = 16.1-1`. That separate source package is outside both lists. Firmware, installer archives and the [other distribution requirements](../THIRD_PARTY.md#local-installer-image) remain open.

### Source notice review

We [searched the sources](../iso/README.md#check-the-sources-for-missing-notices) for the 21 groups above (38,701,914 bytes). The Fedora source index also identified `shim-unsigned-x64-16.1-1.src.rpm` (2,368,302 bytes, SHA-256 `e52ba9071e460f5fe28dd42bc826d3d76a6bbffa60c5604c53d600fe3656f0e9`). All 22 source RPMs passed Fedora signature verification. The additional input stays separate from the payload and boot source counts.

| Result | Sources |
| --- | --- |
| Filename candidates in 11 payload groups | acl, attr, cdparanoia, cmake, efi-rpm-macros, fonts-rpm-macros, libbpf, libglvnd, xcb-util-keysyms, xorg-x11-server-Xwayland, zlib-ng |
| Header hints only | ca-certificates, libdrm, mesa-demos, qt6 |
| Neither | emacs-filesystem, fedora-repos, filesystem, langpacks, rootfiles, shim |
| Separate shim build input | `shim-16.1/COPYRIGHT` in `shim-16.1.tar.bz2` |

RPM 4.18.2 and a disconnected Fedora 45 root with RPM 6.1 produced identical indexes, checksums and file contents. A separate libarchive reader checked the RPM payloads and 15 tarballs, comparing every selected file and header path. Across both scopes the scan found **41 filename candidates, 40 unique files (377,689 bytes) and 3,596 header hints**. SHA-256 of `source-notices.json`: `40efa073ebd2198f933b809bf30f73236068ac3a5fe2b2392a0cba2052b35802`. Repeating the binary collection reproduced the [original report](#payload-notices).

These are leads for human review. For example, CMake includes a file named `License.cmake` while the image includes only `cmake-filesystem`. The shim packaging spec declares `BSD-3-Clause` and the supplementary source spec declares `BSD-2-Clause AND OpenSSL`. Check which notices and sources apply to the shipped EFI files. We have not rebuilt those files or established correspondence to the signed binaries.

### Installer firmware

The [firmware report](../iso/README.md#check-installer-firmware) identified a first-boot risk. The Fedora installer archives include firmware names from **25 candidate RPMs**. The test installation contains just two of those exact packages, `linux-firmware` and `wireless-regdb`. It also contains `linux-firmware-whence` for documentation. The [Kickstart](../iso/kickstart.ks) excludes weak dependencies. The signed `linux-firmware` header recommends 13 other packages, including graphics, audio, Wi-Fi and AMD CPU microcode. None of those recommendations are in the 494-package list.

The 23 absent candidates total **373,084,788 compressed bytes** and 377,936,150 logical installed bytes. The Intel, AMD and NVIDIA GPU packages alone total 146,489,435 compressed bytes. Four Intel Wi-Fi packages (`iwlegacy`, `iwlwifi-dvm`, `iwlwifi-mld`, `iwlwifi-mvm`, each with the `-firmware` suffix) total 90,458,067 bytes. See [the dependency estimates](#offline-firmware-options) below. No device was probed or tested.

| Archive | Firmware entries | Name and type agree | Type differs | Absent from WHENCE | Multiple license lines¹ | No RPM path candidate |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Installer runtime | 4,297 | 3,711 | 559 | 27 | 483 | 0 |
| Initramfs | 1,587 | 1,337 | 248 | 2 | 21 | 0 |

¹ A separate count among unique name matches, including those with a different type. All 1,586 shared paths had identical bytes or link targets across the two archives. `phanfw.bin.xz` appeared only in the initramfs. In every type difference a WHENCE `File` appeared as a symlink. `regulatory.db` and its signature matched the separate `wireless-regdb` RPM in both archives. The other 25 unlisted paths are covered below.

We used the signed `linux-firmware-whence-20260916-1.fc45.noarch.rpm` record for `WHENCE` (474,322 bytes, SHA-256 `9350832c1e9afc35df50fa8b9793b31d60d78ef963152eec903fc0dbc6b4a559`). It contains 4,495 `File`, 107 `RawFile` and 2,419 `Link` entries. Thirteen of 259 sections contained multiple license lines. We verified all 130 distinct companion files named by `See … for details` against the [binary notices](#payload-notices). Eighteen license lines had no such reference. A filename match leaves the contents and terms for each device to be checked separately.

An independent reader compared every entry against the earlier SquashFS and cpio readback, RPM candidates, Fedora lock, metadata and `WHENCE` line numbers. The reader initially counted an extra space before an NVIDIA link arrow as part of its name. Trimming delimiter whitespace fixed the comparison. Before checking alternate paths, the first report counted 22 candidates, 20 absent (372,437,618 compressed bytes). Its SHA-256 was `6bb1c28a701c6a312a094a58179a3d05b83afa40fd8fc3d0327eddd441d827c3`.

### Firmware outside WHENCE

Both archives contain the literal symlink `lib → usr/lib`. The [revised lookup](../iso/README.md#inspect-the-fedora-boot-files) found 25 new single candidates under `/lib/firmware` in the runtime. All other paths and the 966 candidate package identities stayed the same. The runtime now has 31,350 single candidates, 187 multiple and 929 unmatched paths. The initramfs inventory is byte-identical. Three additional signed RPMs (647,170 bytes) supplied all 25 files, five notices and two occurrences of `openfwwf.conf`.

| Fedora package | Signed file matches in the runtime | Independent comparison with the signed source RPM |
| --- | --- | --- |
| `atmel-firmware-1.3-38.fc45` | 21 `.bin.xz` files, `COPYING`, `COPYRIGHT-usb` | Each decompressed binary matched one identically named file: 14 from `atmel-firmware-1.3` and seven from `at76_usb-firmware-0.1`. Both notices matched, including the renamed USB copyright file. |
| `b43-openfwwf-5.2-49.fc45` | Three `.fw` files, `COPYING`, `LICENSE`, module configuration | Both notices and the [rebuilt firmware](#openfwwf-rebuild) matched. The same module configuration matched in the initramfs. |
| `spacemit-firmware-20240829-6.fc45` | `esos.elf`, `LICENSE.spacemit_esos` | Both matched the source package contents directly. |

The three signed SRPMs added 905,707 bytes. The combined source list still lacks 567 Fedora SRPMs (4,584,626,200 bytes); the payload still lacks 338. Both `--require-complete` checks returned 2. The [source locks](#possible-sources-for-the-boot-archives) stayed unchanged. See the [notice requirements](../THIRD_PARTY.md#local-installer-image).

We verified 480 RPMs (498,884,221 bytes) and compared all 38,303 archive entries with a separate reader using Fedora RPM bindings and the earlier independent archive readback. **25,478 entries** matched at least one signed record from 478 packages and 337 sources. For firmware, 1,314 runtime entries and 176 initramfs entries matched. The other 2,983 and 1,411 respectively still need content checks. Across the whole comparison, 486 RPMs (735,864,704 bytes) remain unavailable locally.

Revised SHA-256: `boot.json` `e23f07ef41ef2fbe0a741e2e6cfa986bd192273bd335d09e0c704179556da061`, inventory `stage2.tsv` `2a9a738a6489c853b9de891692454828b474746e123b3fd2be56188d093d77ce`, `comparison.json` `4a0eb6e8c8272b956771f352c3d9d82d4c58387f063022a2f58c77d591eee05f`.

The revised `firmware.json` pins each archive path, type, digest or link text, RPM lookup path and sorted candidate list. The host and disconnected Fedora runs produced the same 3,560,295 bytes, SHA-256 `ccdb17c5148d10462f6eda053b80a41711be0d8d5b4e070edeac71dde09314aa`. The independent reader verified both path spellings, all 5,884 records, vendor references and package sizes. The WHENCE results stayed unchanged.

### OpenFWWF rebuild

The [offline check](../iso/README.md#rebuild-openfwwf-offline) reproduced all three files from Fedora’s signed `b43-openfwwf-5.2-49.fc45.src.rpm`. The source tarball contained assembly, includes, both notices and a Makefile, with no `.fw` files. We followed the spec’s preparation and install commands, removing the owner and group arguments for an unprivileged build. `b43-asm` used GCC’s C++ preprocessor with `DEBUG=1`. We compared the installed files themselves because the Makefile permits install errors.

| File under `b43-open/` | Bytes | Rebuilt, signed RPM and runtime SHA-256 |
| --- | ---: | --- |
| `b0g0bsinitvals5.fw` | 158 | `4b344f29cc2e3115e9cdf6fac5ec0584b25228eddda2dddc1674b350414f16e9` |
| `b0g0initvals5.fw` | 976 | `e792c0263df096c82faf9568d4822c36a38fbeb861fcf5d8454db600ce730cb7` |
| `ucode5.fw` | 9,528 | `f52545d7c6e0778674f932aef0decd7e573a14a1bf65c0e11253df31bf8bb750` |

Each run verified 23 Fedora signatures, including the source and reference RPMs. One build used umask `077` and one make job, the other `022` and two jobs. We repeated the command with both host umasks. All four builds matched. The 3,375-byte JSON reports were identical, SHA-256 `1b9ce05da2192c932921089a11128b4aa4476209bea54868b7358886bb3b3009`. Replacing each of the 23 package inputs, the builder lock or the Fedora key in a temporary cache stopped the check. [Regression tests](../tests/installer.py) also cover missing outputs, symlinks, changed notices, ambiguous or incomplete records, wrong archive paths and insufficient space.

We independently read the six files from the original installer SquashFS and the configuration from its initramfs. Both complete archive hashes matched the compact image readback. The firmware, `COPYING`, `LICENSE` and `openfwwf.conf` matched the binary RPM byte for byte. The RPM’s `README.openfwwf` matched the source and was absent from the runtime. This verifies those contents only. No driver ran. The package remains outside the 494 installed RPMs. The remaining [firmware inventory gaps](#firmware-outside-whence) are unchanged.

### Offline firmware options

We resolved four example selections against the pinned 492 Fedora packages with `hawkey`, keeping weak dependencies off. The two local Korsi packages remain unchanged. Each selection kept the baseline and required no additional dependencies. The last column adds the RPM sizes to the 1,769,781,248-byte [Forma image](#forma-to-anaconda). It excludes any change to repository metadata and ISO padding.

| Selection | Extra RPMs | RPM bytes | Logical installed bytes added | Estimated image bytes |
| --- | ---: | ---: | ---: | ---: |
| All candidates for firmware paths in the archives | 23 | 373,084,788 | 377,936,150 | 2,142,866,036 |
| Example A | 7 | 144,064,226 | 149,990,497 | 1,913,845,474 |
| Example B | 5 | 83,288,245 | 84,541,166 | 1,853,069,493 |
| A and B, shared package counted once | 11 | 213,241,312 | 220,413,762 | 1,983,022,560 |

- **A:** `intel-gpu-firmware`, `intel-audio-firmware`, `alsa-sof-firmware`, `microcode_ctl`, `iwlwifi-mvm-firmware`, `iwlwifi-mld-firmware`, `iwlbluetooth-firmware`.
- **B:** `amd-gpu-firmware`, `amd-ucode-firmware`, `realtek-firmware`, `mt7xxx-firmware`, `alsa-sof-firmware`.

Three packages in A do not occur among the archive candidates, including Intel microcode. Even the first row therefore leaves hardware needs open. A and B together leave only 16,977,440 bytes under 2 GB. These are metadata estimates. No package, installation default or advertised hardware support changed.

## Fedora 45 RPM and installer validation

**These results cover the earlier 0.4.0-dev.3 lab packages and image.** See [Essentials validation](#essentials-validation) for 0.5 and [Fedora software catalog](#fedora-software-catalog) for 0.6. The installer image predates both Essentials and the launcher changes.

The unsigned release-1 application and private Quickshell RPMs and SRPMs matched byte for byte across two offline builds, as did their respective `buildinfo.json` files. We then signed disposable copies for the guest tests. The application RPMs use the source archive from commit `989c406` at epoch `1798329600` (SHA-256 `058cb2d779ee97c4c56299cea2632b372c313de8b43f415552ec04cc540f62f9`). See the [offline RPM build instructions](../packaging/README.md#offline-rpm-builds).

The [signed-package lifecycle](../packaging/README.md#disposable-uefi-lifecycle-test) passed in a disposable Fedora 45 Cloud guest under OVMF with no network adapter. It started with the pinned 448-RPM Cloud inventory, installed and launched Lahaf Studio, upgraded to app release 2, downgraded to release 1, and removed Korsi. It checked the installed inventory, preserved profiles, pins, manually maintained files and login choices, and ran the optional Fedora Niri phase on Sway with a Wayland app. The guest emitted `KORSI_LIFECYCLE_PASS` and powered off cleanly.

Two [offline installer builds](../iso/README.md#prepare-the-cache-and-build-offline) using the same locally signed RPMs produced identical ISOs, `buildinfo.json`, `packages.txt` and `SHA256SUMS`. After adding a host-side `packages.tsv` report we rebuilt with umasks `022` and `077`. Both builds matched the original ISO, inventory and `buildinfo.json` byte for byte. The new report and expanded `SHA256SUMS` also matched each other across the two builds. The host tools included RPM 4.18.2, createrepo_c 0.17.3, xorriso 1.5.6, mkfs.fat 4.2 and mtools 4.0.43.

The image is 1,768,556,544 bytes and contains 492 Fedora RPMs and two Korsi RPMs. It uses a UEFI El Torito boot entry and a GPT EFI partition. The Fedora 45 Kickstart parser accepted the generated file with warnings treated as errors. In the verified Fedora installer runtime, the clean image passed the `%pre` digest and signature checks; a one-byte change in the app RPM failed the digest check. With an empty target root and no network, that runtime's libdnf5 resolved the local Korsi environment to exactly the 494 pinned RPMs.

**Offline package transaction, December 28.** We mounted the ISO and its matching `images/install.img` read-only in a private namespace. We ran the ISO's `%pre`, installed `@^korsi-desktop-environment` with dnf5 5.4.6.0 into a fresh directory on ext4 and ran the ISO's `%post`. We used only the local repository, enabled package signature checking and disabled weak dependencies. All 494 signatures passed. The installed inventory matched `packages.txt` byte for byte, `%post` emitted `KORSI_INSTALLATION_VERIFIED`, and `rpm -V korsi korsi-quickshell` reported no differences. The target had one Wayland session entry, `niri.desktop`, and one Korsi application, Lahaf Studio. Removing just the Korsi application record from this disposable RPM database made `%post` report the missing version and exit unsuccessfully without emitting the success marker.

An initial test wrapper used `install`, which the installer runtime lacks. The repeat used `cp` and `chmod` like the Kickstart. During the transaction RPM reported early group and password file lookup failures and systemd could not preset the absent `systemd-portabled.service`. The transaction completed. This exercise covers package installation and inventory checks. Anaconda's partitioning, bootloader setup and first boot require the VM test.

In a live OVMF guest with two virtual CPUs, 2,304 MiB of RAM and no network adapter, Anaconda 45.30-1.fc45 emitted `KORSI_MEDIA_REJECTED` for the altered ISO during `%pre`. The harness paused QEMU and recorded zero writes and discards on both virtual disks, then stopped QEMU with exit status 0 and verified both disk hashes were unchanged. An earlier run with the default TCG clock timed out activating Anaconda's Services module before `%pre`. The successful retry used QEMU 8.2.2 with the instruction-counted clock; its elapsed host time reflects a heavily contended emulator.

With the clean ISO, live Anaconda emitted `KORSI_MEDIA_VERIFIED`. The host exhausted its memory and swap and killed this QEMU process before disk selection. Both disk hashes still matched their initial values. A server restart interrupted a fresh test using `--icount --file-ram`. See the later [dev.3 installation result](#offline-installation-result).

| Installer artifact | SHA-256 |
| --- | --- |
| ISO | `3d1b00414e22666d0a4cf28c09b7749f3864dbc86b3d20061dd66ed98594edf9` |
| Fedora package lock | `68c48379faa9efbecbd6c01c35e9cd52ca1a5762025e785424a8ef709e0ed361` |
| Expected installed RPM inventory | `56ad8c1c6e48d14fe41fa4820f0d8a68155bfefb5e51626c56695e4d211d1c58` |
| `packages.tsv` | `fa41b7ab81ee726e558ac007f6670b28f3c39040b0c603c9bbcd8bbb2abd1fa8` |
| `buildinfo.json` | `16f1a9f20049c293424f0525156e2de2382aeddceab0231798b55cfa757a945b` |

The ISO and the test signing key are for local use. Rebuilding with a fresh disposable key changes the ISO digest; compare builds made with the same signed RPMs. These checks cover virtual machines. Secure Boot, physical installation and workstation behavior remain unverified.

### Image and package measurements

On 2026-12-27 we measured the ISO, summed the sizes of the signed RPM files and queried each RPM's installed size. The ISO also contains the installer runtime, boot files and repository metadata.

| Packages | RPM files, bytes | Logical installed size, bytes |
| --- | ---: | ---: |
| Fedora (492) | 504,996,715 | 1,389,206,088 |
| Korsi application | 4,023,027 | 5,919,941 |
| Private Quickshell | 1,603,794 | 8,902,470 |
| **All 494** | **510,623,536 (487.0 MiB)** | **1,404,028,499 (1.31 GiB)** |

The ISO occupies **1.65 GiB**. The two Korsi packages account for **14.1 MiB** of logical installed files, excluding system dependencies. Filesystem allocation also depends on compression, shared files, generated initramfs images, logs, metadata and caches.

In the **isolated ext4 transaction** above, `du -x -s -B1 /` inside the fresh target reported **1,594,327,040 allocated bytes (1.48 GiB)**. With `--apparent-size` it reported 1,487,429,741 bytes. This includes generated files such as the initramfs, with `/boot` on the same filesystem. It excludes other mounts, the installer's own storage and free space. See [the installed VM](#first-disk-boot) for Btrfs and separate boot partitions.

The `packages.tsv` records match an independent query of the cached and locally signed RPMs. All 494 records include a license tag and together name 366 distinct source RPMs. This identifies the sources to review; see [distribution requirements](../THIRD_PARTY.md#local-installer-image).

[`iso/measure.py`](../iso/measure.py) samples used RAM (`MemTotal − MemAvailable`), swap and each selected process's share of resident and swapped memory (PSS and SwapPss). Aggregate CPU activity excludes idle, I/O wait and steal; process CPU is relative to one CPU. Missing readings are `null` and excluded from medians. Record the environment, renderer, CPU mode, RAM, process IDs, idle period and sampling interval. The [installed guest instructions](../iso/README.md#measure-the-installed-guest) cover transferring the script offline. For a nested Korsi session, substitute the actual PIDs:

```sh
python3 -B iso/measure.py --samples 31 --interval 1 \
  --pid "$NIRI_PID" --pid "$QUICKSHELL_PID" --pid "$CORE_PID" > idle-measurement.json
```

### Optional desktop workflows

These checks ran in a disposable Fedora 45 Bubblewrap environment on the host, with private D-Bus, AT-SPI and Xvfb. Niri 26.04 provided a 1280 × 800 `winit` output. Mesa and Qt Quick used software rendering with Quickshell 0.3.2 and Qt 6.11.2. The host's two virtual CPUs were heavily contended. Only the installer used QEMU TCG in these experiments. The test environment included additional applications and used local GIO; FUSE, PipeWire and a second sandbox for Glycin were unavailable. We used generated images, copies of Korsi wallpapers and disposable files.

#### Files and images

| [Thunar 4.20.10](images/trial-thunar.webp) | [Ristretto 0.14.0 and Tumbler 4.20.2](images/trial-gallery.webp) |
| :---: | :---: |
| [![Two tiled file managers during a drag, with a green outline around the destination](images/trial-thunar.webp)](images/trial-thunar.webp) | [![Three thumbnails on the left and the selected blue checkerboard on the right](images/trial-gallery.webp)](images/trial-gallery.webp) |

**Use Ctrl+C and Ctrl+V to copy.** In two tiled Thunar windows on the same filesystem, this kept identical copies at both paths. A plain left-button drag moved a second file. Shift-drag also moved it when we first selected that file alone. Ctrl+Z in the destination undid a plain drag and restored both folders. Across filesystems, a plain drag copied one file and then, in a separate trial, two selected files. We verified the different filesystem device IDs and checked the filenames and contents on both sides. Thunar's AT-SPI icon view exposed no individual file children, so we used the rendered icon positions.

Three Ctrl-drag attempts **moved** the file, including one where we pressed Ctrl after starting the drag. The Wayland trace offered both copy and move and negotiated move. We undid the move in the late-Ctrl trial.

Two right-button attempts opened the source context menu and **Send To** without starting a drag; the originals stayed in place and the destinations stayed empty. In a third attempt we selected the file first and sent a series of short pointer movements immediately after pressing the right button. This opened a [drop menu](images/trial-thunar-menu.webp) with **Copy Here**, **Move Here** and **Cancel**. Choosing **Copy Here** produced identical files at both paths. Completed runs preserved the directory and PNG associations and created no `mimeapps.list`; the earlier failed trials stopped before those final checks.

Ristretto displayed three distinct Tumbler thumbnails in a vertical gallery. For each generated 320 × 220 PNG we checked the cached thumbnail's dimensions, source URI and visible colors. **Right** rendered the second image; clicking the third thumbnail rendered the third image. These packages remain optional candidates outside the ISO.

**Six WebP wallpapers.** We opened copies of Depth, Dune, Fold, Mist, Orbit and Prism at 2560 × 1440. Tumbler made a 128 × 72 thumbnail with the correct source URI for each one. We used **Right** to reach Dune, Mist and Orbit, and clicked the thumbnails for Fold and Prism. For every selection we compared the cached image, visible thumbnail and main picture with the corresponding original after reducing each to 64 × 36. The mean absolute difference stayed below 3 levels per RGB channel on a 0–255 scale. All six files kept their original names and contents. Directory, PNG and WebP associations stayed unchanged.

[![Ristretto showing Depth at 42.8% with all six Korsi wallpaper thumbnails down the left side](images/trial-wallpapers.webp)](images/trial-wallpapers.webp)

The first run timed out after 60 seconds waiting for Depth's thumbnail. That file appeared later. The next attempt hit the test's 20-second D-Bus activation timeout. We started Tumbler explicitly in the disposable session, waited for its bus name and allowed up to 300 seconds per completed thumbnail. The gallery checks then passed. We repeated the test in a fresh home after the first successful check's shell wrapper failed on exit. The repeat also passed and exited cleanly. Automatic service startup under load still needs testing.

**Dropping an image into the viewer.** We dragged `01 نمونه.png` from Thunar onto the picture in a running Ristretto window. The Wayland trace showed a `text/uri-list` transfer. Ristretto gained focus, opened the green image and showed all three pictures from its folder. **Right** selected the blue image. Both folders retained their original filenames and bytes. Directory, PNG and WebP associations stayed unchanged.

[![Thunar beside Ristretto, with the same green image selected in both windows and three visible thumbnails](images/trial-drop.webp)](images/trial-drop.webp)

In the first attempt Thunar timed out starting Tumbler and showed generic icons. That test stopped before dragging. We retried in a new temporary home, starting Tumbler through D-Bus first and exposing the installer's Noto Sans Arabic font to Fontconfig for Persian text.

For each [optional selection](../iso/README.md#compare-optional-applications), we asked Hawkey to keep all 492 Fedora packages in the installer and add the named applications with weak dependencies disabled. We used the pinned release metadata, verified the additional RPMs against the [candidate lock](../packaging/fedora/inputs.json) and summed their installed size tags. The Thunar and viewer selections shared 29 RPMs. Thunar already pulled in Tumbler and `xfce4-panel`; adding Ristretto to that set required only one additional RPM. All three sets of filenames and byte counts matched an independent calculation.

| Optional selection | Extra RPMs | RPM files | Logical installed size |
| --- | ---: | ---: | ---: |
| Thunar | 64 | 19.7 MiB | 83.5 MiB |
| Ristretto + Tumbler | 30 | 11.4 MiB | 45.3 MiB |
| All three | 65 | 20.0 MiB | 84.6 MiB |

#### Application menus

| Korsi · Alt+Space | Fedora Niri · Fuzzel 1.14.1 |
| :---: | :---: |
| [![Dark launcher over Fold with a search field, Applications and Recent tabs, rows and pins](images/trial-launcher.webp)](images/trial-launcher.webp) | [![Centered cream Fuzzel list with a search prompt, icons and Lahaf Studio](images/trial-fuzzel.webp)](images/trial-fuzzel.webp) |
| 572 × 474 at (354, 172) | 382 × 386 at (449, 207) |

Coordinates give the top-left corner in pixels. **Korsi** centers the rounded panel horizontally. [PanelScene](../session/PanelScene.qml) reserves space by the bar and places 44% of the remaining vertical gap above the panel. The footer offers Customize, Overview and session controls. Typing `ristretto` reduced the list to one result. Enter dismissed the launcher and opened a focused, painted Ristretto window.

In the [Qt Quick test](../tests/tst_live.qml), clicking the folded K at 1280 × 800 opened the launcher at (354, 172) in Flow and Canvas, (354, 167) in Focus and (354, 126) in Edge. Filtering to one result kept the panel in place. At 520 × 500, the panel fit between the bar and the screen edges, and Enter still launched the selected test entry. These checks passed on Qt 6.9.3 and Fedora’s Qt 6.11.2.

**A late refresh could change the selection.** We held back a real `korsi-core apps list` response, pressed **↓** and then released the unchanged nine-entry list. In the original RPM this moved the highlight from Fcitx 5 Configuration back to Bulk Rename. With the [source fix](../shell/models/Live.qml) in commit `b89c8fc`, the second row stayed selected. We compared the rendered rows before and after the refresh. The Qt tests also check that Enter activates the selected result, and that changed IDs, names, search terms, icons, window classes and ordering still reach the launcher. The frozen RPMs and ISO used for the installer checks predate this fix.

**Fuzzel** opened at the screen center with a rounded dark border and a highlighted first row. Fedora's default Niri configuration uses **Alt+D** when nested and **Super+D** on a TTY. Searches for `lahaf` and `foot` each closed the menu and opened the expected application in a tile on the left. We checked focus and rendered content, ran a command in Foot and closed both windows.

Foot warned that Noto Sans Regular did not appear to be monospace. In a second disposable home we linked the bundled JetBrains Mono file into `$XDG_DATA_HOME/fonts`. Fontconfig then chose JetBrains Mono for `monospace` and retained Noto Sans for `sans-serif`. Foot accepted input without the warning and Fuzzel remained centered at (449, 215), 382 × 370. The ISO and host font settings stayed unchanged.

#### Nested timing observations

| Host wall-clock interval | Observations |
| --- | --- |
| Start a fresh `korsi session` process to the first Niri IPC response listing `korsi-bar` | 10 starts, median 17.850 s, range 15.172–22.472 s |
| Send Alt+Space to the first Quickshell IPC response with `panel=launcher` and `interactive=true` | 3 runs × 8 openings, median 2.957 s, range 2.037–4.103 s |
| Send Alt+D to confirmed Fuzzel geometry and a painted list | 3.221 and 1.572 s with the default font; 3.613 and 2.382 s with the opt-in |

The probes include input dispatch, scheduling and IPC. Korsi's readiness check includes the opening transition and ends before the pixel checks. Fuzzel's check includes at least two frame captures and a compositor query. These intervals have different endpoints. The caches were not flushed between starts.

**Keyboard to visible response.** On December 28 we ran a separate comparison with matching probes. Each menu started on an empty nested desktop, at 1280 × 800, 60 Hz and scale 1. We sent ten sequences using XTest on the private Xvfb server: open the menu, press **↓**, then **Esc**. Both menus listed Bulk Rename and Fcitx 5 Configuration first. Times below are host milliseconds, **median (minimum–maximum)**.

| First frame in which we observed… | Fedora Niri + Fuzzel | Korsi · Flow, Eclipse |
| --- | ---: | ---: |
| Two labeled rows, first highlighted, after Alt+D or Alt+Space | 659 (609–1,119) | 2,421 (1,875–3,379) |
| Highlight on the second row after ↓ | 109 (89–298) | 663 (551–1,216) |
| Original desktop colors after Esc | 71 (56–109) | 478 (161–1,043) |

We timed from before the first key event through the first matching `XGetImage` capture. The 600 × 260 crop began at (340, 160). We checked the menu colors, label pixels and the highlight on both rows. For dismissal we compared 20 points with the original desktop. Between unsuccessful captures we waited 30 ms. Taking and scheduling the captures adds time: the gap from the start of the preceding probe to the end of the first match reached 88 ms.

Fuzzel responded sooner in these runs. Korsi’s default opening and selection animations were enabled. The runs were sequential, with software graphics, an installer VM running in parallel, and the host’s ten-second CPU pressure average (`some`) between 98.6% and 99.4%. Memory pressure changed between runs. Repeat on a workstation before estimating everyday latency or the effect of any one setting.

**Repeat with pointer and reduced motion.** We ran ten more sequences per row in the order below, each row in a fresh temporary home. The source runs used the `b89c8fc` launcher fix over the same RPM payload. The click test sent a left-button press and release on the folded K at (41, 31). The other Korsi runs used Alt+Space. All used the same pixel checks and **↓**, then **Esc**. Values are host milliseconds, **median (minimum–maximum)**.

| Nested menu and input | Open | Highlight second row | Close |
| --- | ---: | ---: | ---: |
| Korsi source · keys | 2,467 (1,759–3,482) | 853 (413–1,389) | 574 (406–864) |
| Korsi source · click | 2,005 (1,405–2,500) | 644 (417–1,384) | 375 (260–826) |
| Korsi source · keys, Reduce motion | 1,843 (1,606–1,985) | 497 (253–754) | 213 (116–842) |
| Original RPM · keys, Reduce motion | 1,819 (1,518–2,277) | 672 (354–1,168) | 242 (150–560) |
| Original RPM · keys | 2,481 (1,769–2,984) | 603 (519–1,068) | 395 (261–900) |
| Fedora Niri + Fuzzel · Alt+D | 475 (404–998) | 84 (56–247) | 56 (50–170) |

We checked first and last captures for both highlighted rows in every series. The largest observation gap was 114 ms. CPU pressure (`some avg10`) ranged from 97.07% to 99.69%, memory pressure from 0.41% to 45.85%. Both runs with Reduce motion had lower median opening times than their respective defaults. The changing load and sequential order prevent attributing that difference to motion alone. The identical-list fix addresses wrong selections; these runs show no clear speedup from that fix.

#### Nested idle measurements

On 2026-12-27 we started a fresh nested session for each run, closed the welcome overlay if present and checked for an empty workspace. Korsi showed the wallpaper, bar and dock; bare Fedora Niri had no shell layers. The 1280 × 800 output ran at 60 Hz and scale 1.0. After **30 seconds** to settle, we took **31 readings one second apart** and checked the workspace again. The two Korsi starts in this series took 27.786 and 20.991 seconds to the bar IPC response, separately from the ten starts above.

| Session and sampled processes | Median PSS | SwapPss | CPU ticks, start → end | % of one CPU |
| --- | ---: | ---: | ---: | ---: |
| Korsi, first: Niri + Quickshell | 195.2 MiB | 34.9 → 34.5 MiB | 269 → 269 | 0.00% |
| Bare Niri, first | 85.2 MiB | 0 → 0 MiB | 189 → 189 | 0.00% |
| **Korsi, repeat: Niri + Quickshell + `korsi-core`** | **164.9 MiB** | **70.5 MiB median** | **286 → 299** | **0.43%** |
| Bare Niri, repeat | 99.3 MiB | 0 MiB median | 182 → 183 | 0.03% |

The first pair recorded SwapPss only at the endpoints and omitted the running `korsi-core` helper from sampling. The repeat sampled all three processes and both memory counters throughout. We summed each reading before taking the median. Combined PSS ranged from 161,296 to 204,020 KiB; SwapPss ranged from 37,028 to 78,236 KiB.

| Korsi repeat | Median PSS, KiB | Median SwapPss, KiB | CPU ticks | % of one CPU |
| --- | ---: | ---: | ---: | ---: |
| Niri | 103,817 | 53,216 | 177 → 188 | 0.37% |
| Quickshell | 64,578 | 18,452 | 109 → 111 | 0.07% |
| `korsi-core` | 973 | 12 | 0 → 0 | 0.00% |

The host kernel (`7.0.0-1015-aws`) reports 100 ticks per second. A zero means the counters did not advance over this short interval. CPU contention and swapping changed between runs. The figures cover only the named processes, excluding portals, buses, the test display and the rest of the OS. The container shares the host's system counters, so these runs cannot establish installed guest RAM use or the cost of enabling Korsi on a workstation.

## Workstation validation

The following checks are **pending**. Use a spare machine or approved test account. Save work, keep an independent route back to the host desktop and record the initial settings. Do not disable the network that provides your only administrative access. Use a local keyboard for Bluetooth tests and avoid sharing serial numbers, network names or private text in logs.

| Check | Expected result |
| --- | --- |
| Host lock | With `--devices`, try **Ask host to lock** on a supported desktop. Check the actual host login screen, all outputs and authentication on return. A lock hint alone is insufficient. Record unavailable or ignored requests separately. |
| Suspend | Use the host’s sleep action with Studio open, then repeat during a scale trial. Check focused input, time, expired banners, draft recovery and display scale after wake. |
| Monitor changes | Test on a Niri hardware backend when available. Try mixed scale, rotated and negative-coordinate displays, move an app by ID, unplug the selected screen mid-trial and verify the next connection. Check the host configuration is unchanged. |
| Input and accessibility | Try a host screen reader in the preview and with `./korsi session --accessibility`. Navigate both launchers, edit a Persian design name with an input method, read each confirmation, cancel a chooser and return to an app. Repeat at high contrast and fractional scale. |
| Controls | With explicit approval, exercise real hardware controls individually, verify the host state, then restore original values. Check behavior when permissions are unavailable and after hotplug. |
| Sound | Record the original preference, default, mute and volume. At a safe listening level, try two outputs, check actual playback separately from the displayed preference, unplug and reconnect a headset, then restore the original settings. |
| Essentials | Test on a disposable Fedora 45 workstation. Compare mirrors on Iranian and international connections. Review the byte cost on metered links, cache-only behavior after reconnecting, real terminal authorization and cancellation. Test a separately mounted thumbnail cache and verify recovery after a new thumbnail appears. |
| Software | Use trusted installers and a disposable account. Compare the installed version and dependencies with the review. Check cancellation at each prompt, a normal password prompt in Foot, application launch, removal, remaining remotes and files, and original desktop shortcuts and default applications. Record the runtime versions and any permissions the program requested. |

For each result include the Korsi revision, distribution, desktop, Qt, Quickshell and Niri versions, relevant device class, display scale, steps, expected and observed behavior and any recovery needed. Keep untested combinations marked as such.

## Manual checks and screenshots

1. Launch `./korsi safe-mode`. Try each theme, layout and wallpaper variant. Drag a bar module and repeat with arrow keys. Compare designs, view the desktop, return, undo and redo, then close Studio and try both Discard and Apply.
2. Save a named copy, rename it using Persian text, replace it and restore the library. Select another layout, import the copied JSON, undo the import and check that a malformed paste leaves the draft alone.
3. Maximize a window with the dock on the bottom, left or right. Move to the corresponding edge, hover an icon and then move away. Try the bottom bar as well.
4. Open the launcher, use keyboard search and try an arithmetic expression. Move a window between workspaces. Type in Canvas Notes and switch to Text Editor. Check that the text survives switching tasks.
5. Test both interface fonts, reduced motion, high contrast and keyboard navigation at 720 × 500 and at a larger size. Check focus rings, text clipping, tooltips, the compact preview button and the date panel. Check the host console for QML diagnostics.

With PySide6 Essentials installed, the commands below regenerate ten [preview screenshots](images/) from the offscreen window and convert eighteen images from the full nested session captured above. Use a fresh capture directory and include `--services --atspi` for the preferred output screenshot. Use `.venv/bin/python` if using the local virtual environment. The clock and calendar show local time. The Performance screenshot shows one test process during a disposable session. See the [measurement limits](architecture.md#performance-readings).

```sh
python3 tools/screenshots.py
python3 tools/screenshots.py --session build/session
```

## Rebuilding the artwork

The artwork is already included. To regenerate it with Python 3.12 and a system Cairo library:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r tools/requirements-art.txt
.venv/bin/python tools/brand.py
.venv/bin/python tools/wallpapers.py
.venv/bin/python tools/readme_art.py
./tools/catalog.sh
```

`brand.py` derives the identity variants, outlined lockups, favicon and shadow from `assets/brand/korsi.svg` and Inter. The app icons and terminal mark are maintained directly. `wallpapers.py` renders all twelve originals and twelve thumbnails. `--previews-only` resizes existing originals. To try a single pair without touching the originals, run `.venv/bin/python tools/wallpapers.py mist --width 1280 --out build/studies`. Encoding may vary with library versions.

`readme_art.py` builds the README banner from the folded K, Inter, the Fold wallpaper and the Studio window in `docs/images/lahaf.webp`. It also builds the two wallpaper strips for light and dark color schemes. Run it again after refreshing the screenshots or artwork. If Studio’s default size or position changes, adjust the crop in `banner()`.

To regenerate the picker, save [`@twemoji/svg` 15.0.0](https://registry.npmjs.org/@twemoji/svg/-/svg-15.0.0.tgz) as `build/svg-15.0.0.tgz`, then run `.venv/bin/python tools/emoji.py build/svg-15.0.0.tgz`. The script verifies the pinned SHA-512 before reading the SVGs in [picker order](../shell/models/Characters.js). CairoSVG 2.9.1 and Pillow 13.0.0 reproduced the 148,692-byte sheet and [package license](../assets/emoji/LICENSE) byte for byte. See [artwork credit](../THIRD_PARTY.md#bundled-icons).

## Source archive

`./tools/build.sh --source` creates `build/korsi-0.6.0-dev.3.tar.gz` using Bash, GNU tar and gzip. It packages the preview, Software and Essentials windows, session scripts and Niri configuration, the Rust workspace, clipboard helper source, Fedora packaging, the offline installer scripts, documentation, tests, tools, notices and artwork. The source list excludes development binaries, the vendored Cargo archive, caches, the Git directory and local user profiles. Run the preview directly from an extracted tree or build the helpers for Storage and the nested session. The archive uses a fixed timestamp by default; set `SOURCE_DATE_EPOCH` to select another timestamp. See [Fedora packaging](../packaging/README.md) for the offline builders, local test signatures and the UEFI lifecycle fixture.

```sh
./tools/build.sh --source
sha256sum build/korsi-0.6.0-dev.3.tar.gz > build/source.sha256
./tools/build.sh --source
sha256sum --check build/source.sha256
```
