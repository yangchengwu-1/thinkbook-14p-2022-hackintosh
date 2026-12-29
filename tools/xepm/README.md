# XEPM — Alder Lake 混合架构 HWP 单位修正 / HWP Unit Rescale for Alder Lake Hybrid

本仓库使用的 `XEPM.kext` 是 [Leaf-tk/XEPM](https://github.com/Leaf-tk/XEPM) **1.0.2** 的本地源码编译版本，用于修正 macOS XCPM 在 Alder Lake 混合架构上的 HWP 频率单位换算问题。

The `XEPM.kext` used by this repository is built locally from [Leaf-tk/XEPM](https://github.com/Leaf-tk/XEPM) **1.0.2**; it fixes XCPM's HWP frequency-unit scaling on hybrid Alder Lake CPUs.

> 详细背景与实测 / Background and measurements: [docs/cpu-power-limit.md](../../docs/cpu-power-limit.md)

## 为什么要用它 / Why

- macOS XCPM 把 `IA32_HWP_REQUEST` 当成 100 MHz/单位来写；本机 i5-12500H 的 P 核 HWP 单位实际约为 78 MHz/单位。
  *XCPM writes `IA32_HWP_REQUEST` in 100 MHz units; on this i5-12500H the P-core HWP unit is actually ~78 MHz.*
- 因此 XCPM 写 `max=45` 时，硬件只跑到 `45 × 78 ≈ 3.5 GHz`，单核与全核都被压在 3.5 GHz。
  *So XCPM's `max=45` becomes `45 × 78 ≈ 3.5 GHz`; both single- and all-core clocks were capped at 3.5 GHz.*
- `CPUFriend hwp=off` 可以绕开 HWP 跑到 4.5 GHz，但空闲大核会常驻高频（见 2026-12-22 历史方案）。
  *`CPUFriend hwp=off` could bypass HWP and reach 4.5 GHz, but kept P-cores high at idle (see the 2026-12-22 historical setup).*
- XEPM 把 P 核的 max/desired 换算到真实的 HWP 最高性能（58 单位），并保持 XCPM 的 EPP=128 不变，因此：
  *XEPM rescales P-core max/desired to the real HWP highest performance (58 units) and leaves XCPM's EPP=128 untouched; therefore:*
  - 单核可到 **4.5 GHz**（1–2 个 P 核活跃），全核到 **4.2 GHz**（4 个 P 核，MSR `0x1AD` 的全核睿频上限）
    *single-core reaches **4.5 GHz** (1–2 active P-cores) and all-core **4.2 GHz** (4 P-cores; all-core turbo limit in MSR `0x1AD`)*
  - 空闲降频保留（实测 1.2–1.6 GHz、约 14–16 W）
    *idle downclocking is preserved (measured 1.2–1.6 GHz, ~14–16 W)*
  - E 核被限制到硬件最高 3.3 GHz
    *E-cores are clamped to their hardware highest 3.3 GHz*

## 版本与来源 / Version and provenance

| 项目 / Item | 值 / Value |
|---|---|
| 上游 / Upstream | [Leaf-tk/XEPM](https://github.com/Leaf-tk/XEPM) |
| 版本 / Version | 1.0.2 |
| 上游提交 / Upstream commit | `ac6e12b0`（2026-12-22） |
| 许可证 / License | Thou Shalt Not Profit License 1.0（见 [LICENSE](LICENSE)） |
| P 核 HWP 最高单位 / P-core HWP highest | 58（约 77.6 MHz/单位 / ~77.6 MHz per unit） |
| E 核 HWP 最高单位 / E-core HWP highest | 33（3.3 GHz） |
| 实测内核偏移 / Matched offset | `0x1190`（4496），macOS 26.7.3 `25G342` |
| 二进制 SHA-256 / Binary SHA-256 | `63f7ac7a25def71a75718b68ace9b325249e9146bd8f57950270431680e7be88` |

本仓库对上游源码未做修改，仅重新编译；源文件在 `XEPM/`，上游说明在 [UPSTREAM-README.md](UPSTREAM-README.md)。
*No source modifications were made; the kext was only rebuilt. Sources are in `XEPM/`; the upstream README is in [UPSTREAM-README.md](UPSTREAM-README.md).*

## 文件 / Files

| 路径 / Path | 说明 / Description |
|---|---|
| `EFI/OC/Kexts/XEPM.kext` | 部署到 EFI 的预编译 kext / prebuilt kext deployed to EFI |
| `tools/xepm/XEPM/` | 上游源码 / upstream source |
| `tools/xepm/build.sh` | 上游构建脚本 / upstream build script |
| `tools/xepm/LICENSE` | TSNPL 1.0 许可证 / license |
| `tools/xepm/UPSTREAM-README.md` | 上游 README / upstream README |

## 构建 / Build

需要 `MacKernelSDK` 与 Lilu **DEBUG** 1.7.2 的 `Contents/Resources`（提供 `Headers/` 与 `Library/plugin_start.cpp`）。
*Requires `MacKernelSDK` and the `Contents/Resources` of Lilu **DEBUG** 1.7.2 (for `Headers/` and `Library/plugin_start.cpp`).*

```bash
# 目录结构 / layout:
# deps/MacKernelSDK/
# deps/Lilu.kext/Contents/Resources/
bash build.sh out
shasum -a 256 out/XEPM.kext/Contents/MacOS/XEPM
```

## 安装与配置 / Install and config

1. 把 `XEPM.kext` 复制到 `EFI/OC/Kexts/`。
   *Copy `XEPM.kext` to `EFI/OC/Kexts/`.*
2. 在 `config.plist → Kernel → Add` 添加并启用 `XEPM.kext`（`ExecutablePath = Contents/MacOS/XEPM`、`PlistPath = Contents/Info.plist`）；放在 Lilu 之后即可。
   *Add and enable `XEPM.kext` in `config.plist → Kernel → Add` (`ExecutablePath = Contents/MacOS/XEPM`, `PlistPath = Contents/Info.plist`), after Lilu.*
3. **不要**同时启用 `CPUFriend` / `CPUFriendDataProvider`（本仓库已禁用）。
   *Do **not** enable `CPUFriend` / `CPUFriendDataProvider` at the same time (both are disabled in this repo).*
4. **不要**重新启用 `SSDT-PL45b` / `SSDT-ECRW` / `SSDT-PERF`（睡眠回归原因）。
   *Do **not** re-enable `SSDT-PL45b` / `SSDT-ECRW` / `SSDT-PERF` (they caused the sleep regression).*

默认无需 boot-arg；可选开关 / No boot-arg needed by default; optional switches:

| Boot-arg | 作用 / Effect |
|---|---|
| `-xepmoff` | 完全禁用 XEPM / disable XEPM entirely |
| `xepmcst=0` | 保留 XCPM 原空闲表（不启用 C8/C10、不关闭 C3）/ keep XCPM's stock idle table |
| `xepmeet=0` | 保留 `MSR_POWER_CTL` bit 19（不关闭能效睿频）/ keep EE turbo bit |
| `xepmepp=0..255` | 覆盖 EPP（默认 -1 = 保持 XCPM 的 128）/ override EPP (default -1 = XCPM's 128) |
| `xepmauto=1` | 自主 HWP（desired=0）/ autonomous HWP |

## 验证 / Verify

```bash
sysctl debug.xepm.hwp debug.xepm.epp debug.xepm.eet_off debug.xepm.cst debug.xepm.route debug.xepm.offset
sysctl -n debug.xepm.diag
```

- 预期 / Expected: `route: 1`、`offset: 4496`（26.7.x）、`hwp: 1`、`epp: -1`。
- 实测单核最高 `4500 MHz`，全核最高 `4200 MHz`，空闲 `1.2–1.6 GHz` / `14–16 W`（暂停后台负载时）。
  *Measured single-core 4500 MHz, all-core 4200 MHz, idle 1.2–1.6 GHz / 14–16 W with background paused.*
- **Intel Power Gadget 的 REQ 会显示到 5800**：IPG 3.7 按 100 MHz/单位读取 HWP，XEPM 修正后它把 58 单位当作 5800 MHz；这是 IPG 的显示问题，实际频率（CORE MAX / powermetrics）才是准的。
  ***Intel Power Gadget's REQ will show up to 5800**: IPG 3.7 reads HWP as 100 MHz/unit; after XEPM rescales the request to 58 units it displays 5800 MHz. That is an IPG reporting artifact; trust the actual frequency (CORE MAX / powermetrics).*

## 睡眠测试 / Sleep

XEPM 只修改 CPU HWP 请求与 XCPM 空闲表，不涉及 PCI D3hot / EC / 显示唤醒。
*XEPM only touches CPU HWP requests and XCPM's idle table; it does not touch PCI D3hot, EC, or display wake.*
- 如睡眠/唤醒出现异常，先把 `xepmcst=0` 加入 boot-args 测试（保留原空闲表）。
  *If sleep/wake breaks, first add `xepmcst=0` to boot-args to keep the stock idle table.*
- 本机睡眠修复（禁用 EC 三件套）仍保持不变。
  *The local sleep fix (EC SSDTs disabled) is unchanged.*

## 已知限制 / Known limitations

- 55 W 满载仍会到 90–95 °C，这是散热/风扇曲线问题，不是 XEPM 问题；可把 ThinkBookPL 的 PL 降到 45 W 换取更低温度。
  *At 55 W the package still reaches 90–95 °C; that is cooling/fan-curve related, not XEPM. Lower ThinkBookPL's PL to 45 W if you prefer cooler operation.*
- `local.ecperf`（EC 性能/风扇曲线命令）因 `SSDT-ECRW` 被禁用而失败；EC 仍报告 performance 模式且 PL 可到 55 W，但该命令不再下发。详见功耗文档。
  *`local.ecperf` (EC performance/fan-curve command) fails because `SSDT-ECRW` is disabled; the EC still reports performance mode and PL reaches 55 W, but the command is no longer executed. See the power doc.*

## 许可证与致谢 / License and attribution

XEPM 采用 **Thou Shalt Not Profit License 1.0**（TSNPL 1.0），完整条款见 [LICENSE](LICENSE)。上游 README 的致谢列出了 JulioNectar、rodgod-rr、retropineaple、yusufklncc 等来源；本仓库仅按许可证要求保留源码、许可证与署名。
*XEPM is licensed under the **Thou Shalt Not Profit License 1.0** (TSNPL 1.0); see [LICENSE](LICENSE). Upstream credits include JulioNectar, rodgod-rr, retropineaple, yusufklncc, etc.; this repository keeps the source, license, and attribution as required.*
