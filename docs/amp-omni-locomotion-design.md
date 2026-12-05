# Roborigo Isaac Lab AMP 全向走跑设计

## 目标

在现有普通动作追踪和 AMP 动作追踪之外，新增基于目标速度命令的 AMP 全向走跑任务。训练策略根据机身坐标系下的目标平面线速度与偏航角速度移动；任务奖励负责速度跟踪与稳定性，AMP 判别器负责动作风格约束。

## 任务边界

| 任务类型 | 任务 ID | 算法 | 参考数据 |
|---|---|---|---|
| 动作追踪 | `Roborigo-Tracking-v0` | PPO | 原有追踪 NPZ |
| AMP 动作追踪 | `Roborigo-AMP-Tracking-v0` | AMP-PPO | 单个 动作追踪 NPZ |
| AMP 全向速度控制 | `Roborigo-AMP-Omni-v0` | AMP-PPO | 多个 AMP 全向走跑 NPZ |

现有 `Roborigo-Tracking-Play-v0` 和 `Roborigo-Tracking-Run-v0` 保持注册。

## 模块边界

- `tasks/amp_locomotion/`：速度命令、命令观测、速度追踪奖励、全向 AMP 环境配置及任务注册。
- `utils/amp/`：保留 AMP-PPO runner、环境包装和判别器；专家数据集扩展为支持多文件与可选刚体名称映射。
- `scripts/train.py`：按任务配置决定 AMP 初始化；动作追踪 AMP 与速度命令 AMP 使用各自的 AMP 观测项、专家数据路径和算法配置，不把 AMP 行为绑定到单一 `commands.motion` 字段。
- `docs/`：说明任务用途、命令和 AMP 全向数据来源。

## 数据与运动定义

全向专家动作来自 `source/motion/roborigo/amp_omni/`。逐文件检查其 NPZ 字段；适配时按 `joint_names`、`body_names` 进行重排，统一 Isaac Lab 的四元数顺序和速度坐标系。首版涵盖 stand、walk、run、side、turn 数据。任务采用 Roborigo 的 21 个关节与现有动作缩放，锚点使用 `base_link` 或经数据核对后确定的共同刚体。

策略命令包含机身坐标系平面线速度 `(vx, vy)` 和偏航角速度 `wz`。命令按站立、原地转向、纯侧移及混合运动四类采样，并采用 mjlab AMP 全向配置中的分布比例、死区和范围。任务奖励约束平面线速度误差、偏航角速度误差及姿态/非足部接触等稳定性项。

## 验收

- 三类训练任务均可注册，普通 PPO 跟踪路径保持兼容。
- AMP track 继续支持单个追踪 NPZ；AMP omni 加载多段专家动作并校验关节、刚体和数组形状。
- 可在 Isaac Lab 环境中构造速度命令任务，检查 actor/critic/AMP 观测维度及 runner 配置。
- Python 静态编译与 diff 检查通过；track、AMP track、AMP omni 均以 2 个环境完成 1 次训练更新（48 个仿真步）。
