"""Origo AMP 全向运动任务注册。"""

import gymnasium as gym


gym.register(
    id="Origo-AMP-Omni-v0",
    entry_point="isaaclab.envs:ManagerBasedRLEnv",
    disable_env_checker=True,
    kwargs={
        "env_cfg_entry_point": f"{__name__}.env_cfg:OrigoOmniAMPEnvCfg",
        "rsl_rl_cfg_entry_point": f"{__name__}.agents.amp_ppo_cfg:OrigoOmniAMPRunnerCfg",
    },
)
