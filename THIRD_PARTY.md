# Third-party notices

These notices apply to the listed files and dependencies. They do not grant a project-wide license to the original Korsi source, branding or wallpapers.

## Bundled fonts

The variable TrueType files in [assets/fonts](assets/fonts/) use the SIL Open Font License 1.1. Each file retains its own name and copyright metadata.

| Typeface | Upstream | Notice |
| --- | --- | --- |
| Inter 4.001 | [The Inter Project Authors](https://github.com/rsms/inter) | [Inter OFL](assets/fonts/Inter-OFL.txt) |
| JetBrains Mono 2.211 | [The JetBrains Mono Project Authors](https://github.com/JetBrains/JetBrainsMono) | [JetBrains Mono OFL](assets/fonts/JetBrainsMono-OFL.txt) |
| Vazirmatn 33.003 | [The Vazirmatn Project Authors](https://github.com/rastikerdar/vazirmatn) | [Vazirmatn OFL](assets/fonts/Vazirmatn-OFL.txt) |

The Korsi wordmarks and installer lockup use outlined Inter lettering. The geometric K is drawn separately.

## Bundled icons

- [Lucide](assets/icons/lucide/): 73 unmodified SVGs from [`lucide-static` 0.468.0](https://www.npmjs.com/package/lucide-static/v/0.468.0). Copyright Lucide Contributors, with portions from Feather by Cole Bemis. See the [ISC notice](assets/icons/lucide/LICENSE) and [Feather MIT notice](assets/icons/lucide/FEATHER-LICENSE). Forma tints these files at display time.
- [Papirus](assets/icons/papirus/): 50 unmodified 64 px SVG source files from [Papirus Icon Theme, revision `e37bfc3183`](https://github.com/PapirusDevelopmentTeam/papirus-icon-theme/tree/e37bfc3183379430e26bf46769c7e8cd715a8c10/Papirus/64x64), by Alexey Varfolomeev and the [Papirus contributors](https://github.com/PapirusDevelopmentTeam/papirus-icon-theme/blob/e37bfc3183379430e26bf46769c7e8cd715a8c10/AUTHORS), under the [GNU GPL v3](assets/icons/papirus/LICENSE). The folder icon comes from `places/folder-blue.svg`. All other filenames match the files under `apps/`.
- [Rust logo with white outline](assets/icons/apps/rust-logo-white-outline.svg), unmodified, from the [Rust Project artwork collection](https://github.com/rust-lang/rust-artwork/tree/7b54b6689dc310db2f301d7bcda847f016bd447c/logo), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The Rust logo and Rust and Cargo names are registered trademarks of the Rust Foundation. They identify the language and tools. Korsi is independent of the Rust Project and Rust Foundation.
- [Twemoji](https://github.com/jdecked/twemoji) graphics by Twitter, Inc. and other contributors, licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The [picker sheet](assets/emoji/twemoji.webp) and screenshots use 128 designs from [`@twemoji/svg` 15.0.0](https://www.npmjs.com/package/@twemoji/svg/v/15.0.0). Korsi [rasterizes the SVGs](tools/emoji.py) at 48 × 48 px and arranges them in a lossless WebP grid. The [MIT notice](assets/emoji/LICENSE) covers Samuel Kopp’s SVG package. The artwork retains the attribution license above.

The [compressed list](essentials/fedora45.txt.gz) contains binary package names from the Fedora Project's Fedora 45 release. [Regenerate or verify it](tools/fedora_catalog.py) from the [pinned repository metadata](packaging/fedora/inputs.json). Package descriptions, versions and RPMs are fetched separately at the user's request.

Firefox is a trademark of the Mozilla Foundation. The preview tile identifies an offline guide. In a Niri session, Korsi can launch a separately installed browser and use icons from the local icon theme. Other product names and marks belong to their respective owners. The screenshots in `docs/images/` show Korsi and related test workflows, including [Thunar](https://docs.xfce.org/xfce/thunar/start), [Wine](https://www.winehq.org/) and [7-Zip](https://www.7-zip.org/) by Igor Pavlov.

## Runtime, build and test dependencies

The preview uses [Qt](https://www.qt.io/licensing/), [Quickshell](https://quickshell.org/) or [Qt for Python](https://doc.qt.io/qtforpython-6/). The nested Wayland session uses [Niri](https://github.com/niri-wm/niri), Quickshell, util-linux `setsid`, D-Bus and GLib/GIO. Optional integrations use Xwayland, [Xwayland Satellite](https://github.com/Supreeeme/xwayland-satellite), PipeWire, NetworkManager, BlueZ, UPower, `gdbus`, `brightnessctl` and `powerprofilesctl`. Python 3 with [PyGObject](https://pygobject.gnome.org/) provides the optional GIO bridge to [XDG Desktop Portal](https://flatpak.github.io/xdg-desktop-portal/), [AT-SPI](https://gitlab.gnome.org/GNOME/at-spi2-core), logind and device service monitoring. These are external programs and services. Development builds in `build/` and `target/` are excluded from the source distribution. Check each upstream license before distributing binaries.

Korsi Software and Essentials use the system’s RPM, DNF5, sudo and Foot for Fedora transactions. Optional compatibility routes use Wine, [Podman](https://podman.io/), [Distrobox](https://distrobox.it/) with an Ubuntu image, or [Flatpak](https://flatpak.org/). The [compatibility checks](docs/testing.md#software-validation) also used an [AppImage runtime](https://github.com/AppImage/type2-runtime), GNU Hello and 7-Zip. The source archive contains none of these external runtimes, packages, installers or container images.

The Rust workspace pins crate versions in [Cargo.lock](Cargo.lock). The Linux build resolves the following dependencies. Inspect the tree with `cargo tree --locked --format '{p} {l}'`.

| License | Crates |
| --- | --- |
| MPL-2.0 | [`freedesktop-desktop-entry` 0.8.4](https://crates.io/crates/freedesktop-desktop-entry/0.8.4) |
| MIT | `quick-xml`, `zmij` |
| MIT or Apache-2.0 | `bstr`, `itoa`, `libc`, `log`, `percent-encoding`, `proc-macro2`, `quote`, `regex-automata`, `serde`, `serde_core`, `serde_derive`, `serde_json`, `syn`, `thiserror`, `thiserror-impl`, `unicase`, `xdg` |
| (MIT or Apache-2.0) and Unicode-3.0 | `unicode-ident` |
| Unlicense or MIT | `memchr` |

Artwork regeneration uses NumPy, SciPy, Pillow, CairoSVG and fontTools. Integration checks use external tools including Weston, Sway, wtype, Xvfb, xdotool, Foot, Grim, libnotify, WirePlumber utilities, dbus-python, python-dbusmock, the GTK portal backend, AT-SPI, Fcitx 5, m17n and xmessage. The optional headless test builds inside a separate [Niri 26.04](https://github.com/niri-wm/niri/tree/v26.04) checkout (GPL-3.0-or-later) and links its libraries and dependencies. The Korsi source archive includes no runtime or test binaries.

### Wayland clipboard protocol

The [clipboard helper](clipboard/main.cpp) links to Qt Gui, Qt Core and `libwayland-client`. [Its build](tools/clipboard.sh) uses `wayland-scanner` to generate bindings from the installed [ext-data-control-v1.xml](https://gitlab.freedesktop.org/wayland/wayland-protocols/-/blob/main/staging/ext-data-control/ext-data-control-v1.xml). The local application RPM ships the XML under `/usr/share/licenses/korsi/`. The protocol notice follows:

```text
Copyright © 2018 Simon Ser
Copyright © 2019 Ivan Molodetskikh
Copyright © 2024 Neal Gompa

Permission to use, copy, modify, distribute, and sell this
software and its documentation for any purpose is hereby granted
without fee, provided that the above copyright notice appear in
all copies and that both that copyright notice and this permission
notice appear in supporting documentation, and that the name of
the copyright holders not be used in advertising or publicity
pertaining to distribution of the software without specific,
written prior permission.  The copyright holders make no
representations about the suitability of this software for any
purpose.  It is provided "as is" without express or implied
warranty.

THE COPYRIGHT HOLDERS DISCLAIM ALL WARRANTIES WITH REGARD TO THIS
SOFTWARE, INCLUDING ALL IMPLIED WARRANTIES OF MERCHANTABILITY AND
FITNESS, IN NO EVENT SHALL THE COPYRIGHT HOLDERS BE LIABLE FOR ANY
SPECIAL, INDIRECT OR CONSEQUENTIAL DAMAGES OR ANY DAMAGES
WHATSOEVER RESULTING FROM LOSS OF USE, DATA OR PROFITS, WHETHER IN
AN ACTION OF CONTRACT, NEGLIGENCE OR OTHER TORTIOUS ACTION,
ARISING OUT OF OR IN CONNECTION WITH THE USE OR PERFORMANCE OF
THIS SOFTWARE.
```

## Local Fedora RPMs

- The **Korsi application RPM** includes the fonts, icons and notices above, and links the locked Rust dependencies. It installs the crate license files under `/usr/share/licenses/korsi/crate-notices/`. Its source RPM contains the Korsi source archive, the exact vendored crate sources (including `freedesktop-desktop-entry` under MPL-2.0) and the build spec.
- The **private Quickshell RPM** builds [Quickshell 0.3.2 at `4f508be5`](https://github.com/quickshell-mirror/quickshell/tree/4f508be500dea6e5732cc3d50382a0048b17e7b1), under LGPL-3.0-only. The exact upstream archive and build spec are in its source RPM. It compiles against the Fedora release's [CLI11](https://github.com/CLIUtils/CLI11) headers (BSD-3-Clause) and the Wayland protocol definitions listed in [the spec](packaging/fedora/korsi-quickshell.spec). It installs the upstream LGPL and GPL texts, the CLI11 notice and the protocol XML carrying the relevant notices under `/usr/share/licenses/korsi-quickshell/`.
- System Qt, Fedora Quickshell, Sway, Niri and Xwayland Satellite remain separate Fedora packages. The [pinned inputs](packaging/fedora/inputs.json) identify the Fedora source of the development and test packages. Keep matching source RPMs, build instructions and notices available if distributing any binaries, and review the obligations for each included component first. The local test signatures do not authorize public distribution.

## Local installer image

The [image builder](iso/image.py) assembles a test ISO from the [pinned Fedora Everything netinst image and Fedora repository](iso/inputs.json) and the two locally built Korsi RPMs above. It copies Fedora's Anaconda runtime, kernel, initramfs, shim, GRUB binaries, font and upstream notice files from the verified media. It supplies Korsi's GRUB configuration and generates the final Kickstart and repository metadata. Fedora's `rpmkeys` executable is also extracted from the pinned Fedora RPM for use inside Anaconda.

The [boot inventory](iso/README.md#inspect-the-fedora-boot-files) checks the kernel, EFI programs and font against Fedora RPM file digests. It also lists possible packages for files and symlinks in the initramfs and installer runtime. The [archive comparison](iso/README.md#compare-files-inside-the-boot-archives) checks file bytes and symlink targets against available signed RPMs. Review [unresolved paths and possible sources](docs/testing.md#fedora-boot-inputs) and the applicable terms. Preserve notices for the installer itself, including firmware and components that never reach the installed disk.

For firmware, use the [WHENCE line references](iso/README.md#check-installer-firmware) and read each relevant section and companion notice. The [results](docs/testing.md#installer-firmware) identify sections with several possible terms, unlisted files and symlinks in place of regular files. The [upstream packaging script](https://git.kernel.org/pub/scm/linux/kernel/git/firmware/linux-firmware.git/plain/copy-firmware.sh) explains compression and `RawFile` handling. Confirm the terms for the actual files on the image before distributing them.

Review [firmware outside WHENCE](docs/testing.md#firmware-outside-whence) separately. Under `/usr/share/licenses/` in the installer runtime, preserve both `atmel-firmware/{COPYING,COPYRIGHT-usb}` notices (object code, accompanying materials and endorsement conditions). Check `spacemit-firmware/LICENSE.spacemit_esos` for the chipset and packaging restrictions on `esos.elf`. Also check `wireless-regdb` and its signed regulatory data separately.

Preserve `b43-openfwwf/{COPYING,LICENSE}`. Fedora labels `b43-openfwwf-5.2-49.fc45` **GPL-2.0-only**. The [three generated files](docs/testing.md#openfwwf-rebuild) matched independent builds from the signed source RPM. Keep that exact source, including the spec, assembly, includes and Makefile, with the [build instructions](iso/README.md#rebuild-openfwwf-offline). Providing corresponding source to recipients remains part of the distribution review.

The [UEFI theme](iso/theme/) uses the folded K and Fold wallpaper. The [artwork script](tools/boot_art.py) renders English and Persian text in Inter and Vazirmatn. `boot.pf2` is a renamed ASCII bitmap subset of Inter, **Korsi Boot**, under the [SIL Open Font License 1.1](assets/fonts/Inter-OFL.txt). The script tints and rasterizes the Lucide monitor, square, book-open and power icons and adds a terminal prompt to the square. Both the full image and the temporary menu preview include the two font notices and the Lucide and Feather notices under `/licenses/`.

The optional [storage planner](iso/README.md#preview-the-storage-planner) adds Python, QML, a theme catalog, a package manifest and a separate [Kickstart path](iso/README.md#review-disks-inside-the-guest). It uses Fedora’s Anaconda session helper and GNOME Kiosk. At launch it reads the selected Qt libraries and plugins, Quickshell, fonts, artwork and icons from the existing RPMs into a temporary directory. Keep the corresponding sources and notices for those packages with any distribution that includes the planner.

Keep the image local. The builder's [packages.tsv report](iso/README.md#prepare-the-cache-and-build-offline) lists source RPM names and license tags for the payload. The [source review tool](iso/README.md#review-the-source-rpms) matches those names to the Fedora source repository and the local RPM build records. [Current coverage](docs/testing.md#payload-source-review) is partial. Before public distribution, review the Fedora components embedded in the boot files, initramfs and installer runtime as well as every RPM on the ISO, including firmware. Record matching source and redistribution terms and preserve the applicable notices. The Fedora source offer copied from the original media describes Fedora's release. Any Korsi distribution needs its own review of how to provide the corresponding source.

The [offline notice collection](iso/README.md#collect-rpm-notices-offline) preserves files marked `%license` and separately lists possible notices by filename. For groups with no selected binary notices, [search the matching sources](iso/README.md#check-the-sources-for-missing-notices), including the separate shim build input. Review the [remaining gaps](docs/testing.md#source-notice-review) and [Fedora's packaging guidance](https://docs.fedoraproject.org/en-US/packaging-guidelines/LicensingGuidelines/) before preparing a distribution.

This lab image retains Fedora release packages and the original installer's Fedora artwork. Review [Fedora's trademark guidelines](https://docs.fedoraproject.org/en-US/legal/trademarks/) for combined distributions before choosing branding for a public image. The pinned inputs and experimental key identify the test artifacts; license, source and trademark obligations are separate release gates.
