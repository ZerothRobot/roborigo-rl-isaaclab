"""MuJoCo sim2sim 交叉验证：用导出的 ONNX 策略驱动 Origo 跟踪参考动作。

Usage Examples:
    python sim2sim.py --robot origo --motion_file source/motion/origo/npz/run1_subject2.npz \
    --xml_path source/origo/origo/assets/origo/mjcf/edu3_nqj13_trainable_fullbody.xml \
    --policy_path /path/to/origo_policy.onnx --motion_speed_scale 1.5 --loop
"""

import argparse
import json
import time

import mujoco
import mujoco.viewer
import numpy as np
import onnx
import onnxruntime
import torch
import yaml
from scipy.spatial.transform import Rotation as R

# Simulation parameters
simulation_duration = 300.0
simulation_dt = 0.002
control_decimation = 10

# Robot configurations
ROBOT_CONFIGS = {
    
    "origo": {
        "num_actions": 21,
        "num_obs": 120,
        "reference_body": "base_link",
        "anchor_body_name": "torso_link",
        # New Origo NPZ files carry body_names; this is only a legacy fallback.
        "motion_anchor_body_index": 13,
        "default_xml": "source/origo/origo/assets/origo/mjcf/edu3_nqj13_trainable_fullbody.xml",
        "default_motion_speed_scale": 1.0,
        "joint_names": [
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
        ],
        "motion_body_index": 0,
        "observation_structure": {
            "command": 42,
            "motion_anchor_pos_b": 3,
            "motion_anchor_ori_b": 6,
            "base_lin_vel": 3,
            "base_ang_vel": 3,
            "joint_pos": 21,
            "joint_vel": 21,
            "actions": 21,
        },
    },
}


def matrix_from_quat(quaternions: torch.Tensor) -> torch.Tensor:
    """Convert rotations given as quaternions to rotation matrices."""
    r, i, j, k = torch.unbind(quaternions, -1)
    two_s = 2.0 / (quaternions * quaternions).sum(-1)

    o = torch.stack(
        (
            1 - two_s * (j * j + k * k),
            two_s * (i * j - k * r),
            two_s * (i * k + j * r),
            two_s * (i * j + k * r),
            1 - two_s * (i * i + k * k),
            two_s * (j * k - i * r),
            two_s * (i * k - j * r),
            two_s * (j * k + i * r),
            1 - two_s * (i * i + j * j),
        ),
        -1,
    )
    return o.reshape(quaternions.shape[:-1] + (3, 3))


def get_obs(data, ref_body_id: int | None = None):
    """Extracts an observation from the mujoco data structure.

    ``orientation`` / ``angular-velocity`` 所需的量在 Origo 的 MJCF 里没有 sensor 可读：
    该资产的 ``<sensor>`` 段为空（与上游 edu3 同名 MJCF 一致，且其 SHA256 记录在
    ``asset_manifest.json`` 中，不宜为运行期需要而改动）。这里直接由自由关节状态导出，
    与 framequat + gyro 的语义逐项对应：

    - ``quat``   = ``qpos[3:7]``，root free joint 的 wxyz 姿态，等价 framequat；
    - ``omega``  = ``qvel[3:6]``（世界系角速度）旋转到 root 体系，等价 body-frame gyro。

    ``ref_body_id`` 为机器人参考体（base_link，即 free joint 的子体）的 body id；省略时取
    body 0。二者在 Origo 模型中是同一个体，保留该参数只为显式表达所假设的参考体。
    """
    qpos = data.qpos.astype(np.double)
    dq = data.qvel.astype(np.double)
    if mj_model_free_joint(data.model) != 0:
        raise RuntimeError("Origo sim2sim expects the base free joint to be the model's first joint")
    quat = qpos[3:7].astype(np.double)  # [w,x,y,z]
    if ref_body_id is not None and ref_body_id != 0:
        raise ValueError(f"Origo sim2sim expects ref body 0 (base_link), got body id {ref_body_id}")

    # 注意: MuJoCo framequat 是 wxyz, 不能直接用 scipy R.from_quat (期望 xyzw)
    v = quat_rotate_inverse_np(quat, dq[:3]).astype(np.double)
    omega = quat_rotate_inverse_np(quat, dq[3:6]).astype(np.double)
    gvec = quat_rotate_inverse_np(quat, np.array([0.0, 0.0, -1.0])).astype(np.double)
    state_tau = data.qfrc_actuator.astype(np.double) - data.qfrc_bias.astype(np.double)

    return (qpos, dq, quat, v, omega, gvec, state_tau)


