# 12 运行时策略评估：WSL 优先 + Windows conda 回退

- 日期：2026-08-16
- 决策输入：用户指令（本机自用生产力工具，不具推广性质；允许 WSL 支持，必要时回退 Windows conda）
- 定位：修订 reports/01 §12 的"本地 conda、非 WSL"策略为"WSL 优先、Windows conda 回退"
- 状态：done（策略已冻结并落地：WSL envs 复用/建立 + 平台 Runtime 抽象 auto-detect）

---

## 0. 结论（TL;DR）

1. **决策：WSL 优先**。GPU 运行时（教师标注/训练、YOLO 训练/推理/导出）默认走 WSL；平台控制面（FastAPI/UI/launcher）仍在 Windows 侧；Runtime 抽象按 `auto → wsl → windows` 探测回退。
2. 关键收益：**与研究栈零迁移对齐**（WSL 环境版本与研究报告完全一致）、**deepSpeed/flash-attn 原生可用**（Windows 下不可用/困难）、长任务稳定性。
3. 关键风险：双环境维护成本、/mnt/c 跨文件系统性能、GPU 锁跨 Windows/WSL 边界、WSL 发行版状态依赖——均有对策（见 §3）。
4. 已验证（2026-08-16 实测）：WSL Ubuntu-24.04 上 `locate_anything_sft`（transformers 4.57.1 / deepspeed 0.15.4 / peft 0.12.0 / torch 2.9.0+cu130）与 `yolo`（ultralytics 8.4.118 / torch 2.9.0+cu130）CUDA 均可用；新建轻量平台环境 `locateflow`（fastapi 0.141.1 等）。

---

## 1. 背景与决策前提

- 本项目是**本地自用生产力工具**，不面向分发/多机部署 → "部分机器无法开启 WSL"不构成约束（推翻此前"为可移植性放弃 WSL"的理由）。
- 研究栈（locate_anything）的全部资产在 WSL 验证：权重 `~/models/LocateAnything-3B`（ext4，2.9s 加载）、LoRA `~/data/lora_gas/run_v{n}`、YOLO `~/data/yolo_runs/tw_run_v{n}`、脚本路径 `/mnt/c/...` 硬编码、environment.yml 基于 Linux。
- 本机 WSL：Ubuntu-24.04（默认发行版），GPU 直通可用（nvidia-smi 可见 5060 Ti 16GB）。

## 2. 收益（WSL 优先）

