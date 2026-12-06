import numpy as np
import copy
from copy import deepcopy
import random
from Reinforcement_Learning.Simulation import Simulation
from loader import generate_missiles


class WTAEnv:
    def __init__(self, targets, launchers, defenses, defenders_ammunition,
                 amount_of_drones, amount_of_ballistic_missiles, max_waves=3,
                 shahed_cost=50, ballistic_cost=3000, defensive_missile_cost=1500,
                 defense_cooldown=15, defense_reload_time=60,
                 defense_speed=112.0, shahed_effectors=2, ballistic_effectors=4,
                 scenario_params=None):
        self.targets_base = targets
        self.launchers_base = launchers
        self.defenses_base = defenses
        self.defenders_ammunition = defenders_ammunition
        self.amount_of_drones = amount_of_drones
        self.amount_of_ballistic_missiles = amount_of_ballistic_missiles

        self.shahed_cost = shahed_cost
        self.ballistic_cost = ballistic_cost
        self.defensive_missile_cost = defensive_missile_cost
        self.defense_cooldown = defense_cooldown
        self.defense_reload_time = defense_reload_time

        self.scenario_params = scenario_params
        if scenario_params is not None:
            self.defense_speed = scenario_params.get("defense_speed", defense_speed)
            self.shahed_effectors = int(scenario_params.get("shahed_effectors", shahed_effectors))
            self.ballistic_effectors = int(scenario_params.get("ballistic_effectors", ballistic_effectors))
        else:
            self.defense_speed = defense_speed
            self.shahed_effectors = int(shahed_effectors)
            self.ballistic_effectors = int(ballistic_effectors)

        self.T = len(targets)
        self.L = len(launchers)
        self.W = 2  # 0 - shahed, 1 - ballistic

        self.actions_per_launcher = self.T * self.W + 1  # "+1" for holding fire

        self.max_waves = max_waves

        self.reset()

    def reset(self, seed=45):
        self.targets = deepcopy(self.targets_base)
        for t in self.targets:
            if hasattr(t, 'alive'):
                t.alive = True
            if hasattr(t, 'destroyed_in_wave'):
                t.destroyed_in_wave = -1

        self.defenses = deepcopy(self.defenses_base)

        self.x = np.zeros((self.T, self.L), dtype=int)

        self.remaining_def_ammo = self.defenders_ammunition
        self.remaining_drones = self.amount_of_drones
        self.remaining_ballistic = self.amount_of_ballistic_missiles
        self.targets_alive = np.ones(self.T, dtype=int)

        self.target_values = np.array(
            [t.value for t in self.targets],
            dtype=np.float32
        )
        max_val = self.target_values.max() if len(self.target_values) > 0 and self.target_values.max() > 0 else 1
        self.target_values /= max_val

        self.current_wave = 0
        self.done = False
        self.wave_history = []
        self.wave_values = []
        self.sum_damage = 0.0
        self.sum_def_cost = 0.0
        self.sum_atk_cost = 0.0
        self.prev_efficiency = 0.0

        self.rng = random.Random(seed)
        self.action_rng = random.Random(seed)

        return self.get_state()

    def get_state(self):
        norm_drones = np.array([self.remaining_drones / max(1, self.amount_of_drones)], dtype=np.float32)
        norm_ballistic = np.array([self.remaining_ballistic / max(1, self.amount_of_ballistic_missiles)], dtype=np.float32)
        wave_progress = np.array([self.current_wave / max(1, self.max_waves)], dtype=np.float32)
        effective_target_values = (self.target_values * self.targets_alive).astype(np.float32)

        return np.concatenate([
            wave_progress,
            norm_drones,
            norm_ballistic,
            effective_target_values
        ])

    def decode_action(self, action, launcher):
        if action == self.T * self.W:
            return None, launcher, None

        w = action // self.T
        t = action % self.T
        return t, launcher, w

    def build_assignment(self):
        assignment = []
        for l in range(self.L):
            found = False
            for t in range(self.T):
                if self.x[t, l] > 0:
                    weapon_type = self.x[t, l] - 1
                    assignment.append((t, l, weapon_type))
                    found = True
                    break
            if not found:
                assignment.append(None)
        return assignment

    def step(self, actions):
        self.x = np.zeros((self.T, self.L), dtype=int)

        launchers_order = list(range(self.L))
        self.action_rng.shuffle(launchers_order)

        for l in launchers_order:
            action = actions[l]
            t, _, w = self.decode_action(action, l)

            if t is not None:
                if w == 0 and self.remaining_drones > 0:
                    self.remaining_drones -= 1
                    self.x[t, l] = w + 1
                elif w == 1 and self.remaining_ballistic > 0:
                    self.remaining_ballistic -= 1
                    self.x[t, l] = w + 1

        assignment = self.build_assignment()
        self.wave_history.append(copy.deepcopy(assignment))

        wave_damage, wave_def_cost, wave_atk_cost = self.objective_function(assignment)
        self.sum_damage += wave_damage
        self.sum_def_cost += wave_def_cost
        self.sum_atk_cost += wave_atk_cost
        current_efficiency = (self.sum_damage + self.sum_def_cost) / (1.0 + self.sum_atk_cost)

        reward = current_efficiency - self.prev_efficiency
        self.prev_efficiency = current_efficiency
        self.wave_values.append(current_efficiency)

        self.current_wave += 1
        if self.current_wave >= self.max_waves:
            self.done = True

        return self.get_state(), reward, self.done, {}

    def objective_function(self, assignment):
        sim = Simulation(
            targets=self.targets,
            launchers=deepcopy(self.launchers_base),
            defenses=self.defenses,
            assignments=assignment,
            defenders_ammunition=self.remaining_def_ammo,
            amount_of_drones=self.remaining_drones,
            amount_of_ballistic_missiles=self.remaining_ballistic,
            wave_id=self.current_wave,
            shahed_cost=self.shahed_cost,
            ballistic_cost=self.ballistic_cost,
            defensive_missile_cost=self.defensive_missile_cost,
            defense_cooldown=self.defense_cooldown,
            defense_reload_time=self.defense_reload_time,
            defense_speed=self.defense_speed,
            shahed_effectors=self.shahed_effectors,
            ballistic_effectors=self.ballistic_effectors,
            rng=self.rng
        )

        sim.missiles = generate_missiles(
            assignment,
            self.targets,
            sim.launchers,
            self.current_wave,
            sim.rng,
            scenario_params=self.scenario_params
        )
        sim.all_missiles = sim.missiles.copy()

        result = sim.perform_simulation()

        self.remaining_def_ammo = sim.defenders_ammunition
        self.targets = sim.targets
        self.defenses = sim.defenses

        self.targets_alive = np.array([
            1 if t.alive else 0
            for t in self.targets
        ])

        return result

    def get_valid_actions(self):
        """Action Masking"""
        mask = np.ones((self.L, self.actions_per_launcher), dtype=bool)

        for action in range(self.actions_per_launcher):
            if action == self.T * self.W:
                continue

            w = action // self.T
            t = action % self.T

            if self.targets_alive[t] == 0:
                mask[:, action] = False
                continue

            if w == 0 and self.remaining_drones <= 0:
                mask[:, action] = False
            elif w == 1 and self.remaining_ballistic <= 0:
                mask[:, action] = False
        return mask
