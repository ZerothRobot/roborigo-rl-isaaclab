import gymnasium as gym

from . import agents, flat_env_cfg


gym.register(
    id="Roborigo-Tracking-v0",
    entry_point="isaaclab.envs:ManagerBasedRLEnv",
    disable_env_checker=True,
    kwargs={
        "env_cfg_entry_point": flat_env_cfg.RoborigoFlatEnvCfg,
        "rsl_rl_cfg_entry_point": f"{agents.__name__}.rsl_rl_ppo_cfg:RoborigoFlatPPORunnerCfg",
    },
)

gym.register(
    id="Roborigo-Tracking-Play-v0",
    entry_point="isaaclab.envs:ManagerBasedRLEnv",
    disable_env_checker=True,
    kwargs={
        "env_cfg_entry_point": flat_env_cfg.RoborigoFlatEnvCfg,
        "rsl_rl_cfg_entry_point": f"{agents.__name__}.rsl_rl_ppo_cfg:RoborigoFlatPPORunnerCfg",
    },
)

gym.register(
    id="Roborigo-Tracking-Run-v0",
    entry_point="isaaclab.envs:ManagerBasedRLEnv",
    disable_env_checker=True,
    kwargs={
        "env_cfg_entry_point": flat_env_cfg.RoborigoRunFlatEnvCfg,
        "rsl_rl_cfg_entry_point": f"{agents.__name__}.rsl_rl_ppo_cfg:RoborigoFlatPPORunnerCfg",
    },
)



gym.register(
    id="Roborigo-AMP-Tracking-v0",
    entry_point="isaaclab.envs:ManagerBasedRLEnv",
    disable_env_checker=True,
    kwargs={
        "env_cfg_entry_point": flat_env_cfg.RoborigoFlatEnvCfg,
        "rsl_rl_cfg_entry_point": f"{agents.__name__}.amp_ppo_cfg:RoborigoFlatAMPRunnerCfg",
    },
)