def mj_model_free_joint(model) -> int:
    """返回模型中第一个 free joint 的 id，不存在时返回 -1。"""
    for jid in range(model.njnt):
        if model.jnt_type[jid] == mujoco.mjtJoint.mjJNT_FREE:
            return jid
    return -1


def quat_rotate_inverse_np(q: np.ndarray, v: np.ndarray) -> np.ndarray:
    """Rotate a vector by the inverse of a quaternion along the last dimension of q and v (NumPy version)."""
    q_w = q[..., 0]
    q_vec = q[..., 1:]
    
    a = v * np.expand_dims(2.0 * q_w**2 - 1.0, axis=-1)
    b = np.cross(q_vec, v, axis=-1) * np.expand_dims(q_w, axis=-1) * 2.0
    
    if q_vec.ndim == 2:
        dot_product = np.sum(q_vec * v, axis=-1, keepdims=True)
        c = q_vec * dot_product * 2.0
    else:
        dot_product = np.expand_dims(np.einsum('...i,...i->...', q_vec, v), axis=-1)
        c = q_vec * dot_product * 2.0
    
    return a - b + c


def subtract_frame_transforms_mujoco(pos_a, quat_a, pos_b, quat_b):
    """Calculate relative transformation from frame A to frame B (MuJoCo version)."""
    rotm_a = np.zeros(9)
    mujoco.mju_quat2Mat(rotm_a, quat_a)
    rotm_a = rotm_a.reshape(3, 3)
    
    rel_pos = rotm_a.T @ (pos_b - pos_a)
    rel_quat = quaternion_multiply(quaternion_conjugate(quat_a), quat_b)
    rel_quat = rel_quat / np.linalg.norm(rel_quat)
    
    return rel_pos, rel_quat


def quaternion_conjugate(q):
    """Quaternion conjugate: [w, x, y, z] -> [w, -x, -y, -z]"""
    return np.array([q[0], -q[1], -q[2], -q[3]])


def quaternion_multiply(q1, q2):
    """Quaternion multiplication: q1 ⊗ q2"""
    w1, x1, y1, z1 = q1
    w2, x2, y2, z2 = q2
    
    w = w1 * w2 - x1 * x2 - y1 * y2 - z1 * z2
    x = w1 * x2 + x1 * w2 + y1 * z2 - z1 * y2
    y = w1 * y2 - x1 * z2 + y1 * w2 + z1 * x2
    z = w1 * z2 + x1 * y2 - y1 * x2 + z1 * w2
    
    return np.array([w, x, y, z])


def quat_mul_np(q1: np.ndarray, q2: np.ndarray) -> np.ndarray:
    """Multiply two quaternions together."""
    if q1.shape != q2.shape:
        msg = f"Expected input quaternion shape mismatch: {q1.shape} != {q2.shape}."
        raise ValueError(msg)
    
    shape = q1.shape
    q1 = q1.reshape(-1, 4)
    q2 = q2.reshape(-1, 4)
    
    w1, x1, y1, z1 = q1[:, 0], q1[:, 1], q1[:, 2], q1[:, 3]
    w2, x2, y2, z2 = q2[:, 0], q2[:, 1], q2[:, 2], q2[:, 3]
    
    ww = (z1 + x1) * (x2 + y2)
    yy = (w1 - y1) * (w2 + z2)
    zz = (w1 + y1) * (w2 - z2)
    xx = ww + yy + zz
    qq = 0.5 * (xx + (z1 - x1) * (x2 - y2))
    w = qq - ww + (z1 - y1) * (y2 - z2)
    x = qq - xx + (x1 + w1) * (x2 + w2)
    y = qq - yy + (w1 - x1) * (y2 + z2)
    z = qq - zz + (z1 + y1) * (w2 - x2)

    return np.stack([w, x, y, z], axis=-1).reshape(shape)


