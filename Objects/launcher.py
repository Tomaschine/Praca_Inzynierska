class Launcher:
    """Represents a missile launcher with position and occupancy state."""

    def __init__(self, launcher_id: int, position: tuple[float, float]):
        self.launcher_id = launcher_id
        self.position = position
        self.loaded = False

    def load_missile(self) -> None:
        self.loaded = True

    def launch_missile(self) -> None:
        self.loaded = False

    @property
    def is_loaded(self) -> bool:
        return self.loaded
