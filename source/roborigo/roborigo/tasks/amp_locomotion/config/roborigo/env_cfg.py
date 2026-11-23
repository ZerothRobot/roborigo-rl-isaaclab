# Copyright (c) 2026-2027 zh
"""RoboRigo AMP 全向速度控制环境配置。"""

from __future__ import annotations

import isaaclab.envs.mdp as mdp
from isaaclab.managers import EventTermCfg as EventTerm
from isaaclab.managers import ObservationGroupCfg as ObsGroup
from isaaclab.managers import ObservationTermCfg as ObsTerm
from isaaclab.managers import RewardTermCfg as RewTerm
from isaaclab.managers import SceneEntityCfg
from isaaclab.managers import TerminationTermCfg as DoneTerm
from isaaclab.utils import configclass
from isaaclab.utils.noise import AdditiveUniformNoiseCfg as Unoise

from roborigo.assets.roborigo.isaaclab.roborigo_legacy_friction_gate import set_legacy_joint_friction_checked
from roborigo.robots.roborigo import ROBORIGO_ACTION_SCALE, ROBORIGO_JOINT_NAMES, ROBORIGO_CFG
from roborigo.tasks.amp_locomotion import mdp as omni_mdp
from roborigo.tasks.amp_locomotion.mdp.commands import OmniVelocityCommandCfg
from roborigo.tasks.tracking.mdp.observations import imu_ang_vel, imu_projected_gravity
from roborigo.tasks.tracking.tracking_env_cfg import TrackingEnvCfg


@configclass
class OmniCommandsCfg:
    """全向平面速度与偏航角速度命令。"""

    base_velocity = OmniVelocityCommandCfg(
        asset_name="robot",
        resampling_time_range=(10.0, 10.0),
        debug_vis=False,
        ranges=OmniVelocityCommandCfg.Ranges(
            lin_vel_x=(-0.5, 0.8),
            lin_vel_y=(-0.3, 0.3),
            ang_vel_z=(-0.8, 0.8),
            pure_turn_ang_vel_z=(-1.0, 1.0),
            pure_lateral_lin_vel_y=(-0.3, 0.3),
        ),
    )


@configclass
class OmniObservationsCfg:
    """策略、评论家和 AMP 判别器观察。"""

    @configclass
    class PolicyCfg(ObsGroup):
        # 维度 72：3 + 3 + 3 + 21 + 21 + 21；角速度与重力取自 IMU。
        base_ang_vel = ObsTerm(func=imu_ang_vel, noise=Unoise(n_min=-0.2, n_max=0.2))
        projected_gravity = ObsTerm(func=imu_projected_gravity, noise=Unoise(n_min=-0.05, n_max=0.05))
        velocity_commands = ObsTerm(func=mdp.generated_commands, params={"command_name": "base_velocity"})
        joint_pos = ObsTerm(func=mdp.joint_pos_rel, noise=Unoise(n_min=-0.01, n_max=0.01))
        joint_vel = ObsTerm(func=mdp.joint_vel_rel, noise=Unoise(n_min=-0.5, n_max=0.5))
        actions = ObsTerm(func=mdp.last_action)

        def __post_init__(self):
            self.enable_corruption = True
            self.concatenate_terms = True

    @configclass
    class CriticCfg(ObsGroup):
        base_lin_vel = ObsTerm(func=omni_mdp.root_lin_vel_b)
        base_ang_vel = ObsTerm(func=omni_mdp.root_ang_vel_b)
        projected_gravity = ObsTerm(func=mdp.projected_gravity)
        velocity_commands = ObsTerm(func=mdp.generated_commands, params={"command_name": "base_velocity"})
        joint_pos = ObsTerm(func=mdp.joint_pos_rel)
        joint_vel = ObsTerm(func=mdp.joint_vel_rel)
        actions = ObsTerm(func=mdp.last_action)

        def __post_init__(self):
            self.enable_corruption = False
            self.concatenate_terms = True

    @configclass
    class AMPCfg(ObsGroup):
        joint_pos = ObsTerm(func=mdp.joint_pos_rel)
        joint_vel = ObsTerm(func=mdp.joint_vel_rel)
        base_lin_vel = ObsTerm(func=omni_mdp.root_lin_vel_b)
        base_ang_vel = ObsTerm(func=omni_mdp.root_ang_vel_b)

        def __post_init__(self):
            self.enable_corruption = False
            self.concatenate_terms = True

    policy: PolicyCfg = PolicyCfg()
    critic: CriticCfg = CriticCfg()
    amp: AMPCfg = AMPCfg()


@configclass
class OmniRewardsCfg:
    track_planar_velocity = RewTerm(
        func=omni_mdp.track_planar_velocity,
        weight=2.0,
        params={"command_name": "base_velocity", "std": 0.5},
    )
    track_yaw_velocity = RewTerm(
        func=omni_mdp.track_yaw_velocity,
        weight=1.0,
        params={"command_name": "base_velocity", "std": 0.5},
    )
    action_rate_l2 = RewTerm(func=mdp.action_rate_l2, weight=-0.05)
    joint_limit = RewTerm(func=mdp.joint_pos_limits, weight=-10.0, params={"asset_cfg": SceneEntityCfg("robot", joint_names=[".*"])})
    undesired_contacts = RewTerm(
        func=mdp.undesired_contacts,
        weight=-0.1,
        params={
            "sensor_cfg": SceneEntityCfg(
                "contact_forces",
                body_names=[r"^(?!left_ankle_roll_link$)(?!right_ankle_roll_link$).+"],
            ),
            "threshold": 1.0,
        },
    )


@configclass
class OmniTerminationsCfg:
    time_out = DoneTerm(func=mdp.time_out, time_out=True)
    fallen = DoneTerm(func=omni_mdp.fallen)


@configclass
class RoboRigoOmniAMPEnvCfg(TrackingEnvCfg):
    """使用 AMP 风格奖励和全向速度命令训练 RoboRigo。"""

    commands: OmniCommandsCfg = OmniCommandsCfg()
    observations: OmniObservationsCfg = OmniObservationsCfg()
    rewards: OmniRewardsCfg = OmniRewardsCfg()
    terminations: OmniTerminationsCfg = OmniTerminationsCfg()

    def __post_init__(self):
        super().__post_init__()
        self.scene.robot = ROBORIGO_CFG.replace(prim_path="{ENV_REGEX_NS}/Robot")
        self.actions.joint_pos.joint_names = list(ROBORIGO_JOINT_NAMES)
        self.actions.joint_pos.scale = ROBORIGO_ACTION_SCALE
        self.events.legacy_friction_gate = EventTerm(
            func=set_legacy_joint_friction_checked,
            mode="startup",
            params={"asset_cfg": SceneEntityCfg("robot"), "value": 0.0},
        )
        self.scene.num_envs = 4096
