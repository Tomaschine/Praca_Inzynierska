class DefenseBattery:
    """Represents a defense launcher with position, range, alive status and visibility."""

    def __init__(self, battery_id: int, position: tuple[float, float], hidden: int, range: float = 180, cooldown: float = 15, reload_time: float = 30):
        self.battery_id = battery_id
        self.position = position
        self.range = range  # km
        self.cooldown = cooldown
        self.reload_time = reload_time
        self.loaded = cooldown
        self.ammunition = 10
        self.hidden = hidden
        self.value = 1000
        self.active = True
        self.destroyed_in_wave = None

    def load_missile(self) -> None:
        """Incrementing cooldown."""
        self.loaded = min(self.loaded + 1, self.cooldown)

    def launch_missile(self) -> None:
        """Resets self.loaded counter to 0, it will be able to shoot again after cooldown"""
        self.loaded = 0
        self.ammunition -= 1

    def launcher_destroyed(self, wave_number) -> None:
        """Launcher has been destroyed by the enemy's missile. It is not able to shoot anymore"""
        self.active = False
        self.destroyed_in_wave = wave_number

    def reload_missiles(self, added_ammunition: int, reload_time: float = None) -> None:
        """Reloads ammunition and sets reload penalty time."""
        actual_reload = reload_time if reload_time is not None else self.reload_time
        self.ammunition = added_ammunition
        self.loaded = self.cooldown - actual_reload
