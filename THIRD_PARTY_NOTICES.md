# Third-Party Notices

本仓库（`roborigo-rl-isaaclab`）的 Isaac Lab 扩展、训练脚本与动作数据来自上游项目。
本文件列出这些来源、许可证与版权声明，以及本仓库对它们所做的修改。

**任何引入或移除第三方代码、数据集、机器人描述的改动，都必须同步更新本文件。**
同一份清单也登记在 [`../roborigo/THIRD_PARTY_NOTICES.md`](../roborigo/THIRD_PARTY_NOTICES.md)（全工作区总表）。

---

## 1. 代码来源

### Isaac Lab Extension Template

- **来源**：<https://github.com/isaac-sim/IsaacLabExtensionTemplate>
- **许可证**：MIT License（随 `LICENSES/MIT-LICENCE.txt` 一并保留）
- **说明**：`source/roborigo/config/extension.toml`、`source/roborigo/setup.py`、`source/roborigo/pyproject.toml`
  由该模板派生。

### 本仓库所做的修改（逐条）

1. **包与模块重命名**：Python 包重命名为 `roborigo`；
   机器人模块、任务配置目录、资产目录与动作数据目录中的旧机器人前缀统一改为 `roborigo`；
   `scripts/rsl_rl/{train,play,cli_args}.py` 展平到 `scripts/`。
2. **符号重命名**：旧资产前缀统一为 `ROBORIGO_*`；环境配置类统一为
   `RoborigoFlatEnvCfg` / `RoborigoRunFlatEnvCfg` / `RoborigoFlatPPORunnerCfg`；
   PPO 的 `experiment_name` 改为 `roborigo_flat`。
3. **任务 ID 改为 Roborigo 命名**：`Tracking-Flat-旧前缀-v0` → `Roborigo-Tracking-v0`；
   `Tracking-Flat-旧前缀-Play-v0` → `Roborigo-Tracking-Play-v0`；
   `Tracking-Flat-旧前缀-Run-v0` → `Roborigo-Tracking-Run-v0`。
4. **裁剪到单一机器人**：只保留当前机器人的机器人模块、任务配置、资产与动作数据。
5. **裁剪脚本**：只保留当前机器人所需的训练、回放、动作转换与 sim2sim 脚本。
6. **机器人注册表裁剪**：`scripts/csv_to_npz.py` 的 `ROBOT_CONFIGS` 只保留 `roborigo`；
   `scripts/replay_npz.py`、`scripts/sim2sim.py` 同上。
7. **默认动作简化**：`scripts/train.py` 与 `scripts/play.py` 的 `default_motion_file()` 只返回
   Roborigo 的动作。
8. **重写 `scripts/convert2rknn.py`**：上游版本硬编码了作者机器上的绝对路径
   （上游作者机器上的绝对路径）与姿态名，改为命令行参数（`--log_root/--pose/--day/...`）。
9. **删除死注释**：`scripts/play.py` 中指向他人机器的绝对路径注释行。
10. **元数据**：`config/extension.toml` 的 title / author / maintainer / description / repository /
    keywords 改为 Roborigo；`setup.py` 的包名改为 `roborigo`、`license` 改为 `Apache-2.0`、
    去掉过时的 `Isaac Sim :: 2023.1.1` classifier；新增 `source/roborigo/README.md`。
11. **删除备份文件**：`source/motion/roborigo/{csv,npz}/run1_subject2.*.bak_pregfix`。
12. **统一资产包命名**：`assets/roborigo/` 内的文件名统一为 `roborigo.*` 或
    `roborigo_body_trainable_fullbody*`，符号名统一为 `ROBORIGO_*`。
13. **新增**：`THIRD_PARTY_NOTICES.md`、`LICENCE`、`LICENSES/`。

---

## 2. 明确未迁入的上游内容（说明，非待办）

以下内容在上游存在，但**有意**没有迁入本仓库，列出以便追溯来源：

| 上游内容 | 未迁入的原因 |
|---|---|
| GMR（General Motion Retargeting，`GMR/`，1.6G） | 重定向职责归 [`roborigo-retarget`](../roborigo-retarget)；其资产绝大部分是其它机器人 |
| 依赖 GMR 的脚本（`bvh_to_*`、`vis_bvh`） | 同上 |

