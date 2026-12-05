# Copyright (c) 2026-2027 zh
"""为 AMP 判别器按 Roborigo 关节顺序构造专家动作状态转移。"""

from __future__ import annotations

import os
from typing import Sequence

import numpy as np
import torch


class RoborigoMotionDataset:
    """加载一个或多个 Roborigo NPZ 动作并采样等时长状态转移。"""

    def __init__(
        self,
        motion_files: Sequence[str],
        robot,
        device: str,
        terms: Sequence[str],
        transition_dt: float | None = None,
        anchor_name: str = "base_link",
    ):
        self.device = device
        self.terms = tuple(terms)
        robot_joint_names = list(robot.data.joint_names)
        default_joint_pos = robot.data.default_joint_pos[0].detach().cpu()
        current_states = []
        next_states = []

        if not motion_files:
            raise ValueError("AMP expert motion file list is empty")

        for motion_file in motion_files:
            if not os.path.isfile(motion_file):
                raise FileNotFoundError(f"AMP motion file not found: {motion_file}")
            with np.load(motion_file) as motion:
                required = {
                    "fps", "joint_names", "joint_pos", "joint_vel", "body_names", "body_quat_w",
                    "body_lin_vel_w", "body_ang_vel_w",
                }
                missing = required.difference(motion.files)
                if missing:
                    raise ValueError(f"AMP motion file {motion_file} is missing fields: {sorted(missing)}")

                file_joint_names = motion["joint_names"].tolist()
                missing_joints = sorted(set(robot_joint_names).difference(file_joint_names))
                if missing_joints:
                    raise ValueError(f"AMP motion file {motion_file} is missing robot joints: {missing_joints}")
                joint_indices = [file_joint_names.index(name) for name in robot_joint_names]
                joint_pos = torch.as_tensor(motion["joint_pos"][:, joint_indices], dtype=torch.float32)
                joint_vel = torch.as_tensor(motion["joint_vel"][:, joint_indices], dtype=torch.float32)
                joint_pos -= default_joint_pos

                body_names = motion["body_names"].tolist()
                if anchor_name not in body_names:
                    raise ValueError(f"AMP motion file {motion_file} does not contain anchor body {anchor_name}")
                anchor_index = body_names.index(anchor_name)
                quat = torch.as_tensor(motion["body_quat_w"][:, anchor_index], dtype=torch.float32)
                lin_vel = torch.as_tensor(motion["body_lin_vel_w"][:, anchor_index], dtype=torch.float32)
                ang_vel = torch.as_tensor(motion["body_ang_vel_w"][:, anchor_index], dtype=torch.float32)
                w, x, y, z = quat.unbind(-1)
                rotation_inverse = torch.stack(
                    (
                        1 - 2 * (y.square() + z.square()), 2 * (x * y + w * z), 2 * (x * z - w * y),
                        2 * (x * y - w * z), 1 - 2 * (x.square() + z.square()), 2 * (y * z + w * x),
                        2 * (x * z + w * y), 2 * (y * z - w * x), 1 - 2 * (x.square() + y.square()),
                    ),
                    dim=-1,
                ).reshape(-1, 3, 3)
                base_lin = torch.bmm(rotation_inverse, lin_vel.unsqueeze(-1)).squeeze(-1)
                base_ang = torch.bmm(rotation_inverse, ang_vel.unsqueeze(-1)).squeeze(-1)
                state_terms = {
                    "joint_pos": joint_pos,
                    "joint_vel": joint_vel,
                    "base_lin_vel": base_lin,
                    "base_ang_vel": base_ang,
                }
                unknown_terms = sorted(set(self.terms).difference(state_terms))
                if unknown_terms:
                    raise ValueError(f"Unsupported AMP observation terms: {unknown_terms}")
                states = torch.cat([state_terms[name] for name in self.terms], dim=-1)
                if states.shape[0] < 2:
                    raise ValueError(f"AMP motion file {motion_file} must contain at least two frames")

                fps = float(np.asarray(motion["fps"]).reshape(()))
                dt = transition_dt if transition_dt is not None else 1.0 / fps
                if fps <= 0.0 or dt <= 0.0:
                    raise ValueError(f"AMP motion fps and transition interval must be positive: {fps}, {dt}")
                duration = (states.shape[0] - 1) / fps
                sample_times = torch.arange(0.0, duration - dt + 1e-8, dt)
                if sample_times.numel() == 0:
                    raise ValueError(f"AMP motion file {motion_file} is shorter than transition interval {dt}")
                current_states.append(self._interpolate(states, sample_times * fps))
                next_states.append(self._interpolate(states, (sample_times + dt) * fps))

        self.states = torch.cat(current_states, dim=0).to(device)
        self.next_states = torch.cat(next_states, dim=0).to(device)
        self.observation_dim = self.states.shape[-1]

    @staticmethod
    def _interpolate(states: torch.Tensor, frame_positions: torch.Tensor) -> torch.Tensor:
        lower = frame_positions.floor().long().clamp(max=states.shape[0] - 2)
        fraction = (frame_positions - lower).unsqueeze(-1)
        return torch.lerp(states[lower], states[lower + 1], fraction)

    def feed_forward_generator(self, num_mini_batch: int, mini_batch_size: int):
        for _ in range(num_mini_batch):
            indices = torch.randint(len(self.states), (mini_batch_size,), device=self.device)
            yield self.states[indices], self.next_states[indices]
