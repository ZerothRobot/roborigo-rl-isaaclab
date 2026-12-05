# Copyright (c) 2022-2024, The Isaac Lab Project Developers.
# All rights reserved.
#
# SPDX-License-Identifier: BSD-3-Clause

"""Script to train RL agent with RSL-RL."""

"""Launch Isaac Sim Simulator first."""

import argparse
import sys

from isaaclab.app import AppLauncher

# local imports
import cli_args  # isort: skip

# add argparse arguments
parser = argparse.ArgumentParser(description="Train an RL agent with RSL-RL.")
parser.add_argument("--motion_file",type=str,default=None,help="Path to the motion file (e.g., .npz) to load.")
parser.add_argument(
    "--motion_speed_scale",
    type=float,
    default=None,
    help="Reference playback stretch factor; >1 slows the motion and its velocity targets.",
)
parser.add_argument("--video", action="store_true", default=False, help="Record videos during training.")
parser.add_argument("--video_length", type=int, default=200, help="Length of the recorded video (in steps).")
parser.add_argument("--video_interval", type=int, default=2000, help="Interval between video recordings (in steps).")
parser.add_argument("--num_envs", type=int, default=None, help="Number of environments to simulate.")
parser.add_argument("--task", type=str, default=None, help="Name of the task.")
parser.add_argument("--algorithm", choices=("ppo", "amp"), default="ppo", help="训练算法。")
parser.add_argument("--amp_motion_files", nargs="+", default=None, help="AMP 专家动作 NPZ 路径列表。")
parser.add_argument("--seed", type=int, default=None, help="Seed used for the environment")
parser.add_argument("--max_iterations", type=int, default=None, help="RL Policy training iterations.")
parser.add_argument("--registry_name", type=str, required=False, help="The name of the wand registry.")
parser.add_argument("--log_dir_path", type=str, default=None, help="Custom log directory path. If provided, this will be used instead of auto-generated path.")


# append RSL-RL cli arguments
cli_args.add_rsl_rl_args(parser)
# append AppLauncher cli args
AppLauncher.add_app_launcher_args(parser)
args_cli, hydra_args = parser.parse_known_args()

# always enable cameras to record video
if args_cli.video:
    args_cli.enable_cameras = True

# clear out sys.argv for Hydra
sys.argv = [sys.argv[0]] + hydra_args

# launch omniverse app
app_launcher = AppLauncher(args_cli)
simulation_app = app_launcher.app

"""Rest everything follows."""

import gymnasium as gym
import os
import torch
from datetime import datetime

from isaaclab.envs import (
    DirectMARLEnv,
    DirectMARLEnvCfg,
    DirectRLEnvCfg,
    ManagerBasedRLEnvCfg,
    multi_agent_to_single_agent,
)
from isaaclab.utils.dict import print_dict
from isaaclab.utils.io import dump_pickle, dump_yaml
from isaaclab_rl.rsl_rl import RslRlOnPolicyRunnerCfg, RslRlVecEnvWrapper
from isaaclab_tasks.utils import get_checkpoint_path
from isaaclab_tasks.utils.hydra import hydra_task_config

# Import extensions to set up environment tasks
import roborigo.tasks  # noqa: F401
from roborigo.utils.my_on_policy_runner import MotionOnPolicyRunner as OnPolicyRunner

torch.backends.cuda.matmul.allow_tf32 = True
torch.backends.cudnn.allow_tf32 = True
torch.backends.cudnn.deterministic = False
torch.backends.cudnn.benchmark = False


def default_motion_file(task_name: str) -> str:
    """Roborigo 的默认参考动作；命令行 --motion_file 可覆盖。"""
    return "source/motion/roborigo/npz/dance1_subject2.npz"


