#!/usr/bin/env bash
# Runs only in the throwaway UEFI guest started by lifecycle.py.
set -euo pipefail
export LC_ALL=C.UTF-8
cd /run/korsi-lab
trap 'printf "KORSI_LIFECYCLE_FAIL at line %s (exit %s)\n" "$LINENO" "$?" >&2' ERR
[[ $EUID == 0 && $(hostname) == korsi-lab && -d /sys/firmware/efi && $(uname -m) == x86_64 ]]
[[ $(findmnt -n -o OPTIONS "$PWD") == ro,* && -z $(find /sys/class/net -mindepth 1 -maxdepth 1 ! -name lo -print -quit) ]]
cat /etc/fedora-release
# shellcheck disable=SC1091
. /etc/os-release
[[ $ID == fedora && $VERSION_ID == 45 && $VARIANT_ID == cloud ]]
work=$(mktemp -d /run/korsi-lifecycle.XXXXXXXX)
chmod 755 "$work"
install -m 644 guest-graphical.py "$work"

# Record identities exactly, excluding only imported trust keys.
inventory() { rpm -qa --qf '%{NAME}.%{ARCH} %{EVR}\n' | grep -v '^gpg-pubkey\.' | LC_ALL=C sort; }
inventory > "$work/cloud"
diff -u cloud-packages.txt "$work/cloud"
for name in korsi korsi-quickshell niri; do
    if rpm -q "$name"; then exit 1; fi
done

verify() {
    local key=$1; shift
    local db
    db=$(mktemp -d "$work/keys.XXXXXXXX")
    rpmkeys --dbpath "$db" --import "$key"
    rpmkeys --dbpath "$db" --define '_pkgverify_level all' -K "$@" > "$db/results"
}
mapfile -t fedora_rpms < <(find rpms -type f -name '*.rpm' | sort)
verify fedora45.asc "${fedora_rpms[@]}"
verify local-test.asc runtime.rpm app1.rpm app2.rpm
# The private keyring must reject a Fedora RPM, and the Fedora keyring must
# reject these local builds. The normal transaction below requires both keys.
if verify fedora45.asc runtime.rpm; then exit 1; fi
if verify local-test.asc "${fedora_rpms[0]}"; then exit 1; fi
rpmkeys --import fedora45.asc local-test.asc
dnf=(dnf5 -y --disable-repo='*' --setopt=install_weak_deps=False
     --setopt=localpkg_gpgcheck=True --setopt=clean_requirements_on_remove=False)

