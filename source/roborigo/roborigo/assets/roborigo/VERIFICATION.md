# RoboRigo 可训练资产验收

验收时间：2026-11-23（Asia/Shanghai）

## 来源与生成

- 权威来源：`roborigo-description/assets/roborigo`（URDF / MJCF / 网格）与 `config/*.yaml`。
- 生成命令：`tools/build_roborigo_assets.py`；USD 由 `tools/build_roborigo_usd.py` 从新 URDF 全新转换。
- URDF SHA256：`a6985cb4fa55172167077620efa585994f421160cd1fd6ec27f6bdeee2c01026`
- MJCF SHA256：`2ba8f4b95e0c797aa5319bb45aec3a1e04a9b4081cb98106e59e18ea4e94927c`

## 结果

| 项 | 结果 |
|---|---|
| URDF / MJCF / manifest 生成 | PASS：22 links、21 joints、9.547509587 kg |
| USD 全新转换 | PASS：`ROBORIGO_USD_BUILD=PASS` |
| USD 执行器与摩擦覆盖 | PASS：21 关节，maxForce = 硬件 effort_limit，maxJointVelocity = URDF 限速，旧摩擦与 drive damping = 0 |
| USD 严格回读 | PASS：22 刚体、21 转动关节、质量 9.547509491 kg，ROM/effort/velocity 与 manifest 一致 |
| MuJoCo MJCF 编译 | PASS：描述包与 retarget/mjlab/PartyMimic 副本均可编译（nq=28、nu=21、nsensor=4、质量 9.54751 kg） |
| Isaac Lab 16 环境 smoke | PASS：`ROBORIGO_ISAACLAB_16ENV_SMOKE=PASS envs=16 joints=21 steps=4`；摩擦模型与 legacy friction gate 均 PASS |

## 说明

- 本包不再使用旧版的 box/sphere 碰撞代理，USD 以权威 URDF 的完整网格做 convex hull。
- 执行器合同：6 个 25 Nm 关节（thigh_pitch / thigh_roll / knee）与 15 个 10 Nm 关节；
  速度限值取自权威 URDF（24 / 12 rad/s）。
