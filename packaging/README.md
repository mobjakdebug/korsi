# Fedora 45 packages

These RPMs are for **local x86-64 Fedora 45 development**. Use a disposable guest for package transactions. Use the [source launcher](../README.md#start-here) on your regular desktop. Binary distribution is pending a project-wide license decision and a review of [third-party source and notices](../THIRD_PARTY.md#local-fedora-rpms).

| RPM | Purpose |
| --- | --- |
| `korsi-0.6.0~dev.3-1.fc45.x86_64.rpm` | Installs the launcher, Rust helper, Wayland clipboard helper, QML, Essentials bridge, artwork and **Lahaf Studio**, **Korsi Essentials** and **Korsi Software** desktop entries. |
| `korsi-0.6.0~dev.3-2.fc45.x86_64.rpm` | The same application with a later RPM release number for upgrade and downgrade testing. |
| `korsi-quickshell-0.3.2-1.fc45.x86_64.rpm` | Installs the private runtime under `/usr/libexec/korsi/quickshell`. Fedora's `/usr/bin/qs` and its configuration stay in place. |

The Korsi packages own no login session entry or display-manager settings. Niri is optional. Installing Fedora's own `niri` RPM adds its **Niri** login option; `korsi session` explicitly starts a nested session inside your current desktop. Essentials uses Python 3, DNF5 and RPM. Foot and sudo enable interactive transactions on Wayland; `nmcli` supplies optional connection status. See [architecture](../docs/architecture.md#fedora-package-layout) for the launcher and storage behavior.

The [Software entry](fedora/org.korsi.Software.desktop) accepts one local file via `%f`. The package leaves `mimeapps.list` alone. Wine, Podman, Distrobox and Flatpak are optional and stay outside the base package. See [compatibility requirements](../docs/software.md).

## Verify the inputs

Use an unprivileged account on x86-64 Linux. Input preparation needs Python 3.12+ with the distribution's `hawkey` bindings (from `python3-hawkey` on Fedora and Ubuntu), RPM tools with `rpmkeys`, and GnuPG. The [pins](fedora/inputs.json) record the Fedora signing fingerprint, release metadata, image and signed checksum, Quickshell revision, and the digest of each dependency lock. The guest sets are resolved against the [exact Cloud inventory](fedora/cloud-packages.txt) with weak dependencies disabled.

From the repository root, fetch and verify the inputs once. Use a fresh cache or one with the same pins; a mismatched file fails verification. Leave out `--fetch` to verify an existing cache offline.

```sh
cache=build/fedora45
python3 -B packaging/fedora/inputs.py --cache "$cache" --fetch \
  cloud quickshell builder guest-existing guest-preview guest-nested
```

The `integration` closure adds the automated test tools. The `candidates` closure records optional Thunar, Ristretto and Tumbler dependencies. These applications have not been selected as defaults. For the optional interactive guest test, also request `guest-handoff`. This adds `wtype` to the `guest-nested` set for input on a private virtual display. The test packages stay out of the installer image.

For a smaller application-only workflow, request just `builder quickshell` and follow the transactions section below. The independent `catalog` target compares all 67,222 bundled names and 62 curated entries with Fedora’s x86-64 and noarch packages. It needs only `repomd.xml` and the 16,188,209-byte compressed primary index. It downloads no application RPMs. With `zstd` installed, the [generator](../tools/fedora_catalog.py) can also check the list by streaming Fedora’s XML. Pass `--write` to the generator to rebuild the compressed file.

```sh
python3 -B packaging/fedora/inputs.py --cache "$cache" --fetch catalog
python3 -B tools/fedora_catalog.py --cache "$cache"
```

## Offline RPM builds

Install Bubblewrap with unprivileged user namespaces enabled, `rpm2cpio`, `cpio`, Bash, GNU tar and gzip on the host. The builder uses a fresh Fedora filesystem and a separate network namespace. Its toolchain comes from the verified `builder` lock, including Rust 1.98.1, Clang 23.1.2 and Qt 6.11.2. No container image or host RPM installation is needed.

Prepare the Cargo archive from the pinned [Cargo.lock](../Cargo.lock). The first `cargo vendor` may use the network. The RPM checks the expected archive digest in [its spec](fedora/korsi.spec). Packaging the vendor directory normalizes file modes, ownership and timestamps.

```sh
cargo vendor --locked "$cache/vendor"
python3 -B packaging/fedora/build.py --cache "$cache" vendor-archive "$cache/vendor"

source_archive="$cache/korsi-rpm-source.tar.gz"
cp "$(SOURCE_DATE_EPOCH=1798329600 ./tools/build.sh --source)" "$source_archive"
python3 -B packaging/fedora/build.py --cache "$cache" rpm both "$cache/build-a" --source "$source_archive"
python3 -B packaging/fedora/build.py --cache "$cache" rpm both "$cache/build-b" --source "$source_archive"
python3 -B packaging/fedora/build.py --cache "$cache" rpm app "$cache/release-2" --source "$source_archive" --app-release 2

# Compare both binary RPMs and both SRPMs before signing any copies.
for rpm in "$cache/build-a/"*.rpm; do
  cmp "$rpm" "$cache/build-b/${rpm##*/}" || exit 1
done
cmp "$cache/build-a/buildinfo.json" "$cache/build-b/buildinfo.json"
```

Use a new destination for each build. The output contains unsigned binary RPMs, source RPMs, build logs and `buildinfo.json` with input and output SHA-256 digests. The sandbox fixes the build hostname, timestamps and internal paths recorded by RPM and Quickshell. Use the same build job count for comparisons. Keep a copy of the source archive before running `./tools/build.sh --source` with a different timestamp. `rpm --vendor` selects an existing Cargo archive.

## Sign disposable copies

`sign-test` signs copies in an isolated keyring and discards the private key. The public key expires after one day. Keep it inside the isolated test environments. Both the DNF5 check and the optional guest use these copies.

For recovery testing, add `--previous /path/to/korsi-0.4.0~dev.3-1.fc45.x86_64.rpm` after `sign-test` below. Use a trusted **unsigned** build from the [previous source](../iso/README.md#prepare-the-cache-and-build-offline). The cross-version test re-signs a copy with the same temporary key as the new packages. It never rewrites an existing ISO or uses the ISO’s expired test key.

```sh
a="$cache/build-a"
b="$cache/release-2"
python3 -B packaging/fedora/build.py --cache "$cache" sign-test "$cache/signed" \
  "$a/korsi-quickshell-0.3.2-1.fc45.x86_64.rpm" \
  "$a/korsi-0.6.0~dev.3-1.fc45.x86_64.rpm" \
  "$b/korsi-0.6.0~dev.3-2.fc45.x86_64.rpm"
```

For the installer alone, omit the final release-2 argument. The upgrade tests still need both application versions.

## Offline Essentials transactions

Use the same unprivileged build account and install `createrepo_c`. With a fresh cache, the first command fetches release metadata and any missing packages from the pinned 492-RPM Fedora set (about 482 MiB of RPMs in total). It skips the netinst and Cloud images. If `installer.lock`, the RPMs and `fedora45.asc` are already present, omit `--fetch` to validate them offline.

```sh
python3 -B iso/image_inputs.py --cache "$cache" --fetch --packages-only
python3 -B packaging/fedora/transactions.py --cache "$cache" "$cache/signed" \
  "$a/korsi-0.6.0~dev.3-1.fc45.x86_64.rpm"
```

The [harness](fedora/transactions.py) creates two `file://` repositories, a temporary Fedora filesystem and disconnected Bubblewrap namespaces. The first runs queries as an ordinary user. The second registers the 489 unpacked seed packages in a disposable RPM database, then uses DNF5 to install Foot and its missing dependency, install a signed local RPM, and install, upgrade, downgrade and remove Korsi. It runs without a host root account. The [test client](../tests/dnf5.py) supplies answers to the isolated DNF5 prompt in place of Foot and sudo. It checks signature failures, cancellation, exact versions and preservation of user data and existing configuration. Look for `KORSI_ESSENTIALS_DNF_PASS`. The seed skips system account creation and installation scripts; testing boot and interactive authorization takes a separate environment.

A third namespace starts with an empty user cache and the final RPM database mounted read-only. It checks the estimate for Korsi plus its runtime, or for one selected update with `--desktop`. Look for `KORSI_ESTIMATE_PASS` and an unchanged inventory.

### Recovery and installed desktop

With `previous.rpm` present, the same command also tests a signed **0.4 → current → 0.4 → current** cycle. It applies a selected release-2 update, returns to release 1, checks that the Software bridge refuses the older signed RPM, then uses the separate `dnf5 downgrade` command to test cancellation and deliberate rollback. The final upgrade uses the reviewed local file with all repositories disabled. Look for `KORSI_DOWNGRADE_BLOCKED` and `KORSI_ROLLBACK_PASS`. [What survived the 0.5 rollback](../docs/testing.md#signed-upgrades-and-rollback)

For the optional desktop check, prepare `guest-existing` and use `--desktop`. It needs the four signed RPMs, including `previous.rpm`, and ten extra Fedora packages beyond the installer lock. No Cloud image or QEMU is needed.

```sh
python3 -B packaging/fedora/inputs.py --cache "$cache" --fetch guest-existing
python3 -B packaging/fedora/transactions.py --desktop --cache "$cache" "$cache/signed" \
  "$a/korsi-0.6.0~dev.3-1.fc45.x86_64.rpm"
```

After removal the harness reinstalls the signed pair. It starts Fedora’s Quickshell with a manual configuration, launches the three installed menu entries and checks an explicit nested Niri session on Sway. The desktop sees the recovered test home, installed files and read-only fixtures. Look for `KORSI_INSTALLED_DESKTOP_PASS`.

## Disposable UEFI lifecycle test

Install QEMU (including `qemu-img`), x86-64 OVMF and one ISO tool (`genisoimage`, `mkisofs` or `xorriso`). Set `OVMF_CODE` and `OVMF_VARS` together if the files are outside their usual paths. Run as a regular user. The test uses software emulation, a fresh overlay and copied UEFI variables. It has no NIC, shared home or physical disk access. The default timeout is 4,600 host seconds. Use `--timeout SECONDS` to adjust it. Guest timestamps can advance much more slowly than the host clock.

```sh
signed="$cache/signed"
python3 -B packaging/fedora/lifecycle.py --cache "$cache" --log "$cache/lifecycle.log" \
  "$signed/local-test.asc" "$signed/runtime.rpm" "$signed/app1.rpm" "$signed/app2.rpm"
```

The fixture checks the signed inputs, installs a baseline Sway and system Quickshell environment, opens all three Korsi applications, then upgrades, downgrades and removes Korsi. It compares the exact RPM inventory, the original session entries and login defaults, manually maintained files, design JSON, Essentials preferences and dock pins. The optional final phase installs Fedora's Niri RPM separately and checks an explicit nested session on Sway. Use `--preview-only` to omit that phase. A successful run emits `KORSI_LIFECYCLE_PASS` and powers off cleanly; it leaves the serial log for review.

For a separate test of **Foot → sudo → DNF5**, prepare the additional lock and include `--handoff` in the guest command:

```sh
python3 -B packaging/fedora/inputs.py --cache "$cache" --fetch guest-handoff
python3 -B packaging/fedora/lifecycle.py --handoff --cache "$cache" --log "$cache/handoff.log" \
  "$signed/local-test.asc" "$signed/runtime.rpm" "$signed/app1.rpm" "$signed/app2.rpm"
```

This phase opens the installed Software window with a local RPM and uses the Fedora Cloud user’s existing sudo policy. It drives the review with `wtype` and sends `n` and then `y` to Foot in separate transactions, exclusively on the guest’s private Sway display. It checks the full package inventory after cancellation, the installed release after approval, and that the original window stays open throughout the update. It then submits the older signed RPM directly to the bridge. The bridge must reject that request before opening Foot, with the RPM inventory unchanged. Look for `KORSI_HANDOFF_CANCEL_PASS`, `KORSI_HANDOFF_DOWNGRADE_BLOCKED` and `KORSI_HANDOFF_PASS` before the final lifecycle marker. The test never enters a password or changes sudo policy. Workstation authorization prompts need a separate check.

## Qt and Quickshell updates

Quickshell uses Qt private APIs. When Qt changes, update the pinned dependency inputs, rebuild the private runtime against that Qt release and rerun the [preview and nested checks](../docs/testing.md) and the package lifecycle. Keep the version checks in [the runtime spec](fedora/korsi-quickshell.spec) and the dependency locks aligned, including for patch updates. Keep the private binary and its QML metadata together. Do not overwrite Fedora's system runtime or disable package signature verification to make an update work.
