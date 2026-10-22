"""Origo nqj13 robot configuration used by training and motion conversion."""

from __future__ import annotations

from origo.assets.origo.isaaclab import (  # noqa: F401
    IMU_GYRO_SENSOR,
    IMU_MOUNT_POS,
    IMU_MOUNT_QUAT_WXYZ,
    IMU_SITE_NAME,
    IMU_UPDATE_PERIOD_S,
    IMU_UPDATE_RATE_HZ,
    ORIGO_TRAINABLE_CFG,
)


# Keep this order identical to the Origo MJCF/URDF and to the motion NPZ files
# emitted by ``scripts/csv_to_npz.py``.
ORIGO_JOINT_NAMES = [
    "left_thigh_pitch_joint",
    "left_thigh_roll_joint",
    "left_thigh_yaw_joint",
    "left_knee_joint",
    "left_ankle_pitch_joint",
    "left_ankle_roll_joint",
    "right_thigh_pitch_joint",
    "right_thigh_roll_joint",
    "right_thigh_yaw_joint",
    "right_knee_joint",
    "right_ankle_pitch_joint",
    "right_ankle_roll_joint",
    "torso_joint",
    "left_arm_pitch_joint",
    "left_arm_roll_joint",
    "left_arm_yaw_joint",
    "left_elbow_pitch_joint",
    "right_arm_pitch_joint",
    "right_arm_roll_joint",
    "right_arm_yaw_joint",
    "right_elbow_pitch_joint",
]

# These are the bodies used for tracking.  Their names are also present in
# the GMR Origo IK configuration and the motion command's body subset.
ORIGO_BODY_NAMES = [
    "base_link",
    "left_thigh_roll_link",
    "left_knee_link",
    "left_ankle_roll_link",
    "right_thigh_roll_link",
    "right_knee_link",
    "right_ankle_roll_link",
    "torso_link",
    "left_arm_roll_link",
    "left_elbow_pitch_link",
    "right_arm_roll_link",
    "right_elbow_pitch_link",
]

# Position-action scale is deliberately conservative for the first Origo
# running-policy pass.  It is 0.25 * torque_limit / stiffness, matching the
# existing HI policy convention while preserving the Origo actuator contract.
ORIGO_ACTION_SCALE = {
    **{
        name: 0.125
        for name in (
            "left_thigh_pitch_joint",
            "left_knee_joint",
            "right_thigh_pitch_joint",
            "right_knee_joint",
        )
    },
    **{
        name: 0.0625
        for name in (
            "left_thigh_roll_joint",
            "left_thigh_yaw_joint",
            "right_thigh_roll_joint",
            "right_thigh_yaw_joint",
            "torso_joint",
        )
    },
    **{
        name: 0.25
        for name in (
            "left_ankle_pitch_joint",
            "left_ankle_roll_joint",
            "right_ankle_pitch_joint",
            "right_ankle_roll_joint",
        )
    },
    **{
        name: 1.0 / 12.0
        for name in (
            "left_arm_pitch_joint",
            "left_arm_roll_joint",
            "left_arm_yaw_joint",
            "left_elbow_pitch_joint",
            "right_arm_pitch_joint",
            "right_arm_roll_joint",
            "right_arm_yaw_joint",
            "right_elbow_pitch_joint",
        )
    },
}

ORIGO_JOINT_VELOCITY_LIMITS = {
    **{name: 24.0 for name in ORIGO_JOINT_NAMES},
    **{
        name: 12.0
        for name in (
            "left_ankle_pitch_joint",
            "left_ankle_roll_joint",
            "right_ankle_pitch_joint",
            "right_ankle_roll_joint",
        )
    },
}

ORIGO_CFG = ORIGO_TRAINABLE_CFG

