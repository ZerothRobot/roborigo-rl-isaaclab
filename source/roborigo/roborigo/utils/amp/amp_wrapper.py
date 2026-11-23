# Copyright (c) 2026-2027 zh
"""为 AMP-PPO 提供 Isaac Lab 环境接口。"""

from __future__ import annotations

import torch

from .vecenv_wrapper import RslRlVecEnvWrapper


class AMPEnvWrapper(RslRlVecEnvWrapper):
    """扩展向量环境包装器，提供 AMP 状态和终止状态接口。"""

    def __init__(self, env, clip_actions: float | None = None, *, motion_dataset):
        super().__init__(env, clip_actions)
        self.motion_dataset = motion_dataset
        self.unwrapped.motion_dataset = motion_dataset
        self._terminal_amp_obs = None
        self._terminal_amp_env_ids = None
        original_reset_idx = self.unwrapped._reset_idx

        def capture_terminal_amp_obs(env_ids):
            self._terminal_amp_env_ids = env_ids.clone()
            self._terminal_amp_obs = self.unwrapped.observation_manager.compute_group("amp")[env_ids].clone()
            original_reset_idx(env_ids)

        self.unwrapped._reset_idx = capture_terminal_amp_obs

    def get_observations(self) -> torch.Tensor:
        obs_dict = self.unwrapped.observation_manager.compute()
        return obs_dict["policy"].clamp(-500, 500)

    def get_amp_observations(self) -> torch.Tensor:
        obs_dict = self.unwrapped.observation_manager.compute()
        return obs_dict["amp"].clamp(-500, 500)

    def get_privileged_observations(self) -> torch.Tensor | None:
        obs_dict = self.unwrapped.observation_manager.compute()
        return obs_dict.get("critic")

    @property
    def dof_pos_limits(self) -> torch.Tensor:
        return self.unwrapped.scene["robot"].data.joint_pos_limits

    def step(self, actions: torch.Tensor, *, not_amp: bool = True, **kwargs):
        if not_amp:
            return super().step(actions, **kwargs)
        if self.clip_actions is not None:
            actions = torch.clamp(actions, -self.clip_actions, self.clip_actions)
        self._terminal_amp_obs = None
        self._terminal_amp_env_ids = None
        obs_dict, rewards, terminated, truncated, extras = self.env.step(actions)
        dones = (terminated | truncated).to(dtype=torch.long)
        policy_obs = obs_dict["policy"].clamp(-500, 500)
        critic_obs = obs_dict.get("critic", policy_obs).clamp(-500, 500)
        terminal_amp_obs = obs_dict["amp"].clamp(-500, 500)
        extras["observations"] = obs_dict
        if not self.unwrapped.cfg.is_finite_horizon:
            extras["time_outs"] = truncated
        reset_env_ids = torch.where(dones)[0]
        if self._terminal_amp_env_ids is not None and torch.equal(reset_env_ids, self._terminal_amp_env_ids):
            terminal_amp_obs = self._terminal_amp_obs
        else:
            terminal_amp_obs = terminal_amp_obs[reset_env_ids]
        return policy_obs, critic_obs, rewards, dones, extras, reset_env_ids, terminal_amp_obs
