# CPU 功耗墙、睿频上限与 HWP 单位修正 — 最终解决 / Sustained CPU Power Limit, Turbo Cap & HWP Scaling — Solved

> 更新 / Updated：2026-12-29（macOS 26.7.3 `25G342`，XEPM 1.0.2）
>
> 2026-12-22 记录的“CPUFriend `hwp=off` + EPP/perf-bias=0 解锁 4.5 GHz”解释不完整；3.5 GHz 上限的真正原因是 **Alder Lake HWP 单位换算**。旧方案内容保留在文末“历史 / History”。
> *The 2026-12-22 explanation ("CPUFriend `hwp=off` + EPP/perf-bias=0 unlocked 4.5 GHz") was incomplete. The real cause of the 3.5 GHz cap is **Alder Lake HWP unit scaling**. The old setup is kept in the History section at the end.*

## 当前结果 / Current results (2026-12-29)

| 指标 / Metric | 2026-12-22 旧方案 / old setup | 当前方案 / current (XEPM 1.0.2) |
|---|---|---|
| 单核最高 / Single-core peak | 4.5 GHz（HWP off，空闲锁高频） | **4500 MHz**（实测 / measured） |
| 全核最高 / All-core peak | ~4.5 GHz 上限，实际受 EPP 影响 | **4200 MHz**（MSR `0x1AD` 4 核睿频上限 / measured） |
| 空闲 P 核 / Idle P-cores | ~3.8 GHz，C6 ~4% | **1.2–1.6 GHz**（暂停后台负载时 / background paused） |
| 空闲包功耗 / Idle package | ~43 W（取决于负载 / load-dependent） | **14–16 W**（暂停后台负载时 / background paused） |
| EPP | 0（强制性能 / forced performance） | **128**（XCPM 原值 / stock） |
| PL1/PL2 | 55/55 W（ThinkBookPL） | **55/55 W**（不变 / unchanged） |
| 睡眠 / Sleep | 2026-12-24 起禁用 EC 三件套 / EC SSDTs disabled | 不变 / unchanged |

## 根因 / Root causes

三个独立问题叠加 / Three independent issues stacked up:

1. **EC 功耗策略**：EC 在没有执行性能命令时曾把持续功耗压到 25 W；需要执行 `ECCC(0x60,0xA0)`。
   *EC power policy*: the EC used to clamp sustained power to 25 W unless the performance command `ECCC(0x60,0xA0)` was executed.
   - **现状 / Current state**：`debug.legionec.status` 仍报告 `mode 0x3 (performance)`，ThinkBookPL 写入 PL1/PL2=55 W，实测 package 可达 54–56 W。EC 三件套（`SSDT-PL45b` / `SSDT-ECRW` / `SSDT-PERF`）自 2026-12-24 起因睡眠挂死已禁用；`local.ecperf` 写 `0x98` 失败（`0xe00002ca`），即 EC 性能/风扇曲线命令不再下发。
   - *`debug.legionec.status` still reports mode 0x3 (performance); ThinkBookPL writes PL1/PL2 = 55 W and the package reaches 54–56 W. The three EC SSDTs have been disabled since 2026-12-24 because of the sleep hang; `local.ecperf` writing `0x98` now fails (`0xe00002ca`), so the EC performance/fan-curve command is no longer sent.*

2. **RAPL 镜像寄存器**：package power limit 除了 MSR `0x610` 还有 **`MCHBAR + 0x59A0`** 镜像；只改 MSR 不会持续生效。
   *RAPL mirror*: besides MSR `0x610`, the package power limit also lives at **`MCHBAR + 0x59A0`**; writing the MSR alone is not sustained.
   - ThinkBookPL 定时重写两处 / ThinkBookPL rewrites both locations periodically.

