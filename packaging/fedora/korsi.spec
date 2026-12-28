# Local development RPM. The original Korsi source has no project-wide
# distribution license yet. See THIRD_PARTY.md for the bundled material.
%global upstream_version 0.6.0-dev.3
%global private_dir %{_libexecdir}/korsi
%global debug_package %{nil}

Name:           korsi
Version:        0.6.0~dev.3
Release:        %{?korsi_test_release}%{!?korsi_test_release:1}%{?dist}
Summary:        Korsi Software, Essentials, Lahaf Studio and the desktop preview
License:        LicenseRef-Korsi-local-test AND OFL-1.1 AND GPL-3.0-only AND CC-BY-4.0 AND ISC AND MIT AND MPL-2.0 AND Unicode-3.0 AND HPND-sell-variant
URL:            https://github.com/mobjakdebug/korsi
Source0:        korsi-%{upstream_version}.tar.gz
Source1:        korsi-crates-%{upstream_version}.tar.gz
ExclusiveArch:  x86_64

BuildRequires:  cargo rust gcc binutils desktop-file-utils diffutils tar gzip redhat-rpm-config
BuildRequires:  gcc-c++ pkgconf-pkg-config qt6-qtbase-devel wayland-devel wayland-protocols-devel
Requires:       korsi-quickshell%{?_isa} = 0.3.2
Requires:       bash coreutils glib2 fontconfig shared-mime-info
Requires:       qt6-qtimageformats qt6-qtsvg
Requires:       python3 dnf5 rpm
Suggests:       foot sudo NetworkManager

%description
Browse Fedora applications and programming languages, or open local
installers in Korsi Software. Review Fedora packages, select
mirrors and manage thumbnail caches in Korsi Essentials. Edit a design
in Lahaf Studio, preview a desktop in a window,
or start a nested session explicitly if Niri is installed separately. This
package does not set up a login session or change the current desktop.

%prep
%autosetup -n korsi-%{upstream_version}
echo '7dda257896c3e79528f35695be2e424ee74f626d51ba4e35eb59db5d42353f4e  %{SOURCE1}' | sha256sum -c -
tar -xzf %{SOURCE1}
mkdir -p .cargo
cat > .cargo/config.toml <<'EOF'
[source.crates-io]
replace-with = "vendored-sources"
[source.vendored-sources]
directory = "vendor"
EOF

%build
export CARGO_HOME="$PWD/.cargo-home" CARGO_NET_OFFLINE=true
export RUSTFLAGS="-C linker=/usr/bin/gcc -C link-arg=-fuse-ld=bfd --remap-path-prefix=$PWD=/usr/src/korsi"
./tools/build.sh

%install
dst=%{buildroot}%{private_dir}
install -d "$dst"/{session,tools} %{buildroot}%{_bindir}
install -m 755 korsi target/release/korsi-core target/release/korsi-clipboard "$dst"
cp %{_datadir}/wayland-protocols/staging/ext-data-control/ext-data-control-v1.xml .
ln -s ../libexec/korsi/korsi %{buildroot}%{_bindir}/korsi
install -m 644 Preview.qml shell.qml session.qml essentials.qml software.qml UtilityHost.qml "$dst"
cp -a apps assets essentials forma lahaf settings shell themes "$dst"
cp -a session/. "$dst/session"
install -m 644 tools/qt_preview.py "$dst/tools"
printf '%s\n' '%{version}-%{release}' > "$dst/package-release"
install -D -m 644 packaging/fedora/org.korsi.Preview.desktop %{buildroot}%{_datadir}/applications/org.korsi.Preview.desktop
install -D -m 644 assets/brand/korsi.svg %{buildroot}%{_datadir}/icons/hicolor/scalable/apps/org.korsi.Preview.svg
install -D -m 644 packaging/fedora/org.korsi.Essentials.desktop %{buildroot}%{_datadir}/applications/org.korsi.Essentials.desktop
install -D -m 644 assets/icons/apps/apps.svg %{buildroot}%{_datadir}/icons/hicolor/scalable/apps/org.korsi.Essentials.svg
install -D -m 644 packaging/fedora/org.korsi.Software.desktop %{buildroot}%{_datadir}/applications/org.korsi.Software.desktop
install -D -m 644 assets/icons/apps/software.svg %{buildroot}%{_datadir}/icons/hicolor/scalable/apps/org.korsi.Software.svg

