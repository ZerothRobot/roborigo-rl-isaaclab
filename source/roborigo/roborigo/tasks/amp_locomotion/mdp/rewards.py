# Copyright (c) 2026-2027 zh
"""AMP 全向运动任务的速度跟踪奖励。"""

from __future__ import annotations

from typing import TYPE_CHECKING

import torch

if TYPE_CHECKING:
    from isaaclab.envs import ManagerBasedRLEnv


def track_planar_velocity(env: ManagerBasedRLEnv, command_name: str, std: float) -> torch.Tensor:
    """奖励根坐标系平面线速度接近全向速度命令。"""
    command = env.command_manager.get_command(command_name)
    velocity = env.scene["robot"].data.root_lin_vel_b[:, :2]
    return torch.exp(-torch.sum(torch.square(command[:, :2] - velocity), dim=-1) / std**2)


def track_yaw_velocity(env: ManagerBasedRLEnv, command_name: str, std: float) -> torch.Tensor:
    """奖励根坐标系偏航角速度接近命令。"""
    command = env.command_manager.get_command(command_name)
    angular_velocity = env.scene["robot"].data.root_ang_vel_b[:, 2]
    return torch.exp(-torch.square(command[:, 2] - angular_velocity) / std**2)
