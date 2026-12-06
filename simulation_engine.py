import math
import random
import os
from dataclasses import dataclass, field
from typing import List, Optional
from loader import (
    load_targets, load_launchers, load_defenses,
    load_assignments, generate_missiles, launch_loaded_wave,
    load_scenario_params
)
from Objects.missile import Missile, calculate_interception_point, calculate_time_to_exit_range


@dataclass
class MissileSnapshot:
    missile_id: int
    missile_type: int        # 0: Shahed, 1: ballistic, 2: defense
    target_type: int
    position: tuple          # (x, y, z)
    target_position: tuple   # (x, y, z)
    status: int              # 0: in arsenal, 1: flying, 2: hit target, 3: destroyed
    explosion_time: float
    wave_number: int
    altitude_m: float


@dataclass
class TargetSnapshot:
    target_id: int
    position: tuple          # (x, y)
    is_alive: bool
    value: float
    icon_id: int
    battery_active: Optional[bool] = None


@dataclass
class DefenseSnapshot:
    battery_id: int
    position: tuple          # (x, y, z)
    active: bool
    ammunition: int


@dataclass
class FrameSnapshot:
    frame_index: int
    time_seconds: float
    wave_number: int
    max_wave: int
    is_finished: bool
    sim_phase_text: str

    missiles: List[MissileSnapshot] = field(default_factory=list)
    targets: List[TargetSnapshot] = field(default_factory=list)
    defenses: List[DefenseSnapshot] = field(default_factory=list)

    atk_cost: float = 0.0
    def_cost: float = 0.0
    damage_val: float = 0.0
    efficiency: float = 0.0


