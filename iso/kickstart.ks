#version=F45
text
url --url=file:///run/install/repo
lang en_US.UTF-8
keyboard --vckeymap=us --xlayouts=us
timezone Etc/UTC --utc
timesource --ntp-disable
rootpw --lock
selinux --enforcing
# This local installation ships the SSH client. Fedora's public zone and
# Anaconda both allow incoming SSH unless we explicitly remove the service.
firewall --enabled --remove-service=ssh
firstboot --disable
# Fedora 45 presets prefer kmsconvt, which the offline package set omits.
# Leave metered or disconnected guests on manual metadata refresh.
services --enabled=getty@tty1.service --disabled=dnf-makecache.timer
shutdown

%packages --nocore --exclude-weakdeps
@^korsi-desktop-environment
%end

%pre --interpreter=/usr/bin/bash --erroronfail --log=/tmp/pre-anaconda-logs/korsi-verify.log
set -euo pipefail
export LC_ALL=C
work=
finish() {
    local status=$?
    if (( status != 0 )); then
        echo 'KORSI_MEDIA_REJECTED (see /tmp/pre-anaconda-logs/korsi-verify.log)' > /dev/console
    fi
    if [[ -n $work ]]; then rm -rf -- "$work"; fi
}
trap finish EXIT
cd /run/install/repo
mount=$(findmnt --noheadings --raw --output SOURCE,FSTYPE,OPTIONS --mountpoint "$PWD")
read -r device filesystem options <<< "$mount"
if [[ $filesystem != iso9660 || ,$options, != *,ro,* ]]; then
    echo "Korsi needs read-only ISO9660 installation media: $mount" >&2
    exit 1
fi
printf 'Korsi installation source: %s on %s (%s, %s)\n' "$device" "$PWD" "$filesystem" "$options"
sha256sum --strict --quiet --check - <<'KORSI_CHECKSUMS'
@CHECKSUMS@
KORSI_CHECKSUMS
work=$(mktemp -d /run/korsi-rpm.XXXXXXXX)
cp -- verify/rpmkeys "$work/rpmkeys"
chmod 0700 "$work/rpmkeys"
verify() {
    local key=$1 db
    shift
    db=$(mktemp -d "$work/db.XXXXXXXX")
    "$work/rpmkeys" --dbpath "$db" --import "$key"
    "$work/rpmkeys" --dbpath "$db" --define '_pkgverify_level all' -K "$@"
}
verify verify/fedora45.asc @FEDORA_RPMS@
verify verify/korsi-local.asc @KORSI_RPMS@
echo KORSI_MEDIA_VERIFIED | tee /dev/console
%end

%post --nochroot --interpreter=/usr/bin/bash --erroronfail
set -euo pipefail
export LC_ALL=C
work=$(mktemp -d /run/korsi-inventory.XXXXXXXX)
trap 'rm -rf -- "$work"' EXIT
chroot /mnt/sysroot /usr/bin/rpm -qa --qf '%{NAME}.%{ARCH} %{EVR}\n' > "$work/packages"
awk '!/^gpg-pubkey\./' "$work/packages" | sort > "$work/inventory"
comm --check-order -3 /run/install/repo/packages.txt "$work/inventory" > "$work/diff"
if [ -s "$work/diff" ]; then
    echo 'The installed RPM inventory differs from the pinned repository.' >&2
    cat "$work/diff" >&2
    exit 1
fi
if ! state=$(systemctl --root=/mnt/sysroot is-enabled getty@tty1.service) || [[ $state != enabled ]]; then
    echo 'Expected a persistent local login on tty1.' >&2
    exit 1
fi
# is-enabled returns 1 for a disabled timer. A missing or masked unit is an error here.
status=0
state=$(systemctl --root=/mnt/sysroot is-enabled dnf-makecache.timer) || status=$?
if [[ $status != 1 || $state != disabled ]]; then
    echo 'Expected the DNF metadata timer to be disabled.' >&2
    exit 1
fi
if ! state=$(systemctl --root=/mnt/sysroot is-enabled firewalld.service) || [[ $state != enabled ]]; then
    echo 'Expected firewalld.service to be persistently enabled.' >&2
    exit 1
fi
# Inspect the installed files before booting. A failed query can also exit 1.
if ! chroot /mnt/sysroot /usr/bin/firewall-offline-cmd --check-config; then
    echo 'Invalid offline firewall configuration.' >&2
    exit 1
fi
status=0
state=$(chroot /mnt/sysroot /usr/bin/firewall-offline-cmd --query-service=ssh) || status=$?
if [[ $status != 1 || $state != no ]]; then
    echo 'Could not confirm the default zone excludes the SSH service.' >&2
    exit 1
fi
# The installed VM starts at a text login. Leave Fedora's /etc/issue and
# any local messages intact. Both gettys read this file before sign-in.
messages=/mnt/sysroot/etc/issue.d
hint=$messages/60-korsi.issue
if [[ -d $messages && ! -L /mnt/sysroot/etc && ! -L $messages && ! -e $hint && ! -L $hint ]]; then
    umask 022
    set -C
    cat > "$hint" <<'KORSI_CONSOLE'
Korsi VM | US keyboard
Sign in on the VM display (tty1), then run: niri-session
In Niri, press Super+D and choose Foot. Run: korsi setup
Ctrl+L changes the app language. Close setup, then run: korsi session
In Korsi, Alt+Shift+Space switches English and Persian typing.
Leave Korsi with Alt+Shift+E and Enter. Close Foot.
Quit Niri with Super+Shift+E and Enter. Type exit at the console to log out.

KORSI_CONSOLE
fi
echo KORSI_INSTALLATION_VERIFIED | tee /dev/console
%end
