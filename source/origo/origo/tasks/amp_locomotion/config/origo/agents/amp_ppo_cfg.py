# Copyright (c) 2026-2027 zh
"""Origo AMP 全向运动任务的 PPO 配置。"""

from isaaclab.utils import configclass

from origo.tasks.tracking.config.origo.agents.amp_ppo_cfg import OrigoFlatAMPRunnerCfg


@configclass
class OrigoOmniAMPRunnerCfg(OrigoFlatAMPRunnerCfg):
    experiment_name = "origo_amp_omni"
