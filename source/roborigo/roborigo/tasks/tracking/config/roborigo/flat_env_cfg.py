from __future__ import annotations

from isaaclab.managers import EventTermCfg as EventTerm
from isaaclab.managers import SceneEntityCfg
from isaaclab.utils import configclass

import roborigo.tasks.tracking.mdp as mdp
from roborigo.assets.roborigo.isaaclab.roborigo_legacy_friction_gate import (
    set_legacy_joint_friction_checked,
)
from roborigo.robots.roborigo import (
    ROBORIGO_ACTION_SCALE,
    ROBORIGO_BODY_NAMES,
    ROBORIGO_CFG,
    ROBORIGO_JOINT_NAMES,
)
from roborigo.tasks.tracking.tracking_env_cfg import TrackingEnvCfg


ROBORIGO_MOTION_FILE = "source/motion/roborigo/npz/dance1_subject2.npz"


@configclass
class RoboRigoFlatEnvCfg(TrackingEnvCfg):
    def __post_init__(self):
        super().__post_init__()

        self.scene.robot = ROBORIGO_CFG.replace(prim_path="{ENV_REGEX_NS}/Robot")
        self.actions.joint_pos.joint_names = list(ROBORIGO_JOINT_NAMES)
        self.actions.joint_pos.scale = ROBORIGO_ACTION_SCALE

        self.commands.motion.motion_file = ROBORIGO_MOTION_FILE
        self.commands.motion.joint_names = list(ROBORIGO_JOINT_NAMES)
        self.commands.motion.anchor_body_name = "torso_link"
        self.commands.motion.body_names = list(ROBORIGO_BODY_NAMES)

        # RoboRigo's final asset contract requires both explicit SI friction and
        # a checked-zero legacy PhysX friction field at startup.
        self.events.legacy_friction_gate = EventTerm(
            func=set_legacy_joint_friction_checked,
            mode="startup",
            params={"asset_cfg": SceneEntityCfg("robot"), "value": 0.0},
        )

        self.events.base_com = EventTerm(
            func=mdp.randomize_rigid_body_com,
            mode="startup",
            params={
                "asset_cfg": SceneEntityCfg("robot", body_names="torso_link"),
                "com_range": {"x": (-0.025, 0.025), "y": (-0.05, 0.05), "z": (-0.05, 0.05)},
            },
        )

        self.commands.motion.debug_vis = False
        self.scene.contact_forces.debug_vis = False

        self.rewards.motion_global_anchor_pos.weight = 0.8
        self.rewards.motion_body_pos.weight = 1.5
        self.rewards.motion_body_lin_vel.weight = 0.8
        self.rewards.motion_body_ang_vel.weight = 0.6
        self.rewards.action_rate_l2.weight = -5e-2

        self.terminations.anchor_pos.params["threshold"] = 0.40
        self.terminations.anchor_ori.params["threshold"] = 0.85
        self.terminations.ee_body_pos.params["body_names"] = [
            "left_ankle_roll_link",
            "right_ankle_roll_link",
        ]
        self.terminations.ee_body_pos.params["threshold"] = 0.35
        self.rewards.undesired_contacts.params["sensor_cfg"] = SceneEntityCfg(
            "contact_forces",
            body_names=[r"^(?!left_ankle_roll_link$)(?!right_ankle_roll_link$).+$"],
        )

        self.viewer.eye = (1.5, 1.5, 1.2)
        self.viewer.lookat = (0.0, 0.0, 0.55)
        self.viewer.origin_type = "world"
        self.viewer.asset_name = None


@configclass
class RoboRigoRunFlatEnvCfg(RoboRigoFlatEnvCfg):
    """RoboRigo running configuration with a little more flight-phase tolerance."""

    def __post_init__(self):
        super().__post_init__()
        self.terminations.anchor_pos.params["threshold"] = 0.45
        self.terminations.anchor_ori.params["threshold"] = 0.90
        self.terminations.ee_body_pos.params["threshold"] = 0.40
