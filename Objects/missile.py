import math
import random


class Missile:
    """
    Represents a missile.

    Target type:
    0 - building
    1 - missile
    2 - defensive battery

    Missile type:
    0 - Shahed 238
    1 - ballistic missile
    2 - defensive missile

    Status:
    0 - in arsenal
    1 - flying
    2 - hit target
    3 - destroyed
    """

    def __init__(
        self,
        missile_id: int,
        missile_type: int,
        target_type: int,
        target_id: int,
        launcher_id: int,
        v_cruise: float = None,
        a: float = None
    ):
        self.missile_id = missile_id
        self.wave_number = 0
        self.missile_type = missile_type
        self.target_type = target_type
        self.target_id = target_id
        self.launcher_id = launcher_id
        self.target_object = None  # target, missile or defensive battery object
        self.status = 0
        self.position: tuple[float, float, float] = (
            0, 0, 0)  # (x, y, z) [km]
        self.target_position: tuple[float, float, float] = (
            0, 0, 0)  # (x, y, z) [km]
        self.assigned_count = 0  # count of assigned defensive missiles to this missile
        self.explosion_time = 0
        self.flight_time = 0  # [min]

        self.a = a if a is not None else 300
        if v_cruise is not None:
            self.v_cruise = v_cruise
        else:
            if self.missile_type == 0:
                self.v_cruise = 10  # km/min
            elif self.missile_type == 1:
                self.v_cruise = 220  # km/min
            else:
                self.v_cruise = 112  # km/min

    def set_rng(self, rng):
        self.rng = rng

    def get_ballistic_alpha(
        self, d_total: float, z_0: float, z_target: float, v_cruise: float, a: float, g: float
    ) -> float:
        t1 = v_cruise / a

        def g_err(alpha: float) -> float:
            cos_alpha = math.cos(alpha)
            sin_alpha = math.sin(alpha)

            if a * sin_alpha <= g:
                return 1e9

            v_xy = v_cruise * cos_alpha
            d_1 = 0.5 * (a * cos_alpha) * (t1 ** 2)
            if d_total <= d_1:
                return 1e9

            d_2 = (d_total - d_1) / v_xy
            z_t1 = z_0 + 0.5 * (a * sin_alpha - g) * (t1 ** 2)
            v_z1 = (a * sin_alpha - g) * t1
            z_fin = z_t1 + v_z1 * d_2 - 0.5 * g * (d_2 ** 2)
            return abs(z_fin - z_target)

        a_gold = math.radians(5)
        b_gold = math.radians(85)
        phi = (math.sqrt(5) - 1) / 2

        c = b_gold - phi * (b_gold - a_gold)
        d = a_gold + phi * (b_gold - a_gold)

        for _ in range(35):
            if g_err(c) < g_err(d):
                b_gold = d
                d = c
                c = b_gold - phi * (b_gold - a_gold)
            else:
                a_gold = c
                c = d
                d = a_gold + phi * (b_gold - a_gold)

        return (a_gold + b_gold) / 2

    def predict_position(self, t: float) -> tuple[float, float, float]:
        if self.status != 1 or not hasattr(self, 'trajectory'):
            return self.position

        tr = self.trajectory

        if self.missile_type == 0:
            t1, t2, t3 = tr['t1'], tr['t2'], tr['t3']
            dx_ratio, dy_ratio = tr['dx_ratio'], tr['dy_ratio']

            if t <= t1:
                d_xy = tr['v_0xy'] * t + 0.5 * tr['a_xy'] * (t ** 2)
                x = tr['x_0'] + d_xy * dx_ratio
                y = tr['y_0'] + d_xy * dy_ratio
                z = tr['z_0'] + tr['v_0z'] * t + 0.5 * tr['a_z'] * (t ** 2)
            elif t <= t1 + t2:
                t_p2 = t - t1
                x = tr['x_1end'] + tr['v_cruise'] * t_p2 * dx_ratio
                y = tr['y_1end'] + tr['v_cruise'] * t_p2 * dy_ratio
                z = tr['z_0'] + tr['h']
            elif t < t1 + t2 + t3:
                t_p3 = t - t1 - t2
                x = tr['x_2end'] + tr['v_cruise'] * t_p3 * dx_ratio
                y = tr['y_2end'] + tr['v_cruise'] * t_p3 * dy_ratio
                z = tr['z_0'] + tr['h'] - 0.5 * tr['g'] * (t_p3 ** 2)
            else:
                x, y, z = tr['x_target'], tr['y_target'], tr['z_target']
            return (x, y, z)

        elif self.missile_type == 1:
            if t <= tr['t1']:
                d_xy = 0.5 * (tr['a'] * tr['cos_alpha']) * (t ** 2)
                x = tr['x_0'] + d_xy * tr['dx_ratio']
                y = tr['y_0'] + d_xy * tr['dy_ratio']
                z = tr['z_0'] + 0.5 * \
                    (tr['a'] * tr['sin_alpha'] - tr['g']) * (t ** 2)
            elif t < tr['t_total']:
                dt2 = t - tr['t1']
                x = tr['x_1end'] + tr['vx1_t1'] * dt2
                y = tr['y_1end'] + tr['vy1_t1'] * dt2
                z = tr['z_1end'] + tr['vz1_t1'] * \
                    dt2 - 0.5 * tr['g'] * (dt2 ** 2)
            else:
                x, y, z = tr['x_target'], tr['y_target'], tr['z_target']
            return (x, y, z)

        else:
            x_0, y_0, z_0 = tr['x_0'], tr['y_0'], tr['z_0']
            x_target, y_target, z_target = self.target_position

            dx = x_target - x_0
            dy = y_target - y_0
            dz = z_target - z_0
            d_to_target = math.sqrt(dx**2 + dy**2 + dz**2)
            d_safe = d_to_target if d_to_target > 0 else 1e-6

            a = tr['a']
            t1 = tr['t1']

            if t <= t1:
                d_total = 0.5 * a * (t ** 2)
            else:
                d_total = tr['d_acceleration'] + \
                    tr['v_cruise'] * (t - t1)

            if d_total >= d_to_target:
                return (x_target, y_target, z_target)

            x = x_0 + d_total * (dx / d_safe)
            y = y_0 + d_total * (dy / d_safe)
            z = z_0 + d_total * (dz / d_safe)
            return (x, y, z)

    def launch(
        self,
        start_position: tuple[float, float, float],
        target_position: tuple[float, float, float]
    ) -> None:
        x_0 = float(start_position[0])
        y_0 = float(start_position[1])
        z_0 = float(start_position[2]) if len(start_position) > 2 else 0

        x_target = float(target_position[0])
        y_target = float(target_position[1])
        z_target = float(target_position[2]) if len(target_position) > 2 else 0

        self.position = (x_0, y_0, z_0)
        self.target_position = (x_target, y_target, z_target)
        self.status = 1
        self.flight_time = 0

        g = 35.316   # 9.81 m/s^2 = 35.316 km/min^2

        if self.missile_type == 0:
            v_0 = 0.6
            h = 0.5
            alpha = math.radians(30)

            v_0xy = v_0 * math.cos(alpha)
            v_0z = v_0 * math.sin(alpha)

            # Phase 1: Ascent phase
            t1 = (2 * h) / v_0z
            a_xy = (self.v_cruise - v_0xy) / t1
            a_z = -v_0z / t1
            d_ascent = v_0xy * t1 + 0.5 * a_xy * (t1 ** 2)

            # Phase 3: Descent phase
            t3 = math.sqrt((2 * h) / g)
            d_descent = self.v_cruise * t3

            # Phase 2: Cruise phase
            d_total = math.sqrt((x_target - x_0)**2 + (y_target - y_0)**2)
            d_phase2 = max(0, d_total - d_ascent - d_descent)
            t2 = d_phase2 / self.v_cruise

            d_safe = d_total if d_total > 0 else 1e-6
            dx_ratio = (x_target - x_0) / d_safe
            dy_ratio = (y_target - y_0) / d_safe

            x_1end = x_0 + d_ascent * dx_ratio
            y_1end = y_0 + d_ascent * dy_ratio

            x_2end = x_1end + self.v_cruise * t2 * dx_ratio
            y_2end = y_1end + self.v_cruise * t2 * dy_ratio

            self.trajectory = {
                'x_0': x_0, 'y_0': y_0, 'z_0': z_0,
                'x_target': x_target, 'y_target': y_target, 'z_target': z_target,
                'v_0xy': v_0xy, 'v_0z': v_0z,
                'a_xy': a_xy, 'a_z': a_z,
                'v_cruise': self.v_cruise,
                'h': h, 'g': g,
                't1': t1, 't2': t2, 't3': t3,
                'd_total': d_safe,
                'dx_ratio': dx_ratio,
                'dy_ratio': dy_ratio,
                'x_1end': x_1end, 'y_1end': y_1end,
                'x_2end': x_2end, 'y_2end': y_2end
            }

        elif self.missile_type == 1:
            a = getattr(self, "a", 300)

            dx = x_target - x_0
            dy = y_target - y_0
            d_total = math.sqrt(dx**2 + dy**2)
            d_safe = d_total if d_total > 0 else 1e-6

            dx_ratio = dx / d_safe
            dy_ratio = dy / d_safe

            t1 = self.v_cruise / a
            alpha = self.get_ballistic_alpha(
                d_safe, z_0, z_target, self.v_cruise, a, g)

            cos_alpha = math.cos(alpha)
            sin_alpha = math.sin(alpha)

            v_xy_t1 = a * t1 * cos_alpha
            vx1_t1 = v_xy_t1 * dx_ratio
            vy1_t1 = v_xy_t1 * dy_ratio
            vz1_t1 = (a * sin_alpha - g) * t1

            d1_xy = 0.5 * (a * cos_alpha) * (t1 ** 2)
            x_1end = x_0 + d1_xy * dx_ratio
            y_1end = y_0 + d1_xy * dy_ratio
            z_1end = z_0 + 0.5 * (a * sin_alpha - g) * (t1 ** 2)

            v_xy = self.v_cruise * cos_alpha
            dt2 = max(0, (d_safe - d1_xy) / v_xy)
            t_total = t1 + dt2

            self.trajectory = {
                'x_0': x_0, 'y_0': y_0, 'z_0': z_0,
                'x_target': x_target, 'y_target': y_target, 'z_target': z_target,
                'a': a, 'g': g,
                'cos_alpha': cos_alpha, 'sin_alpha': sin_alpha,
                'dx_ratio': dx_ratio, 'dy_ratio': dy_ratio,
                't1': t1, 't_total': t_total,
                'vx1_t1': vx1_t1, 'vy1_t1': vy1_t1, 'vz1_t1': vz1_t1,
                'x_1end': x_1end, 'y_1end': y_1end, 'z_1end': z_1end
            }
        else:
            a = getattr(self, "a", 300)
            t1 = self.v_cruise / a
            d_acceleration = 0.5 * a * (t1 ** 2)

            self.trajectory = {
                'x_0': x_0, 'y_0': y_0, 'z_0': z_0,
                'a': a,
                'v_cruise': self.v_cruise,
                't1': t1,
                'd_acceleration': d_acceleration,
            }

    def position_update(self, dt: float) -> None:
        if self.status != 1:
            return

        if self.target_type == 1 and getattr(self, "target_object", None):
            if self.target_object.status in [2, 3]:
                self.missile_destroyed()
                return

        if self.missile_type == 0:
            self.flight_time += dt
            t = self.flight_time
            tr = self.trajectory

            t1, t2, t3 = tr['t1'], tr['t2'], tr['t3']
            dx_ratio, dy_ratio = tr['dx_ratio'], tr['dy_ratio']

            if t <= t1:
                d_xy = tr['v_0xy'] * t + 0.5 * tr['a_xy'] * (t ** 2)
                x = tr['x_0'] + d_xy * dx_ratio
                y = tr['y_0'] + d_xy * dy_ratio
                z = tr['z_0'] + tr['v_0z'] * t + 0.5 * tr['a_z'] * (t ** 2)
            elif t <= t1 + t2:
                dt_p2 = t - t1
                x = tr['x_1end'] + tr['v_cruise'] * dt_p2 * dx_ratio
                y = tr['y_1end'] + tr['v_cruise'] * dt_p2 * dy_ratio
                z = tr['z_0'] + tr['h']
            elif t < t1 + t2 + t3:
                dt_p3 = t - t1 - t2
                x = tr['x_2end'] + tr['v_cruise'] * dt_p3 * dx_ratio
                y = tr['y_2end'] + tr['v_cruise'] * dt_p3 * dy_ratio
                z = tr['z_0'] + tr['h'] - 0.5 * tr['g'] * (dt_p3 ** 2)
            else:
                x, y, z = tr['x_target'], tr['y_target'], tr['z_target']

            self.position = (x, y, z)

            if t >= t1 + t2 + t3:
                self.position = self.target_position
                self.handle_impact()
                return

        elif self.missile_type == 1:
            self.flight_time += dt
            t = self.flight_time
            tr = self.trajectory

            if t <= tr['t1']:
                d_xy = 0.5 * (tr['a'] * tr['cos_alpha']) * (t ** 2)
                x = tr['x_0'] + d_xy * tr['dx_ratio']
                y = tr['y_0'] + d_xy * tr['dy_ratio']
                z = tr['z_0'] + 0.5 * \
                    (tr['a'] * tr['sin_alpha'] - tr['g']) * (t ** 2)
            elif t < tr['t_total']:
                dt2 = t - tr['t1']
                x = tr['x_1end'] + tr['vx1_t1'] * dt2
                y = tr['y_1end'] + tr['vy1_t1'] * dt2
                z = tr['z_1end'] + tr['vz1_t1'] * \
                    dt2 - 0.5 * tr['g'] * (dt2 ** 2)
            else:
                x, y, z = tr['x_target'], tr['y_target'], tr['z_target']

            self.position = (x, y, z)

            if t >= tr['t_total']:
                self.position = self.target_position
                self.handle_impact()
                return

        else:
            self.flight_time += dt
            t = self.flight_time
            tr = self.trajectory

            x_0, y_0, z_0 = tr['x_0'], tr['y_0'], tr['z_0']
            x_target, y_target, z_target = self.target_position

            dx = x_target - x_0
            dy = y_target - y_0
            dz = z_target - z_0
            d_to_target = math.sqrt(dx**2 + dy**2 + dz**2)
            d_safe = d_to_target if d_to_target > 0 else 1e-6

            a = tr['a']
            t1 = tr['t1']

            if t <= t1:
                d_total = 0.5 * a * (t ** 2)
            else:
                d_total = tr['d_acceleration'] + \
                    tr['v_cruise'] * (t - t1)

            if d_total >= d_to_target:
                self.position = self.target_position
                self.handle_impact()
                return

            x = x_0 + d_total * (dx / d_safe)
            y = y_0 + d_total * (dy / d_safe)
            z = z_0 + d_total * (dz / d_safe)

            self.position = (x, y, z)

    def handle_impact(self) -> None:
        rng = getattr(self, 'rng', random)
        random_number = rng.random()

        if self.target_type == 1:  # Shooting at the missile
            if self.status != 3:
                if random_number > 0.15 and self.target_object.missile_type == 0:
                    self.target_object.missile_destroyed()
                elif random_number > 0.3 and self.target_object.missile_type == 1:
                    self.target_object.missile_destroyed()
                self.target_hit()
                self.target_object.assigned_count -= 1
        elif self.target_type == 0:  # Shooting at the building
            if random_number > 0.3 and self.missile_type == 0:
                self.target_object.destroy_target(wave_number=self.wave_number)
            elif random_number > 0.1 and self.missile_type == 1:
                self.target_object.destroy_target(wave_number=self.wave_number)
            self.target_hit()
        else:  # Shooting at the defensive battery
            self.target_object.launcher_destroyed(wave_number=self.wave_number)
            self.target_hit()

    def missile_destroyed(self) -> None:
        self.status = 3

    def target_hit(self) -> None:
        self.status = 2

    def __repr__(self):
        return f"Missile(id={self.missile_id}, status={self.status}, pos={self.position}, target={self.target_id})"