class SimulationEngine:
    """Simulation engine for uploaded and RL based assignment."""

    def __init__(self, dt: float = 0.05):
        self.dt = dt
        self.step_duration_sec = self.dt * 60
        self.explosion_duration = 0.5

        self.targets = []
        self.launchers = []
        self.defenses = []
        self.assignments = []
        self.missiles = []
        self.waves_history = []

        self.shahed_cost = 500
        self.ballistic_cost = 3000
        self.defensive_missile_cost = 1500
        self.amount_of_drones = 48
        self.amount_of_ballistic_missiles = 20
        self.defenders_ammunition = 40
        self.initial_defenders_ammunition = 40
        self.defense_cooldown = 15
        self.defense_reload_time = 30
        self.used_defenders_ammunition = 0

        self.wave_number = 0
        self.max_wave = 0
        self.started = False
        self.finish = False
        self.wave_launched = False
        self.rng = random.Random(45)

        self.snapshots: List[FrameSnapshot] = []

    def load_scenario(self, targets_file: str, launchers_file: str, defense_file: str,
                      assignments_file: str):
        """Loads config file."""
        self.targets = load_targets(targets_file)
        self.launchers = load_launchers(launchers_file)
        self.assignments = load_assignments(assignments_file)

        data_dir = os.path.dirname(targets_file)
        costs_file = os.path.join(data_dir, "missile_settings.csv")
        costs = load_scenario_params(costs_file)
        self.scenario_params = costs
        self.defenses = load_defenses(defense_file, self.targets)
        
        self.shahed_cost = costs["shahed_cost"]
        self.ballistic_cost = costs["ballistic_cost"]
        self.defensive_missile_cost = costs["defensive_missile_cost"]

        self.amount_of_drones = costs.get("amount_of_drones", 48)
        self.amount_of_ballistic_missiles = costs.get(
            "amount_of_ballistic_missiles", 20)
        self.initial_defenders_ammunition = costs.get(
            "defenders_ammunition", 40)
        self.defenders_ammunition = self.initial_defenders_ammunition
        self.defense_cooldown = costs.get("defense_cooldown", 15)
        self.defense_reload_time = costs.get("defense_reload_time", 10)  / self.dt

        for d in self.defenses:
            d.cooldown = self.defense_cooldown
            d.reload_time = self.defense_reload_time
            d.loaded = self.defense_cooldown

        self.defense_speed = costs.get("defense_speed", 112.0)
        self.shahed_effectors = int(costs.get("shahed_effectors", 2))
        self.ballistic_effectors = int(costs.get("ballistic_effectors", 4))

        self.rng = random.Random(45)

        self.max_wave = max((a[0] for a in self.assignments), default=0)
        self.reset()

    def reset(self):
        """Reset simulation to the starting position."""
        self.finish = False
        self.started = False
        self.wave_launched = False
        self.wave_number = 0
        self.used_defenders_ammunition = 0
        self.defenders_ammunition = getattr(
            self, 'initial_defenders_ammunition', 40)
        self.rng = random.Random(45)

        self.missiles.clear()
        self.waves_history.clear()
        self.snapshots.clear()

        for target in self.targets:
            if hasattr(target, 'alive'):
                target.alive = True

        for d in self.defenses:
            d.active = True
            d.ammunition = getattr(d, 'max_ammunition', 10)
            d.loaded = getattr(d, 'cooldown', self.defense_cooldown)

    def load_missiles_for_current_wave(self):
        scenario_params = getattr(self, 'scenario_params', None)
        self.missiles = generate_missiles(
            self.assignments, self.targets, self.launchers, self.wave_number, self.rng, scenario_params)

    def update_defense(self):
        for d in self.defenses:
            if not d.active:
                continue

            if d.ammunition == 0 and self.defenders_ammunition > 0:
                added_ammunition = min(10, self.defenders_ammunition)
                d.reload_missiles(added_ammunition, reload_time=self.defense_reload_time)
                self.defenders_ammunition -= added_ammunition

            d.load_missile()
            reachable_targets = []

            for target_missile in self.missiles:
                if target_missile.missile_type == 2 or target_missile.status != 1:
                    continue

                max_count = self.shahed_effectors if target_missile.missile_type == 0 else self.ballistic_effectors
                if target_missile.assigned_count >= max_count:
                    continue

                interception_result = calculate_interception_point(
                    effector_start_pos=d.position,
                    target_missile=target_missile,
                    v_cruise=self.defense_speed
                )
                if interception_result is None:
                    continue

                interception_point, dt_intercept = interception_result
                dz_launcher = d.position[2] if len(d.position) > 2 else 0
                dx = interception_point[0] - d.position[0]
                dy = interception_point[1] - d.position[1]
                dz = interception_point[2] - dz_launcher
                d_to_interception = math.sqrt(dx**2 + dy**2 + dz**2)

                if d_to_interception <= d.range:
                    time_to_exit = calculate_time_to_exit_range(
                        effector_start_pos=d.position,
                        target_missile=target_missile,
                        launcher_range=d.range
                    )
                    reachable_targets.append({
                        'target_missile': target_missile,
                        'interception_point': interception_point,
                        'time_to_exit': time_to_exit,
                        'max_count': max_count
                    })

            if d.loaded < d.cooldown or d.ammunition == 0:
                continue

            while reachable_targets:
                reachable_targets = [
                    target for target in reachable_targets
                    if target['target_missile'].assigned_count < target['max_count']
                    and target['target_missile'].status == 1
                ]
                if not reachable_targets:
                    break

                best_target_info = min(
                    reachable_targets, key=lambda target: target['time_to_exit'])
                target_missile = best_target_info['target_missile']
                interception_point = best_target_info['interception_point']

                defense_missile = Missile(
                    missile_id=len(self.missiles),
                    missile_type=2,
                    target_type=1,
                    target_id=target_missile.missile_id,
                    launcher_id=d.battery_id,
                    v_cruise=self.defense_speed
                )
                defense_missile.set_rng(self.rng)
                self.used_defenders_ammunition += 1

                defense_missile.launch(
                    start_position=d.position, target_position=interception_point)
                target_missile.assigned_count += 1
                defense_missile.target_object = target_missile
                self.missiles.append(defense_missile)
                d.launch_missile()

                reachable_targets.remove(best_target_info)
                break

    def is_wave_finished(self) -> bool:
        for m in self.missiles:
            if not hasattr(m, "wave_number") or m.wave_number != self.wave_number:
                continue
            if m.status in (0, 1, 2):
                return False
        return True

    def calculate_metrics(self) -> tuple:
        damage = 0
        total_cost = 0
        shahed_cost = self.shahed_cost
        ballistic_cost = self.ballistic_cost
        defensive_missile_cost = self.defensive_missile_cost

        for target in self.targets:
            if not target.alive:
                damage += target.value

        for battery in self.defenses:
            if getattr(battery, 'hidden', 0) == 1 and not battery.active:
                damage += getattr(battery, 'value', 1000)

        counted_ids = set()
        for wave in self.waves_history:
            for missile in wave:
                m_id = id(missile)
                if missile.status != 0 and m_id not in counted_ids:
                    counted_ids.add(m_id)
                    if missile.missile_type == 0:
                        total_cost += shahed_cost
                    elif missile.missile_type == 1:
                        total_cost += ballistic_cost

        for missile in self.missiles:
            m_id = id(missile)
            if missile.status != 0 and m_id not in counted_ids:
                counted_ids.add(m_id)
                if missile.missile_type == 0:
                    total_cost += shahed_cost
                elif missile.missile_type == 1:
                    total_cost += ballistic_cost

        def_cost = self.used_defenders_ammunition * defensive_missile_cost
        efficiency = (damage + def_cost) / (1 + total_cost)

        return total_cost, def_cost, damage, efficiency

    def take_snapshot(self, frame_index: int) -> FrameSnapshot:
        """Creates snapshot based on current state of the simulation."""
        time_sec = frame_index * self.step_duration_sec
        atk_cost, def_cost, damage, efficiency = self.calculate_metrics()

        phase_text = "Zakończono" if self.finish else f"Fala {self.wave_number + 1} z {self.max_wave + 1}"

        snapshot = FrameSnapshot(
            frame_index=frame_index,
            time_seconds=time_sec,
            wave_number=self.wave_number,
            max_wave=self.max_wave,
            is_finished=self.finish,
            sim_phase_text=phase_text,
            atk_cost=atk_cost,
            def_cost=def_cost,
            damage_val=damage,
            efficiency=efficiency
        )

        for m in self.missiles:
            target_pos = tuple(m.target_position) if hasattr(
                m, 'target_position') else (0, 0, 0)
            altitude = m.position[2] if len(m.position) > 2 else 0

            snapshot.missiles.append(MissileSnapshot(
                missile_id=m.missile_id,
                missile_type=m.missile_type,
                target_type=m.target_type,
                position=tuple(m.position),
                target_position=target_pos,
                status=m.status,
                explosion_time=m.explosion_time,
                wave_number=getattr(m, 'wave_number', self.wave_number),
                altitude_m=altitude * 1000
            ))

        for t in self.targets:
            bat_active = t.defensive_battery_object.active if t.defensive_battery_object else None

            snapshot.targets.append(TargetSnapshot(
                target_id=id(t),
                position=tuple(t.position),
                is_alive=t.alive,
                value=t.value,
                icon_id=getattr(t, 'icon_id', 1),
                battery_active=bat_active
            ))

        for d in self.defenses:
            snapshot.defenses.append(DefenseSnapshot(
                battery_id=d.battery_id,
                position=tuple(d.position),
                active=d.active,
                ammunition=d.ammunition
            ))

        return snapshot

    def run_full_simulation(self) -> List[FrameSnapshot]:
        """Main function which returns snapshots."""
        self.reset()
        if not self.assignments:
            return []

        self.started = True
        self.wave_number = 0
        self.load_missiles_for_current_wave()

        frame_idx = 0
        self.snapshots.append(self.take_snapshot(frame_idx))

        max_steps_guard = 20000
        while not self.finish and frame_idx < max_steps_guard:
            frame_idx += 1

            for m in self.missiles:
                m.position_update(self.dt)

                if m.status == 2:
                    m.explosion_time += self.dt
                    if m.explosion_time >= self.explosion_duration:
                        m.missile_destroyed()

            self.update_defense()

            if not self.wave_launched:
                launch_loaded_wave(self.missiles, self.targets,
                                   self.launchers, self.wave_number)
                self.wave_launched = True

            if self.is_wave_finished():
                self.waves_history.append(list(self.missiles))
                self.wave_number += 1
                self.wave_launched = False
                if self.wave_number > self.max_wave:
                    self.finish = True
                    self.started = False
                else:
                    self.load_missiles_for_current_wave()
            self.snapshots.append(self.take_snapshot(frame_idx))

        return self.snapshots