---

## 3. 机器人描述资产

### Roborigo（本项目的机器人）

- **位置**：`source/roborigo/roborigo/assets/roborigo/`
- **来源**：自有资产（Zeroth 内部的 `roborigo_body_trainable_fullbody_v1` 训练化资产包，
  SolidWorks 导出 → URDF / MJCF / USD 加工，含实测 SI 摩擦与阻尼合同），
  随上游实现一并演进至此。
- **许可证**：自有，无第三方授权问题。`asset_manifest.json` 记录了源文件 SHA256 与 21 关节合同。
- **机器人描述的权威参照**：[`../roborigo-description`](../roborigo-description)（本仓库自带资产副本）。

---

## 4. 动作数据

### `source/motion/roborigo/`

- **文件**：`csv/{run1_subject2,dance1_subject2}.csv`（重定向输出）、
  `npz/{run1_subject2,dance1_subject2}.npz`（训练输入，由 `scripts/csv_to_npz.py` 生成）
- **来源**：在 LAFAN1 动作基础上重定向到 Roborigo 得到的关节轨迹
- **上游数据许可**：LAFAN1（Ubisoft La Forge Animation Dataset）为
  **CC BY-NC-ND 4.0**（署名 — 非商业性使用 — **禁止演绎**）。
  上游文档也提示参考动作需「follow the original licenses」。
- **⚠️ 注意**：NC 禁止商业使用；ND 禁止演绎，而「重定向到 Roborigo」本身已构成演绎作品，
  因此**这些动作文件不宜对外分发**，仅限内部研究使用。

上游另有 KungfuBot、ASAP 等来源的动作数据，**未**迁入本仓库。

---

## 5. Python 依赖

以下依赖经 `source/roborigo/setup.py` 与 Isaac Lab 环境引入，不在本仓库内嵌：

| 组件 | 许可证 | 用途 |
|---|---|---|
| [Isaac Lab](https://github.com/isaac-sim/IsaacLab) | BSD-3-Clause | 仿真与训练框架（仓库外安装） |
| Isaac Sim | NVIDIA Omniverse 条款 | 物理引擎运行时（仓库外安装） |
| [RSL-RL](https://github.com/leggedrobotics/rsl_rl) | BSD-3-Clause | PPO 实现 |
| onnxruntime / onnxscript | MIT / Apache-2.0 | ONNX 策略导出与推理 |
| [wandb](https://github.com/wandb/wandb) | MIT | 实验记录 |
| [MuJoCo](https://github.com/google-deepmind/mujoco) | Apache-2.0 | `scripts/sim2sim.py` 的交叉验证 |
| [rknn-toolkit2](https://github.com/airockchip/rknn-toolkit2) | 见上游 | `scripts/convert2rknn.py` 的 NPU 导出 |

---

## 6. 合规要求

1. **保留版权声明。** 任何保留下来的第三方代码文件，其版权头与许可证声明一律原文保留。
2. **保留 NOTICE 内容。** 若上游后续补充 `NOTICE`，其内容必须随附。
3. **声明修改。** 对第三方代码的修改逐条列在本文件第 1 节。
4. **如实标注来源。** 可以重写实现，既有归属声明一律保留。
5. **动作数据不得越权分发。** `source/motion/roborigo/` 派生自 LAFAN1（CC BY-NC-ND），
   对外发布前必须逐项复核。


### rsl_rl_amp —— AMP-PPO 算法组件

AMP 实现已随本仓库打包，不在运行时导入或安装 beyondAMP。`source/roborigo/roborigo/utils/amp/rsl_rl_amp/` 中的 PPO/AMP 算法、网络、存储和工具代码基于 beyondAMP 所带的 `rsl_rl_amp`，其源码标注 NVIDIA 与 ETH Zurich 版权及 BSD-3-Clause；保留了相关源码文件的版权与许可证头。许可证文本见 [`LICENSES/rsl_rl_amp-BSD-3-Clause.txt`](LICENSES/rsl_rl_amp-BSD-3-Clause.txt)。Roborigo 环境包装器与专家动作适配在本仓库实现。
