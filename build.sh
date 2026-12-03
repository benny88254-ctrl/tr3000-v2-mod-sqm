#!/usr/bin/env bash
set -euo pipefail
BUILD_SPEC_DIR="$(cd -- "$(dirname -- "$0")" && pwd)"
BUILD_OUTPUT_DIR="${BUILD_OUTPUT_DIR:-$PWD/build}"
mkdir -p "$BUILD_OUTPUT_DIR"
BUILD_OUTPUT_DIR="$(cd -- "$BUILD_OUTPUT_DIR" && pwd)"
read_version() { python3 -c 'import json,sys;print(json.load(open(sys.argv[1]))[sys.argv[2]])' "$BUILD_SPEC_DIR/versions.json" "$1"; }
clone_pinned() {
  local address="$1" revision="$2" destination="$3"
  git init "$destination"
  git -C "$destination" remote add origin "$address"
  git -C "$destination" fetch --depth 1 origin "$revision"
  git -C "$destination" checkout --detach FETCH_HEAD
  test "$(git -C "$destination" rev-parse HEAD)" = "$revision"
}
clone_pinned https://github.com/openwrt/openwrt.git "$(read_version openwrt)" "$BUILD_OUTPUT_DIR/openwrt"
clone_pinned https://github.com/Openwrt-Passwall/openwrt-passwall.git "$(read_version passwall)" "$BUILD_OUTPUT_DIR/passwall"
clone_pinned https://github.com/Openwrt-Passwall/openwrt-passwall-packages.git "$(read_version passwall_packages)" "$BUILD_OUTPUT_DIR/passwall_packages"
python3 "$BUILD_SPEC_DIR/prepare.py" "$BUILD_OUTPUT_DIR/openwrt"
cd "$BUILD_OUTPUT_DIR/openwrt"
cp feeds.conf.default feeds.conf
printf '\nsrc-link passwall_packages %s\nsrc-link passwall_luci %s\n' "$BUILD_OUTPUT_DIR/passwall_packages" "$BUILD_OUTPUT_DIR/passwall" >> feeds.conf
./scripts/feeds update -a
./scripts/feeds install -a
./scripts/feeds install -a -f -p passwall_packages
./scripts/feeds install -a -f -p passwall_luci
cp "$BUILD_SPEC_DIR/config.seed" .config
make defconfig
python3 - <<'PY'
from pathlib import Path
lines = set(Path('.config').read_text().splitlines())
for option in ['TARGET_mediatek_filogic_DEVICE_cudy_tr3000-v2-mod','PACKAGE_luci-app-sqm',
               'PACKAGE_sqm-scripts','PACKAGE_kmod-sched-cake','PACKAGE_kmod-ifb',
               'PACKAGE_kmod-sched-ctinfo','PACKAGE_tc-full','PACKAGE_luci-app-passwall',
               'PACKAGE_haproxy','PACKAGE_xray-core','PACKAGE_chinadns-ng',
               'PACKAGE_iperf3','PACKAGE_tcpdump','PACKAGE_ethtool','PACKAGE_htop',
               'PACKAGE_irqbalance','PACKAGE_luci-app-statistics']:
    if f'CONFIG_{option}=y' not in lines:
        raise SystemExit(f'Unresolved required configuration: {option}')
PY
make download -j8
make -j"$(nproc)" || make -j1 V=s
python3 "$BUILD_SPEC_DIR/verify.py" "$BUILD_OUTPUT_DIR/openwrt"
cp .config bin/targets/mediatek/filogic/custom.config
cp "$BUILD_SPEC_DIR/versions.json" bin/targets/mediatek/filogic/source-versions.json
for feed in feeds/*; do
  if [ -d "$feed/.git" ] || [ -f "$feed/.git" ]; then
    printf '%s ' "$feed"
    git -C "$feed" rev-parse HEAD
  fi
done > bin/targets/mediatek/filogic/resolved-feeds.txt
