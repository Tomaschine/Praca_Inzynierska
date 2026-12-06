import os
import csv
import copy
import random
import numpy as np
import torch
from loader import load_targets, load_launchers, load_defenses, load_scenario_params
from Reinforcement_Learning.env import WTAEnv
from Reinforcement_Learning.DQN_Agent import DQNAgent
from Reinforcement_Learning.DDQN_Agent import DDQNAgent
from Reinforcement_Learning.PPO_Agent import PPOAgent


def set_seed(seed):
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)


def save_top5(top5, output_dir, path_prefix="best_assignment"):
    os.makedirs(output_dir, exist_ok=True)

    for rank, (total_reward, waves, wave_values, episode_seed) in enumerate(top5):
        filename = os.path.join(output_dir, f"{path_prefix}_{rank + 1}.csv")
        with open(filename, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow([
                "target_id",
                "weapon_type",
                "launcher_id",
                "wave_number"
            ])
            for wave_idx, wave in enumerate(waves):
                if wave is None:
                    continue
                for item in wave:
                    if item is None:
                        continue
                    target_id, launcher_id, weapon_type = item
                    writer.writerow([
                        target_id,
                        weapon_type,
                        launcher_id,
                        wave_idx
                    ])

        summary_file = os.path.join(
            output_dir, f"{path_prefix}_{rank + 1}_summary.csv")
        with open(summary_file, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow([
                "episode_seed",
                "wave_values",
                "total_reward"
            ])
            wave_values_str = ";".join(str(v) for v in wave_values)
            writer.writerow([
                episode_seed,
                wave_values_str,
                total_reward
            ])


def train(data_dir=None, models_dir=None, results_dir=None, method="DQN", hyperparams=None, progress_callback=None):
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    if data_dir is None:
        data_dir = os.path.join(base_dir, "Data")
    if models_dir is None:
        models_dir = os.path.join(base_dir, "Models")
    if results_dir is None:
        results_dir = os.path.join(base_dir, "Best_results")

    os.makedirs(models_dir, exist_ok=True)
    os.makedirs(results_dir, exist_ok=True)

    selected_method = str(hyperparams.get("method", method)
                          if hyperparams else method).upper()

    if selected_method == "PPO":
        config = {
            "method": "PPO",
            "episodes": 1000,
            "lr": 0.0003,
            "gamma": 0.99,
            "batch_size": 64,
            "clip_eps": 0.20,
            "ppo_epochs": 10,
            "gae_lambda": 0.95,
            "entropy_coef": 0.01,
            "value_coef": 0.50
        }
    else:
        config = {
            "method": selected_method,
            "episodes": 1000,
            "gamma": 0.95,
            "lr": 0.00014,
            "batch_size": 128,
            "buffer_size": 200000,
            "epsilon": 1,
            "epsilon_min": 0.01,
            "epsilon_decay": 0.9915,
            "target_update_freq": 10
        }

    if hyperparams:
        config.update(hyperparams)

    episodes = int(config["episodes"])

    targets = load_targets(os.path.join(data_dir, "targets.csv"))
    launchers = load_launchers(os.path.join(data_dir, "launchers.csv"))
    defenses = load_defenses(os.path.join(data_dir, "defense.csv"), targets)

    scenario_params = load_scenario_params(
        os.path.join(data_dir, "missile_settings.csv"))

    env = WTAEnv(
        targets=targets,
        launchers=launchers,
        defenses=defenses,
        defenders_ammunition=scenario_params["defenders_ammunition"],
        amount_of_drones=scenario_params["amount_of_drones"],
        amount_of_ballistic_missiles=scenario_params["amount_of_ballistic_missiles"],
        shahed_cost=scenario_params["shahed_cost"],
        ballistic_cost=scenario_params["ballistic_cost"],
        defensive_missile_cost=scenario_params["defensive_missile_cost"],
        defense_cooldown=scenario_params["defense_cooldown"],
        defense_reload_time=scenario_params["defense_reload_time"],
        scenario_params=scenario_params
    )

    state = env.reset()
    state_dim = len(state)
    action_dim = env.actions_per_launcher

    if selected_method == "PPO":
        model_filename = "ppo_final_model.pth"
        agent = PPOAgent(
            state_dim=state_dim,
            action_dim=action_dim,
            num_launchers=env.L,
            lr=float(config["lr"]),
            gamma=float(config["gamma"]),
            gae_lambda=float(config.get("gae_lambda", 0.95)),
            clip_eps=float(config.get("clip_eps", 0.20)),
            ppo_epochs=int(config.get("ppo_epochs", 10)),
            batch_size=int(config["batch_size"]),
            entropy_coef=float(config.get("entropy_coef", 0.01)),
            value_coef=float(config.get("value_coef", 0.50))
        )
    elif selected_method == "DDQN":
        model_filename = "ddqn_final_model.pth"
        agent = DDQNAgent(
            state_dim,
            action_dim,
            num_launchers=env.L,
            gamma=float(config["gamma"]),
            lr=float(config["lr"]),
            batch_size=int(config["batch_size"]),
            buffer_size=int(config["buffer_size"]),
            epsilon=float(config.get("epsilon", 1)),
            epsilon_min=float(config["epsilon_min"]),
            epsilon_decay=float(config["epsilon_decay"])
        )
    elif selected_method == "DQN":
        model_filename = "dqn_final_model.pth"
        agent = DQNAgent(
            state_dim,
            action_dim,
            num_launchers=env.L,
            gamma=float(config["gamma"]),
            lr=float(config["lr"]),
            batch_size=int(config["batch_size"]),
            buffer_size=int(config["buffer_size"]),
            epsilon=float(config.get("epsilon", 1)),
            epsilon_min=float(config["epsilon_min"]),
            epsilon_decay=float(config["epsilon_decay"])
        )
    else:
        raise ValueError(f"Nieobsługiwana metoda uczenia: {selected_method}")

    target_update_freq = int(config.get("target_update_freq", 10))
    top5 = []
    set_seed(45)

    for episode in range(episodes):
        set_seed(45)
        state = env.reset()

        total_reward = 0
        done = False

        while not done:
            valid_mask = env.get_valid_actions()

            if selected_method == "PPO":
                action, log_prob, value = agent.act(state, valid_mask)
                next_state, reward, done, _ = env.step(action)
                agent.store(state, action, log_prob,
                            reward, value, done, valid_mask)
            else:
                action = agent.act(state, valid_mask)
                next_state, reward, done, _ = env.step(action)
                next_mask = env.get_valid_actions()
                agent.store((state, action, reward, next_state, done, next_mask))
                agent.train_step()

            state = next_state
            total_reward += reward

        if selected_method == "PPO":
            agent.update()
        else:
            if episode % target_update_freq == 0:
                agent.update_target()

        episode_seed = 45
        episode_solution = copy.deepcopy(env.wave_history)
        wave_values = copy.deepcopy(env.wave_values)

        entry = (total_reward, episode_solution, wave_values, episode_seed)

        if len(top5) < 5:
            top5.append(entry)
            top5.sort(key=lambda x: x[0], reverse=True)
        else:
            if total_reward > top5[-1][0]:
                top5[-1] = entry
                top5.sort(key=lambda x: x[0], reverse=True)

        if progress_callback:
            progress_callback(episode + 1, episodes, total_reward)

    save_top5(top5, output_dir=results_dir)

    best_assignment_file = os.path.join(results_dir, "best_assignment_1.csv")
    main_assignment_file = os.path.join(data_dir, "assignments.csv")
    if os.path.exists(best_assignment_file):
        with open(best_assignment_file, "r", encoding="utf-8") as src, open(main_assignment_file, "w", encoding="utf-8") as dst:
            dst.write(src.read())

    model_path = os.path.join(models_dir, model_filename)
    if selected_method == "PPO":
        torch.save({
            'model_state_dict': agent.policy.state_dict(),
            'optimizer_state_dict': agent.optimizer.state_dict(),
            'gamma': agent.gamma,
            'batch_size': agent.batch_size
        }, model_path)
    else:
        torch.save({
            'model_state_dict': agent.model.state_dict(),
            'target_model_state_dict': agent.target_model.state_dict(),
            'optimizer_state_dict': agent.optimizer.state_dict(),
            'epsilon': agent.epsilon,
            'gamma': agent.gamma,
            'batch_size': agent.batch_size
        }, model_path)

    return main_assignment_file
