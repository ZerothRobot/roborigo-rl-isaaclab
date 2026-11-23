# Copyright (c) 2026-2027 zh
"""AMP 全向运动任务的跌倒终止条件。"""

from __future__ import annotations

from typing import TYPE_CHECKING

import torch

if TYPE_CHECKING:
    from isaaclab.envs import ManagerBasedRLEnv


def fallen(env: ManagerBasedRLEnv, min_height: float = 0.22, max_tilt: float = 0.85) -> torch.Tensor:
    """机器人根部过低或倾斜超过阈值时结束回合。"""
    robot = env.scene["robot"]
    low = robot.data.root_pos_w[:, 2] < min_height
    gravity = robot.data.projected_gravity_b
    tilted = torch.linalg.vector_norm(gravity[:, :2], dim=-1) > max_tilt
    return low | tilted
