# Copyright (c) 2026-2027 zh
"""AMP 全向运动任务的策略观察函数。"""

from __future__ import annotations

from typing import TYPE_CHECKING

import torch

if TYPE_CHECKING:
    from isaaclab.envs import ManagerBasedRLEnv


def root_lin_vel_b(env: ManagerBasedRLEnv) -> torch.Tensor:
    """返回机器人根坐标系下的线速度。"""
    return env.scene["robot"].data.root_lin_vel_b


def root_ang_vel_b(env: ManagerBasedRLEnv) -> torch.Tensor:
    """返回机器人根坐标系下的角速度。"""
    return env.scene["robot"].data.root_ang_vel_b
