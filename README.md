# origo-rl-isaaclab

**Origo 强化学习训练后端 B** —— 基于 [Isaac Lab](https://github.com/isaac-sim/IsaacLab)。

本仓库定义 Origo 在 Isaac Sim / Isaac Lab 上的训练任务与机器人接入，
**依赖** Isaac Lab，框架代码通过依赖获取。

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
参考动作、动作缩放**必须完全一致**——全部来自 `origo-description`。

> ⚠️ 两个后端训练出的策略行为出现明显差异时，**优先检查两者的机器人描述**。
> 这正是 `origo-description` 存在的理由。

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

Isaac Lab 需按官方文档**在仓库外**安装。

---

## 目录结构

```
origo-rl-isaaclab/
├── README.md
├── pyproject.toml
├── source/
│   ├── origo/                          # 本项目的 Isaac Lab 扩展
│   │   ├── robots/origo.py             # 机器人接入
│   │   └── tasks/tracking/config/origo/ # 任务配置
│   └── motion/                         # 动作加载与转换
└── scripts/
    ├── train.py
    ├── play.py
    ├── csv_to_npz.py                   # 动作数据格式转换
    └── sim2sim.py                      # MuJoCo 交叉验证
```

---

## 使用

```bash
# 需先按 Isaac Lab 官方文档安装 Isaac Lab，并进入其 Python 环境
pip install -e .

python scripts/train.py --task Origo-Flat
python scripts/play.py  --task Origo-Flat
```

---

## 现状与计划

- [ ] 完善训练任务目录结构
- [ ] 校正仓库定位与文档描述
- [ ] 改为依赖 `origo-description`，删除重复的机器人资产
- [ ] 与 `origo-rl-mjlab` 对齐奖励项与动作缩放

---

## 相关仓库

- [`origo-description`](../origo-description) — 机器人描述（**上游依赖**）
- [`origo-retarget`](../origo-retarget) — 参考动作来源
- [`origo-rl-mjlab`](../origo-rl-mjlab) — 另一训练后端
- [`origo-deploy`](../origo-deploy) — 策略部署

---

## 许可证

Apache License 2.0。第三方组件见 [`../origo/THIRD_PARTY_NOTICES.md`](../origo/THIRD_PARTY_NOTICES.md)。
