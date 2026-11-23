"""把导出的 ONNX 策略转换成 RKNN 模型（Rockchip NPU 部署用）。

用法示例：
    python scripts/convert2rknn.py \
        --log_root logs/rsl_rl --pose roborigo_flat --day 2025-10-07_16-28-57_kick1_80_COM \
        --model_version model_30000_action --platform rk3588s
"""

from __future__ import annotations

import argparse
import os

from rknn.api import RKNN


def main() -> None:
    parser = argparse.ArgumentParser(description="Convert an exported ONNX policy to RKNN.")
    parser.add_argument("--log_root", type=str, default="logs/rsl_rl", help="RSL-RL 日志根目录")
    parser.add_argument("--pose", type=str, default="roborigo_flat", help="实验名（rsl_rl 的 experiment_name）")
    parser.add_argument("--day", type=str, required=True, help="训练运行的日期目录名")
    parser.add_argument("--model_version", type=str, default="model_30000_action", help="导出的模型名（不含扩展名）")
    parser.add_argument("--platform", type=str, default="rk3588s", help="目标 NPU 平台")
    args = parser.parse_args()

    file_dir = os.path.join(args.log_root, args.pose, args.day, "exported")
    file_path = os.path.join(file_dir, f"{args.model_version}.onnx")

    rknn = RKNN()
    rknn.config(target_platform=args.platform)

    print("--> Loading model: %s" % file_path)
    if rknn.load_onnx(file_path) != 0:
        raise SystemExit("load model failed")

    print("--> Building model")
    if rknn.build(do_quantization=False) != 0:
        raise SystemExit("build model failed")

    out_dir = file_dir
    rknn_model_path = os.path.join(out_dir, f"{args.model_version}_{args.day}.rknn")
    os.makedirs(out_dir, exist_ok=True)
    print("--> Export RKNN model: %s" % rknn_model_path)
    if rknn.export_rknn(rknn_model_path) != 0:
        raise SystemExit("Export rknn model failed.")

    rknn.release()
    print("done")


if __name__ == "__main__":
    main()