check_locks() {
    # Check each distinct local file against the supplied pinned release lock.
    cut -d' ' -f1,3 guest-*.lock | sort -u | sed -E 's@ Packages/[^/]+/@  rpms/@' |
        sha256sum --quiet --strict --check -
}
index_lock() {
    local lock=$1 rows i
    local -a files identities
    mapfile -t files < <(awk '{sub(".*/", "", $3); print "rpms/" $3}' "$lock")
    (( ${#files[@]} > 0 ))
    rows=$(rpm -qp --qf '%{NAME}.%{ARCH} %{EVR}\n' "${files[@]}")
    mapfile -t identities <<< "$rows"
    [[ ${#files[@]} == "${#identities[@]}" ]]
    for i in "${!files[@]}"; do
        printf '%s\t%s\n' "${identities[i]}" "${files[i]}"
    done > "$work/$lock.index"
}
pending() {
    inventory > "$work/installed"
    awk -F '\t' 'NR==FNR {have[$0]=1; next} !($1 in have) {print $2}' \
        "$work/installed" "$work/$1.index"
}
expected() {
    {
        cat "$work/cloud"
        local lock=$1; shift
        cut -f1 "$work/$lock.index"
        if (( $# )); then rpm -qp --qf '%{NAME}.%{ARCH} %{EVR}\n' "$@"; fi
    } | LC_ALL=C sort -u > "$work/expected"
    inventory > "$work/installed"
    diff -u "$work/expected" "$work/installed"
}
sessions() {
    for dir in /usr/share/wayland-sessions /usr/share/xsessions; do
        if [[ -d $dir ]]; then find "$dir" -maxdepth 1 \( -type f -o -type l \) -print0; fi
    done | LC_ALL=C sort -z | xargs -0 -r sha256sum
}
as_user() { runuser -u fedora -- env HOME=/home/fedora LC_ALL=C.UTF-8 "$@"; }
graphical() {
    printf 'KORSI_GRAPHICAL %s\n' "$*"
    as_user dbus-run-session -- python3 -I -u "$work/guest-graphical.py" "$@"
}
preserved() {
    rpm -V sway quickshell
    [[ $(sha256sum /usr/bin/quickshell /usr/bin/qs) == "$system_qs" ]]
    sessions > "$work/sessions.now"
    diff -u "$work/sessions" "$work/sessions.now"
    [[ $(systemctl get-default) == "$default_target" ]]
    [[ $(readlink /etc/systemd/system/display-manager.service || :) == "$display_manager" ]]
    sha256sum --quiet -c "$work/manual"
}
profiles() {
    local path
    for path in preview/current.json preview/previous.json profiles/current.json dock/current.json essentials/settings.json; do
        [[ -f /home/fedora/.config/korsi/$path ]] || return 1
    done
    find /home/fedora/.config/korsi -type f -name '*.json' -print0 | LC_ALL=C sort -z |
        while IFS= read -r -d '' path; do
            stat -c '%u:%a %n' "$path"
            sha256sum "$path"
        done
}
profile_ok() {
    profiles > "$work/profile.now"
    diff -u "$work/profile" "$work/profile.now"
    as_user korsi profile export 'کرسی۱' | cmp "$work/persian.json"
    as_user korsi profile export | cmp "$work/active.json"
}
installed() {
    local input=$1
    rpm -q --qf '%{EVR}\n' korsi | cmp /usr/libexec/korsi/package-release
    rpm -qp --qf '%{EVR}\n' "$input" | cmp /usr/libexec/korsi/package-release
    [[ $(readlink -f /usr/bin/korsi) == /usr/libexec/korsi/korsi ]]
    desktop-file-validate /usr/share/applications/org.korsi.Preview.desktop
    desktop-file-validate /usr/share/applications/org.korsi.Essentials.desktop
    desktop-file-validate /usr/share/applications/org.korsi.Software.desktop
    as_user korsi software status | python3 -I -c 'import sys,json; assert json.load(sys.stdin)["runtimes"]["appimage"]'
    as_user korsi essentials status | python3 -I -c 'import sys,json; assert json.load(sys.stdin)["fedora"]'
    as_user korsi storage scan | python3 -I -c 'import sys,json; assert json.load(sys.stdin)["home"]["total"] > 0'
    as_user korsi doctor | grep -Fx 'Preview host: /usr/libexec/korsi/quickshell/bin/quickshell (qs)'
    as_user korsi doctor | grep -Fx 'Rust backend: /usr/libexec/korsi/korsi-core'
    rpm -V korsi korsi-quickshell
    preserved
}

echo 'KORSI_PHASE verified inputs'
echo 'KORSI_CHECK pinned guest package digests'
check_locks
for lock in guest-*.lock; do
    printf 'KORSI_CHECK package identities in %s\n' "$lock"
    index_lock "$lock"
done
echo 'KORSI_CHECK original login defaults'
default_target=$(systemctl get-default)
display_manager=$(readlink /etc/systemd/system/display-manager.service || :)
echo 'KORSI_PHASE install existing desktop fixture'
paths=$(pending guest-existing.lock)
[[ -n $paths ]]
mapfile -t fixture <<< "$paths"
"${dnf[@]}" install "${fixture[@]}"
expected guest-existing.lock
system_qs=$(sha256sum /usr/bin/quickshell /usr/bin/qs)
sessions > "$work/sessions"
grep -q ' /usr/share/wayland-sessions/sway.desktop$' "$work/sessions"
# The user shell expands its own home directory.
# shellcheck disable=SC2016
as_user bash -eu -c '
    umask 077
    mkdir -p "$HOME"/{Documents,.config/{niri,sway,quickshell,korsi/essentials}}
    mkdir -p "$HOME/.local/share/applications"
    printf "input type:keyboard xkb_layout us\n" > "$HOME/.config/sway/config"
    printf "// Manually maintained Niri config.\ninput {\n    keyboard { xkb { layout \"us\"; } }\n}\n" > "$HOME/.config/niri/config.kdl"
    printf "This file belongs to the user.\n" > "$HOME/.config/korsi/local.txt"
    printf "{\"language\":\"en\",\"finished\":false,\"offline\":true,\"mirror\":\"iut\"}\n" > "$HOME/.config/korsi/essentials/settings.json"
    printf "Offline test document.\n" > "$HOME/Documents/unrelated.txt"
    printf "[Desktop Entry]\nType=Application\nName=Local test application\nExec=/usr/bin/true\n" > "$HOME/.local/share/applications/example.desktop"
    cat > "$HOME/.config/quickshell/shell.qml" <<"QML"
import QtQuick
import Quickshell
ShellRoot {
    FloatingWindow { title: "Existing Quickshell fixture"; implicitWidth: 360; implicitHeight: 240 }
}
QML
'
sha256sum /home/fedora/.config/{sway/config,niri/config.kdl,quickshell/shell.qml,korsi/local.txt} \
    /home/fedora/.local/share/applications/example.desktop /home/fedora/Documents/unrelated.txt > "$work/manual"
graphical existing

echo 'KORSI_PHASE install preview'
paths=$(pending guest-preview.lock)
[[ -n $paths ]]
mapfile -t more <<< "$paths"
"${dnf[@]}" install "${more[@]}" ./runtime.rpm ./app1.rpm
expected guest-preview.lock runtime.rpm app1.rpm
installed app1.rpm
as_user korsi profile apply canvas
as_user korsi profile copy 'کرسی۱'
as_user korsi profile apply edge
as_user /usr/libexec/korsi/korsi-core apps pin example
as_user korsi apps pins | python3 -I -c 'import json,sys; assert "example" in json.load(sys.stdin)'
as_user korsi profile export 'کرسی۱' > "$work/persian.json"
as_user korsi profile export > "$work/active.json"
python3 -I -c 'import json,sys; assert json.load(open(sys.argv[1]))["layout"] == "canvas"' "$work/persian.json"
profiles > "$work/profile"
graphical preview
profile_ok

echo 'KORSI_PHASE upgrade preview'
"${dnf[@]}" upgrade ./app2.rpm
expected guest-preview.lock runtime.rpm app2.rpm
installed app2.rpm
graphical preview
profile_ok

echo 'KORSI_PHASE downgrade preview'
"${dnf[@]}" downgrade ./app1.rpm
expected guest-preview.lock runtime.rpm app1.rpm
installed app1.rpm
graphical preview
profile_ok

echo 'KORSI_PHASE remove preview and private runtime'
"${dnf[@]}" remove korsi korsi-quickshell
expected guest-preview.lock
[[ ! -e /usr/libexec/korsi && ! -e /usr/share/applications/org.korsi.Preview.desktop ]]
[[ ! -e /usr/share/applications/org.korsi.Essentials.desktop ]]
[[ ! -e /usr/share/applications/org.korsi.Software.desktop ]]
if command -v korsi; then exit 1; fi
preserved
profiles > "$work/profile.now"
diff -u "$work/profile" "$work/profile.now"
graphical existing

if [[ -f guest-nested.lock ]]; then
    echo 'KORSI_PHASE optional nested session on Sway'
    paths=$(pending guest-nested.lock)
    [[ -n $paths ]]
    mapfile -t more <<< "$paths"
    "${dnf[@]}" install "${more[@]}"
    expected guest-nested.lock
    sessions > "$work/sessions.niri"
    grep -v ' /usr/share/wayland-sessions/niri.desktop$' "$work/sessions.niri" | cmp "$work/sessions"
    grep -q ' /usr/share/wayland-sessions/niri.desktop$' "$work/sessions.niri"
    mv "$work/sessions.niri" "$work/sessions"
    "${dnf[@]}" install ./runtime.rpm ./app1.rpm
    expected guest-nested.lock runtime.rpm app1.rpm
    installed app1.rpm
    graphical nested
    profile_ok
    final_lock=guest-nested.lock
    if [[ -f guest-handoff.lock ]]; then
        echo 'KORSI_PHASE signed local RPM through Software, Foot, sudo and DNF5'
        paths=$(pending guest-handoff.lock)
        [[ -n $paths ]]
        mapfile -t more <<< "$paths"
        "${dnf[@]}" install "${more[@]}"
        final_lock=guest-handoff.lock
        expected "$final_lock" runtime.rpm app1.rpm
        install -m 644 app1.rpm app2.rpm "$work"
        graphical handoff
        expected "$final_lock" runtime.rpm app2.rpm
        installed app2.rpm
        profile_ok
    fi
    "${dnf[@]}" remove korsi korsi-quickshell
    expected "$final_lock"
    preserved
    profiles > "$work/profile.now"
    diff -u "$work/profile" "$work/profile.now"
fi

echo KORSI_LIFECYCLE_PASS
