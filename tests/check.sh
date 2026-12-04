#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
bash -n scripts/*.sh iso/airootfs/usr/local/bin/korsi-session iso/airootfs/etc/skel/.bash_profile
python3 -m json.tool iso/airootfs/etc/skel/.config/waybar/config >/dev/null
python3 - <<'PY'
from pathlib import Path
p = [x.strip() for x in Path('iso/packages.txt').read_text().splitlines() if x.strip() and not x.startswith('#')]
assert len(p) == len(set(p)), 'Duplicate packages'
assert {'hyprland', 'waybar', 'pipewire', 'networkmanager'} <= set(p)
PY
# Exercise profile assembly without requiring an Arch host.
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
mkdir -p "$tmp/releng/airootfs"
printf 'file_permissions=()\n' > "$tmp/releng/profiledef.sh"
printf 'hyprland\nbase\n' > "$tmp/releng/packages.x86_64"
ARCHISO_RELENG="$tmp/releng" scripts/prepare-profile.sh "$tmp/profile"
[[ $(grep -c '^hyprland$' "$tmp/profile/packages.x86_64") == 1 ]]
[[ -f "$tmp/profile/airootfs/etc/skel/.config/hypr/hyprland.conf" ]]
bash -n "$tmp/profile/profiledef.sh"
echo 'Checks passed.'
