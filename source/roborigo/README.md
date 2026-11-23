# roborigo（Isaac Lab 扩展）

RoboRigo 人形机器人在 [Isaac Lab](https://github.com/isaac-sim/IsaacLab) 上的动作跟踪训练扩展。
本扩展按 [Isaac Lab Extension Template](https://github.com/isaac-sim/IsaacLabExtensionTemplate)
组织，第三方声明见仓库根目录的 `THIRD_PARTY_NOTICES.md`。

## 安装

在当前已装好 Isaac Lab 的 Python 环境里，从仓库根目录执行：

```bash
python -m pip install -e source/roborigo
```

## 结构

| 路径 | 内容 |
|---|---|
| `roborigo/robots/roborigo.py` | RoboRigo 的关节顺序、跟踪 body、动作缩放、速度上限 |
| `roborigo/assets/roborigo/` | RoboRigo 的 URDF / MJCF / USD / 网格与训练化资产包 |
| `roborigo/tasks/tracking/` | 动作跟踪任务的 MDP（命令、奖励、观测、终止）与基类配置 |
| `roborigo/tasks/tracking/config/roborigo/` | RoboRigo 的任务注册与 PPO 配置 |
| `roborigo/utils/` | ONNX 策略导出与自定义 runner |

> `roborigo/assets/roborigo/` 内部的文件名与符号名已统一为 `roborigo.*` 与 `ROBORIGO_*`。
> 保持资产包原样不动；扩展代码对外只用 `ROBORIGO_*` 命名。
