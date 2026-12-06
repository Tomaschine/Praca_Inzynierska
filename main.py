import sys
import os
from PySide6.QtWidgets import QApplication, QMainWindow, QStackedWidget
from PySide6.QtGui import QGuiApplication
from Screens.map_select import Screen1MapSelect
from Screens.config_choice import Screen2ConfigChoice
from Screens.map_generator import Screen3Generator
from Screens.solver_select import Screen4SolverSelect
from Screens.summary_screen import ScreenSummary
from Screens.visualization import Screen5Visualization


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("WTA Simulation")
        screen = QGuiApplication.primaryScreen().availableGeometry()
        width = int(screen.width() * 0.9)
        height = int(screen.height() * 0.9)
        left = screen.left() + (screen.width() - width) // 2
        top = screen.top() + (screen.height() - height) // 2

        self.setGeometry(left, top, width, height)

        self.app_state = {
            "selected_map_path": None,
            "data_dir_path": None,
            "assignments_path": None,
            "solver_previous_screen_idx": 1
        }

        self.stacked_widget = QStackedWidget()
        self.setCentralWidget(self.stacked_widget)

        self.screen1 = Screen1MapSelect()
        self.screen2 = Screen2ConfigChoice()
        self.screen3 = Screen3Generator()
        self.screen4 = Screen4SolverSelect()
        self.screen_summary = ScreenSummary()
        self.screen5 = Screen5Visualization()

        self.stacked_widget.addWidget(self.screen1)
        self.stacked_widget.addWidget(self.screen2)
        self.stacked_widget.addWidget(self.screen3)
        self.stacked_widget.addWidget(self.screen4)
        self.stacked_widget.addWidget(self.screen_summary)
        self.stacked_widget.addWidget(self.screen5)

        self.screen1.map_selected.connect(self.handle_map_selected)
        self.screen2.back_requested.connect(self.handle_back_to_map_select)
        self.screen2.create_new_signal.connect(self.handle_create_new)
        self.screen2.load_existing_signal.connect(self.handle_load_existing)
        self.screen3.back_requested.connect(self.handle_back_to_config_choice)
        self.screen3.config_finished_signal.connect(self.handle_config_created)
        self.screen4.back_requested.connect(self.handle_back_from_solver)
        self.screen4.solution_ready_signal.connect(self.handle_solution_ready)
        self.screen_summary.back_to_solver_signal.connect(self.handle_back_to_solver)
        self.screen_summary.proceed_to_visualization_signal.connect(self.handle_start_visualization)
        self.screen5.back_to_solver_signal.connect(self.handle_back_to_summary)

    def handle_map_selected(self, map_path: str):
        self.app_state["selected_map_path"] = map_path

        map_name = "Zatoka Perska"
        if "map7" in map_path:
            map_name = "Cieśnina Tajwańska"
        elif "map8" in map_path:
            map_name = "Wyżyna Abisyńska"

        self.screen2.set_selected_map(map_name, map_path)
        self.screen4.set_selected_map(map_name, map_path)

        self.stacked_widget.setCurrentIndex(1)

    def handle_back_to_map_select(self):
        self.stacked_widget.setCurrentIndex(0)

    def handle_back_to_config_choice(self):
        """Screen 2 <-- Screen 3"""
        self.stacked_widget.setCurrentIndex(1)

    def handle_back_from_solver(self):
        """Screen 2 or Screen 3 <-- Screen 4"""
        self.stacked_widget.setCurrentIndex(self.app_state["solver_previous_screen_idx"])

    def handle_create_new(self):
        """--> Screen 3 <--"""
        if self.app_state["selected_map_path"]:
            self.screen3.set_map(self.app_state["selected_map_path"])
        self.stacked_widget.setCurrentIndex(2)

    def handle_load_existing(self, data_dir: str):
        """--> Screen 4 (load)"""
        self.app_state["data_dir_path"] = data_dir
        self.app_state["solver_previous_screen_idx"] = 1
        map_name = self.screen2.selected_map_name
        map_path = self.app_state["selected_map_path"]
        self.screen4.set_selected_map(map_name, map_path)
        self.screen4.update_summary_from_data_dir(data_dir)
        self.stacked_widget.setCurrentIndex(3)

    def handle_config_created(self, data_dir: str):
        """--> Screen 4 (create)"""
        self.app_state["data_dir_path"] = data_dir
        self.app_state["solver_previous_screen_idx"] = 2
        map_name = self.screen2.selected_map_name
        map_path = self.app_state["selected_map_path"]
        self.screen4.set_selected_map(map_name, map_path)
        self.screen4.update_summary_from_data_dir(data_dir)
        self.stacked_widget.setCurrentIndex(3)

    def handle_solution_ready(self, assignments_path: str):
        """Screen 4 --> Screen Summary"""
        self.app_state["assignments_path"] = assignments_path
        data_dir = self.app_state["data_dir_path"] or os.path.dirname(assignments_path)

        targets_file = os.path.join(data_dir, "targets.csv")
        launchers_file = os.path.join(data_dir, "launchers.csv")
        defense_file = os.path.join(data_dir, "defense.csv")

        self.screen_summary.load_summary(
            targets_file=targets_file,
            launchers_file=launchers_file,
            defense_file=defense_file,
            assignments_file=assignments_path
        )

        self.stacked_widget.setCurrentIndex(4)

    def handle_start_visualization(self, assignments_path: str):
        """Screen Summary --> Screen 5"""
        if self.app_state["selected_map_path"]:
            self.screen5.set_map(self.app_state["selected_map_path"])

        data_dir = self.app_state["data_dir_path"] or os.path.dirname(assignments_path)
        targets_file = os.path.join(data_dir, "targets.csv")
        launchers_file = os.path.join(data_dir, "launchers.csv")
        defense_file = os.path.join(data_dir, "defense.csv")

        self.screen5.load_simulation_data(
            targets_file=targets_file,
            launchers_file=launchers_file,
            defense_file=defense_file,
            assignments_file=assignments_path
        )

        self.stacked_widget.setCurrentIndex(5)

    def handle_back_to_solver(self):
        """Screen 4 <-- Screen Summary"""
        self.stacked_widget.setCurrentIndex(3)

    def handle_back_to_summary(self):
        """Screen Summary <-- Screen 5"""
        self.stacked_widget.setCurrentIndex(4)


if __name__ == "__main__":
    app = QApplication(sys.argv)

    app.setStyleSheet("""
        QMainWindow {
            background-color: #121214;
        }
    """)

    window = MainWindow()
    window.show()
    sys.exit(app.exec())