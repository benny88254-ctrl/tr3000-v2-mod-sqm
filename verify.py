#!/usr/bin/env python3
"""Verify artifacts before presenting a firmware image as a build result."""
from pathlib import Path
import hashlib
import json
import re
import subprocess
import sys
import tarfile

root = Path(sys.argv[1]).resolve()
out = root / 'bin/targets/mediatek/filogic'
dtbs = list(root.glob('build_dir/target-*/linux-mediatek_filogic/**/*tr3000-v2-mod*.dtb'))
if not dtbs:
    raise SystemExit('Compiled exact-board device tree is missing')
for dtb in dtbs:
    decoded = subprocess.run(['dtc', '-I', 'dtb', '-O', 'dts', str(dtb)],
                             check=True, capture_output=True, text=True).stdout
    partition = re.search(r'partition@5c0000\s*\{([^}]+)\}', decoded)
    if not partition or not re.search(r'reg\s*=\s*<0x5c0000\s+0xe280000>', partition.group(1)):
        raise SystemExit(f'Compiled device tree UBI layout mismatch: {dtb}')
    if 'cudy,tr3000-v2-mod' not in decoded or 'mediatek,nmbm' not in decoded:
        raise SystemExit(f'Compiled device tree board/NMBM mismatch: {dtb}')
images = list(out.glob('*cudy_tr3000-v2-mod*squashfs-sysupgrade.bin'))
if len(images) != 1:
    raise SystemExit(f'Expected one exact-board image; got {len(images)}')
image = images[0]
metadata = out / 'tr3000-v2-mod.metadata.json'
subprocess.run([str(root/'staging_dir/host/bin/fwtool'), '-i', str(metadata), str(image)], check=True)
data = json.loads(metadata.read_text())
if data.get('supported_devices') != ['cudy,tr3000-v2-mod']:
    raise SystemExit(f'Wrong supported_devices: {data.get("supported_devices")}')
if image.stat().st_size > 0xe280000:
    raise SystemExit('Image exceeds the original UBI partition')
with tarfile.open(image) as archive:
    names = archive.getnames()
    if not all(any(name.endswith('/'+part) for name in names) for part in ['kernel','root']):
        raise SystemExit('Missing sysupgrade kernel/root payload')
manifests = list(out.glob('*cudy_tr3000-v2-mod*.manifest'))
if len(manifests) != 1:
    raise SystemExit('Exact-board manifest is missing or ambiguous')
packages = {line.split()[0] for line in manifests[0].read_text().splitlines() if line.strip()}
needed = {'luci-app-sqm','sqm-scripts','kmod-sched-cake','kmod-ifb',
          'kmod-sched-core','kmod-sched-ctinfo','tc-full','luci-app-passwall',
          'xray-core','haproxy','chinadns-ng','iperf3','tcpdump','ethtool',
          'htop','irqbalance','luci-app-statistics'}
if needed - packages:
    raise SystemExit(f'Missing packages: {sorted(needed-packages)}')
checksum = hashlib.sha256(image.read_bytes()).hexdigest()
(out/'CUSTOM-SHA256SUMS').write_text(f'{checksum}  {image.name}\n')
(out/'VALIDATION.txt').write_text(
    'Build-time checks passed: compiled DTS board/NMBM/UBI, exact image board ID, UBI upper size, sysupgrade payload, required packages.\n'
    'NOT runtime-tested. Do not force-flash or restore the entire old backup across major versions.\n')
print('Build artifact validation passed:', image.name, checksum)
