# Local development RPM. The original Korsi source has no project-wide
# distribution license yet. See THIRD_PARTY.md for the bundled material.
%global upstream_version 0.4.0-dev.3
%global private_dir %{_libexecdir}/korsi
%global debug_package %{nil}

Name:           korsi
Version:        0.4.0~dev.3
Release:        %{?korsi_test_release}%{!?korsi_test_release:1}%{?dist}
Summary:        Lahaf Studio and the Korsi desktop preview
License:        LicenseRef-Korsi-local-test AND OFL-1.1 AND GPL-3.0-only AND ISC AND MIT AND MPL-2.0 AND Unicode-3.0
URL:            https://github.com/mobjakdebug/korsi
Source0:        korsi-%{upstream_version}.tar.gz
Source1:        korsi-crates-%{upstream_version}.tar.gz
ExclusiveArch:  x86_64

BuildRequires:  cargo rust gcc binutils desktop-file-utils diffutils tar gzip redhat-rpm-config
Requires:       korsi-quickshell%{?_isa} = 0.3.2
Requires:       bash coreutils glib2 fontconfig shared-mime-info
Requires:       qt6-qtimageformats qt6-qtsvg

%description
Edit a desktop design in Lahaf Studio, preview a Korsi desktop in a window,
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
install -m 755 korsi target/release/korsi-core "$dst"
ln -s ../libexec/korsi/korsi %{buildroot}%{_bindir}/korsi
install -m 644 Preview.qml shell.qml session.qml "$dst"
cp -a apps assets forma lahaf settings shell themes "$dst"
cp -a session/. "$dst/session"
install -m 644 tools/qt_preview.py "$dst/tools"
printf '%s\n' '%{version}-%{release}' > "$dst/package-release"
install -D -m 644 packaging/fedora/org.korsi.Preview.desktop %{buildroot}%{_datadir}/applications/org.korsi.Preview.desktop
install -D -m 644 assets/brand/korsi.svg %{buildroot}%{_datadir}/icons/hicolor/scalable/apps/org.korsi.Preview.svg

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
cargo test --locked --offline --release
desktop-file-validate %{buildroot}%{_datadir}/applications/org.korsi.Preview.desktop
%{buildroot}%{_bindir}/korsi --version | grep -Fx 'Korsi Desktop %{upstream_version} (Aurora)'
%{buildroot}%{private_dir}/korsi-core --version | grep -Fx 'korsi-core %{upstream_version}'

%files
%doc README.md
%license THIRD_PARTY.md crate-notices
%dir %{private_dir}
%{private_dir}/apps/
%{private_dir}/assets/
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
%{private_dir}/package-release
%{private_dir}/session.qml
%{private_dir}/shell.qml
%{_bindir}/korsi
%{_datadir}/applications/org.korsi.Preview.desktop
%{_datadir}/icons/hicolor/scalable/apps/org.korsi.Preview.svg

%changelog
* Sun Dec 27 2026 Korsi development <192719139+mobjakdebug@users.noreply.github.com> - 0.4.0~dev.3-1
- Package the preview and the optional nested launcher for local Fedora tests.
