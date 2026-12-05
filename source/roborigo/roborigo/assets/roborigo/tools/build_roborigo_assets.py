#!/usr/bin/env python3
# Copyright (c) 2026-2027 Roborigo Project
"""
内容：
    从 roborigo-description 的权威 URDF、网格与配置生成 Isaac Lab 训练资产包。
    复制 URDF/MJCF/网格，并写入 asset_manifest.json。

用法：
    python tools/build_roborigo_assets.py --description-root ../../../../roborigo-description
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import shutil
import xml.etree.ElementTree as ET
from pathlib import Path

import yaml


PACKAGE_ROOT = Path(__file__).resolve().parents[1]


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _find_description_root() -> Path:
    for parent in PACKAGE_ROOT.parents:
        candidate = parent / "roborigo-description"
        if candidate.is_dir():
            return candidate
    raise FileNotFoundError("未找到 roborigo-description")


def _urdf_limits(path: Path) -> dict[str, dict[str, float]]:
    root = ET.parse(path).getroot()
    limits = {}
    for joint in root.findall("joint"):
        limit = joint.find("limit")
        if limit is None:
            continue
        limits[joint.attrib["name"]] = {
            "lower": float(limit.attrib["lower"]),
            "upper": float(limit.attrib["upper"]),
            "effort": float(limit.attrib["effort"]),
            "velocity": float(limit.attrib["velocity"]),
        }
    return limits


def _load_contract(description_root: Path) -> dict:
    joints = yaml.safe_load((description_root / "config/joints.yaml").read_text(encoding="utf-8"))
    actuators = yaml.safe_load((description_root / "config/actuators.yaml").read_text(encoding="utf-8"))
    imu = yaml.safe_load((description_root / "config/imu.yaml").read_text(encoding="utf-8"))["imu"]
    groups = actuators["actuator_groups"]
    result = {}
    for joint in joints["joints"]:
        name = joint["name"]
        matched = [
            group for group in groups
            if any(re.fullmatch(pattern, name) for pattern in group["patterns"])
        ]
        if len(matched) != 1:
            raise ValueError(f"{name} 匹配到 {len(matched)} 个执行器组")
        group = matched[0]
        result[name] = {
            "lower": float(joint["lower"]),
            "upper": float(joint["upper"]),
            "motor_model": group["motor_model"],
            "effort_limit": float(group["effort_limit"]),
            "effort_limit_sim": float(group["effort_limit_sim"]),
            "velocity_limit": float(group["velocity_limit"]),
            "stiffness": float(group["stiffness"]),
            "damping": float(group["damping"]),
            "action_scale": float(group["action_scale"]),
            "armature": float(group["armature"]),
            "coulomb_friction_nm": float(group["coulomb_friction_nm"]),
            "viscous_damping_nm_s_per_rad": float(group["viscous_damping_nm_s_per_rad"]),
        }
    return {
        "joints": joints,
        "imu": imu,
        "motors": actuators["motor_specs"],
        "groups": result,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--description-root", type=Path, default=_find_description_root())
    parser.add_argument("--package", type=Path, default=PACKAGE_ROOT)
    args = parser.parse_args()

    description_root = args.description_root.resolve()
    package = args.package.resolve()
    source_asset = description_root / "assets/roborigo"
    contract = _load_contract(description_root)

    (package / "urdf").mkdir(parents=True, exist_ok=True)
    (package / "mjcf").mkdir(parents=True, exist_ok=True)
    shutil.copy2(source_asset / "urdf/roborigo.urdf", package / "urdf/roborigo.urdf")
    shutil.copy2(source_asset / "mjcf/roborigo.xml", package / "mjcf/roborigo.xml")
    if (package / "meshes").exists():
        shutil.rmtree(package / "meshes")
    shutil.copytree(source_asset / "meshes", package / "meshes")

    urdf_path = package / "urdf/roborigo.urdf"
    mjcf_path = package / "mjcf/roborigo.xml"
    urdf_limits = _urdf_limits(urdf_path)
    urdf_root = ET.parse(urdf_path).getroot()
    mass_kg = sum(float(link.find("inertial/mass").attrib["value"]) for link in urdf_root.findall("link"))

    limits = {}
    for name, joint in contract["groups"].items():
        peak = float(contract["motors"][joint["motor_model"]]["peak_torque_nm"])
        if not math.isclose(peak, joint["effort_limit"], abs_tol=1e-8):
            raise ValueError(f"{name} effort_limit 与 {joint['motor_model']} 峰值扭矩不一致")
        hardware = urdf_limits[name]
        if not math.isclose(hardware["effort"], joint["effort_limit"], abs_tol=1e-8):
            raise ValueError(f"{name} URDF effort 与执行器组不一致")
        if not math.isclose(hardware["velocity"], joint["velocity_limit"], abs_tol=1e-8):
            raise ValueError(f"{name} URDF velocity 与执行器组不一致")
        limits[name] = {
            "lower": joint["lower"],
            "upper": joint["upper"],
            "effort": hardware["effort"],
            "effort_limit": joint["effort_limit"],
            "effort_limit_sim": joint["effort_limit_sim"],
            "velocity": joint["velocity_limit"],
            "motor_model": joint["motor_model"],
            "stiffness": joint["stiffness"],
            "damping": joint["damping"],
            "action_scale": joint["action_scale"],
            "armature": joint["armature"],
            "coulomb_friction_nm": joint["coulomb_friction_nm"],
            "viscous_damping_nm_s_per_rad": joint["viscous_damping_nm_s_per_rad"],
        }

    manifest = {
        "asset": "roborigo",
        "source_raw_urdf": "roborigo-description/assets/roborigo/urdf/roborigo.urdf",
        "source_raw_sha256": _sha256(urdf_path),
        "urdf_sha256": _sha256(urdf_path),
        "mjcf_sha256": _sha256(mjcf_path),
        "links": len(urdf_root.findall("link")),
        "joints": len(urdf_root.findall("joint")),
        "mass_kg": mass_kg,
        "measured_dynamics_source": "roborigo-description/config/actuators.yaml",
        "imu": {
            "name": contract["imu"]["name"],
            "parent_link": contract["imu"]["parent_link"],
            "pos": contract["imu"]["pos"],
            "quat_wxyz": contract["imu"]["quat_wxyz"],
            "update_rate_hz": contract["imu"]["update_rate_hz"],
            "sensors": contract["imu"]["sensors"],
        },
        "limits": limits,
        "link_map": {name: name for name in (link.attrib["name"] for link in urdf_root.findall("link"))},
        "joint_map": {name: name for name in limits},
        "root_stand_height": contract["joints"]["root_stand_height"],
        "initial_state": contract["joints"]["initial_state"],
    }
    (package / "asset_manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps({
        "package": str(package),
        "links": manifest["links"],
        "joints": manifest["joints"],
        "mass_kg": mass_kg,
        "urdf_sha256": manifest["urdf_sha256"],
        "mjcf_sha256": manifest["mjcf_sha256"],
    }, ensure_ascii=False))


if __name__ == "__main__":
    main()