3. **HWP 单位换算（2026-12-29 更正 / corrected）**：
   - macOS XCPM 按 **100 MHz/单位** 写 `IA32_HWP_REQUEST`（`0x774`）：`max=45` 代表它以为的 4.5 GHz。
     *macOS XCPM writes `IA32_HWP_REQUEST` in **100 MHz units**: `max=45` means what XCPM thinks is 4.5 GHz.*
   - 本机 i5-12500H 的 P 核 HWP 最高性能为 **58 单位**；每单位约 `4500/58 ≈ 77.6 MHz`。`45 × 77.6 ≈ 3492 MHz` → 实测 3.5 GHz。
     *On this i5-12500H the P-core HWP highest performance is **58 units**; each unit is ~`4500/58 ≈ 77.6 MHz`. `45 × 77.6 ≈ 3492 MHz` → the observed 3.5 GHz.*
   - E 核 HWP 最高为 **33 单位**（3.3 GHz）；XCPM 曾请求 36 单位，被硬件钳到 33。
     *E-core HWP highest is **33 units** (3.3 GHz); XCPM requested 36, clamped by hardware to 33.*
   - **EPP/perf-bias 无法突破 max 字段的钳制**：实测把 EPP 设为 32、perf-bias 设为 0、甚至循环强制 EPP=0，P 核实际最高仍为 3500 MHz；且 xcpm 会很快覆盖 EPP 写入。
     ***EPP/perf-bias cannot lift a max-field cap**: with EPP=32, with perf-bias=0, and even with EPP forced to 0 in a loop, P-core actual max remained 3500 MHz; xcpm also overwrote direct EPP writes quickly.*
   - 旧 CPUFriend 数据与当前配置的关键差异是 `hwp=0`（外加 EPP/perf-bias=0）。在已排除 EPP/perf-bias 之后，旧方案能到 4.5 GHz 只能来自 `hwp=off` 绕开 HWP、改用传统 P-State（100 MHz 单位）；代价是空闲大核常驻高频。**EPP/perf-bias=0 不是解锁原因**。
     *The key difference between the old CPUFriend data and the current setup is `hwp=0` (plus EPP/perf-bias=0). With EPP/perf-bias ruled out, reaching 4.5 GHz must have come from `hwp=off` bypassing HWP for legacy P-states (100 MHz units); the cost was high P-core clocks at idle. **EPP/perf-bias=0 was not the unlock reason**.*
   - MSR `0x1AD` 实测 `0x2a2a2a2a2a2a2d2d`：1–2 个 P 核最高 45x（4.5 GHz），4 个 P 核最高 42x（4.2 GHz）。
     *Measured MSR `0x1AD` = `0x2a2a2a2a2a2a2d2d`: 1–2 P-cores up to 45x (4.5 GHz), 4 P-cores up to 42x (4.2 GHz).*

## 当前方案 / Current solution

### 1. ThinkBookPL 2.0.4 — MCHBAR + MSR 功耗设置（保留 / kept）

- 写 `MCHBAR + 0x59A0` 与 MSR `0x610`，PL1/PL2 = **55 W**，每秒重写。
  *Writes `MCHBAR + 0x59A0` and MSR `0x610`, PL1/PL2 = **55 W**, re-written every second.*
- 源码 / source: `tools/power-limit/ThinkBookPL/`；预编译 / prebuilt: `tools/power-limit/prebuilt/ThinkBookPL.kext`。
- 状态 / status: `sysctl debug.legionec.status`（显示 `target 55/55 W`、`mchbar mapped`、`rewrites` 等）。

### 2. XEPM 1.0.2 — HWP 单位修正（2026-12-29 新增 / added）

