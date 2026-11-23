# Copyright (c) 2026-2027 zh
"""RoboRigo AMP 判别器的状态观察组。"""

from isaaclab.managers import ObservationGroupCfg as ObsGroup
from isaaclab.managers import ObservationTermCfg as ObsTerm
from isaaclab.utils import configclass

import roborigo.tasks.tracking.mdp as mdp


@configclass
class RoboRigoAMPObsCfg(ObsGroup):
    joint_pos = ObsTerm(func=mdp.joint_pos_rel)
    joint_vel = ObsTerm(func=mdp.joint_vel_rel)
    base_lin_vel = ObsTerm(func=mdp.base_lin_vel)
    base_ang_vel = ObsTerm(func=mdp.base_ang_vel)

    def __post_init__(self):
        self.enable_corruption = False
        self.concatenate_terms = True
