# Private runtime for the Fedora 45 lab. Rebuild when Qt changes: upstream
# uses private APIs, including in patch releases. Never replace /usr/bin/qs.
%global revision 4f508be500dea6e5732cc3d50382a0048b17e7b1
%global qt_version 6.11.2
%global private_dir %{_libexecdir}/korsi/quickshell
%global toolchain clang
%global _lto_cflags %{nil}
%global debug_package %{nil}

Name:           korsi-quickshell
Version:        0.3.2
Release:        1%{?dist}
Summary:        Private Quickshell runtime for Korsi development
License:        LGPL-3.0-only AND BSD-3-Clause AND HPND-sell-variant AND MIT
URL:            https://quickshell.org/
Source0:        https://github.com/quickshell-mirror/quickshell/archive/%{revision}.tar.gz#/quickshell-%{revision}.tar.gz
ExclusiveArch:  x86_64

BuildRequires:  cmake ninja-build clang gcc-c++ pkgconf-pkg-config redhat-rpm-config tar gzip
BuildRequires:  qt6-qtbase-private-devel = %{qt_version}
BuildRequires:  qt6-qtdeclarative-devel = %{qt_version}
BuildRequires:  qt6-qtshadertools-devel = %{qt_version}
BuildRequires:  qt6-qtwayland-devel = %{qt_version}
BuildRequires:  cli11-devel wayland-devel wayland-protocols-devel libxcb-devel
BuildRequires:  libdrm-devel libglvnd-devel libxkbcommon-devel jemalloc-devel pipewire-devel
Requires:       qt6-qtbase%{?_isa} = %{qt_version}
Requires:       qt6-qtbase-gui%{?_isa} = %{qt_version}
Requires:       qt6-qtdeclarative%{?_isa} = %{qt_version}

%description
Unmodified Quickshell with the features used by Korsi. The executable and
QML tooling metadata are isolated from Fedora's system Quickshell.

%prep
echo '6806c64680b8058918f3c79d9af0603e99004601bc49bd1828029335673774c6  %{SOURCE0}' | sha256sum -c -
%autosetup -n quickshell-%{revision}

%build
export QT_HASH_SEED=0
export CFLAGS="$CFLAGS -ffile-prefix-map=$PWD=/usr/src/korsi-quickshell"
export CXXFLAGS="$CXXFLAGS -ffile-prefix-map=$PWD=/usr/src/korsi-quickshell"
cmake -S . -B build -G Ninja \
    -DCMAKE_BUILD_TYPE=Release -DCMAKE_CXX_FLAGS_RELEASE='-O2 -g0 -DNDEBUG' \
    -DCMAKE_INSTALL_PREFIX=%{private_dir} -DCMAKE_INSTALL_BINDIR=bin \
    -DCMAKE_INSTALL_DATADIR=share -DINSTALL_QML_PREFIX=share/qt6/qml \
    -DGIT_REVISION=%{revision} -DDISTRIBUTOR='Korsi Fedora 45 test' \
    -DCRASH_HANDLER=OFF -DWAYLAND_SESSION_LOCK=OFF -DHYPRLAND=OFF \
    -DSCREENCOPY=OFF -DI3=OFF -DSERVICE_GREETD=OFF -DSERVICE_PAM=OFF \
    -DSERVICE_POLKIT=OFF -DFETCHCONTENT_FULLY_DISCONNECTED=ON
cmake --build build -j%{_smp_build_ncpus}

%install
DESTDIR=%{buildroot} cmake --install build
# CLI11 is header-only. Preserve the notices from every protocol used by
# this build, including the scanner inputs supplied by wayland-protocols.
install -m 644 %{_datadir}/licenses/cli11-devel/LICENSE LICENSE-CLI11
mkdir protocols
cp src/wayland/toplevel/wlr-foreign-toplevel-management-unstable-v1.xml \
   src/wayland/wlr_layershell/wlr-layer-shell-unstable-v1.xml \
   %{_datadir}/wayland-protocols/stable/xdg-shell/xdg-shell.xml \
   %{_datadir}/wayland-protocols/staging/ext-{background-effect,idle-notify,workspace}/*.xml \
   %{_datadir}/wayland-protocols/unstable/{idle-inhibit,keyboard-shortcuts-inhibit}/*.xml protocols/
for protocol in build/src/wayland/*/wl-proto/*; do
    test -s "protocols/${protocol##*/}.xml"
done
cd %{buildroot}%{private_dir}
rm -f bin/qs
rm -rf share/applications share/icons

%check
cd %{buildroot}%{private_dir}
bin/quickshell --version | grep -F 'Quickshell %{version} (revision %{revision},'
for module in . Io Wayland Services/Notifications Services/Pipewire Services/SystemTray Services/UPower Networking Bluetooth; do
    test -s share/qt6/qml/Quickshell/$module/qmldir
done

%files
%license LICENSE LICENSE-GPL LICENSE-CLI11 protocols
%dir %{_libexecdir}/korsi
%{private_dir}

%changelog
* Sun Dec 27 2026 Korsi development <192719139+mobjakdebug@users.noreply.github.com> - 0.3.2-1
- Build the pinned upstream runtime privately for Fedora 45 tests.
