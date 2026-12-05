# Roborigo Isaac Lab AMP-PPO 接入设计

## 目标

在不影响现有 PPO 动作追踪任务的前提下，复用来自 beyondAMP 的 AMP-PPO 算法实现，提供 AMP 动作追踪和 AMP 全向速度控制两类训练任务。

## 模块边界

- `tasks/tracking/`：保留原有 PPO 动作追踪，并提供独立的 AMP 动作追踪 ID 与其 AMP 观察配置。
- `tasks/amp_locomotion/`：定义目标速度命令、速度跟踪奖励、稳定性终止条件和 AMP 全向速度任务配置。
- `utils/amp/`：包含 AMP 环境包装、Roborigo 专家动作适配和 AMP-PPO runner/算法组件。算法组件来源及许可证见 `THIRD_PARTY_NOTICES.md` 和 `LICENSES/`。
- `scripts/train.py`：根据任务 ID 选择普通 PPO 或 AMP-PPO；按任务类型加载单个动作追踪 NPZ 或多个全向专家动作 NPZ。

## 专家数据

AMP 观察由相对关节位置、关节速度及根刚体坐标系下线速度和角速度构成。数据加载器依据 NPZ 中的 `joint_names` 与 `body_names` 对齐 Roborigo 关节和根锚点，并将相邻采样重整到环境控制周期。全向走跑数据采用本仓库 `source/motion/roborigo/amp_omni/` 中携带的 NPZ 集；动作追踪仍可用 `--motion_file` 指定单个 动作追踪 NPZ。

## 任务 ID

| 任务 | 任务 ID | 算法 |
|---|---|---|
| 动作追踪 | `Roborigo-Tracking-v0` | PPO |
| AMP 动作追踪 | `Roborigo-AMP-Tracking-v0` | AMP-PPO |
| AMP 全向速度控制 | `Roborigo-AMP-Omni-v0` | AMP-PPO |

## 验收

- 三类任务均可从 Gym 注册表解析环境和训练配置；原有 `Roborigo-Tracking-Play-v0` 与 `Roborigo-Tracking-Run-v0` 继续可用。
- AMP 动作追踪能加载单个专家 NPZ；AMP 全向任务能加载多文件动作集并校验字段、关节名、锚点和帧数。
- 验证专家转移按环境步长插值，观察维度为 48。
- 在 Isaac Lab 环境可用时，以少量环境运行 AMP track 和 AMP omni 短训练。