- 上游 / upstream: [Leaf-tk/XEPM](https://github.com/Leaf-tk/XEPM) 1.0.2（提交 / commit `ac6e12b0`，TSNPL 1.0）。
- 仓库文件 / repo files: `EFI/OC/Kexts/XEPM.kext`（预编译 / prebuilt）、`tools/xepm/`（源码、构建脚本、许可证、说明 / source, build script, license, docs）。
- 行为 / behavior:
  - 把 P 核 `IA32_HWP_REQUEST` 的 max/desired 换算到真实 HWP 最高性能（58 单位）；E 核钳到 33。
    *Rescales P-core `IA32_HWP_REQUEST` max/desired to the real HWP highest performance (58 units); clamps E-cores to 33.*
  - 默认 `epp=-1`：保持 XCPM 的 EPP=128，空闲降频不受影响。
    *Default `epp=-1`: keeps XCPM's EPP=128; idle downclocking is unaffected.*
  - 默认额外开启：关闭能效睿频（`MSR 0x1FC` bit 19）、C8/C10 空闲表（`eet_off=1`、`cst=1`）。
    *Also enabled by default: energy-efficient turbo off (`MSR 0x1FC` bit 19) and the C8/C10 idle table (`eet_off=1`, `cst=1`).*
- 验证 / verify:
  - `debug.xepm.route = 1`、`offset = 4496`（`0x1190`，macOS 26.7.x）
  - `debug.xepm.diag`: P 核 `cap` 最高 58 / E 核 33；P 核 `req` max/desired 58、E 核 33；`epp=128`；`1AD=0x2a2a2a2a2a2a2d2d`
  - 实测 / measured: 单核 **4500 MHz**（1 线程 burn，暂停后台 / background paused），全核 **4200 MHz**（4 P 核活跃 / active），空闲 **1.2–1.6 GHz / 14–16 W**（暂停后台 / background paused）。
- 可选关闭 / opt-outs: `xepmcst=0`（保留原空闲表 / stock idle table）、`xepmeet=0`（保留 EE turbo bit）、`-xepmoff`（完全禁用 / disable）。
- 详细说明 / details: [tools/xepm/README.md](../tools/xepm/README.md)。

### 3. CPUFriend / CPUFriendDataProvider — 已禁用（2026-12-28 起 / disabled since 2026-12-28）

- 不再使用；其 `hwp=off` + `EPP=0` + `perf-bias=0` 会导致空闲 P 核常驻 3.8 GHz、C6 ~4%。
  *No longer used; its `hwp=off` + `EPP=0` + `perf-bias=0` pinned idle P-cores at ~3.8 GHz with ~4% C6.*
- 文件保留用于回退/实验；`tools/power-limit/make-cpufriend-data.py` 为历史脚本。
  *Files are kept for rollback/experiments; `tools/power-limit/make-cpufriend-data.py` is historical.*

### 4. SSDT-PL45b / SSDT-ECRW / SSDT-PERF — 已禁用（2026-12-24 起 / disabled since 2026-12-24）

- 它们在 `_WAK` 和 EC 写路径里执行 EC 事务/自旋等待，导致 Deep Idle 唤醒后 WindowServer 看门狗挂死；禁用后连续睡眠正常。
  *They performed EC transactions/busy-waits in `_WAK` and the EC write path, causing WindowServer watchdog hangs after Deep Idle wake; disabled, sleep has been stable.*
- `local.ecperf` 因此失败；保持现状，**不要为了 EC 性能/风扇命令重新启用这三个 SSDT**。
  *`local.ecperf` therefore fails; keep them disabled, and **do not re-enable these three SSDTs** just for the EC performance/fan command.*

## 复现步骤 / Reproduction

1. 保留 `ThinkBookPL.kext` 启用（55 W 功耗墙）。
   *Keep `ThinkBookPL.kext` enabled (55 W power limit).*
2. 把 `XEPM.kext` 放到 `EFI/OC/Kexts/`，在 `config.plist → Kernel → Add` 启用（放在 Lilu 之后）。
   *Put `XEPM.kext` in `EFI/OC/Kexts/` and enable it in `config.plist → Kernel → Add` (after Lilu).*
3. 禁用 `CPUFriend.kext`、`CPUFriendDataProvider.kext`（`Kernel → Add` 中 `Enabled=false`）。
   *Disable `CPUFriend.kext` and `CPUFriendDataProvider.kext` (`Enabled=false` in `Kernel → Add`).*
4. 禁用 `SSDT-PL45b.aml`、`SSDT-ECRW.aml`、`SSDT-PERF.aml`（`ACPI → Add` 中 `Enabled=false`）。
   *Disable `SSDT-PL45b.aml`, `SSDT-ECRW.aml`, `SSDT-PERF.aml` (`Enabled=false` in `ACPI → Add`).*
5. 重启，验证 / Reboot and verify:
   - `sysctl debug.xepm.route debug.xepm.offset debug.xepm.hwp debug.xepm.epp` → `1 / 4496 / 1 / -1`
   - `sysctl -n debug.xepm.diag` → P 核 req 58、E 核 req 33、EPP 128
   - 单线程 / single-thread: CORE MAX **4500 MHz**
   - 全核 / all-core: CORE MAX **4200 MHz**
   - 空闲 / idle: 1.2–1.6 GHz，package 14–16 W（暂停后台 / background paused）

## 验证记录 / Verification (2026-12-29)

| 项目 / Item | 实测 / Measured |
|---|---|
| XEPM | `route=1`、`offset=4496`（`0x1190`）、`hwp=1`、`epp=-1`、`eet_off=1`、`cst=1` |
| HWP 能力 / HWP capability | P 核 `cap` highest **58**、E 核 **33**；P 核 `req` max/des **58**、E 核 **33**；EPP **128** |
| 睿频表 / Turbo table | MSR `0x1AD = 0x2a2a2a2a2a2a2d2d`：1–2 核 45x，4 核 42x |
| 单核实测 / Single-core | **4500 MHz**（1 线程 burn，暂停后台 / background paused；package 峰值 ~49 W，温度 90–94 °C） |
| 全核实测 / All-core | **4200 MHz**（后台负载下 / under background load；如 Colima VM，package 33–54 W，温度 75–88 °C） |
| 空闲 / Idle | **1.2–1.6 GHz**、**14–16 W**、56–66 °C（暂停后台 / background paused） |
| PL 功耗墙 / PL | `target 55/55 W`、`active 55/55 W`、`mchbar mapped` |
| 睡眠 / Sleep | 2026-12-29 加入 XEPM 后待复测 / to be re-tested after adding XEPM |

**IPG 的 REQ 显示 5800 是工具误差 / IPG showing REQ 5800 is a tool artifact**：Intel Power Gadget 3.7 按 100 MHz/单位读 HWP；XEPM 把请求换算成 58 单位后，它显示成 5800 MHz。实际频率看 CORE MAX / `powermetrics`。
*Intel Power Gadget 3.7 reads HWP as 100 MHz/unit; after XEPM rescales the request to 58 units it displays 5800 MHz. Use CORE MAX / `powermetrics` for actual frequency.*

## 注意 / Caveats

- 改 CPU 电源管理后必须测试一次 S0ix 睡眠/唤醒；如异常先把 `xepmcst=0` 加入 boot-args。
  *Always test S0ix sleep/wake after CPU power-management changes; if anything breaks, add `xepmcst=0` to boot-args first.*
- 55 W 满载仍到 90–95 °C；若想更凉，把 ThinkBookPL 的 PL 改回 45 W。
  *At 55 W the package still reaches 90–95 °C; lower ThinkBookPL's PL to 45 W for cooler operation.*
- EC 性能/风扇曲线命令（`ECCC(0x60,0xA0)`）当前不再下发（`SSDT-ECRW/PERF` 因睡眠问题禁用）；不要为它重新启用 EC 三件套。
  *The EC performance/fan-curve command (`ECCC(0x60,0xA0)`) is currently not sent (`SSDT-ECRW/PERF` disabled for sleep); do not re-enable the EC SSDTs for it.*
- `voltageshift read` 读取不存在的 MSR 会 #GP panic；需要读 MSR 用 kext 的 `rdmsr_carefully`（如 XEPM 的 `debug.xepm.diag`）。
  *`voltageshift read` on a non-existent MSR causes a #GP panic; use `rdmsr_carefully` in a kext (e.g. XEPM's `debug.xepm.diag`).*
- 已保留 `config.plist` 备份（`*.bak-*`）以便回退。
  *`config.plist` backups (`*.bak-*`) are kept for rollback.*

## 历史 / History

- **2026-11-23**：曾判定“EC 固件限制、macOS 无解”；该结论错误。
  *Wrongly concluded "EC firmware limit, unsolvable from macOS".*
- **2026-12-22**：引入 ThinkBookPL + SSDT-ECRW/PERF + CPUFriend，解决 25 W 功耗墙；当时认为 HWP 的 3.5 GHz 上限要靠 `hwp=off`/`EPP=0`/`perf-bias=0` 解锁单核 4.5 GHz。
  *Introduced ThinkBookPL + SSDT-ECRW/PERF + CPUFriend to solve the 25 W limit; at the time, `hwp=off`/`EPP=0`/`perf-bias=0` was believed to unlock 4.5 GHz.*
- **2026-12-23**：ThinkBookPL 2.0.3 读不存在的 MSR `0x1AF` 导致两次栈溢出 panic；2.0.4 删除 1AD/1AE/1AF 调试读取后修复。
  *ThinkBookPL 2.0.3 read the non-existent MSR `0x1AF`, causing two stack-overflow panics; 2.0.4 removed the 1AD/1AE/1AF debug reads.*
- **2026-12-24**：禁用 `SSDT-PL45b/ECRW/PERF` 后，睡眠/合盖唤醒恢复正常（5 周稳定 vs 12-22 起频发挂死）。
  *Disabling `SSDT-PL45b/ECRW/PERF` fixed sleep/lid wake (stable vs frequent hangs since 12-22).*
- **2026-12-28**：为修“空闲大核常驻 3.8 GHz”禁用 CPUFriend；空闲降频恢复，但 3.5 GHz 上限回归；随后实测 EPP=32、perf-bias=0、强制 EPP=0 都无法突破 3.5 GHz。
  *Disabled CPUFriend to fix "idle P-cores stuck at 3.8 GHz"; idle downclocking returned but the 3.5 GHz cap came back; tests with EPP=32, perf-bias=0 and forced EPP=0 could not lift it.*
- **2026-12-29**：确认根因是 Alder Lake HWP 单位换算；加入 XEPM 1.0.2，单核 4.5 GHz、全核 4.2 GHz，空闲降频保留。旧 CPUFriend 方案保留为历史/回退。
  *Confirmed the Alder Lake HWP unit scaling root cause; added XEPM 1.0.2: single-core 4.5 GHz, all-core 4.2 GHz, idle downclocking preserved. The old CPUFriend setup remains as history/rollback.*

### 关键历史发现 / Historical key findings

| 发现 / Finding | 说明 / Notes |
|---|---|
| Deep Idle (S0ix) 不调用 `_WAK` / `_PTS` | 依赖 `_WAK` 的 ACPI 实验在 S0ix 下无效；EC 标记字节 `0x99` 未变。 *`_WAK`-triggered experiments were no-ops under S0ix; the EC marker byte `0x99` never changed.* |
| ACPI 改名 `_WAK` → `XWAK` | 旧 EC 唤醒钩子的前提；现已禁用。 *Needed by the old EC wake hook; now disabled.* |
| YogaSMC EC 读写的条件 | 需要 `RE1B`/`RECB`/`WE1B`；否则 UserClient 返回 `0xe00002ca`。 *Requires `RE1B`/`RECB`/`WE1B`; otherwise the UserClient returns `0xe00002ca`.* |
| EC 命令寄存器是 MMIO | `CMDB/DAT0..` 在 `0xFE0B0A00`，`MODE` 在 `0xFE0B0300`；通过 SSDT 映射与 `WE1B(0x98)` 触发。 *Command registers live in MMIO at `0xFE0B0A00`/`0xFE0B0300`; mapped by SSDT and triggered via `WE1B(0x98)`.* |
| `voltageshift read` 危险 | 读不存在的 MSR 会 #GP panic；用 kext 的 `rdmsr_carefully`。 *Reading non-existent MSRs via voltageshift causes #GP panics; use `rdmsr_carefully` in a kext.* |

## 参考 / References

- [Leaf-tk/XEPM](https://github.com/Leaf-tk/XEPM) — Alder Lake/Raptor Lake HWP 单位修正 / HWP unit rescale
- [KSLengYu/LYLegionECMode](https://github.com/KSLengYu/LYLegionECMode) — MCHBAR +0x59A0 PL 实现参考 / PL implementation reference
- [acidanthera/CPUFriend](https://github.com/acidanthera/CPUFriend) / [CPUFriendFriend](https://github.com/corpnewt/CPUFriendFriend) — 历史方案 / historical setup
- [OC-Little-Translated — Enabling CPU Power Management](https://github.com/5T33Z0/OC-Little-Translated/tree/main/01_Adding_missing_Devices_and_enabling_Features/CPU_Power_Management)
- [erpalma/throttled](https://github.com/erpalma/throttled) — RAPL/MCHBAR 位置参考 / RAPL/MCHBAR offsets
