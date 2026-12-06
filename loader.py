import os
import csv
from Objects.target import Target
from Objects.launcher import Launcher
from Objects.defense import DefenseBattery
from Objects.missile import Missile


def load_targets(file_path: str) -> list:
    targets = []
    with open(file_path, newline='') as f:
        reader = csv.DictReader(f)
        for idx, row in enumerate(reader):
            x = float(row['x'])
            y = float(row['y'])
            value = int(row['value'])
            new_target = Target(idx, (x, y), value)
            new_target.icon_id = int(row['icon_id'])
            targets.append(new_target)
    return targets


def load_launchers(file_path: str) -> list:
    launchers = []
    with open(file_path, newline='') as f:
        reader = csv.DictReader(f)
        for idx, row in enumerate(reader):
            x = float(row['x'])
            y = float(row['y'])
            launchers.append(Launcher(idx, (x, y)))
    return launchers


def load_defenses(file_path: str, targets: list, scenario_params: dict = None) -> list:
    batteries = []
    default_cd = scenario_params.get("defense_cooldown", 15) if scenario_params else 15
    default_rt = scenario_params.get("defense_reload_time", 10) if scenario_params else 10

    with open(file_path, newline='', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for idx, row in enumerate(reader):
            x = float(row['x'])
            y = float(row['y'])
            hidden = int(row['hidden'])
            value = int(row.get('value', 1000))
            def_range = float(row.get('range', 120))
            cooldown = float(row.get('cooldown', default_cd))
            reload_time = float(row.get('reload_time', default_rt))

            defensive_battery = DefenseBattery(
                battery_id=idx,
                position=(x, y),
                hidden=hidden,
                range=def_range,
                cooldown=cooldown,
                reload_time=reload_time
            )
            defensive_battery.value = value
            batteries.append(defensive_battery)
            if hidden == 0:
                defensive_target = Target(len(targets), (x, y), value)
                defensive_target.defensive_battery_object = defensive_battery
                targets.append(defensive_target)

    return batteries


def load_assignments(file_path: str) -> list:
    assignments = []
    with open(file_path, newline='') as f:
        reader = csv.DictReader(f)
        for row in reader:
            assignments.append(
                (
                    int(row['wave_number']),
                    int(row['target_id']),
                    int(row['weapon_type']),
                    int(row['launcher_id'])
                )
            )
    return assignments


def load_scenario_params(file_path: str) -> dict:
    params = {
        "shahed_cost": 500,
        "ballistic_cost": 3000,
        "defensive_missile_cost": 1500,
        "amount_of_drones": 48,
        "amount_of_ballistic_missiles": 20,
        "defenders_ammunition": 40,
        "defense_cooldown": 15,
        "defense_reload_time": 15,
        "defense_speed": 112.0,
        "shahed_speed": 10.0,
        "shahed_effectors": 2,
        "ballistic_speed": 220.0,
        "ballistic_acc": 288.0,
        "ballistic_effectors": 4,
    }

    with open(file_path, newline='', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            for k in params.keys():
                if k in row:
                    if "cost" in k or "speed" in k or "acc" in k or "cooldown" in k or "reload_time" in k:
                        params[k] = float(row[k])
                    else:
                        params[k] = int(row[k])
    return params

def generate_missiles(assignments, targets, launchers, current_wave_number, rng, scenario_params: dict = None) -> list:
    missiles = []
    missile_id_counter = 0

    shahed_speed = scenario_params.get("shahed_speed") if scenario_params else None
    ballistic_speed = scenario_params.get("ballistic_speed") if scenario_params else None
    ballistic_acc = scenario_params.get("ballistic_acc") if scenario_params else None

    for item in assignments:
        if item is None:
            continue

        if len(item) == 4:
            wave_number, target_id, weapon_type, launcher_id = item
        else:
            target_id, launcher_id, weapon_type = item
            wave_number = current_wave_number

        if wave_number != current_wave_number:
            continue

        target = targets[target_id]
        launcher = launchers[launcher_id]

        if not launcher.is_loaded:
            launcher.load_missile()
            v_cr = shahed_speed if weapon_type == 0 else ballistic_speed
            a_value = ballistic_acc if weapon_type == 1 else None

            m = Missile(
                missile_id=missile_id_counter,
                missile_type=weapon_type,
                target_type=0,
                target_id=target.target_id,
                launcher_id=launcher.launcher_id,
                v_cruise=v_cr,
                a=a_value
            )
            m.wave_number = wave_number

            if getattr(target, "defensive_battery_object", None) is not None:
                m.target_object = target.defensive_battery_object
                m.target_type = 2
            else:
                m.target_object = target

            m.set_rng(rng)
            missiles.append(m)
            missile_id_counter += 1

    return missiles


def launch_loaded_wave(missiles, targets, launchers, wave_number) -> None:
    for m in missiles:
        if not hasattr(m, "wave_number") or m.missile_type == 2:
            continue

        if m.wave_number != wave_number:
            continue

        launcher = launchers[m.launcher_id]
        target = targets[m.target_id]

        if m.status == 0:
            m.launch(
                start_position=launcher.position,
                target_position=target.position
            )
            launcher.launch_missile()


def load_seed(file_path: str) -> int:
    with open(file_path, newline="") as f:
        reader = csv.DictReader(f)
        row = next(reader)

        return int(row["episode_seed"])


def validate_config_directory(dir_path: str) -> tuple[bool, str]:
    schema = {
        "targets.csv": {
            "min_rows": 1,
            "max_rows": None,
            "columns": {
                "x": (float, 0, 1350),
                "y": (float, 1, 700),
                "value": (int, 1000, 20000),
                "icon_id": (int, {1, 2, 3, 4}),
            },
        },
        "launchers.csv": {
            "min_rows": 1,
            "max_rows": None,
            "columns": {
                "x": (float, 0, 1350),
                "y": (float, 1, 700),
            },
        },
        "defense.csv": {
            "min_rows": 0,
            "max_rows": None,
            "columns": {
                "x": (float, 0, 1350),
                "y": (float, 1, 700),
                "hidden": (int, {0, 1}),
                "value": (int, 1000, 20000),
                "range": (float, 100, 200),
            },
        },
        "missile_settings.csv": {
            "min_rows": 1,
            "max_rows": 1,
            "columns": {
                "shahed_cost": (float, 50, 1000),
                "ballistic_cost": (float, 500, 5000),
                "defensive_missile_cost": (float, 500, 3000),
                "amount_of_drones": (int, 0, 100),
                "amount_of_ballistic_missiles": (int, 0, 100),
                "defenders_ammunition": (int, 0, 100),
                "defense_cooldown": (float, 15, 60),
                "defense_reload_time": (float, 5, 15),
                "defense_speed": (float, 15, 50),
                "shahed_speed": (float, 5, 20),
                "shahed_effectors": (int, 1, 5),
                "ballistic_speed": (float, 200, 300),
                "ballistic_acc": (float, 280, 400),
                "ballistic_effectors": (int, 1, 5),
            },
        },
    }

    for filename, rules in schema.items():
        file_path = os.path.join(dir_path, filename)
        if not os.path.exists(file_path):
            return False, f"Błąd w pliku: {filename}\nBrak wymaganego pliku w katalogu."

        try:
            with open(file_path, mode="r", newline="", encoding="utf-8-sig") as f:
                reader = csv.DictReader(f)
                if not reader.fieldnames:
                    return False, f"Błąd w pliku: {filename}\nPlik jest pusty lub brakuje wiersza nagłówka."

                missing_cols = [col for col in rules["columns"] if col not in reader.fieldnames]
                if missing_cols:
                    return False, f"Błąd w pliku: {filename}\nBrak wymaganych kolumn: {', '.join(missing_cols)}."

                rows = list(reader)
        except UnicodeDecodeError:
            return False, f"Błąd w pliku: {filename}\nNiepoprawne kodowanie pliku."
        except Exception as e:
            return False, f"Błąd w pliku: {filename}\nNie udało się odczytać pliku ({e})."

        if len(rows) < rules["min_rows"]:
            return False, f"Błąd w pliku: {filename}\nPlik musi zawierać co najmniej {rules['min_rows']} wiersz danych."

        if rules["max_rows"] is not None and len(rows) > rules["max_rows"]:
            return False, f"Błąd w pliku: {filename}\nPlik może zawierać maksymalnie {rules['max_rows']} wiersz danych."

        for row_idx, row in enumerate(rows, start=2):
            for col_name, constraint in rules["columns"].items():
                raw_val = row.get(col_name)
                if raw_val is None or str(raw_val).strip() == "":
                    return False, f"Błąd w pliku: {filename}\nPusta wartość w kolumnie '{col_name}' (wiersz {row_idx})."

                expected_type = constraint[0]
                try:
                    if expected_type is int:
                        f_val = float(raw_val)
                        if not f_val.is_integer():
                            raise ValueError
                        val = int(f_val)
                    else:
                        val = float(raw_val)
                except ValueError:
                    type_label = "liczbą całkowitą" if expected_type is int else "liczbą"
                    return False, f"Błąd w pliku: {filename}\nNieprawidłowy typ danych w kolumnie '{col_name}' (wiersz {row_idx}) - wartość musi być {type_label}."

                if len(constraint) == 2:
                    allowed_set = constraint[1]
                    if val not in allowed_set:
                        allowed_str = ", ".join(str(x) for x in sorted(allowed_set))
                        return False, f"Błąd w pliku: {filename}\nWartość {val} w kolumnie '{col_name}' (wiersz {row_idx}) spoza dozwolonego zbioru {{{allowed_str}}}."
                else:
                    min_v, max_v = constraint[1], constraint[2]
                    if not (min_v <= val <= max_v):
                        return False, f"Błąd w pliku: {filename}\nWartość {val} w kolumnie '{col_name}' (wiersz {row_idx}) spoza zakresu [{min_v}, {max_v}]."

    return True, ""


def validate_assignments_file(file_path: str, data_dir: str = None) -> tuple[bool, str]:
    filename = os.path.basename(file_path) if file_path else "assignments.csv"

    if not file_path or not os.path.exists(file_path):
        return False, f"Błąd w pliku: {filename}\nWybrany plik nie istnieje."

    required_cols = ["wave_number", "target_id", "weapon_type", "launcher_id"]

    try:
        with open(file_path, mode="r", newline="", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            if not reader.fieldnames:
                return False, f"Błąd w pliku: {filename}\nPlik jest pusty lub brakuje wiersza nagłówka."

            missing_cols = [col for col in required_cols if col not in reader.fieldnames]
            if missing_cols:
                return False, f"Błąd w pliku: {filename}\nBrak wymaganych kolumn: {', '.join(missing_cols)}."

            rows = list(reader)
    except UnicodeDecodeError:
        return False, f"Błąd w pliku: {filename}\nNiepoprawne kodowanie pliku (wymagane UTF-8)."
    except Exception as e:
        return False, f"Błąd w pliku: {filename}\nNie udało się odczytać pliku ({e})."

    if len(rows) < 1:
        return False, f"Błąd w pliku: {filename}\nPlik musi zawierać co najmniej 1 wiersz danych."

    max_target_id = None
    max_launcher_id = None
    if data_dir and os.path.exists(data_dir):
        try:
            targets = load_targets(os.path.join(data_dir, "targets.csv"))
            def_path = os.path.join(data_dir, "defense.csv")
            if os.path.exists(def_path):
                load_defenses(def_path, targets)
            launchers = load_launchers(os.path.join(data_dir, "launchers.csv"))
            max_target_id = len(targets) - 1
            max_launcher_id = len(launchers) - 1
        except Exception:
            pass

    for row_idx, row in enumerate(rows, start=2):
        parsed = {}
        for col_name in required_cols:
            raw_val = row.get(col_name)
            if raw_val is None or str(raw_val).strip() == "":
                return False, f"Błąd w pliku: {filename}\nPusta wartość w kolumnie '{col_name}' (wiersz {row_idx})."

            try:
                f_val = float(raw_val)
                if not f_val.is_integer():
                    raise ValueError
                parsed[col_name] = int(f_val)
            except ValueError:
                return False, f"Błąd w pliku: {filename}\nNieprawidłowy typ danych w kolumnie '{col_name}' (wiersz {row_idx}) - wartość musi być liczbą całkowitą."

        if parsed["wave_number"] < 0:
            return False, f"Błąd w pliku: {filename}\nWartość {parsed['wave_number']} w kolumnie 'wave_number' (wiersz {row_idx}) nie może być ujemna."

        if parsed["weapon_type"] not in {0, 1}:
            return False, f"Błąd w pliku: {filename}\nWartość {parsed['weapon_type']} w kolumnie 'weapon_type' (wiersz {row_idx}) spoza dozwolonego zbioru {{0, 1}}."

        if parsed["target_id"] < 0 or (max_target_id is not None and parsed["target_id"] > max_target_id):
            upper = max_target_id if max_target_id is not None else "N"
            return False, f"Błąd w pliku: {filename}\nWartość {parsed['target_id']} w kolumnie 'target_id' (wiersz {row_idx}) spoza zakresu [0, {upper}]."

        if parsed["launcher_id"] < 0 or (max_launcher_id is not None and parsed["launcher_id"] > max_launcher_id):
            upper = max_launcher_id if max_launcher_id is not None else "N"
            return False, f"Błąd w pliku: {filename}\nWartość {parsed['launcher_id']} w kolumnie 'launcher_id' (wiersz {row_idx}) spoza zakresu [0, {upper}]."

    return True, ""