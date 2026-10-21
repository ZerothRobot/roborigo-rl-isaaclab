# Copyright (c) 2026-2027 zh
"""AMP 全向运动任务的速度命令采样器。"""

from __future__ import annotations

from dataclasses import MISSING
from typing import Sequence

import torch
from isaaclab.managers import CommandTerm, CommandTermCfg
from isaaclab.utils import configclass


class OmniVelocityCommand(CommandTerm):
    """按站立、原地转向、纯侧移和混合运动模式采样速度命令。"""

    cfg: OmniVelocityCommandCfg

    def __init__(self, cfg: OmniVelocityCommandCfg, env):
        super().__init__(cfg, env)
        self.vel_command_b = torch.zeros(self.num_envs, 3, device=self.device)
        self.is_standing_env = torch.zeros(self.num_envs, dtype=torch.bool, device=self.device)

    @property
    def command(self) -> torch.Tensor:
        return self.vel_command_b

    def _update_metrics(self):
        return None

    def _resample_command(self, env_ids: Sequence[int]):
        count = len(env_ids)
        ranges = self.cfg.ranges
        commands = torch.empty(count, 3, device=self.device)
        commands[:, 0].uniform_(*ranges.lin_vel_x)
        commands[:, 1].uniform_(*ranges.lin_vel_y)
        commands[:, 2].uniform_(*ranges.ang_vel_z)
        draws = torch.rand(count, device=self.device)
        standing = draws < self.cfg.rel_standing_envs
        turning = (draws >= self.cfg.rel_standing_envs) & (
            draws < self.cfg.rel_standing_envs + self.cfg.rel_turning_envs
        )
        lateral = (draws >= self.cfg.rel_standing_envs + self.cfg.rel_turning_envs) & (
            draws
            < self.cfg.rel_standing_envs + self.cfg.rel_turning_envs + self.cfg.rel_lateral_envs
        )
        self.is_standing_env[env_ids] = standing
        commands[standing] = 0.0
        commands[turning, :2] = 0.0
        commands[turning, 2] = self._sample_deadband(
            int(turning.sum().item()), ranges.pure_turn_ang_vel_z, self.cfg.turning_deadband
        )
        commands[lateral, 0] = 0.0
        commands[lateral, 2] = 0.0
        commands[lateral, 1] = self._sample_deadband(
            int(lateral.sum().item()), ranges.pure_lateral_lin_vel_y, self.cfg.lateral_deadband
        )
        self.vel_command_b[env_ids] = commands

    def _update_command(self):
        self.vel_command_b[self.is_standing_env] = 0.0

    def _sample_deadband(self, count: int, value_range: tuple[float, float], deadband: float) -> torch.Tensor:
        low, high = value_range
        if low >= -deadband or high <= deadband:
            return torch.empty(count, device=self.device).uniform_(low, high)
        negative_span = -deadband - low
        positive_span = high - deadband
        positive = torch.rand(count, device=self.device) < positive_span / (negative_span + positive_span)
        magnitude = torch.rand(count, device=self.device)
        negative_value = low + magnitude * (-deadband - low)
        positive_value = deadband + magnitude * (high - deadband)
        return torch.where(positive, positive_value, negative_value)

    def _set_debug_vis_impl(self, debug_vis: bool):
        del debug_vis


@configclass
class OmniVelocityCommandCfg(CommandTermCfg):
    """全向速度命令采样配置。"""

    class_type: type = OmniVelocityCommand
    asset_name: str = "robot"
    rel_standing_envs: float = 0.1
    rel_turning_envs: float = 0.1
    rel_lateral_envs: float = 0.1
    turning_deadband: float = 0.4
    lateral_deadband: float = 0.15

    @configclass
    class Ranges:
        lin_vel_x: tuple[float, float] = MISSING
        lin_vel_y: tuple[float, float] = MISSING
        ang_vel_z: tuple[float, float] = MISSING
        pure_turn_ang_vel_z: tuple[float, float] = MISSING
        pure_lateral_lin_vel_y: tuple[float, float] = MISSING

    ranges: Ranges = MISSING