mkdir -p crate-notices
for crate in vendor/*; do
    install -d "crate-notices/${crate##*/}"
    for notice in "$crate"/LICENSE* "$crate"/COPYING "$crate"/UNLICENSE; do
        if test -f "$notice"; then install -m 644 "$notice" "crate-notices/${crate##*/}/"; fi
    done
    test -n "$(ls -A "crate-notices/${crate##*/}")"
done

%check
export CARGO_HOME="$PWD/.cargo-home" CARGO_NET_OFFLINE=true
export RUSTFLAGS="-C linker=/usr/bin/gcc -C link-arg=-fuse-ld=bfd --remap-path-prefix=$PWD=/usr/src/korsi"
bash tools/clipboard.sh --test
cargo test --locked --offline --release
desktop-file-validate %{buildroot}%{_datadir}/applications/org.korsi.Preview.desktop
desktop-file-validate %{buildroot}%{_datadir}/applications/org.korsi.Essentials.desktop
desktop-file-validate %{buildroot}%{_datadir}/applications/org.korsi.Software.desktop
%{buildroot}%{_bindir}/korsi software status | grep -F '"runtimes":'
%{buildroot}%{_bindir}/korsi essentials status | grep -F '"prefs":'
%{buildroot}%{_bindir}/korsi storage scan | grep -F '"available":'
%{buildroot}%{_bindir}/korsi --version | grep -Fx 'Korsi Desktop %{upstream_version} (Aurora)'
%{buildroot}%{private_dir}/korsi-core --version | grep -Fx 'korsi-core %{upstream_version}'

%files
%doc README.md
%license THIRD_PARTY.md crate-notices ext-data-control-v1.xml
%dir %{private_dir}
%{private_dir}/apps/
%{private_dir}/assets/
%{private_dir}/essentials/
%{private_dir}/essentials.qml
%{private_dir}/software.qml
%{private_dir}/UtilityHost.qml
%{private_dir}/forma/
%{private_dir}/lahaf/
%{private_dir}/session/
%{private_dir}/settings/
%{private_dir}/shell/
%{private_dir}/themes/
%{private_dir}/tools/
%{private_dir}/Preview.qml
%{private_dir}/korsi
%{private_dir}/korsi-core
%{private_dir}/korsi-clipboard
%{private_dir}/package-release
%{private_dir}/session.qml
%{private_dir}/shell.qml
%{_bindir}/korsi
%{_datadir}/applications/org.korsi.Preview.desktop
%{_datadir}/icons/hicolor/scalable/apps/org.korsi.Preview.svg
%{_datadir}/applications/org.korsi.Essentials.desktop
%{_datadir}/icons/hicolor/scalable/apps/org.korsi.Essentials.svg
%{_datadir}/applications/org.korsi.Software.desktop
%{_datadir}/icons/hicolor/scalable/apps/org.korsi.Software.svg

%changelog
* Mon Dec 28 2026 Korsi development <192719139+mobjakdebug@users.noreply.github.com> - 0.6.0~dev.3-1
- Add an opt-in Super+V history, persistent pins and offline emoji in nested Niri.

* Mon Dec 28 2026 Korsi development <192719139+mobjakdebug@users.noreply.github.com> - 0.6.0~dev.2-1
- Select the newest Fedora build across architectures in the catalog and package reviews.

* Mon Dec 28 2026 Korsi development <192719139+mobjakdebug@users.noreply.github.com> - 0.6.0~dev.1-1
- Browse the Fedora 45 catalog offline and index Fedora mirrors on demand.
- Review optional tools directly, including Distrobox and Podman together.

* Mon Dec 28 2026 Korsi development <192719139+mobjakdebug@users.noreply.github.com> - 0.5.0~dev.4-1
- Preview dependency counts, RPM sizes and disk usage using the local DNF5 cache.

* Mon Dec 28 2026 Korsi development <192719139+mobjakdebug@users.noreply.github.com> - 0.5.0~dev.3-1
- Check RPM version ordering during review and before the interactive transaction.
- Accept copy actions only when dropping an installer. Preserve Persian filenames in review.
- Explain per-user Flatpak sources that may survive cancellation or removal.
- Describe blocked installers on the focused Cancel control in both languages.
- Keep Quickshell from reloading drafts and reviews on file replacement.
- Check local rootless Podman, the Distrobox label and the shared home before APT.

* Mon Dec 28 2026 Korsi development <192719139+mobjakdebug@users.noreply.github.com> - 0.5.0~dev.2-1
- Add Korsi Software and a file manager action for local installers.

* Mon Dec 28 2026 Korsi development <192719139+mobjakdebug@users.noreply.github.com> - 0.5.0~dev.1-1
- Add the bilingual Essentials window and on-demand system tools.

* Sun Dec 27 2026 Korsi development <192719139+mobjakdebug@users.noreply.github.com> - 0.4.0~dev.3-1
- Package the preview and the optional nested launcher for local Fedora tests.
