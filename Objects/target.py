class Target:
    """Represents a target with position, value and alive status."""

    def __init__(self, target_id: int, position: tuple[float, float], value: int):
        self.target_id = target_id
        self.position = position
        self.value = value
        self.alive = True
        self.defensive_battery_object = None
        self.destroyed_in_wave = None
        self.icon_id = 1

    def destroy_target(self, wave_number) -> None:
        self.alive = False
        self.destroyed_in_wave = wave_number

    @property
    def is_alive(self) -> bool:
        return self.alive
