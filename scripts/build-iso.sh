#!/usr/bin/env bash
set -euo pipefail
root=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
[[ $(id -u) == 0 ]] || { echo 'Run as root on Arch Linux (sudo scripts/build-iso.sh).' >&2; exit 1; }
command -v mkarchiso >/dev/null || { echo 'Install archiso first.' >&2; exit 1; }
base=${KORSI_BUILD_DIR:-"$root/.build"}
mkdir -p "$base" "$root/out"
profile=$(mktemp -d "$base/profile.XXXXXX")
"$root/scripts/prepare-profile.sh" "$profile"
# Use fresh work trees: interrupted mkarchiso runs can leave mounts behind.
work=$(mktemp -d "$base/work.XXXXXX")
mkarchiso -v -w "$work" -o "$root/out" "$profile"
(cd "$root/out" && sha256sum korsi-linux-*.iso > SHA256SUMS)
echo "ISO and checksum: $root/out"
