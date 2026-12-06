import math
import random
from Objects.missile import Missile, calculate_interception_point, calculate_time_to_exit_range
from loader import launch_loaded_wave


class Simulation:
    def __init__(self, targets, launchers, defenses, assignments, defenders_ammunition,
                 amount_of_drones, amount_of_ballistic_missiles, wave_id, shahed_cost=500,
                 ballistic_cost=3000, defensive_missile_cost=1500, defense_cooldown=15,
                 defense_reload_time=60, defense_speed=112.0, shahed_effectors=2, ballistic_effectors=4, rng=None):
        self.targets = targets
        self.launchers = launchers
        self.defenses = defenses
        self.assignments = assignments
        self.missiles = []
        self.all_missiles = []
        self.defenders_ammunition = defenders_ammunition
        self.used_defenders_ammunition = 0
        self.amount_of_drones = amount_of_drones
        self.amount_of_ballistic_missiles = amount_of_ballistic_missiles
        self.wave_id = wave_id
        if rng is None:
            self.rng = random.Random(45)
        else:
            self.rng = rng
        self.dt = 0.05
        self.shahed_cost = shahed_cost
        self.ballistic_cost = ballistic_cost
        self.defensive_missile_cost = defensive_missile_cost
        self.defense_cooldown = defense_cooldown
        self.defense_reload_time = defense_reload_time / self.dt
        self.defense_speed = defense_speed
        self.shahed_effectors = shahed_effectors
        self.ballistic_effectors = ballistic_effectors
        self.explosion_duration = 0.5
        self.wave_launched = False

        for d in self.defenses:
            d.cooldown = self.defense_cooldown
            d.reload_time = self.defense_reload_time
            if self.wave_id == 0:
                d.loaded = self.defense_cooldown

    def update_defense_logic(self):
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

                best_target_info = min(reachable_targets, key=lambda target: target['time_to_exit'])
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

                defense_missile.launch(start_position=d.position, target_position=interception_point)
                target_missile.assigned_count += 1
                defense_missile.target_object = target_missile
                self.missiles.append(defense_missile)
                d.launch_missile()

                reachable_targets.remove(best_target_info)
                break

    def perform_simulation(self, max_steps=20000) -> tuple:
        step = 0
        while step < max_steps:
            step += 1

            for m in self.missiles:
                m.position_update(self.dt)

                if m.status == 2:
                    m.explosion_time += self.dt
                    if m.explosion_time >= self.explosion_duration:
                        m.missile_destroyed()

            self.update_defense_logic()

            if not self.wave_launched:
                launch_loaded_wave(self.missiles, self.targets, self.launchers, self.wave_id)
                self.wave_launched = True

            wave_finished = True
            for m in self.missiles:
                if m.status in (0, 1, 2):
                    wave_finished = False
                    break

            if wave_finished:
                break

        damage = 0
        total_cost = 0

        for target in self.targets:
            if not target.alive:
                if getattr(target, 'destroyed_in_wave', -1) == self.wave_id:
                    damage += target.value

        for battery in self.defenses:
            if getattr(battery, 'hidden', 0) == 1 and not battery.active:
                if getattr(battery, 'destroyed_in_wave', -1) == self.wave_id:
                    damage += getattr(battery, 'value', 1000)

        for missile in self.missiles:
            if missile.status != 0:
                if missile.missile_type == 0:
                    total_cost += self.shahed_cost
                elif missile.missile_type == 1:
                    total_cost += self.ballistic_cost

        def_cost = self.used_defenders_ammunition * self.defensive_missile_cost

        return damage, def_cost, total_cost