def quat_conjugate_np(q: np.ndarray) -> np.ndarray:
    """Computes the conjugate of a quaternion."""
    shape = q.shape
    q = q.reshape(-1, 4)
    return np.concatenate((q[..., 0:1], -q[..., 1:]), axis=-1).reshape(shape)


def quat_inv_np(q: np.ndarray, eps: float = 1e-9) -> np.ndarray:
    """Computes the inverse of a quaternion."""
    return quat_conjugate_np(q) / np.clip(np.sum(q**2, axis=-1, keepdims=True), a_min=eps, a_max=None)


def pd_control(target_q, q, kp, target_dq, dq, kd):
    """Calculates torques from position commands"""
    return (target_q - q) * kp + (target_dq - dq) * kd

def create_observation_origo(obs, motioninput, anchor_pos_b, anchor_ori_b, base_lin_vel, omega, qpos_seq, qvel_seq, prev_action_processed, joint_pos_array_seq, num_actions):
    """Create the Origo observation (120-dim, matches the training PolicyCfg order).

    Order: command(46) + motion_anchor_pos_b(3) + motion_anchor_ori_b(6)
           + base_lin_vel(3) + base_ang_vel(3) + joint_pos(23) + joint_vel(23) + actions(23)
    """
    offset = 0
    cmd_size = len(motioninput)
    obs[offset:offset + cmd_size] = motioninput
    offset += cmd_size
    obs[offset:offset + 3] = anchor_pos_b
    offset += 3
    obs[offset:offset + 6] = anchor_ori_b
    offset += 6
    obs[offset:offset + 3] = base_lin_vel
    offset += 3
    obs[offset:offset + 3] = omega
    offset += 3
    obs[offset:offset + num_actions] = qpos_seq - joint_pos_array_seq
    offset += num_actions
    obs[offset:offset + num_actions] = qvel_seq
    offset += num_actions
    obs[offset:offset + num_actions] = prev_action_processed
    return obs


