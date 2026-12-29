# CPU 功耗墙 / 睿频修复文件 / CPU power limit & turbo fix

> **当前状态（2026-12-29）/ Current state**: 生效的是 `ThinkBookPL.kext`（55 W）与 [`tools/xepm`](../xepm)（Alder Lake HWP 单位修正）。`CPUFriend*` 与 `SSDT-ECRW/PERF` 已禁用：前者让空闲大核常驻 3.8 GHz，后者导致 Deep Idle 唤醒挂死。本目录保留为历史与回退。
> *Active: `ThinkBookPL.kext` (55 W) + [`tools/xepm`](../xepm) (Alder Lake HWP unit rescale). `CPUFriend*` and `SSDT-ECRW/PERF` are disabled: the former pinned idle P-cores at 3.8 GHz, the latter caused Deep Idle wake hangs. This directory is kept for history/rollback.*

对应文档 / See: [docs/cpu-power-limit.md](../../docs/cpu-power-limit.md)

## 内容 / Contents

| 文件 / File | 说明 / Description |
|---|---|
| `prebuilt/ThinkBookPL.kext` | 写 `MCHBAR+0x59A0` 与 MSR 0x610，PL1/PL2 = 55 W |
| `prebuilt/CPUFriend.kext` | Acidanthera CPUFriend 1.3.0 — **已禁用 / disabled** |
| `prebuilt/CPUFriendDataProvider.kext` | 历史频率向量（`hwp=off`/`epp=0`/`perf-bias=0`）；**已禁用**，会让空闲大核常驻 3.8 GHz / historical data; **disabled**, pinned idle P-cores at 3.8 GHz |
| `prebuilt/SSDT-ECRW.aml` | `RE1B` / `RECB` / `WE1B`，`WE1B(0x98)` 触发 PERF — **已禁用（2026-12-24，睡眠挂死）/ disabled for sleep** |
| `prebuilt/SSDT-PERF.aml` | 映射 `SMA2`/`ERAM`，执行 `ECCC(0x60,0xA0)` — **已禁用（2026-12-24，睡眠挂死）/ disabled for sleep** |
| `ThinkBookPL/` | kext 源码（派生自 KSLengYu/LYLegionECMode，MIT） |
| `ecwrite.c` | YogaSMC UserClient EC 读写工具源码 |
| `make-cpufriend-data.py` | 历史生成脚本（当前方案用 XEPM）/ historical generator (current fix uses XEPM) |
| `install-power-limit.sh` | 历史一键安装；会重新启用 EC 三件套，当前不要运行 / historical installer; re-enables EC SSDTs, do not run now |

## 历史安装 / Historical install（当前不要运行 / do not run for current setup）

```bash
sudo bash install-power-limit.sh
```

重启后 / After reboot:

```bash
sysctl debug.legionec.status          # target 55/55 W, mchbar mapped
cat /var/log/ec-perf.log              # EC trigger log
```

## 重新生成 CPUFriend 数据 / Regenerate CPUFriend data

```bash
python3 make-cpufriend-data.py /tmp/CPUFriendDataProvider.kext
```

需要本机存在 `/System/Library/Extensions/IOPlatformPluginFamily.kext/.../Mac-E1008331FDC96864.plist`
（MacBookPro16,1 的板号 / board-id for MacBookPro16,1）。

## 回退 / Rollback

- `config.plist.bak-powerfix`（安装时自动生成 / created by the installer）
- 删除 `ThinkBookPL.kext`、`CPUFriend*.kext`、`SSDT-ECRW/PERF`，停用 `local.ecperf`
