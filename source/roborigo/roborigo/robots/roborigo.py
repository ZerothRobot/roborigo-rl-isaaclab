"""RoboRigo nqj13 robot configuration used by training and motion conversion."""

from __future__ import annotations

from roborigo.assets.roborigo.isaaclab import (  # noqa: F401
    IMU_GYRO_SENSOR,
    IMU_MOUNT_POS,
    IMU_MOUNT_QUAT_WXYZ,
    IMU_SITE_NAME,
    IMU_UPDATE_PERIOD_S,
    IMU_UPDATE_RATE_HZ,
    ROBORIGO_ACTION_SCALE,
    ROBORIGO_JOINT_VELOCITY_LIMITS,
    ROBORIGO_TRAINABLE_CFG,
)


# Keep this order identical to the RoboRigo MJCF/URDF and to the motion NPZ files
# emitted by ``scripts/csv_to_npz.py``.
ROBORIGO_JOINT_NAMES = [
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
# the GMR RoboRigo IK configuration and the motion command's body subset.
ROBORIGO_BODY_NAMES = [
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

# ROBORIGO_ACTION_SCALE / ROBORIGO_JOINT_VELOCITY_LIMITS 由 asset manifest 派生，
# 与 roborigo-description/config/actuators.yaml 保持一致，避免消费者侧硬编码。

ROBORIGO_CFG = ROBORIGO_TRAINABLE_CFG

