#!/usr/bin/env bash
# Build locally. The optional source archive deliberately excludes all runtimes,
# Cargo output, user exports, VCS metadata, caches and virtual environments.
set -euo pipefail
cd -- "$(dirname -- "$0")/.."
export LC_ALL=C
./tools/catalog.sh --check
case ${1:-release} in
    release)
        bash tools/clipboard.sh --if-available
        exec cargo build --release --locked ;;
    --source) ;;
    *) echo 'Usage: ./tools/build.sh [--source]' >&2; exit 2 ;;
esac

version=$(sed -n 's/^version = "\([^"]*\)"$/\1/p' core/Cargo.toml)
[[ $version =~ ^[0-9]+\.[0-9]+\.[0-9]+(-dev\.[0-9]+)?$ ]] || exit 1
name=korsi-"$version"
files=(
    .gitignore README.md THIRD_PARTY.md Cargo.{toml,lock} Preview.qml korsi shell.qml session.qml
    essentials.qml software.qml UtilityHost.qml essentials/*.{qml,js,py} essentials/fedora45.txt.gz
    session/*.qml session/host/*.qml session/*.{sh,py} session/bin/korsi-panel session/niri.kdl
    core/Cargo.toml core/{src,tests}/*.rs
    clipboard/*.{cpp,h} assets/emoji/{twemoji.webp,LICENSE}
    {apps,forma,lahaf,settings,shell,shell/components,shell/host,shell/models,shell/panels}/*.qml
    {forma,lahaf,settings,shell/models}/qmldir shell/models/*.js themes/{aurora.json,Catalog.js}
    assets/brand/*.{ico,svg,txt} assets/fonts/*.{ttf,txt} assets/shadow.png
    assets/icons/{apps,lucide,papirus}/*.svg assets/icons/{lucide,papirus}/*LICENSE
    assets/wallpapers/*.webp assets/wallpapers/previews/*.webp
    {iso,storage,packaging}/README.md
    planner.qml iso/{boot_compare.py,boot_inventory.py,firmware.py,grub.cfg,guest.py,image.py,image_inputs.py,inputs.json,install_replay.py,kickstart.ks,measure.py,media.txt,notices.py,openfwwf.py,planner.ks,preview_plan.py,review.py,source_notices.py,sources.py,vm_test.py,*.qml}
    iso/theme/*.{txt,jpg,pf2,png} iso/theme/icons/*.png
    packaging/fedora/{*.spec,*.desktop,*.py,*.sh,inputs.json,cloud-packages.txt}
    docs/*.md docs/images/*.webp
    tests/*.{qml,py,rs,cpp} tools/*.{sh,py} tools/requirements-art.txt
)
for file in "${files[@]}"; do
    [[ -f $file && ! -L $file ]] || { echo "Expected a source file: $file" >&2; exit 1; }
done
mkdir -p build
tmp=$(mktemp "build/.$name.XXXXXXXX")
trap 'rm -f -- "$tmp"' EXIT
tar --format=gnu --mtime="@${SOURCE_DATE_EPOCH:-0}" --numeric-owner --owner=0 --group=0 \
    --mode='u+rw,go+r,go-w,a+X' --transform="s,^,$name/," -cf - -- "${files[@]}" | gzip -n > "$tmp"
mv -- "$tmp" "build/$name.tar.gz"
echo "build/$name.tar.gz"
