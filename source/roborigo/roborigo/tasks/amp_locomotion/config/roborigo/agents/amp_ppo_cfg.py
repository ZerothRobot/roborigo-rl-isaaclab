# Copyright (c) 2026-2027 zh
"""Roborigo AMP 全向运动任务的 PPO 配置。"""

from isaaclab.utils import configclass

from roborigo.tasks.tracking.config.roborigo.agents.amp_ppo_cfg import RoborigoFlatAMPRunnerCfg


@configclass
class RoborigoOmniAMPRunnerCfg(RoborigoFlatAMPRunnerCfg):
    experiment_name = "roborigo_amp_omni"
