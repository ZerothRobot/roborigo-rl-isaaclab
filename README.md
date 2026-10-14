# origo-rl-isaaclab

**Origo 强化学习训练后端 B** —— 基于 [Isaac Lab](https://github.com/isaac-sim/IsaacLab)。

本仓库定义 Origo 在 Isaac Sim / Isaac Lab 上的训练任务与机器人接入，
**依赖** Isaac Lab，框架代码通过依赖获取。

---

## 扩展结构

本仓库基于 [Isaac Lab](https://github.com/isaac-sim/IsaacLab) 与
[Isaac Lab Extension Template](https://github.com/isaac-sim/IsaacLabExtensionTemplate)
组织扩展结构。本地所做的修改逐条列在 [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md)。

命令都在**本仓库目录内**执行，本仓库不依赖工作区的统一入口。

---

## 与 `origo-rl-mjlab` 的关系

两个仓库是**并列关系**：

| | `origo-rl-mjlab` | `origo-rl-isaaclab` |
|---|---|---|
| 物理后端 | MuJoCo-Warp | Isaac Sim / PhysX |
| 硬件要求 | NVIDIA GPU（较宽松） | NVIDIA GPU（要求较高） |
| 启动开销 | 低 | 高（需 Isaac Sim 运行时） |
| 生态 | MuJoCo 生态 | Isaac Lab 生态 |
| 训练目标 | **相同**（同一台机器人、同类任务） | |

**两者的训练目标一致，区别只在仿真后端。** 因此它们的机器人描述、
参考动作、动作缩放均以 `origo-description` 的取值为准。

> 两个后端训练出的策略行为出现明显差异时，**对照两者的机器人描述**，
> 以 `origo-description` 的取值判定哪一侧需要修正。

---

## 职责

| 做什么 | 边界（归属仓库） |
|---|---|
| Isaac Lab 扩展与任务注册 | Isaac Lab 源码 → 上游 Isaac Lab |
| 环境配置、奖励、观测、终止条件 | 机器人模型定义 → `origo-description` |
| RSL-RL 训练入口与策略导出 | 动作重定向 → `origo-retarget` |
| MuJoCo Sim2Sim 交叉验证脚本 | 实机部署 → `origo-deploy` |

---

## 依赖

| 依赖 | 角色 |
|---|---|
| [Isaac Lab](https://github.com/isaac-sim/IsaacLab) | 仿真框架（BSD-3-Clause） |
| Isaac Sim | 物理引擎运行时 |
| [RSL-RL](https://github.com/leggedrobotics/rsl_rl) | PPO 实现 |
| [`origo-description`](../origo-description) | 关节定义、MJCF、USD、执行器参数 |

Isaac Lab 需按官方文档**在仓库外**安装。本仓库的扩展额外依赖
`psutil`、`onnxscript`、`wandb>=0.19`、`mujoco`、`onnxruntime`（见 `source/origo/setup.py`）。

---

## 目录结构

```
origo-rl-isaaclab/
├── README.md
├── THIRD_PARTY_NOTICES.md
├── pyproject.toml                      # isort / pyright 配置
├── LICENCE                              # Apache-2.0 许可原文
├── LICENSES/                            # 上游许可证原文
├── source/
│   ├── origo/                           # 本项目的 Isaac Lab 扩展（pip install -e source/origo）
│   │   ├── config/extension.toml
│   │   ├── setup.py
│   │   └── origo/
│   │       ├── robots/origo.py          # 关节顺序、跟踪 body、动作缩放、速度上限
│   │       ├── assets/origo/            # URDF / MJCF / USD / 网格 / 训练化资产包
│   │       ├── tasks/tracking/          # 跟踪任务的 MDP 与配置（config/origo 注册任务）
│   │       └── utils/                   # ONNX 策略导出、自定义 runner
│   └── motion/origo/                    # 参考动作：csv（重定向输出）/ npz（训练输入）
└── scripts/
    ├── train.py                         # RSL-RL 训练入口
    ├── play.py                          # 回放 / 导出 ONNX
    ├── cli_args.py
    ├── csv_to_npz.py                    # CSV → 训练 NPZ（含足底高度验收门）
    ├── replay_npz.py                    # 在 Isaac 中回放 NPZ
    ├── sim2sim.py                       # MuJoCo sim2sim 交叉验证
    ├── convert2rknn.py                  # ONNX → RKNN（NPU 部署）
    └── upload_npz.py                    # 动作上传到 WandB registry
```

任务 ID：

| 任务 ID | 用途 |
|---|---|
| `Origo-Tracking-v0` | 训练（自适应采样） |
| `Origo-Tracking-Play-v0` | 回放 / 导出 |
| `Origo-Tracking-Run-v0` | 跑步（放宽终止阈值） |

> `source/origo/origo/assets/origo/` 内部的文件名与符号名（`edu3_*`、`EDU3_NQJ13_TRAINABLE_CFG` 等）
> 保持资产包原样不动；扩展代码对外只用 `ORIGO_*` 命名。

---

## 使用

```bash
# 0) 先按 Isaac Lab 官方文档安装 Isaac Lab / Isaac Sim，并激活其 Python 环境
#    然后在本仓库目录内安装扩展：
python -m pip install -e source/origo

# 1) 训练
python scripts/train.py --task Origo-Tracking-v0 --headless

# 2) 回放 / 导出 ONNX
python scripts/play.py --task Origo-Tracking-Play-v0

# 3) 参考动作：重定向好的 CSV → 训练用 NPZ
python scripts/csv_to_npz.py --robot origo \
    --input_file source/motion/origo/csv/dance1_subject2.csv --input_fps 30 \
    --output_name source/motion/origo/npz/dance1_subject2 --output_fps 50

# 4) MuJoCo sim2sim 交叉验证
python scripts/sim2sim.py --robot origo \
    --motion_file source/motion/origo/npz/run1_subject2.npz \
    --xml_path source/origo/origo/assets/origo/mjcf/edu3_nqj13_trainable_fullbody.xml \
    --policy_path /path/to/origo_policy.onnx --loop
```

动作的 CSV 由 [`origo-retarget`](../origo-retarget) 生成；也可从 LAFAN1 等人体动作重定向得到。

---

## 现状与计划

- [x] 迁入 Isaac Lab 扩展与脚本，重命名为 `origo`
- [x] 补上来源与归属声明（`THIRD_PARTY_NOTICES.md`、`LICENSES/`、脚本与文档页眉）
- [x] 在已装 Isaac Lab 的 `edu3_isaaclab` 环境里验证扩展可加载：三个任务
      （`Origo-Tracking-v0` / `-Play-v0` / `-Run-v0`）注册成功，
      `parse_env_cfg("Origo-Tracking-v0")` 构建出 `OrigoFlatEnvCfg`，
      USD 解析到本仓库的 `source/origo/origo/assets/origo/usd/`、21 个关节
      （以 `PYTHONPATH=source/origo` 直接加载，未改动该 Conda 环境）
- [ ] 跑通一次完整的短训练与 `play`（上面的验证只到 env cfg 构建，未做仿真步进）
- [ ] 显式声明所依据的 `origo-description` 版本
- [ ] 与 `origo-rl-mjlab` 对齐奖励项与动作缩放
- [ ] 用 `source/motion/origo/` 的成熟动作替换当前的探索性动作

---

## 相关仓库

- [`origo-description`](../origo-description) — 机器人描述（**上游依赖**）
- [`origo-retarget`](../origo-retarget) — 参考动作来源
- [`origo-rl-mjlab`](../origo-rl-mjlab) — 另一训练后端
- [`origo-deploy`](../origo-deploy) — 策略部署

---

## 许可证

本仓库自身按 Apache License 2.0 使用；迁移自上游的部分为 MIT License，
两者兼容，但上游的版权与许可声明必须保留 —— 见
[`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md) 与 [`LICENSES/`](LICENSES/)，
并已登记在全工作区总表 [`../origo/THIRD_PARTY_NOTICES.md`](../origo/THIRD_PARTY_NOTICES.md)。