@hydra_task_config(args_cli.task, "rsl_rl_cfg_entry_point")
def main(env_cfg: ManagerBasedRLEnvCfg | DirectRLEnvCfg | DirectMARLEnvCfg, agent_cfg: RslRlOnPolicyRunnerCfg):
    """Train with PPO or AMP-PPO."""
    amp_task = args_cli.algorithm == "amp" or args_cli.task in {
        "Roborigo-AMP-Tracking-v0",
        "Roborigo-AMP-Omni-v0",
    }
    if args_cli.task == "Roborigo-AMP-Omni-v0":
        from roborigo.tasks.amp_locomotion.config.roborigo.agents.amp_ppo_cfg import RoborigoOmniAMPRunnerCfg

        agent_cfg = RoborigoOmniAMPRunnerCfg()
    elif amp_task:
        from roborigo.tasks.tracking.config.roborigo.agents.amp_ppo_cfg import RoborigoFlatAMPRunnerCfg

        agent_cfg = RoborigoFlatAMPRunnerCfg()

    # override configurations with non-hydra CLI arguments
    agent_cfg = cli_args.update_rsl_rl_cfg(agent_cfg, args_cli)
    env_cfg.scene.num_envs = args_cli.num_envs if args_cli.num_envs is not None else env_cfg.scene.num_envs
    agent_cfg.max_iterations = (
        args_cli.max_iterations if args_cli.max_iterations is not None else agent_cfg.max_iterations
    )
    if hasattr(env_cfg.commands, "motion"):
        env_cfg.commands.motion.motion_file = args_cli.motion_file or default_motion_file(args_cli.task)
        if args_cli.motion_speed_scale is not None:
            env_cfg.commands.motion.motion_speed_scale = args_cli.motion_speed_scale
        if amp_task:
            from roborigo.tasks.tracking.config.roborigo.amp_obs_cfg import RoborigoAMPObsCfg

            env_cfg.observations.amp = RoborigoAMPObsCfg()

    # set the environment seed
    # note: certain randomizations occur in the environment initialization so we set the seed here
    env_cfg.seed = agent_cfg.seed
    env_cfg.sim.device = args_cli.device if args_cli.device is not None else env_cfg.sim.device

    # load the motion file from the wandb registry
    # registry_name = args_cli.registry_name
    # if ":" not in registry_name:  # Check if the registry name includes alias, if not, append ":latest"
    #     registry_name += ":latest"
    import pathlib

    # import wandb

    # api = wandb.Api()
    # artifact = api.artifact(registry_name)

    # specify directory for logging experiments
    if args_cli.log_dir_path:
        log_dir = args_cli.log_dir_path
    else:
        log_root_path = os.path.join("logs", "rsl_rl", agent_cfg.experiment_name)
        log_root_path = os.path.abspath(log_root_path)
        print(f"[INFO] Logging experiment in directory: {log_root_path}")
        # specify directory for logging runs: {time-stamp}_{run_name}
        log_dir = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        if agent_cfg.run_name:
            log_dir += f"_{agent_cfg.run_name}"
        log_dir = os.path.join(log_root_path, log_dir)

    # create isaac environment
    # Disable rgb_array render mode to avoid DOF velocity issues
    env = gym.make(args_cli.task, cfg=env_cfg, render_mode=None)
    # wrap for video recording - temporarily disabled to fix DOF velocity issue
    if False:  # args_cli.video:
        video_kwargs = {
            "video_folder": os.path.join(log_dir, "videos", "train"),
            "step_trigger": lambda step: step % args_cli.video_interval == 0,
            "video_length": args_cli.video_length,
            "disable_logger": True,
        }
        print("[INFO] Recording videos during training.")
        print_dict(video_kwargs, nesting=4)
        env = gym.wrappers.RecordVideo(env, **video_kwargs)

    # convert to single-agent instance if required by the RL algorithm
    if isinstance(env.unwrapped, DirectMARLEnv):
        env = multi_agent_to_single_agent(env)

    if amp_task:
        try:
            from roborigo.utils.amp.amp_wrapper import AMPEnvWrapper
            from roborigo.utils.amp.rsl_rl_amp.runners.amp_on_policy_runner import AMPOnPolicyRunner
        except ImportError as exc:
            raise RuntimeError("AMP components could not be imported from the Roborigo extension.") from exc

        from roborigo.utils.amp.dataset import RoborigoMotionDataset

        robot = env.unwrapped.scene["robot"]
        if args_cli.amp_motion_files:
            amp_motion_files = args_cli.amp_motion_files
        elif args_cli.task == "Roborigo-AMP-Omni-v0":
            repository = pathlib.Path(__file__).resolve().parents[1]
            motion_dir = repository / "source/motion/roborigo/amp_omni"
            amp_motion_files = [str(path) for path in sorted(motion_dir.glob("*.npz"))]
            if not amp_motion_files:
                raise FileNotFoundError(f"No AMP expert NPZ files found in {motion_dir}; pass --amp_motion_files.")
        else:
            amp_motion_files = [env_cfg.commands.motion.motion_file]
        motion_dataset = RoborigoMotionDataset(
            amp_motion_files,
            robot,
            env.unwrapped.device,
            agent_cfg.amp_obs_terms,
            transition_dt=env.unwrapped.step_dt,
        )
        env = AMPEnvWrapper(env, motion_dataset=motion_dataset)
        runner_cfg = agent_cfg.to_dict()
        runner_cfg["amp_data"] = {"motion_files": amp_motion_files}
        runner_cfg["amp_reward_coef"] = agent_cfg.amp_reward_coef
        runner_cfg["amp_task_reward_lerp"] = agent_cfg.amp_task_reward_lerp
        runner_cfg["amp_discr_hidden_dims"] = agent_cfg.amp_discr_hidden_dims
        runner_cfg["amp_min_normalized_std"] = 0.0
        runner_cfg["algorithm"]["class_name"] = "AMPPPO"
        runner_cfg["algorithm"]["amp_replay_buffer_size"] = agent_cfg.amp_replay_buffer_size
        runner = AMPOnPolicyRunner(env, runner_cfg, log_dir=log_dir, device=agent_cfg.device)
    else:
        env = RslRlVecEnvWrapper(env)
        runner = OnPolicyRunner(env, agent_cfg.to_dict(), log_dir=log_dir, device=agent_cfg.device)

    if hasattr(runner, "add_git_repo_to_log"):
        runner.add_git_repo_to_log(__file__)
    # save resume path before creating a new log_dir
    if agent_cfg.resume:
        # get path to previous checkpoint
        resume_path = get_checkpoint_path(log_root_path, agent_cfg.load_run, agent_cfg.load_checkpoint)
        print(f"[INFO]: Loading model checkpoint from: {resume_path}")
        # load previously trained model
        runner.load(resume_path)

    # dump the configuration into log-directory
    dump_yaml(os.path.join(log_dir, "params", "env.yaml"), env_cfg)
    dump_yaml(os.path.join(log_dir, "params", "agent.yaml"), agent_cfg)
    dump_pickle(os.path.join(log_dir, "params", "env.pkl"), env_cfg)
    dump_pickle(os.path.join(log_dir, "params", "agent.pkl"), agent_cfg)

    # run training
    runner.learn(num_learning_iterations=agent_cfg.max_iterations, init_at_random_ep_len=True)

    # close the simulator
    env.close()


if __name__ == "__main__":
    # run the main function
    main()
    # close sim app
    simulation_app.close()
