# Roborigo 可训练全身资产

本包由 `roborigo-description` 的权威资产生成，是 Isaac Lab 训练与 USD 转换的入口。

## 来源

| 项 | 路径 |
|---|---|
| 权威 URDF | `roborigo-description/assets/roborigo/urdf/roborigo.urdf` |
| 权威 MJCF | `roborigo-description/assets/roborigo/mjcf/roborigo.xml` |
| 网格 | `roborigo-description/assets/roborigo/meshes/` |
| 关节与执行器 | `roborigo-description/config/joints.yaml`、`actuators.yaml` |
| IMU | `roborigo-description/config/imu.yaml` |

生成命令：

```bash
python tools/build_roborigo_assets.py
python tools/build_roborigo_usd.py          # 需要 Isaac Sim 环境
python tools/roborigo_usd_patch_friction_kit.py
```

## 规格

- 22 links、21 个铰链关节，整机质量 `9.547509587 kg`。
- 执行器：6 个 25 Nm 模组（thigh_pitch / thigh_roll / knee）与 15 个 10 Nm 模组。
- 关节限速取自权威 URDF：25 Nm 与非踝部 10 Nm 关节 `24 rad/s`，踝 pitch/roll `12 rad/s`。
- IMU 安装位姿与 sensor 命名取自 `config/imu.yaml`，MJCF 含 `framequat` / gyro / velocimeter / accelerometer。
- 根站立高度 `0.368 m`，初始基座高度 `0.3617 m`。

## 文件说明

- `urdf/roborigo.urdf`：权威 URDF 副本。
- `mjcf/roborigo.xml`：权威 MJCF 副本（浮动基座、IMU、21 电机）。
- `usd/roborigo_body_trainable_fullbody.usd`：由 URDF 全新转换并施加执行器限制与实测摩擦的 Isaac USD，`configuration/` 子层需一同保留。
- `meshes/`：22 个 STL。
- `isaaclab/roborigo_trainable_cfg.py`：加载最终 USD，从 `asset_manifest.json` 读取合同。
- `isaaclab/measured_friction_actuator.py`：显式施加实测 SI 摩擦与阻尼。
- `isaaclab/roborigo_legacy_friction_gate.py`：旧 PhysX 摩擦字段清零与回读门。
- `asset_manifest.json`：关节、执行器、IMU、初始状态与哈希。
- `tools/`：资产生成、USD 生成、摩擦覆盖、USD 严格验证与 16 环境 smoke。

## 验收

```bash
# 资产与清单
python tools/build_roborigo_assets.py

# USD（需 Isaac Sim）
python tools/build_roborigo_usd.py
python tools/roborigo_usd_patch_friction_kit.py
python tools/roborigo_usd_strict_validate_kit.py
```

最近一次验收记录见 [`VERIFICATION.md`](VERIFICATION.md)。

训练前必须在 Isaac Lab 环境运行 `tools/isaaclab_16env_smoke.py`，日志需出现：

```
ROBORIGO_MEASURED_FRICTION_MODEL=PASS
ROBORIGO_LEGACY_FRICTION_GATE=PASS envs=16 joints=21 ...
ROBORIGO_ISAACLAB_16ENV_SMOKE=PASS envs=16 joints=21
```

## 边界

- 碰撞几何使用权威 URDF 的完整 CAD 网格，USD 以 convex hull 近似；不再使用旧版的 box/sphere 代理。
- 实测摩擦只通过显式执行器施加，PhysX 旧摩擦字段与 drive damping 置 0，避免重复计算。
- 差动踝的真实双电机耦合仍由运行时处理，资产不表达该机构。
