#!/usr/bin/env python3
"""Port the original Kwrt board layout to the pinned OpenWrt tree."""
from pathlib import Path
import re
import sys

root = Path(sys.argv[1]).resolve()
base = root / 'target/linux/mediatek'
dtsi = base / 'dts/mt7981b-cudy-tr3000-v1.dtsi'
text = dtsi.read_text()
# Verify the inherited bootloader/calibration layout before creating a profile.
expected = {
    'BL2': (0, 0x100000),
    'u-boot-env': (0x100000, 0x80000),
    'Factory': (0x180000, 0x200000),
    'bdinfo': (0x380000, 0x40000),
    'FIP': (0x3c0000, 0x200000),
}
for name, values in expected.items():
    pattern = r'label\s*=\s*"' + re.escape(name) + r'";\s*reg\s*=\s*<([^>]+)>'
    match = re.search(pattern, text)
    actual = tuple(int(x, 0) for x in match.group(1).split()) if match else None
    if actual != values:
        raise SystemExit(f'Partition mismatch: {name}: {actual} != {values}')
if 'ubi: partition@5c0000' not in text:
    raise SystemExit('Expected UBI offset is absent; do not build')

(base / 'dts/mt7981b-cudy-tr3000-v2-mod.dts').write_text('''// SPDX-License-Identifier: GPL-2.0-or-later OR MIT
// Layout from Kwrt 033598f429ab294208888dd0b1651e21e720fe30.
#include "mt7981b-cudy-tr3000-v1.dtsi"
/ {
    model = "Cudy TR3000 v2 256MB SQM";
    compatible = "cudy,tr3000-v2-mod", "mediatek,mt7981";
};
&spi_nand {
    spi-cal-enable;
    spi-cal-mode = "read-data";
    spi-cal-datalen = <7>;
    spi-cal-data = /bits/ 8 <0x53 0x50 0x49 0x4e 0x41 0x4e 0x44>;
    spi-cal-addrlen = <5>;
    spi-cal-addr = /bits/ 32 <0 0 0 0 0>;
    mediatek,nmbm;
    mediatek,bmt-max-ratio = <1>;
    mediatek,bmt-max-reserved-blocks = <64>;
};
&ubi {
    reg = <0x5c0000 0xe280000>;
};
''')

image = base / 'image/filogic.mk'
content = image.read_text()
if 'define Device/cudy_tr3000-v2-mod' in content:
    raise SystemExit('Profile already exists; review it instead of overwriting')
content += '''
define Device/cudy_tr3000-v2-mod
  DEVICE_VENDOR := Cudy
  DEVICE_MODEL := TR3000
  DEVICE_VARIANT := v2 256MB SQM
  DEVICE_DTS := mt7981b-cudy-tr3000-v2-mod
  DEVICE_DTS_DIR := ../dts
  SUPPORTED_DEVICES := cudy,tr3000-v2-mod
  UBINIZE_OPTS := -E 5
  BLOCKSIZE := 128k
  PAGESIZE := 2048
  IMAGE_SIZE := 231936k
  KERNEL_IN_UBI := 1
  IMAGES := sysupgrade.bin
  IMAGE/sysupgrade.bin := sysupgrade-tar | append-metadata
  DEVICE_PACKAGES := kmod-usb3 kmod-mt7915e kmod-mt7981-firmware mt7981-wo-firmware
endef
TARGET_DEVICES += cudy_tr3000-v2-mod
'''
image.write_text(content)

# Extend the existing TR3000 rules without changing port assignments.
required = {
    base / 'filogic/base-files/etc/board.d/02_network',
    base / 'base-files/lib/preinit/05_set_preinit_iface',
    base / 'filogic/base-files/etc/hotplug.d/ieee80211/11_fix_wifi_mac',
}
modified = set()
for directory in [base / 'base-files', base / 'filogic/base-files']:
    for file in directory.rglob('*'):
        if not file.is_file():
            continue
        try:
            value = file.read_text()
        except UnicodeError:
            continue
        anchor = 'cudy,tr3000-256mb-v1|\\'
        if anchor in value:
            file.write_text(value.replace(anchor, 'cudy,tr3000-v2-mod|\\\n\t' + anchor))
            modified.add(file)
if not required <= modified:
    raise SystemExit(f'Port/boot/MAC rules not patched: {required - modified}')
print('Prepared exact board ID, original UBI size, and matching network rules.')
