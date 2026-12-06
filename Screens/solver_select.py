import os
import csv
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QFrame, QFileDialog, QMessageBox, QSizePolicy, QProgressDialog
)
from PySide6.QtGui import QPixmap
from PySide6.QtCore import Qt, Signal, QThread
from Screens.rl_params import HyperparamsDialog
from Reinforcement_Learning.train import train as train_rl
from loader import validate_assignments_file


class Screen4SolverSelect(QWidget):
    """Screen 4: load assignment or choose solver."""

    solution_ready_signal = Signal(str)
    back_requested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)

        self.base_dir = os.path.dirname(
            os.path.dirname(os.path.abspath(__file__)))
        self.selected_mode = "rl"
        self.selected_rl_method = "PPO"
        self.selected_assignments_path = None
        self.selected_map_name = "Zatoka Perska"
        self.selected_map_path = os.path.join(
            self.base_dir, "Icons_Map", "map6_1350_700.png")
        self.config_summary_text = ""

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(30, 20, 30, 20)
        main_layout.setSpacing(16)

        # Step bar ------------------------------------------------------------

        nav_bar = QHBoxLayout()
        nav_bar.addStretch()

        steps_layout = QHBoxLayout()
        steps_layout.setSpacing(12)

        step_style_inactive = "font-size: 13px; font-weight: 500; color: #94a3b8; padding: 4px 6px;"
        step_style_completed = "font-size: 13px; font-weight: bold; color: #cbd5e1; background-color: #1e293b; padding: 4px 12px; border-radius: 6px;"
        step_style_active = "font-size: 13px; font-weight: bold; color: #0f172a; background-color: #00E5FF; padding: 4px 12px; border-radius: 6px;"

        step1 = QLabel("✓  Mapa >")
        step1.setFixedHeight(28)
        step1.setStyleSheet(step_style_completed)

        step2 = QLabel("✓  Konfiguracja >")
        step2.setFixedHeight(28)
        step2.setStyleSheet(step_style_completed)

        step3 = QLabel("3  Rozwiązanie >")
        step3.setFixedHeight(28)
        step3.setStyleSheet(step_style_active)

        step4 = QLabel("4  Raport >")
        step4.setFixedHeight(28)
        step4.setStyleSheet(step_style_inactive)

        step5 = QLabel("5  Wizualizacja")
        step5.setFixedHeight(28)
        step5.setStyleSheet(step_style_inactive)

        steps_layout.addWidget(step1, alignment=Qt.AlignVCenter)
        steps_layout.addWidget(step2, alignment=Qt.AlignVCenter)
        steps_layout.addWidget(step3, alignment=Qt.AlignVCenter)
        steps_layout.addWidget(step4, alignment=Qt.AlignVCenter)
        steps_layout.addWidget(step5, alignment=Qt.AlignVCenter)

        nav_bar.addLayout(steps_layout)
        nav_bar.addStretch()

        main_layout.addLayout(nav_bar)

        line = QFrame()
        line.setFrameShape(QFrame.HLine)
        line.setStyleSheet("color: #1e293b; background-color: #1e293b;")
        main_layout.addWidget(line)

        # Top section ---------------------------------------------------------

        header_layout = QVBoxLayout()
        header_layout.setSpacing(4)

        title_label = QLabel("Wybór metody rozwiązania")
        title_label.setStyleSheet(
            "font-size: 26px; font-weight: bold; color: #FFFFFF;")

        subtitle_label = QLabel(
            "Wczytaj własne rozwiązanie lub wybierz metodę uczenia ze wzmocnieniem dla konfiguracji.")
        subtitle_label.setStyleSheet("font-size: 14px; color: #cbd5e1;")

        header_layout.addWidget(title_label)
        header_layout.addWidget(subtitle_label)

        main_layout.addLayout(header_layout)

        self.config_banner = QFrame()
        self.config_banner.setObjectName("ConfigBanner")
        self.config_banner.setFixedHeight(70)
        self.config_banner.setStyleSheet("""
            QFrame#ConfigBanner {
                background-color: #181e2b;
                border: 1px solid #2d3748;
                border-radius: 10px;
            }
        """)
        banner_layout = QHBoxLayout(self.config_banner)
        banner_layout.setContentsMargins(12, 10, 16, 10)
        banner_layout.setSpacing(15)

        self.map_thumb = QLabel()
        self.map_thumb.setFixedSize(70, 48)
        self.map_thumb.setScaledContents(True)
        self.map_thumb.setStyleSheet(
            "border-radius: 6px; background-color: #0f172a;")
        if self.selected_map_path and os.path.exists(self.selected_map_path):
            self.map_thumb.setPixmap(QPixmap(self.selected_map_path))
        banner_layout.addWidget(self.map_thumb)

        map_info_layout = QVBoxLayout()
        map_info_layout.setSpacing(2)

        map_lbl_hdr = QLabel("WYBRANA MAPA")
        map_lbl_hdr.setStyleSheet(
            "font-size: 10px; font-weight: bold; color: #94a3b8; background: transparent;")

        self.map_name_lbl = QLabel(self.selected_map_name)
        self.map_name_lbl.setStyleSheet(
            "font-size: 16px; font-weight: bold; color: #FFFFFF; background: transparent;")

        map_info_layout.addWidget(map_lbl_hdr)
        map_info_layout.addWidget(self.map_name_lbl)
        banner_layout.addLayout(map_info_layout)

        banner_layout.addSpacing(30)

        self.summary_desc = QLabel(self.config_summary_text)
        self.summary_desc.setStyleSheet(
            "font-size: 13px; color: #cbd5e1; background: transparent;")
        banner_layout.addWidget(self.summary_desc)

        banner_layout.addStretch()

        main_layout.addWidget(self.config_banner)

        # Main part -----------------------------------------------------------

        panels_layout = QHBoxLayout()
        panels_layout.setSpacing(20)

        badge_style = """
            QLabel {
                background-color: #083344;
                color: #00E5FF;
                font-size: 11px;
                font-weight: bold;
                padding: 2px 8px;
                border-radius: 4px;
                border: 1px solid #0891b2;
            }
        """

        # Load ----------------------------------------------------------------
        self.panel_load = QFrame()
        self.panel_load.setObjectName("PanelLoad")
        self.panel_load.setCursor(Qt.PointingHandCursor)
        self.panel_load.setSizePolicy(
            QSizePolicy.Expanding, QSizePolicy.Expanding)

        load_layout = QVBoxLayout(self.panel_load)
        load_layout.setContentsMargins(20, 20, 20, 20)
        load_layout.setSpacing(12)

        load_hdr_row = QHBoxLayout()
        self.radio_load = QLabel()
        self.radio_load.setFixedSize(18, 18)

        load_title = QLabel("Wczytaj gotowe rozwiązanie")
        load_title.setStyleSheet(
            "font-size: 18px; font-weight: bold; color: #FFFFFF; background: transparent;")

        self.badge_load = QLabel("Wybrano")
        self.badge_load.setFixedHeight(22)
        self.badge_load.setStyleSheet(badge_style)
        self.badge_load.setVisible(False)

        load_hdr_row.addWidget(self.radio_load, alignment=Qt.AlignVCenter)
        load_hdr_row.addWidget(load_title, alignment=Qt.AlignVCenter)
        load_hdr_row.addStretch()
        load_hdr_row.addWidget(self.badge_load, alignment=Qt.AlignVCenter)
        load_layout.addLayout(load_hdr_row)

        load_desc = QLabel(
            "Użyj pliku rozwiązania przygotowanego dla tego samego zestawu obiektów i parametrów.")
        load_desc.setWordWrap(True)
        load_desc.setStyleSheet(
            "font-size: 13px; color: #cbd5e1; background: transparent;")
        load_layout.addWidget(load_desc)

        self.dropzone = QFrame()
        self.dropzone.setObjectName("DropZone")
        self.dropzone.setStyleSheet("""
            QFrame#DropZone {
                background-color: #0f172a;
                border: 2px dashed #334155;
                border-radius: 10px;
            }
        """)
        dropzone_layout = QVBoxLayout(self.dropzone)
        dropzone_layout.setContentsMargins(20, 25, 20, 25)
        dropzone_layout.setAlignment(Qt.AlignCenter)

        self.btn_browse = QPushButton("📁  Wybierz plik")
        self.btn_browse.setFixedWidth(150)
        self.btn_browse.setFixedHeight(38)
        self.btn_browse.setCursor(Qt.PointingHandCursor)
        self.btn_browse.setStyleSheet("""
            QPushButton {
                background-color: #1e293b;
                color: #FFFFFF;
                font-size: 13px;
                font-weight: bold;
                border: 1px solid #475569;
                border-radius: 6px;
            }
            QPushButton:hover {
                background-color: #334155;
            }
        """)
        self.btn_browse.clicked.connect(self.browse_assignments_file)

        dropzone_layout.addWidget(self.btn_browse, alignment=Qt.AlignCenter)

        load_layout.addWidget(self.dropzone, stretch=1)

        info_fmt = QLabel("CSV UTF-8, separator: przecinek")
        info_fmt.setStyleSheet(
            "font-size: 11px; font-weight: bold; color: #94a3b8; background: transparent;")

        self.file_status_lbl = QLabel(
            "Nie wybrano pliku")
        self.file_status_lbl.setWordWrap(True)
        self.file_status_lbl.setStyleSheet(
            "font-size: 12px; font-weight: 500; color: #94a3b8; background: transparent;")

        load_layout.addWidget(info_fmt)
        load_layout.addWidget(self.file_status_lbl)

        panels_layout.addWidget(self.panel_load, stretch=1)

        # Pick RL method ------------------------------------------------------
        self.panel_rl = QFrame()
        self.panel_rl.setObjectName("PanelRL")
        self.panel_rl.setCursor(Qt.PointingHandCursor)
        self.panel_rl.setSizePolicy(
            QSizePolicy.Expanding, QSizePolicy.Expanding)

        rl_layout = QVBoxLayout(self.panel_rl)
        rl_layout.setContentsMargins(20, 20, 20, 20)
        rl_layout.setSpacing(12)

        rl_hdr_row = QHBoxLayout()
        self.radio_rl = QLabel()
        self.radio_rl.setFixedSize(18, 18)

        rl_title = QLabel("Rozwiąż zadanie metodą RL")
        rl_title.setStyleSheet(
            "font-size: 18px; font-weight: bold; color: #FFFFFF; background: transparent;")

        self.badge_rl = QLabel("Wybrano")
        self.badge_rl.setFixedHeight(22)
        self.badge_rl.setStyleSheet(badge_style)

        rl_hdr_row.addWidget(self.radio_rl, alignment=Qt.AlignVCenter)
        rl_hdr_row.addWidget(rl_title, alignment=Qt.AlignVCenter)
        rl_hdr_row.addStretch()
        rl_hdr_row.addWidget(self.badge_rl, alignment=Qt.AlignVCenter)
        rl_layout.addLayout(rl_hdr_row)

        rl_desc = QLabel(
            "Wybierz jedną metodę dla bieżącej konfiguracji scenariusza.")
        rl_desc.setStyleSheet(
            "font-size: 13px; color: #cbd5e1; background: transparent;")
        rl_layout.addWidget(rl_desc)

        methods_layout = QHBoxLayout()
        methods_layout.setSpacing(12)

        self.card_ppo = self.create_rl_card(
            "PPO", "Optymalizacja strategi przy użyciu architerktury aktor-krytyk.")
        self.card_dqn = self.create_rl_card(
            "DQN", "Uczenie Q-wartości z siecią neuronową.")
        self.card_ddqn = self.create_rl_card(
            "DDQN", "Double DQN - rozdzielenie wyboru i oceny akcji na dwie sieci neuronowe.")

        self.card_ppo.mousePressEvent = lambda e: self.select_rl_method("PPO")
        self.card_dqn.mousePressEvent = lambda e: self.select_rl_method("DQN")
        self.card_ddqn.mousePressEvent = lambda e: self.select_rl_method(
            "DDQN")

        methods_layout.addWidget(self.card_ppo, stretch=1)
        methods_layout.addWidget(self.card_dqn, stretch=1)
        methods_layout.addWidget(self.card_ddqn, stretch=1)

        rl_layout.addLayout(methods_layout, stretch=3)
        rl_layout.addStretch(1)

        panels_layout.addWidget(self.panel_rl, stretch=2)

        main_layout.addLayout(panels_layout, stretch=1)

        self.panel_load.mousePressEvent = lambda e: self.select_main_mode(
            "load")
        self.panel_rl.mousePressEvent = lambda e: self.select_main_mode("rl")

        # Bottom part ---------------------------------------------------------

        bottom_bar = QHBoxLayout()

        self.btn_back = QPushButton("←  Cofnij")
        self.btn_back.setFixedWidth(120)
        self.btn_back.setFixedHeight(42)
        self.btn_back.setCursor(Qt.PointingHandCursor)
        self.btn_back.setStyleSheet("""
            QPushButton {
                background-color: #1e293b;
                color: #FFFFFF;
                font-size: 14px;
                font-weight: bold;
                border: 1px solid #334155;
                border-radius: 8px;
            }
            QPushButton:hover {
                background-color: #334155;
            }
        """)
        self.btn_back.clicked.connect(self.on_back_clicked)
        bottom_bar.addWidget(self.btn_back, alignment=Qt.AlignVCenter)

        bottom_bar.addStretch()

        self.confirm_button = QPushButton("Przejdź do raportu →")
        self.confirm_button.setFixedWidth(220)
        self.confirm_button.setFixedHeight(42)
        self.confirm_button.clicked.connect(self.proceed_to_visualization)
        bottom_bar.addWidget(self.confirm_button, alignment=Qt.AlignVCenter)

        main_layout.addLayout(bottom_bar)

        self.select_main_mode("rl")
        self.select_rl_method("PPO")

    def update_summary_from_data_dir(self, data_dir: str):
        """Counts objects on the map."""
        self.current_data_dir = data_dir
        def count_csv_rows(filename):
            path = os.path.join(data_dir, filename)
            if not os.path.exists(path):
                return 0
            with open(path, "r", encoding="utf-8") as f:
                reader = csv.reader(f)
                header = next(reader, None)
                if header is None:
                    return 0
                return sum(1 for row in reader if row)

        targets_cnt = count_csv_rows("targets.csv")
        defenses_cnt = count_csv_rows("defense.csv")
        launchers_cnt = count_csv_rows("launchers.csv")

        self.config_summary_text = (
            f"Konfiguracja:   {targets_cnt} cele   "
            f"{defenses_cnt} baterie obrony   {launchers_cnt} wyrzutnie atakującego"
        )
        self.summary_desc.setText(self.config_summary_text)

    def set_selected_map(self, map_name: str, map_path: str):
        """Shows mini selected map"""
        self.selected_map_name = map_name
        self.selected_map_path = map_path
        self.map_name_lbl.setText(map_name)

        if map_path and os.path.exists(map_path):
            pixmap = QPixmap(map_path)
            self.map_thumb.setPixmap(pixmap)

    def set_scenario_info(self, map_name: str, map_path: str, targets_cnt: int = 4, defenses_cnt: int = 2, launchers_cnt: int = 4):
        self.set_selected_map(map_name, map_path)
        self.config_summary_text = f"Konfiguracja:   {targets_cnt} cele   {defenses_cnt} baterie obrony   {launchers_cnt} wyrzutnie atakującego"
        self.summary_desc.setText(self.config_summary_text)

    def update_confirm_button_state(self):
        """Checks if assignment file has been uploaded."""
        if self.selected_mode == "load":
            has_file = self.selected_assignments_path is not None and os.path.exists(
                self.selected_assignments_path)
            self.confirm_button.setEnabled(has_file)
            if has_file:
                self.confirm_button.setCursor(Qt.PointingHandCursor)
                self.confirm_button.setStyleSheet("""
                    QPushButton {
                        background-color: #00E5FF;
                        color: #0f172a;
                        font-size: 15px;
                        font-weight: bold;
                        border-radius: 8px;
                    }
                    QPushButton:hover {
                        background-color: #38bdf8;
                    }
                """)
            else:
                self.confirm_button.setCursor(Qt.ForbiddenCursor)
                self.confirm_button.setStyleSheet("""
                    QPushButton {
                        background-color: #334155;
                        color: #94a3b8;
                        font-size: 15px;
                        font-weight: bold;
                        border-radius: 8px;
                    }
                """)
        else:
            self.confirm_button.setEnabled(True)
            self.confirm_button.setCursor(Qt.PointingHandCursor)
            self.confirm_button.setStyleSheet("""
                QPushButton {
                    background-color: #00E5FF;
                    color: #0f172a;
                    font-size: 15px;
                    font-weight: bold;
                    border-radius: 8px;
                }
                QPushButton:hover {
                    background-color: #38bdf8;
                }
            """)

    def create_rl_card(self, title: str, desc: str) -> QFrame:
        card = QFrame()
        card.setObjectName(f"RLCard_{title}")
        card.setCursor(Qt.PointingHandCursor)
        card.setMinimumHeight(200)
        card.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

        layout = QVBoxLayout(card)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(10)

        hdr_row = QHBoxLayout()
        t_lbl = QLabel(title)
        t_lbl.setStyleSheet(
            "font-size: 18px; font-weight: bold; color: #FFFFFF; background: transparent;")

        radio_ind = QLabel()
        radio_ind.setObjectName("RadioInd")
        radio_ind.setFixedSize(16, 16)

        hdr_row.addWidget(t_lbl, alignment=Qt.AlignVCenter)
        hdr_row.addStretch()
        hdr_row.addWidget(radio_ind, alignment=Qt.AlignVCenter)
        layout.addLayout(hdr_row)

        d_lbl = QLabel(desc)
        d_lbl.setWordWrap(True)
        d_lbl.setStyleSheet(
            "font-size: 12px; color: #cbd5e1; background: transparent;")
        layout.addWidget(d_lbl)
        layout.addStretch()

        return card

    def update_rl_cards_style(self):
        """Visualization of selection of RL method."""
        cards = [("PPO", self.card_ppo), ("DQN", self.card_dqn),
                 ("DDQN", self.card_ddqn)]

        for name, card in cards:
            radio = card.findChild(QLabel, "RadioInd")

            is_active = (self.selected_mode == "rl") and (
                name == self.selected_rl_method)

            if is_active:
                card.setStyleSheet(f"""
                    QFrame#RLCard_{name} {{
                        background-color: #0f172a;
                        border: 2px solid #00E5FF;
                        border-radius: 8px;
                    }}
                """)
                if radio:
                    radio.setStyleSheet("""
                        background-color: #00E5FF;
                        border: 4px solid #0f172a;
                        border-radius: 8px;
                    """)
            else:
                card.setStyleSheet(f"""
                    QFrame#RLCard_{name} {{
                        background-color: #0f172a;
                        border: 1px solid #1e293b;
                        border-radius: 8px;
                    }}
                """)
                if radio:
                    radio.setStyleSheet("""
                        background-color: transparent;
                        border: 2px solid #64748b;
                        border-radius: 8px;
                    """)

    def select_main_mode(self, mode: str):
        self.selected_mode = mode

        if mode == "rl":
            self.panel_rl.setStyleSheet("""
                QFrame#PanelRL {
                    background-color: #172033;
                    border: 2px solid #00E5FF;
                    border-radius: 12px;
                }
            """)
            self.radio_rl.setStyleSheet("""
                background-color: #00E5FF;
                border: 4px solid #172033;
                border-radius: 9px;
            """)
            self.badge_rl.setVisible(True)

            self.panel_load.setStyleSheet("""
                QFrame#PanelLoad {
                    background-color: #181e2b;
                    border: 1px solid #2d3748;
                    border-radius: 12px;
                }
            """)
            self.radio_load.setStyleSheet("""
                background-color: transparent;
                border: 2px solid #64748b;
                border-radius: 9px;
            """)
            self.badge_load.setVisible(False)

        else:
            self.panel_load.setStyleSheet("""
                QFrame#PanelLoad {
                    background-color: #172033;
                    border: 2px solid #00E5FF;
                    border-radius: 12px;
                }
            """)
            self.radio_load.setStyleSheet("""
                background-color: #00E5FF;
                border: 4px solid #172033;
                border-radius: 9px;
            """)
            self.badge_load.setVisible(True)

            self.panel_rl.setStyleSheet("""
                QFrame#PanelRL {
                    background-color: #181e2b;
                    border: 1px solid #2d3748;
                    border-radius: 12px;
                }
            """)
            self.radio_rl.setStyleSheet("""
                background-color: transparent;
                border: 2px solid #64748b;
                border-radius: 9px;
            """)
            self.badge_rl.setVisible(False)

        self.update_rl_cards_style()
        self.update_confirm_button_state()

    def select_rl_method(self, method: str):
        self.selected_rl_method = method
        self.select_main_mode("rl")

    def browse_assignments_file(self):
        data_dir = os.path.join(self.base_dir, "Data")
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Wybierz plik rozwiązania assignments.csv", data_dir, "CSV Files (*.csv)"
        )

        if file_path:
            is_valid, error_msg = validate_assignments_file(
                file_path, data_dir=self.current_data_dir
            )
            if not is_valid:
                self.selected_assignments_path = None
                self.file_status_lbl.setText(
                    "Błąd walidacji pliku - wybierz poprawny plik CSV")
                self.file_status_lbl.setStyleSheet(
                    "font-size: 12px; font-weight: bold; color: #EF4444; background: transparent;")
                self.update_confirm_button_state()
                QMessageBox.warning(
                    self,
                    "Błąd wczytywania rozwiązania",
                    error_msg
                )
            else:
                self.selected_assignments_path = file_path
                self.file_status_lbl.setText(
                    f"✓ Wczytano plik: {os.path.basename(file_path)}")
                self.file_status_lbl.setStyleSheet(
                    "font-size: 12px; font-weight: bold; color: #10B981; background: transparent;")
                self.select_main_mode("load")

    def proceed_to_visualization(self):
        """Passes the file to the visualization."""
        if self.selected_mode == "load":
            if self.selected_assignments_path and os.path.exists(self.selected_assignments_path):
                self.solution_ready_signal.emit(self.selected_assignments_path)
            else:
                QMessageBox.warning(
                    self, "Brak pliku", "Wskazuj plik rozwiązania przyciskiem 'Wybierz plik'.")
        else:
            self.start_rl_solving(method=self.selected_rl_method)

    def start_rl_solving(self, method: str = "PPO"):
        """Window for RL training parameters."""
        dialog = HyperparamsDialog(method_name=method, parent=self)
        if not dialog.exec():
            return

        params = dialog.get_params()

        self.progress_dialog = QProgressDialog(
            "Inicjalizacja środowiska", "Anuluj", 0, params["episodes"], self
        )
        self.progress_dialog.setWindowTitle(f"Optymalizacja WTA ({method})")
        self.progress_dialog.setWindowModality(Qt.WindowModal)
        self.progress_dialog.setMinimumDuration(0)
        self.progress_dialog.setStyleSheet("""
            QProgressDialog { background-color: #181e2b; color: #FFFFFF; }
            QLabel { color: #FFFFFF; font-size: 13px; }
            QProgressBar {
                border: 1px solid #334155; border-radius: 5px; text-align: center; color: #FFFFFF;
                background-color: #0f172a;
            }
            QProgressBar::chunk { background-color: #00E5FF; }
            QPushButton { background-color: #334155; color: #FFFFFF; border-radius: 4px; padding: 4px 12px; }
        """)

        self.worker = RLWorker(method=method, hyperparams=params, parent=self)
        self.worker.progress_signal.connect(self.on_rl_progress)
        self.worker.finished_signal.connect(self.on_rl_finished)
        self.worker.error_signal.connect(self.on_rl_error)

        self.progress_dialog.canceled.connect(self.worker.cancel)

        self.worker.start()
        self.progress_dialog.show()

    def on_rl_progress(self, current_ep: int, total_eps: int, reward: float):
        if hasattr(self, 'progress_dialog') and self.progress_dialog:
            self.progress_dialog.setValue(current_ep)
            self.progress_dialog.setLabelText(
                f"[{self.selected_rl_method}] Epizod {current_ep} z {total_eps}\nBieżąca nagroda: {reward:.3f}"
            )

    def on_rl_finished(self, assignments_path: str):
        if hasattr(self, 'progress_dialog') and self.progress_dialog:
            self.progress_dialog.close()

        QMessageBox.information(
            self,
            "Sukces",
            f"Trening agenta {self.selected_rl_method} zakończony pomyślnie!\nWynikowe alokacje zostały zapisane."
        )
        self.solution_ready_signal.emit(assignments_path)

    def on_rl_error(self, err_msg: str):
        if hasattr(self, 'progress_dialog') and self.progress_dialog:
            self.progress_dialog.close()

        QMessageBox.critical(
            self,
            f"Błąd optymalizacji {self.selected_rl_method}",
            f"Wystąpił błąd podczas uczenia agenta:\n{err_msg}"
        )

    def on_back_clicked(self):
        self.back_requested.emit()


class RLWorker(QThread):
    """Runs RL training in the background."""
    progress_signal = Signal(int, int, float)
    finished_signal = Signal(str)
    error_signal = Signal(str)

    def __init__(self, method: str = "DQN", hyperparams: dict = None, data_dir: str = None, parent=None):
        super().__init__(parent)
        self.method = method
        self.hyperparams = hyperparams or {}
        self.data_dir = data_dir
        self._cancelled = False

    def cancel(self):
        self._cancelled = True

    def run(self):
        try:
            def callback(current_ep, total_eps, reward):
                if self._cancelled:
                    raise InterruptedError("Anulowano")
                self.progress_signal.emit(current_ep, total_eps, reward)

            assignments_path = train_rl(
                data_dir=self.data_dir,
                method=self.method,
                hyperparams=self.hyperparams,
                progress_callback=callback
            )
            self.finished_signal.emit(assignments_path)
        except InterruptedError:
            pass
        except Exception as e:
            self.error_signal.emit(str(e))