def run_simulation(
    robot_type: str,
    motion_file: str,
    xml_path: str,
    policy_path: str,
    save_json: bool = False,
    loop: bool = False,
    motion_speed_scale: float | None = None,
):
    """Run the sim2sim simulation."""
    config = ROBOT_CONFIGS[robot_type]
    print(f"[INFO]: Using robot configuration: {robot_type}")
    print(f"[INFO]: Actions: {config['num_actions']}, Observations: {config['num_obs']}")
    
    # Load motion data
    motion = np.load(motion_file)
    motionpos = motion["body_pos_w"]
    motionquat = motion["body_quat_w"]
    motioninputpos_raw = motion["joint_pos"]
    motioninputvel_raw = motion["joint_vel"]
    motioninputpos = motioninputpos_raw
    motioninputvel = motioninputvel_raw
    motion_joint_names = motion["joint_names"].tolist() if "joint_names" in motion.files else None
    motion_body_names = motion["body_names"].tolist() if "body_names" in motion.files else None
    speed_scale = (
        motion_speed_scale if motion_speed_scale is not None else config.get("default_motion_speed_scale", 1.0)
    )
    if speed_scale <= 0.0:
        raise ValueError(f"motion_speed_scale must be positive, got {speed_scale}")
    # number of frames available across all sequences
    num_frames = min(motioninputpos.shape[0], motioninputvel.shape[0], motionpos.shape[0], motionquat.shape[0])
    playback_frames = max(1, int(np.ceil(num_frames * speed_scale)))
    # safe index helper (supports looping)
    def frame_idx(t):
        playback_t = (t % playback_frames) if loop else min(t, playback_frames - 1)
        return min(int(playback_t / speed_scale), num_frames - 1)
    
    # Save motion data to JSON if requested
    if save_json:
        motion_dict = {
            "body_pos_w": motionpos.tolist(),
            "body_quat_w": motionquat.tolist(),
            "joint_pos": motioninputpos.tolist(),
            "joint_vel": motioninputvel.tolist()
        }
        # Convert npz path to json path: npz/file.npz -> json/file.json
        import os
        motion_dir = os.path.dirname(motion_file)
        motion_basename = os.path.basename(motion_file)
        
        # Replace 'npz' directory with 'json' directory
        if motion_dir.endswith('/npz') or motion_dir.endswith('\\npz'):
            json_dir = motion_dir[:-3] + 'json'  # Replace last 3 characters 'npz' with 'json'
        else:
            json_dir = motion_dir  # If not in npz directory, use same directory
            
        # Create json directory if it doesn't exist
        os.makedirs(json_dir, exist_ok=True)
        
        # Create json filename
        json_basename = motion_basename.replace('.npz', '.json')
        json_filename = os.path.join(json_dir, json_basename)
        with open(json_filename, 'w') as f:
            json.dump(motion_dict, f, indent=2)
        print(f"[INFO]: Motion data saved to: {json_filename}")
    
    # Load ONNX model and extract metadata
    model = onnx.load(policy_path)
    joint_seq = None
    joint_pos_array_seq = None
    stiffness_array_seq = None
    damping_array_seq = None
    action_scale = None
    
    for prop in model.metadata_props:
        if prop.key == "joint_names":
            joint_seq = prop.value.split(",")
        elif prop.key == "default_joint_pos":   
            joint_pos_array_seq = np.array([float(x) for x in prop.value.split(",")])
        elif prop.key == "joint_stiffness":
            stiffness_array_seq = np.array([float(x) for x in prop.value.split(",")])
        elif prop.key == "joint_damping":
            damping_array_seq = np.array([float(x) for x in prop.value.split(",")])
        elif prop.key == "action_scale":
            action_scale = np.array([float(x) for x in prop.value.split(",")])
        print(f"{prop.key}: {prop.value}")
    
    if joint_seq is None:
        joint_seq = list(config["joint_names"])
    if joint_pos_array_seq is None or stiffness_array_seq is None or damping_array_seq is None or action_scale is None:
        raise ValueError("ONNX policy is missing required joint/default/stiffness/damping/action_scale metadata")

    if motion_joint_names is not None:
        motion_joint_indices = [motion_joint_names.index(name) for name in joint_seq]
        motioninputpos = motioninputpos_raw[:, motion_joint_indices]
        motioninputvel = motioninputvel_raw[:, motion_joint_indices]

    joint_velocity_limits = config.get("joint_velocity_limits")
    if joint_velocity_limits is not None:
        max_reference_velocity = np.max(np.abs(motioninputvel), axis=0) / speed_scale
        limits = np.asarray(joint_velocity_limits, dtype=np.float64)
        policy_limits = np.asarray([limits[config["joint_names"].index(name)] for name in joint_seq])
        if np.any(max_reference_velocity > policy_limits * 1.001):
            bad = np.where(max_reference_velocity > policy_limits * 1.001)[0].tolist()
            raise RuntimeError(
                "Reference motion exceeds Origo joint velocity limits after time scaling: "
                f"indices={bad}, max={max_reference_velocity.tolist()}, limits={policy_limits.tolist()}. "
                "Increase --motion_speed_scale or regenerate the motion."
            )

    # Remap to XML joint order
    joint_xml = config["joint_names"]
    joint_pos_array = np.array([joint_pos_array_seq[joint_seq.index(joint)] for joint in joint_xml])
    stiffness_array = np.array([stiffness_array_seq[joint_seq.index(joint)] for joint in joint_xml])
    damping_array = np.array([damping_array_seq[joint_seq.index(joint)] for joint in joint_xml])
    
    print("stiffness_array", stiffness_array)
    print("damping_array", damping_array)
    print("action_scale", action_scale)
    
    # Initialize variables
    num_actions = config["num_actions"]
    num_obs = config["num_obs"]
    action = np.zeros(num_actions, dtype=np.float32)
    obs = np.zeros(num_obs, dtype=np.float32)
    counter = 0
    
    # Load robot model
    if xml_path is None:
        xml_path = config.get("default_xml")
    if xml_path is None:
        raise ValueError(f"No XML path provided for robot {robot_type}")
    m = mujoco.MjModel.from_xml_path(xml_path)
    d = mujoco.MjData(m)
    m.opt.timestep = simulation_dt
    control_period = simulation_dt * control_decimation
    
    # Load policy
    policy = onnxruntime.InferenceSession(policy_path)
    
    action_buffer = np.zeros((num_actions,), dtype=np.float32)
    timestep = 0 
    motioninputvel_scaled = motioninputvel / speed_scale
    motioninput = np.concatenate(
        (motioninputpos[frame_idx(timestep), :], motioninputvel_scaled[frame_idx(timestep), :]), axis=0
    )
    
    motion_body_idx = config["motion_body_index"]
    motion_anchor_body_index = config.get("motion_anchor_body_index")
    if motion_body_names is not None:
        if config["anchor_body_name"] not in motion_body_names:
            raise ValueError(
                f"Motion file does not contain anchor body {config['anchor_body_name']}; "
                f"available bodies: {motion_body_names}"
            )
        motion_anchor_body_index = motion_body_names.index(config["anchor_body_name"])
    motionposcurrent = motionpos[frame_idx(timestep), motion_body_idx, :]
    motionquatcurrent = motionquat[frame_idx(timestep), motion_body_idx, :]
    
    target_dof_pos = joint_pos_array.copy()
    if robot_type == "origo":
        # 以运动首帧姿态初始化 —— 与训练环境 reset 一致(机器人被直接放置到运动姿态,
        # 见 MotionCommand._resample_command:root=运动位姿(含 x,y),关节=clip(运动关节,限位),速度=运动速度)
        # 注意:必须用运动的完整 base 位置(含 x,y),否则初始 anchor 误差巨大,策略在训练分布外
        d.qpos[0:3] = motionpos[0, 0, 0:3]       # base pos (x, y, z)
        d.qpos[3:7] = motionquat[0, 0]           # base quat [w,x,y,z]
        # 初始关节角:npz(USD 顺序) -> XML 顺序,clip 到关节限位(训练 reset 同样会裁剪)
        for jn in joint_xml:
            jid = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_JOINT, jn)
            v = float(motioninputpos[0, joint_seq.index(jn)])
            d.qpos[m.jnt_qposadr[jid]] = float(np.clip(v, m.jnt_range[jid, 0], m.jnt_range[jid, 1]))
        # 初始速度(世界系):root 线/角速度 + 关节速度,与训练 reset 写入的状态一致
        d.qvel[0:3] = motion["body_lin_vel_w"][0, 0] / speed_scale
        d.qvel[3:6] = motion["body_ang_vel_w"][0, 0] / speed_scale
        for jn in joint_xml:
            jid = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_JOINT, jn)
            d.qvel[m.jnt_dofadr[jid]] = float(motioninputvel_scaled[0, joint_seq.index(jn)])

    # Set reference body
    body_name = config["reference_body"]
    body_id = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, body_name)
    if body_id == -1:
        raise ValueError(f"Body {body_name} not found in model")

    with mujoco.viewer.launch_passive(m, d) as viewer:
        start = time.time()
        while viewer.is_running() and time.time() - start < simulation_duration:
            step_start = time.time()

            mujoco.mj_step(m, d)
            qpos, dq, quat, v, omega, gvec, state_tau = get_obs(d)
            tau = pd_control(target_dof_pos, d.qpos[7:], stiffness_array, np.zeros_like(damping_array), d.qvel[6:], damping_array)

            d.ctrl[:] = tau
            counter += 1
            
            if counter % control_decimation == 0:
                # Update motion data
                idx = frame_idx(timestep)
                motioninput = np.concatenate((motioninputpos[idx, :], motioninputvel_scaled[idx, :]), axis=0)
                motionquatcurrent = motionquat[idx, motion_body_idx, :]
                
                # Create observations based on robot type
                offset = 0
                if robot_type == "origo":
                    # Origo: 120-dim obs, anchor = torso_link (与训练 PolicyCfg 一致)
                    anchor_bid = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, config["anchor_body_name"])
                    robot_anchor_pos = d.xpos[anchor_bid].copy()
                    robot_anchor_quat = d.xquat[anchor_bid].copy()  # [w,x,y,z]
                    motion_anchor_pos = motionpos[idx, motion_anchor_body_index]
                    motion_anchor_quat = motionquat[idx, motion_anchor_body_index]

                    # motion_anchor_pos_b: 锚点在机器人锚点坐标系下的相对位置
                    anchor_pos_b = quat_rotate_inverse_np(robot_anchor_quat, motion_anchor_pos - robot_anchor_pos)
                    # motion_anchor_ori_b: 相对旋转矩阵前两列 (6-dim)
                    q12 = quat_mul_np(quat_inv_np(robot_anchor_quat), motion_anchor_quat)
                    mat = matrix_from_quat(torch.from_numpy(q12))
                    anchor_ori_b = mat[..., :2].reshape(6).numpy()

                    qpos_xml = d.qpos[7:7 + num_actions]
                    qpos_seq = np.array([qpos_xml[joint_xml.index(joint)] for joint in joint_seq])
                    qvel_xml = d.qvel[6:6 + num_actions]
                    qvel_seq = np.array([qvel_xml[joint_xml.index(joint)] for joint in joint_seq])

                    # actions obs = 上一步 processed action (训练 last_action 语义)
                    obs = create_observation_origo(
                        obs,
                        motioninput,
                        anchor_pos_b,
                        anchor_ori_b,
                        v,
                        omega,
                        qpos_seq,
                        qvel_seq,
                        action_buffer,
                        joint_pos_array_seq,
                        num_actions,
                    )
                # Run policy inference
                obs_tensor = torch.from_numpy(obs).unsqueeze(0)
                action = policy.run(['actions'], {
                    'obs': obs_tensor.numpy(),
                    'time_step': np.array([frame_idx(timestep)], dtype=np.float32).reshape(1, 1)
                })[0]
                
                action = np.asarray(action).reshape(-1)
                # processed action (raw*scale + default), 与训练环境 last_action/position target 一致
                processed_action = action * action_scale + joint_pos_array_seq
                # obs 的 actions 项用 processed action (USD/joint_seq 顺序)
                action_buffer = processed_action.copy()
                target_dof_pos = np.array([processed_action[joint_seq.index(joint)] for joint in joint_xml])
                if joint_velocity_limits is not None:
                    max_target_delta = np.asarray(joint_velocity_limits, dtype=np.float64) * control_period
                    current_q = d.qpos[7 : 7 + num_actions]
                    target_dof_pos = np.clip(target_dof_pos, current_q - max_target_delta, current_q + max_target_delta)
                
                # advance time step; if not looping and超过序列则保持在末帧
                if loop or timestep + 1 < playback_frames:
                    timestep += 1

            viewer.sync()

            time_until_next_step = m.opt.timestep - (time.time() - step_start)
            if time_until_next_step > 0:
                time.sleep(time_until_next_step)


