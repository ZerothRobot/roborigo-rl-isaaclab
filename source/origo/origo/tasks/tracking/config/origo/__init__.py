import gymnasium as gym

from . import agents, flat_env_cfg


gym.register(
    id="Origo-Tracking-v0",
    entry_point="isaaclab.envs:ManagerBasedRLEnv",
    disable_env_checker=True,
    kwargs={
        "env_cfg_entry_point": flat_env_cfg.OrigoFlatEnvCfg,
        "rsl_rl_cfg_entry_point": f"{agents.__name__}.rsl_rl_ppo_cfg:OrigoFlatPPORunnerCfg",
    },
)

gym.register(
    id="Origo-Tracking-Play-v0",
    entry_point="isaaclab.envs:ManagerBasedRLEnv",
    disable_env_checker=True,
    kwargs={
        "env_cfg_entry_point": flat_env_cfg.OrigoFlatEnvCfg,
        "rsl_rl_cfg_entry_point": f"{agents.__name__}.rsl_rl_ppo_cfg:OrigoFlatPPORunnerCfg",
    },
)

gym.register(
    id="Origo-Tracking-Run-v0",
    entry_point="isaaclab.envs:ManagerBasedRLEnv",
    disable_env_checker=True,
    kwargs={
        "env_cfg_entry_point": flat_env_cfg.OrigoRunFlatEnvCfg,
        "rsl_rl_cfg_entry_point": f"{agents.__name__}.rsl_rl_ppo_cfg:OrigoFlatPPORunnerCfg",
    },
)



gym.register(
    id="Origo-AMP-Tracking-v0",
    entry_point="isaaclab.envs:ManagerBasedRLEnv",
    disable_env_checker=True,
    kwargs={
        "env_cfg_entry_point": flat_env_cfg.OrigoFlatEnvCfg,
        "rsl_rl_cfg_entry_point": f"{agents.__name__}.amp_ppo_cfg:OrigoFlatAMPRunnerCfg",
    },
)
