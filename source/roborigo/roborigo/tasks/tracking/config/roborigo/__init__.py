import gymnasium as gym

from . import agents, flat_env_cfg


gym.register(
    id="RoboRigo-Tracking-v0",
    entry_point="isaaclab.envs:ManagerBasedRLEnv",
    disable_env_checker=True,
    kwargs={
        "env_cfg_entry_point": flat_env_cfg.RoboRigoFlatEnvCfg,
        "rsl_rl_cfg_entry_point": f"{agents.__name__}.rsl_rl_ppo_cfg:RoboRigoFlatPPORunnerCfg",
    },
)

gym.register(
    id="RoboRigo-Tracking-Play-v0",
    entry_point="isaaclab.envs:ManagerBasedRLEnv",
    disable_env_checker=True,
    kwargs={
        "env_cfg_entry_point": flat_env_cfg.RoboRigoFlatEnvCfg,
        "rsl_rl_cfg_entry_point": f"{agents.__name__}.rsl_rl_ppo_cfg:RoboRigoFlatPPORunnerCfg",
    },
)

gym.register(
    id="RoboRigo-Tracking-Run-v0",
    entry_point="isaaclab.envs:ManagerBasedRLEnv",
    disable_env_checker=True,
    kwargs={
        "env_cfg_entry_point": flat_env_cfg.RoboRigoRunFlatEnvCfg,
        "rsl_rl_cfg_entry_point": f"{agents.__name__}.rsl_rl_ppo_cfg:RoboRigoFlatPPORunnerCfg",
    },
)



gym.register(
    id="RoboRigo-AMP-Tracking-v0",
    entry_point="isaaclab.envs:ManagerBasedRLEnv",
    disable_env_checker=True,
    kwargs={
        "env_cfg_entry_point": flat_env_cfg.RoboRigoFlatEnvCfg,
        "rsl_rl_cfg_entry_point": f"{agents.__name__}.amp_ppo_cfg:RoboRigoFlatAMPRunnerCfg",
    },
)