def calculate_interception_point(
    effector_start_pos: tuple[float, float, float],
    target_missile: Missile,
    v_cruise: float = 45,
    a: float = 300,
    max_iterations: int = 20
) -> tuple[tuple[float, float, float], float] | None:
    """Returns calculated interception point and interception time"""
    x_effector = float(effector_start_pos[0])
    y_effector = float(effector_start_pos[1])
    z_effector = float(effector_start_pos[2]) if len(effector_start_pos) > 2 else 0
    t1 = v_cruise / a
    d_1 = 0.5 * a * (t1 ** 2)

    def effector_distance(dt: float) -> float:
        if dt <= 0:
            return 0
        if dt <= t1:
            return 0.5 * a * (dt ** 2)
        return d_1 + v_cruise * (dt - t1)

    t_current = target_missile.flight_time
    t_total = target_missile.trajectory.get('t_total', target_missile.trajectory.get(
        't1', 0) + target_missile.trajectory.get('t2', 0) + target_missile.trajectory.get('t3', 0))
    t_remaining = t_total - t_current

    if t_remaining <= 0:
        return None

    def f_intercept(dt_eff: float) -> float:
        x_prediction, y_prediction, z_prediction = target_missile.predict_position(
            t_current + dt_eff)
        dist_to_target = math.sqrt(
            (x_prediction - x_effector)**2 + (y_prediction - y_effector)**2 + (z_prediction - z_effector)**2)
        return dist_to_target - effector_distance(dt_eff)

    low = 0
    high = t_remaining
    f_low = f_intercept(low)
    f_high = f_intercept(high)

    if f_high > 0:
        return None

    for _ in range(max_iterations):
        mid = (low + high) / 2
        f_mid = f_intercept(mid)
        if abs(f_mid) < 1e-3:
            low = high = mid
            break

        if f_low * f_mid <= 0:
            high = mid
        else:
            low = mid
            f_low = f_mid

    dt_intercept = (low + high) / 2
    interception_point = target_missile.predict_position(
        t_current + dt_intercept)

    return interception_point, dt_intercept


def calculate_time_to_exit_range(
    effector_start_pos: tuple[float, float, float],
    target_missile: Missile,
    launcher_range: float
) -> float:
    x_effector = float(effector_start_pos[0])
    y_effector = float(effector_start_pos[1])
    z_effector = float(effector_start_pos[2]) if len(effector_start_pos) > 2 else 0

    t_current = target_missile.flight_time
    tr = getattr(target_missile, 'trajectory', {})
    t_total = tr.get('t_total', tr.get('t1', 0) + tr.get('t2', 0) + tr.get('t3', 0))

    def dist_at(t: float) -> float:
        x_prediction, y_prediction, z_prediction = target_missile.predict_position(t)
        return math.sqrt((x_prediction - x_effector)**2 + (y_prediction - y_effector)**2 + (z_prediction - z_effector)**2)

    if dist_at(t_total) <= launcher_range:
        return max(0, t_total - t_current)

    low = t_current
    high = t_total

    for _ in range(20):
        mid = (low + high) / 2
        if dist_at(mid) <= launcher_range:
            low = mid
        else:
            high = mid

    t_exit = (low + high) / 2
    return max(0, t_exit - t_current)
