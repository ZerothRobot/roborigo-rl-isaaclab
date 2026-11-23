#!/usr/bin/env python3
# Copyright (c) 2026-2027 RoboRigo Project
"""
内容：
    读取 usd/config.yaml，用 Isaac Lab UrdfConverter 从权威 URDF 生成训练 USD。

用法：
    python tools/build_roborigo_usd.py
"""

from __future__ import annotations

from pathlib import Path

import yaml
from isaaclab.app import AppLauncher


PACKAGE_ROOT = Path(__file__).resolve().parents[1]
USD_DIR = PACKAGE_ROOT / "usd"
CONFIG_PATH = USD_DIR / "config.yaml"

app_launcher = AppLauncher({"headless": True})
simulation_app = app_launcher.app

from isaaclab.sim.converters import UrdfConverter, UrdfConverterCfg


def main() -> None:
    data = yaml.safe_load(CONFIG_PATH.read_text(encoding="utf-8"))
    data["asset_path"] = str((USD_DIR / data["asset_path"]).resolve())
    data["usd_dir"] = str((USD_DIR / data["usd_dir"]).resolve())
    data["force_usd_conversion"] = True
    joint_drive = data.pop("joint_drive")
    drive_cfg = UrdfConverterCfg.JointDriveCfg
    cfg = UrdfConverterCfg(
        **data,
        joint_drive=drive_cfg(
            drive_type=joint_drive["drive_type"],
            target_type=joint_drive["target_type"],
            gains=drive_cfg.PDGainsCfg(**joint_drive["gains"]),
        ),
    )
    converter = UrdfConverter(cfg)
    print(f"ROBORIGO_USD_BUILD=PASS usd={converter.usd_path}", flush=True)


if __name__ == "__main__":
    try:
        main()
    finally:
        simulation_app.close()
