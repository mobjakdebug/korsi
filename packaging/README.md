# Fedora 45 packages

These RPMs are for **local x86-64 Fedora 45 development**. Use a disposable guest for package transactions. Use the [source launcher](../README.md#start-here) on your regular desktop. Binary distribution is pending a project-wide license decision and a review of [third-party source and notices](../THIRD_PARTY.md#local-fedora-rpms).

| RPM | Purpose |
| --- | --- |
| `korsi-0.4.0~dev.3-1.fc45.x86_64.rpm` | Installs the `korsi` launcher, Rust helper, QML and artwork. The **Lahaf Studio** application opens in a window. |
| `korsi-0.4.0~dev.3-2.fc45.x86_64.rpm` | The same application with a later RPM release number for upgrade and downgrade testing. |
| `korsi-quickshell-0.3.2-1.fc45.x86_64.rpm` | Installs the private runtime under `/usr/libexec/korsi/quickshell`. Fedora's `/usr/bin/qs` and its configuration stay in place. |

The Korsi packages own no login session entry or display-manager settings. Niri is optional. Installing Fedora's own `niri` RPM adds its **Niri** login option; `korsi session` explicitly starts a nested session inside your current desktop. See [architecture](../docs/architecture.md#fedora-package-layout) for the launcher and storage behavior.

## Verify the inputs

Use an unprivileged account on x86-64 Linux. Input preparation needs Python 3.12+ with the distribution's `hawkey` bindings (from `python3-hawkey` on Fedora and Ubuntu), RPM tools with `rpmkeys`, and GnuPG. The [pins](fedora/inputs.json) record the Fedora signing fingerprint, release metadata, image and signed checksum, Quickshell revision, and the digest of each dependency lock. The guest sets are resolved against the [exact Cloud inventory](fedora/cloud-packages.txt) with weak dependencies disabled.

From the repository root, fetch and verify the inputs once. Use a fresh cache or one with the same pins; a mismatched file fails verification. Leave out `--fetch` to verify an existing cache offline.

```sh
cache=build/fedora45
python3 -B packaging/fedora/inputs.py --cache "$cache" --fetch \
  cloud quickshell builder guest-existing guest-preview guest-nested
```

The `integration` closure adds the automated test tools. The `candidates` closure records optional Thunar, Ristretto and Tumbler dependencies. These applications have not been selected as defaults. Both closures can be prepared with the same input tool.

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
```

Use a new destination for each build. The output contains unsigned binary RPMs, source RPMs, build logs and `buildinfo.json` with input and output SHA-256 digests. The sandbox fixes the build hostname, timestamps and internal paths recorded by RPM and Quickshell. Use the same build job count for comparisons. Keep a copy of the source archive before running `./tools/build.sh --source` with a different timestamp. `rpm --vendor` selects an existing Cargo archive.

## Disposable UEFI lifecycle test

Install QEMU (including `qemu-img`), x86-64 OVMF and one ISO tool (`genisoimage`, `mkisofs` or `xorriso`). Set `OVMF_CODE` and `OVMF_VARS` together if the files are outside their usual paths. Run as a regular user. The test uses software emulation, a fresh overlay and copied UEFI variables. It has no NIC, shared home or physical disk access.

```sh
a="$cache/build-a"
b="$cache/release-2"
python3 -B packaging/fedora/build.py --cache "$cache" sign-test "$cache/signed" \
  "$a/korsi-quickshell-0.3.2-1.fc45.x86_64.rpm" \
  "$a/korsi-0.4.0~dev.3-1.fc45.x86_64.rpm" \
  "$b/korsi-0.4.0~dev.3-2.fc45.x86_64.rpm"

signed="$cache/signed"
python3 -B packaging/fedora/lifecycle.py --cache "$cache" --log "$cache/lifecycle.log" \
  "$signed/local-test.asc" "$signed/runtime.rpm" "$signed/app1.rpm" "$signed/app2.rpm"
```

`sign-test` signs copies in an isolated keyring and discards the private key. Its public key is only for the disposable guest. The fixture checks the signed inputs, installs a baseline Sway and system Quickshell environment, tests the installed entry and visible preview, then upgrades, downgrades and removes Korsi. It compares the exact RPM inventory, the original session entries and login defaults, manually maintained files, design JSON and dock pins. The optional final phase installs Fedora's Niri RPM separately and checks an explicit nested session on Sway. Use `--preview-only` to omit that phase. A successful run emits `KORSI_LIFECYCLE_PASS` and powers off cleanly; it leaves the serial log for review.

## Qt and Quickshell updates

Quickshell uses Qt private APIs. When Qt changes, update the pinned dependency inputs, rebuild the private runtime against that Qt release and rerun the [preview and nested checks](../docs/testing.md) and the package lifecycle. Keep the version checks in [the runtime spec](fedora/korsi-quickshell.spec) and the dependency locks aligned, including for patch updates. Keep the private binary and its QML metadata together. Do not overwrite Fedora's system runtime or disable package signature verification to make an update work.
