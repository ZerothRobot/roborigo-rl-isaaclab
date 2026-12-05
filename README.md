# roborigo-rl-isaaclab

**Roborigo 强化学习训练后端 B** —— 基于 [Isaac Lab](https://github.com/isaac-sim/IsaacLab)。

本仓库定义 Roborigo 在 Isaac Sim / Isaac Lab 上的训练任务与机器人接入，
**依赖** Isaac Lab，框架代码通过依赖获取。

---

## 扩展结构

本仓库基于 [Isaac Lab](https://github.com/isaac-sim/IsaacLab) 与
[Isaac Lab Extension Template](https://github.com/isaac-sim/IsaacLabExtensionTemplate)
组织扩展结构。本地所做的修改逐条列在 [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md)。

命令都在**本仓库目录内**执行，本仓库不依赖工作区的统一入口。

---

## 与 `roborigo-rl-mjlab` 的关系

两个仓库是**并列关系**：

| | `roborigo-rl-mjlab` | `roborigo-rl-isaaclab` |
|---|---|---|
| 物理后端 | MuJoCo-Warp | Isaac Sim / PhysX |
| 硬件要求 | NVIDIA GPU（较宽松） | NVIDIA GPU（要求较高） |
| 启动开销 | 低 | 高（需 Isaac Sim 运行时） |
| 生态 | MuJoCo 生态 | Isaac Lab 生态 |
| 训练目标 | **相同**（同一台机器人、同类任务） | |

**两者的训练目标一致，区别只在仿真后端。** 因此它们的机器人描述、
参考动作、动作缩放均以 `roborigo-description` 的取值为准。

> 两个后端训练出的策略行为出现明显差异时，**对照两者的机器人描述**，
> 以 `roborigo-description` 的取值判定哪一侧需要修正。

---

## 职责

| 做什么 | 边界（归属仓库） |
|---|---|
| Isaac Lab 扩展与任务注册 | Isaac Lab 源码 → 上游 Isaac Lab |
| 环境配置、奖励、观测、终止条件 | 机器人模型定义 → `roborigo-description` |
| RSL-RL 训练入口与策略导出 | 动作重定向 → `roborigo-retarget` |
| MuJoCo Sim2Sim 交叉验证脚本 | 实机部署 → `roborigo-deploy` |

---

## 依赖

| 依赖 | 角色 |
|---|---|
| [Isaac Lab](https://github.com/isaac-sim/IsaacLab) | 仿真框架（BSD-3-Clause） |
| Isaac Sim | 物理引擎运行时 |
| [RSL-RL](https://github.com/leggedrobotics/rsl_rl) | PPO 实现 |
| [`roborigo-description`](../roborigo-description) | 关节定义、MJCF、USD、执行器参数 |

Isaac Lab 需按官方文档**在仓库外**安装。本仓库的扩展额外依赖
`psutil`、`onnxscript`、`wandb>=0.19`、`mujoco`、`onnxruntime`（见 `source/roborigo/setup.py`）。

---

## 目录结构

```
roborigo-rl-isaaclab/
├── README.md
├── THIRD_PARTY_NOTICES.md
├── pyproject.toml                      # isort / pyright 配置
├── LICENCE                              # Apache-2.0 许可原文
├── LICENSES/                            # 上游许可证原文
├── source/
│   ├── roborigo/                           # 本项目的 Isaac Lab 扩展（pip install -e source/roborigo）
│   │   ├── config/extension.toml
│   │   ├── setup.py
│   │   └── roborigo/
│   │       ├── robots/roborigo.py          # 关节顺序、跟踪 body、动作缩放、速度上限
│   │       ├── assets/roborigo/            # URDF / MJCF / USD / 网格 / 训练化资产包
│   │       ├── tasks/tracking/          # 动作追踪与 AMP 动作追踪
│   │       ├── tasks/amp_locomotion/     # AMP 全向速度控制
│   │       └── utils/                   # ONNX 导出、AMP-PPO 与自定义 runner
│   └── motion/roborigo/                    # 参考动作与 AMP 全向走跑专家数据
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
| `Roborigo-Tracking-v0` | 训练（自适应采样） |
| `Roborigo-Tracking-Play-v0` | 回放 / 导出 |
| `Roborigo-Tracking-Run-v0` | 跑步追踪（放宽终止阈值） |
| `Roborigo-AMP-Tracking-v0` | AMP 动作追踪 |
| `Roborigo-AMP-Omni-v0` | AMP 全向速度控制（前后、侧向、偏航及站立） |

> `source/roborigo/roborigo/assets/roborigo/` 内部的文件名与符号名已统一为 `roborigo.*` 与 `ROBORIGO_*`。
> 保持资产包原样不动；扩展代码对外只用 `ROBORIGO_*` 命名。

---

## 使用

```bash
# 0) 激活已安装 Isaac Sim / Isaac Lab 的环境；后续命令在本仓库根目录执行
conda activate edu3_isaaclab

# 1) 安装本仓库扩展
python -m pip install -e source/roborigo

# 2) 训练
python scripts/train.py --task Roborigo-Tracking-v0 --headless

# 3) 回放 / 导出 ONNX
python scripts/play.py --task Roborigo-Tracking-Play-v0

# 4) 参考动作：重定向好的 CSV → 训练用 NPZ
python scripts/csv_to_npz.py --robot roborigo \
    --input_file source/motion/roborigo/csv/dance1_subject2.csv --input_fps 30 \
    --output_name source/motion/roborigo/npz/dance1_subject2 --output_fps 50

# 5) MuJoCo sim2sim 交叉验证
python scripts/sim2sim.py --robot roborigo \
    --motion_file source/motion/roborigo/npz/run1_subject2.npz \
    --xml_path source/roborigo/roborigo/assets/roborigo/mjcf/roborigo.xml \
    --policy_path /path/to/roborigo_policy.onnx --loop
```

动作的 CSV 由 [`roborigo-retarget`](../roborigo-retarget) 生成；也可从 LAFAN1 等人体动作重定向得到。

---

## IMU 与部署契约

- 资产：`mjcf/roborigo.xml` 的 `imu` site 与 `imu_ang_vel` / `imu_lin_vel` / `imu_lin_acc`；
  Isaac Lab 用 `ImuCfg` 挂在 `base_link`，offset 取 `roborigo-description/config/imu.yaml`。
- 训练：tracking actor 120 维，`base_ang_vel` 读 IMU；AMP actor 72 维，
  `base_ang_vel` / `projected_gravity` 读 IMU。
- 维度不变：tracking 120/228，AMP 72/75；只替换取数来源。

与 `roborigo-deploy` 的差异（部署策略是 120 维学生契约）：

- 部署侧 42–44 槽位固定 0，51–53 槽位填参考 root 线速度；训练侧仍是仿真观测。
- 部署侧 gyro 可经 20 ms 一阶低通（`speech_ft3` 契约），训练侧是原始 IMU 角速度。
- 部署侧可对 quaternion 施加 pitch/roll 常值偏置，训练侧没有。
- 当前 `quat_wxyz` 为单位四元数，`motion_anchor_ori_b` 仍由 torso link 姿态计算；
  若改成非单位安装旋转，需把该观测改为“IMU 四元数 × torso yaw”，否则姿态通道
  不会反映安装旋转。

因此，训练侧导出的策略不能直接视为部署学生契约；若要做可直接部署的学生策略，需在
训练侧复现上述槽位替换、低通与偏置。

---

## 现状与计划

- [x] 迁入 Isaac Lab 扩展与脚本，重命名为 `roborigo`
- [x] 补上来源与归属声明（`THIRD_PARTY_NOTICES.md`、`LICENSES/`、脚本与文档页眉）
- [x] 验证五个任务注册，并能解析 track、AMP track、AMP omni 的环境与训练配置
- [x] 三类训练任务分别完成 2 个环境、1 次 PPO/AMP-PPO 更新（每次 48 个仿真步）
- [ ] 完成 `play` 回放验证
- [ ] 显式声明所依据的 `roborigo-description` 版本
- [ ] 与 `roborigo-rl-mjlab` 对齐奖励项与动作缩放
- [ ] 用 `source/motion/roborigo/` 的成熟动作替换当前的探索性动作

---

## 相关仓库

- [`roborigo-description`](../roborigo-description) — 机器人描述（**上游依赖**）
- [`roborigo-retarget`](../roborigo-retarget) — 参考动作来源
- [`roborigo-rl-mjlab`](../roborigo-rl-mjlab) — 另一训练后端
- [`roborigo-deploy`](../roborigo-deploy) — 策略部署

---

## 许可证

本仓库自身按 Apache License 2.0 使用；迁移自上游的部分为 MIT License，
两者兼容，但上游的版权与许可声明必须保留 —— 见
[`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md) 与 [`LICENSES/`](LICENSES/)，
并已登记在全工作区总表 [`../roborigo/THIRD_PARTY_NOTICES.md`](../roborigo/THIRD_PARTY_NOTICES.md)。

## AMP-PPO 训练

本仓库在自身扩展中包含 AMP-PPO 算法、判别器、runner、Isaac Lab 环境包装和 Roborigo 专家动作适配，不依赖下载目录中的 beyondAMP 源码。训练应在现有 `edu3_isaaclab` Conda 环境中执行：

```bash
conda activate edu3_isaaclab
python -m pip install -e source/roborigo
python scripts/train.py --task Roborigo-AMP-Tracking-v0 --headless
```

AMP track 使用 Roborigo 已有的 动作追踪 NPZ（需包含 `joint_names`、`joint_pos`、`joint_vel`、`body_names`、`body_pos_w`、`body_quat_w`、`body_lin_vel_w` 和 `body_ang_vel_w`）。可通过 `--motion_file` 指定专家动作，`--num_envs`、`--max_iterations` 等参数仍可照常覆盖。AMP 判别器使用相对关节位置、关节速度及根刚体局部线/角速度；数据适配器根据动作文件中的名称重排关节，并检查必要字段。AMP 接入设计见 [`docs/amp-training-design.md`](docs/amp-training-design.md)。


## AMP 全向速度训练

AMP 训练包含独立的动作追踪与速度命令任务。全向任务默认读取本仓库携带的 14 个专家动作文件 `source/motion/roborigo/amp_omni/*.npz`，运行时不依赖其它仓库；也可通过 `--amp_motion_files` 指定一组专家动作文件。训练脚本通过 Isaac Lab 的 `AppLauncher` 启动 pip 安装的 Isaac Sim 5.0。

```bash
python scripts/train.py --task Roborigo-AMP-Omni-v0 --headless
```

最小训练检查可对三类任务各运行 1 次更新：

```bash
python scripts/train.py --task Roborigo-Tracking-v0 --headless --num_envs 2 --max_iterations 1
python scripts/train.py --task Roborigo-AMP-Tracking-v0 --headless --num_envs 2 --max_iterations 1
python scripts/train.py --task Roborigo-AMP-Omni-v0 --headless --num_envs 2 --max_iterations 1
```

AMP-PPO 算法实现、数据适配和任务边界见 [`docs/amp-training-design.md`](docs/amp-training-design.md) 与 [`docs/amp-omni-locomotion-design.md`](docs/amp-omni-locomotion-design.md)。