def main():
    parser = argparse.ArgumentParser(description="Unified sim2sim script for multiple robots.")
    parser.add_argument(
        "--robot",
        type=str,
        choices=["origo"],
        required=True,
        help="Robot type: origo",
    )
    parser.add_argument("--motion_file", type=str, required=True, 
                        help="Path to the motion NPZ file")
    parser.add_argument("--xml_path", type=str, default=None,
                        help="Path to the robot XML file (origo has a repository default)")
    parser.add_argument("--policy_path", type=str, required=True,
                        help="Path to the ONNX policy file")
    parser.add_argument("--save_json", action="store_true",
                        help="Save motion data to JSON file")
    parser.add_argument("--loop", action="store_true",
                        help="Loop motion/policy when reaching the end of sequence")
    parser.add_argument(
        "--motion_speed_scale",
        type=float,
        default=None,
        help="Reference playback stretch factor; >1 slows motion and velocity targets",
    )
    
    args = parser.parse_args()
    
    # All parameters are now required, so no additional validation needed
    
    print(f"[INFO]: Robot: {args.robot}")
    print(f"[INFO]: Motion file: {args.motion_file}")
    xml_path = args.xml_path or ROBOT_CONFIGS[args.robot].get("default_xml")
    print(f"[INFO]: XML path: {xml_path}")
    print(f"[INFO]: Policy path: {args.policy_path}")
    print(
        f"[INFO]: Motion speed scale: {args.motion_speed_scale if args.motion_speed_scale is not None else ROBOT_CONFIGS[args.robot].get('default_motion_speed_scale', 1.0)}"
    )
    
    run_simulation(
        args.robot,
        args.motion_file,
        xml_path,
        args.policy_path,
        args.save_json,
        args.loop,
        args.motion_speed_scale,
    )


if __name__ == "__main__":
    main()
