#!/usr/bin/env python3
# HISTORICAL / 历史脚本 (2026-12-22).
# Rebuild CPUFriendDataProvider.kext from the current system's platform plist:
#   hwp = off, epp = 0x00, perf-bias = 0x00
# NOTE (2026-12-29): this is NOT the current turbo fix. CPUFriend is disabled; the real
# 3.5 GHz cap was Alder Lake HWP unit scaling, fixed by XEPM (tools/xepm). This data
# pinned idle P-cores at ~3.8 GHz. Kept for history/experiments.
# 说明（2026-12-29）：这不是当前方案。CPUFriend 已禁用；3.5 GHz 上限真正原因是
# Alder Lake HWP 单位换算，现由 XEPM（tools/xepm）修正。此数据会让空闲大核常驻
# ~3.8 GHz。仅保留作历史/实验用途。
# Usage / 用法: python3 make-cpufriend-data.py [output-dir]
import plistlib, binascii, os, sys

SRC = "/System/Library/Extensions/IOPlatformPluginFamily.kext/Contents/PlugIns/X86PlatformPlugin.kext/Contents/Resources/Mac-E1008331FDC96864.plist"
OUT = sys.argv[1] if len(sys.argv) > 1 else "CPUFriendDataProvider.kext"
EPP = "6570700000000000000000000000000000000000"
PB  = "706572662D626961730000000000000000000000"

d = plistlib.load(open(SRC, "rb"))
fv = d["IOPlatformPowerProfile"]["FrequencyVectors"]
new = []
for x in fv:
    h = binascii.hexlify(x).decode().upper()
    for marker in (EPP, PB):
        i = h.find(marker)
        if i >= 0:
            h = h[:i + len(marker)] + "00" + h[i + len(marker) + 2:]
    i = h.find("687770")          # "hwp"
    j = h.find("6F6E", i)         # "on"
    if i >= 0 and j > 0:
        h = h[:j - 8] + "00" + h[j - 8 + 2:]
    new.append(binascii.unhexlify(h))
d["IOPlatformPowerProfile"]["FrequencyVectors"] = new

kext = os.path.join(OUT, "Contents")
os.makedirs(kext, exist_ok=True)
info = {
    "CFBundleIdentifier": "org.acidanthera.driver.CPUFriendDataProvider",
    "CFBundleInfoDictionaryVersion": "6.0",
    "CFBundleName": "CPUFriendDataProvider",
    "CFBundlePackageType": "KEXT",
    "CFBundleShortVersionString": "1.0.1",
    "CFBundleVersion": "1.0.1",
    "IOKitPersonalities": {
        "CPUFriendDataProvider": {
            "cf-frequency-data": plistlib.dumps(d),
            "CFBundleIdentifier": "com.apple.driver.AppleACPIPlatform",
            "IOClass": "AppleACPICPU",
            "IONameMatch": "processor",
            "IOProbeScore": 1100,
            "IOProviderClass": "IOACPIPlatformDevice",
        }
    },
    "OSBundleRequired": "Root",
}
plistlib.dump(info, open(os.path.join(kext, "Info.plist"), "wb"))
print("wrote", OUT)
