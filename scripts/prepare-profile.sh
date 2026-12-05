#!/usr/bin/env bash
# Create a disposable profile from the installed version of archiso's releng.
set -euo pipefail
root=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
dest=${1:?Usage: prepare-profile.sh EMPTY_DESTINATION}
source_profile=${ARCHISO_RELENG:-/usr/share/archiso/configs/releng}
[[ -f "$source_profile/profiledef.sh" ]] || { echo "archiso releng profile not found: $source_profile" >&2; exit 1; }
if [[ -e "$dest" ]] && [[ -n "$(ls -A "$dest")" ]]; then echo "Destination must be empty: $dest" >&2; exit 1; fi
mkdir -p "$dest"
cp -a "$source_profile/." "$dest/"
cp -a "$root/iso/airootfs/." "$dest/airootfs/"
# Keep the releng boot configuration and install_dir, so its boot labels stay valid.
cat >> "$dest/profiledef.sh" <<'PROFILE'

iso_name="korsi-linux"
iso_publisher="Korsi Linux"
iso_application="Korsi Linux experimental live environment"
file_permissions["/usr/local/bin/korsi-session"]="0:0:755"
file_permissions["/etc/sudoers.d/10-korsi-live"]="0:0:440"
PROFILE
# A package may already be present in releng; avoid duplicates.
while IFS= read -r package; do
  [[ -z "$package" || "$package" == \#* ]] && continue
  grep -Fxq "$package" "$dest/packages.x86_64" || printf '%s\n' "$package" >> "$dest/packages.x86_64"
done < "$root/iso/packages.txt"
# Avoid competing network managers in the live image.
rm -f "$dest/airootfs/etc/systemd/system/multi-user.target.wants/systemd-networkd.service" "$dest/airootfs/etc/systemd/system/sockets.target.wants/systemd-networkd.socket" "$dest/airootfs/etc/systemd/system/network-online.target.wants/systemd-networkd-wait-online.service" "$dest/airootfs/etc/systemd/system/multi-user.target.wants/iwd.service"
mkdir -p "$dest/airootfs/etc/systemd/system/multi-user.target.wants"
ln -sf /usr/lib/systemd/system/NetworkManager.service "$dest/airootfs/etc/systemd/system/multi-user.target.wants/NetworkManager.service"
echo "Prepared $dest"
