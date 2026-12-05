# 内置麦克风（Intel DMIC）——已解决 / Internal DMIC microphone — solved

> 2026-12-05。用 [VoodooHDA-SOF](https://github.com/new-green/VoodooHDA-SOF) 让 Alder Lake 内置 DMIC 在 macOS 上工作。
> Solved with [VoodooHDA-SOF](https://github.com/new-green/VoodooHDA-SOF), which boots Intel SOF firmware on the audio DSP and publishes the DMIC as a CoreAudio input.

## 背景 / Background

本机内置麦克风是 **Intel SST/SOF 数字麦克风阵列**（PCI `8086:51C8`，cAVS 2.5，IPC3），
不走 Realtek ALC257 的模拟输入，所以 AppleALC/AppleHDA 无法驱动。

The internal mic is an Intel SST/SOF DMIC array behind the audio DSP (`8086:51C8`, cAVS 2.5, IPC3), not wired to the ALC257 codec, so AppleHDA/AppleALC cannot see it.

## 方案 / Solution

`new-green/VoodooHDA-SOF`：VoodooHDA 的实验分支，从驱动内部启动 Intel SOF 固件（`sof-adl.ri`）、
回放 Linux 的 IPC3 拓扑、把 DMIC 作为普通 CoreAudio 输入设备暴露。

- 测试机：HP ProBook 440 G9（ADL-P，`51C8`）
- 本机：`51C8`，subsystem `17aa:3806`，使用 **candidate** profile（`-voodoosofcandidate`）

## 安装步骤 / Install

1. 构建：
   ```bash
   cd VoodooHDA-SOF && ./build-kext.sh
   ```
2. SIP 需允许未签名 kext（`csr-active-config` bit0，本机 `0x803`）。
3. **安装到 `/Library/Extensions`**（不能 OC 注入，IOAudioFamily 在系统 KC 里）：
   ```bash
   sudo bash install/install-kext.sh
   ```
4. 禁用原音频驱动（否则 codec 冲突）：OpenCore 里关闭 `SimpleHDA.kext` 和 `AppleALC.kext`。
5. boot-args 增加：`-voodoosof -voodoosofcandidate`
6. 重启。若系统提示批准，去「系统设置 → 隐私与安全性」允许，再执行 `install-kext.sh --finish`。

## 验证 / Verify

```bash
kextstat | grep VoodooHDA
log show --last boot --predicate 'eventMessage CONTAINS "VoodooHDA SOF"' --style compact
ioreg -l -w0 | grep SofHealth
```

正常日志：`FW_READY: version 2.2.0`、`firmware boot complete`、`capture engine published`、`DSP idle: D0i3`。

录音测试：`~/Desktop/sofmictest`（选择 Internal Microphone，2 秒采样，打印 peak）。

## 实测结果 / Results

- `SofMatch: matched`，profile `adl-p-generic-2ch`（candidate），固件 `sof-adl-v2.2`，启动 157 ms
- 麦克风录音正常（说话时 peak 0.1–0.5），48 kHz / 2ch / S16
- 噪声抑制设备 `Internal Microphone (Noise Reduction)` 可用
- **睡眠唤醒后麦克风仍可用**（实测 21:59 睡 → 22:01 醒，录音正常）
- 输出声音由 VoodooHDA 接管（Speaker/Headphones），实测正常

## 注意 / Caveats

- VoodooHDA 接管 HDA codec：原来的 SimpleHDA + AppleALC 必须禁用
- 实验性 kext，有 panic 风险；保留 EFI 备份
- 睡眠唤醒依赖 WEX 的 Display13 gate 修复（见 `docs/sleep.md`）
- 想回退：重新启用 SimpleHDA/AppleALC，去掉 `-voodoosof*` 参数