| # | 收益 | 说明 | 证据/实测 |
|---|---|---|---|
| B1 | 研究栈零迁移 | 环境/版本/路径与研究报告完全一致，无需重建验证 | WSL envs 版本=研究版本（§0） |
| B2 | deepSpeed 原生可用 | 教师 LoRA 训练前提；Windows 官方支持残缺/不稳定 | `locate_anything_sft` import deepspeed 0.15.4 OK |
| B3 | flash-attn 可编译安装 | 教师推理加速（研究实测 FA2 ≈2×：1.45s/图） | reports/03 环境巩固 |
| B4 | 长任务稳定性 | Linux 进程/内存管理成熟；.wslconfig 48GB 已配置 | 研究多轮训练在 WSL 完成 |
| B5 | 路径心智一致 | 研究脚本硬编码 `/mnt/c` 与 `~/data`，WSL 下直接复用 | scripts/* 全部按 Linux 路径编写 |

## 3. 风险与对策

| # | 风险 | 影响 | 对策 |
|---|---|---|---|
| R1 | 可移植性（部分机器无 WSL） | 推广受限 | **自用工具，接受**；Windows conda 回退兜底 |
| R2 | 双环境维护成本 | 两套 env/路径语义易错位 | Runtime 抽象统一分派；configs/locateflow.yaml 单点定义 env 映射 |
| R3 | /mnt/c 跨文件系统性能 | 大数据集读写损耗 | 权重/模型移入 WSL ext4（研究已做）；数据只读时容忍 |
| R4 | GPU 锁跨边界 | Windows 与 WSL 各自进程可能并发抢卡 | 平台 GPU Lock 统一在 Control Plane 侧（锁文件+显存记录），跨边界生效 |
| R5 | WSL 状态依赖 | wsl --shutdown / systemd 关闭会中断 | Runtime 探测失败即回退 Windows conda（auto 模式） |
| R6 | 端口/网络转发 | WSL2 localhost 转发偶发问题 | 默认 127.0.0.1 转发可用；launcher 显式 bind；故障时回退 |

## 4. 权衡对比（WSL vs Windows conda）

| 维度 | WSL 优先 | Windows conda 回退 |
|---|---|---|
| 研究栈对齐 | ✅ 完全一致 | ⚠️ 需重建/适配版本 |
| deepSpeed / flash-attn | ✅ 原生 | ❌ 不可用或困难 |
| 教师 LoRA 训练 | ✅ 可行（实测 ds import OK） | ⚠️ deepspeed 受限 |
| 平台控制面 | ✅ 可在任一侧运行 | ✅ 原生 |
| 文件系统性能 | ⚠️ /mnt/c 有损耗 | ✅ NTFS 原生 |
| 长任务稳定性 | ✅ | ⚠️ |
| 可移植/推广 | ❌ 需 WSL | ✅ 任意 Windows |
| 维护成本 | 双环境（较高） | 单环境（较低） |

> 结论：对本机自用场景，B1–B5 的收益（尤其 deepSpeed/flash-attn/研究对齐）显著大于 R1–R6 的成本；R2–R6 均可工程化消解。

## 5. 落地策略

1. **运行时职责划分**：
   - 平台控制面（FastAPI/UI/CLI/launcher）：Windows 侧（既定架构，浏览器入口）
   - GPU 运行时：WSL 优先（teacher→`locate_anything_sft`，student→`yolo`）；回退 Windows conda（teacher/student→`locateflow`）
2. **Runtime 抽象**（`app/execution/runtime.py`）：`mode: auto | wsl | windows`；auto=探测 WSL 可用则 WSL，否则 Windows conda。
3. **环境矩阵**（configs/locateflow.yaml）：

```yaml
runtime:
  mode: auto
  wsl:
    distro: Ubuntu-24.04
    conda_sh: /home/xu/miniconda3/etc/profile.d/conda.sh
    envs: { teacher: locate_anything_sft, student: yolo, platform: locateflow }
  windows:
    conda_env: locateflow
    python: C:\Conda\Envs\locateflow\python.exe
    envs: { teacher: locateflow, student: locateflow, platform: locateflow }
```

## 6. 落地清单（2026-08-16 已完成）

- ✅ WSL 运行时环境**复用**验证：`locate_anything_sft` / `yolo`（版本与 CUDA 实测通过）
- ✅ WSL 平台环境**建立**：conda `locateflow`（python 3.10，fastapi 0.141.1 / pydantic 2.13.4 / uvicorn 0.52.3）
- ✅ 平台 Runtime 抽象：`app/execution/runtime.py`（WSL 探测 + 命令构造 + 回退）+ 单元测试
- ✅ 配置/文档：configs/locateflow.yaml（env 矩阵）、README（WSL 说明）、本报告
- ⏳ 后续：P1 Run Engine 用 Runtime 抽象分派真实 GPU 任务（TeacherAnnotate/YOLOTrain Stage）

## 7. 验证记录（本机实测）

- `locate_anything_sft`: torch 2.9.0+cu130 / cuda=True / transformers 4.57.1 / deepspeed 0.15.4 / peft 0.12.0
- `yolo`: torch 2.9.0+cu130 / cuda=True / ultralytics 8.4.118
- `locateflow`(WSL): fastapi 0.141.1 / pydantic 2.13.4 / uvicorn 0.52.3
- GPU：NVIDIA GeForce RTX 5060 Ti 16311 MiB（Windows 与 WSL 均可见）

## 8. 关联

- 修订：reports/01 §12（本地 conda、非 WSL → WSL 优先 + 回退）
- 工程：app/execution/runtime.py、configs/locateflow.yaml、README
- 研究：locate_anything reports/03（FA）、05（LoRA/deepspeed）、09（YOLO env）