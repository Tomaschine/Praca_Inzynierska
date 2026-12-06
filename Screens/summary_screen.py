from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel,
    QFrame, QTableWidget, QTableWidgetItem, QHeaderView, QAbstractItemView
)
from PySide6.QtCore import Qt, Signal

from simulation_engine import SimulationEngine


def format_time(seconds: float) -> str:
    """Formats time into mm:ss"""
    m = int(seconds // 60)
    s = int(seconds % 60)
    return f"{m:02d}:{s:02d}"


class ScreenSummary(QWidget):
    """Simulation summary screen"""
    back_to_solver_signal = Signal()
    proceed_to_visualization_signal = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)

        self.engine = SimulationEngine(dt=0.05)
        self.assignments_path = None

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(30, 20, 30, 20)
        main_layout.setSpacing(16)

        # Step bar ------------------------------------------------------------

        nav_bar = QHBoxLayout()
        nav_bar.addStretch()

        steps_layout = QHBoxLayout()
        steps_layout.setSpacing(12)

        step_style_completed = "font-size: 13px; font-weight: bold; color: #cbd5e1; background-color: #1e293b; padding: 4px 12px; border-radius: 6px;"
        step_style_inactive = "font-size: 13px; font-weight: 500; color: #94a3b8; padding: 4px 6px;"
        step_style_active = "font-size: 13px; font-weight: bold; color: #0f172a; background-color: #00E5FF; padding: 4px 12px; border-radius: 6px;"

        step1 = QLabel("✓  Mapa >")
        step1.setFixedHeight(28)
        step1.setStyleSheet(step_style_completed)

        step2 = QLabel("✓  Konfiguracja >")
        step2.setFixedHeight(28)
        step2.setStyleSheet(step_style_completed)

        step3 = QLabel("✓  Rozwiązanie >")
        step3.setFixedHeight(28)
        step3.setStyleSheet(step_style_completed)

        step4 = QLabel("4  Raport >")
        step4.setFixedHeight(28)
        step4.setStyleSheet(step_style_active)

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

        # Top part ------------------------------------------------------------

        header_layout = QVBoxLayout()
        header_layout.setSpacing(4)

        title_label = QLabel("Podsumowanie rozwiązania")
        title_label.setStyleSheet("font-size: 26px; font-weight: bold; color: #FFFFFF;")

        header_layout.addWidget(title_label)

        main_layout.addLayout(header_layout)

        kpi_layout = QHBoxLayout()
        kpi_layout.setSpacing(16)

        self.card_efficiency = self.create_kpi_card("EFEKTYWNOŚĆ", "0.00", "#F8F8F8")
        self.card_atk_cost = self.create_kpi_card("KOSZT ATAKU", "$0k", "#F8F8F8")
        self.card_def_cost = self.create_kpi_card("KOSZT OBRONY", "$0k", "#F8F8F8")
        self.card_damage = self.create_kpi_card("WARTOŚĆ ZNISZCZEŃ", "$0k", "#F8F8F8")
        self.card_waves = self.create_kpi_card("LICZBA FAL", "0", "#F8F8F8")

        kpi_layout.addWidget(self.card_efficiency)
        kpi_layout.addWidget(self.card_atk_cost)
        kpi_layout.addWidget(self.card_def_cost)
        kpi_layout.addWidget(self.card_damage)
        kpi_layout.addWidget(self.card_waves)

        main_layout.addLayout(kpi_layout)

        # Main part -----------------------------------------------------------

        details_layout = QHBoxLayout()
        details_layout.setSpacing(20)

        # Left part -----------------------------------------------------------

        left_box = QFrame()
        left_box.setStyleSheet("""
            QFrame {
                background-color: #181e2b;
                border: 1px solid #2d3748;
                border-radius: 10px;
            }
        """)
        left_layout = QVBoxLayout(left_box)
        left_layout.setContentsMargins(20, 20, 20, 20)
        left_layout.setSpacing(10)

        left_title = QLabel("PODSUMOWANIE SYMULACJI")
        left_title.setStyleSheet("font-size: 12px; font-weight: bold; color: #94a3b8; letter-spacing: 0.5px; border: none;")
        left_layout.addWidget(left_title)

        self.lbl_ballistic_count = self.add_info_row(left_layout, "Liczba wystrzelonych rakiet balistycznych:", "0")
        self.lbl_shahed_count = self.add_info_row(left_layout, "Liczba wystrzelonych dronów bojowych:", "0")
        self.lbl_defender_effectors = self.add_info_row(left_layout, "Liczba zużytych pocisków obrońcy:", "0")
        self.lbl_destroyed_targets = self.add_info_row(left_layout, "Liczba zniszczonych celów:", "0")
        self.lbl_destroyed_batteries = self.add_info_row(left_layout, "W tym baterie obrońcy:", "0")
        self.lbl_sim_time = self.add_info_row(left_layout, "Rzeczywisty czas symulacji [mm:ss]:", "00:00")
        self.lbl_vis_time = self.add_info_row(left_layout, "Czas trwania wizualizacji [mm:ss]:", "00:00")

        left_layout.addStretch()
        details_layout.addWidget(left_box, stretch=1)

        # Right part ----------------------------------------------------------

        right_box = QFrame()
        right_box.setStyleSheet("""
            QFrame {
                background-color: #181e2b;
                border: 1px solid #2d3748;
                border-radius: 10px;
            }
        """)
        right_layout = QVBoxLayout(right_box)
        right_layout.setContentsMargins(20, 20, 20, 20)
        right_layout.setSpacing(12)

        right_title = QLabel("ROZKŁAD OSTRZAŁU W FALACH")
        right_title.setStyleSheet("font-size: 12px; font-weight: bold; color: #94a3b8; letter-spacing: 0.5px; border: none;")
        right_layout.addWidget(right_title)

        self.table_waves = QTableWidget(0, 5)
        self.table_waves.setHorizontalHeaderLabels([
            "Fala",
            "Liczba rakiet\nbalistycznych",
            "Liczba dronów\nbojowych",
            "Liczba zniszczonych\ncelów",
            "Efektywność\nfali"
        ])
        self.table_waves.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table_waves.verticalHeader().setDefaultAlignment(Qt.AlignCenter)
        self.table_waves.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table_waves.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table_waves.setStyleSheet("""
            QTableWidget {
                background-color: #0f172a;
                color: #cbd5e1;
                gridline-color: #1e293b;
                border: 1px solid #2d3748;
                border-radius: 6px;
                font-size: 13px;
            }
            QTableWidget::item {
                padding: 6px;
            }
            QTableWidget::item:selected {
                background-color: #172033;
                color: #FFFFFF;
            }
            QHeaderView::section {
                background-color: #1e293b;
                color: #FFFFFF;
                font-weight: bold;
                border: none;
                border-right: 1px solid #2d3748;
                border-bottom: 1px solid #2d3748;
                padding: 8px;
                font-size: 12px;
            }
            QHeaderView::section:vertical {
                background-color: #1e293b;
                color: #94a3b8;
                font-weight: bold;
                border: none;
                border-bottom: 1px solid #2d3748;
                border-right: 1px solid #2d3748;
                padding: 0 10px;
                font-size: 12px;
            }
            QTableCornerButton::section {
                background-color: #1e293b;
                border: none;
                border-right: 1px solid #2d3748;
                border-bottom: 1px solid #2d3748;
            }
        """)
        right_layout.addWidget(self.table_waves)

        details_layout.addWidget(right_box, stretch=2)
        main_layout.addLayout(details_layout, stretch=1)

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
        self.btn_back.clicked.connect(self.back_to_solver_signal.emit)

        self.btn_proceed = QPushButton("Przejdź do wizualizacji →")
        self.btn_proceed.setFixedHeight(42)
        self.btn_proceed.setCursor(Qt.PointingHandCursor)
        self.btn_proceed.setStyleSheet("""
            QPushButton {
                background-color: #00E5FF;
                color: #0f172a;
                font-size: 15px;
                font-weight: bold;
                border-radius: 8px;
                padding: 0 24px;
            }
            QPushButton:hover {
                background-color: #38bdf8;
            }
        """)
        self.btn_proceed.clicked.connect(self.on_proceed_clicked)

        bottom_bar.addWidget(self.btn_back, alignment=Qt.AlignVCenter)
        bottom_bar.addStretch()
        bottom_bar.addWidget(self.btn_proceed, alignment=Qt.AlignVCenter)

        main_layout.addLayout(bottom_bar)

    def create_kpi_card(self, title: str, value: str, accent_color: str) -> QFrame:
        card = QFrame()
        card.setStyleSheet("""
            QFrame {
                background-color: #181e2b;
                border: 1px solid #2d3748;
                border-radius: 10px;
            }
        """)
        layout = QVBoxLayout(card)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(4)

        lbl_title = QLabel(title)
        lbl_title.setStyleSheet("font-size: 11px; font-weight: bold; color: #94a3b8; border: none;")

        lbl_value = QLabel(value)
        lbl_value.setStyleSheet(f"font-size: 22px; font-weight: bold; color: {accent_color}; border: none;")

        layout.addWidget(lbl_title)
        layout.addWidget(lbl_value)
        return card

    def add_info_row(self, layout: QVBoxLayout, label_text: str, default_val: str) -> QLabel:
        row = QHBoxLayout()
        lbl_name = QLabel(label_text)
        lbl_name.setStyleSheet("font-size: 13px; color: #cbd5e1; border: none;")

        lbl_val = QLabel(default_val)
        lbl_val.setStyleSheet("font-size: 13px; font-weight: bold; color: #FFFFFF; border: none;")

        row.addWidget(lbl_name)
        row.addStretch()
        row.addWidget(lbl_val)
        layout.addLayout(row)
        return lbl_val

    def load_summary(self, targets_file: str, launchers_file: str, defense_file: str,
                     assignments_file: str):
        """Loads necessary values from simulation"""
        self.assignments_path = assignments_file
        self.engine.load_scenario(targets_file, launchers_file, defense_file, assignments_file)

        snapshots = self.engine.run_full_simulation()
        if not snapshots:
            return

        final_snap = snapshots[-1]

        self.update_kpi_val(self.card_efficiency, f"{final_snap.efficiency:.2f}")
        self.update_kpi_val(self.card_atk_cost, f"${int(final_snap.atk_cost)}k")
        self.update_kpi_val(self.card_def_cost, f"${int(final_snap.def_cost)}k")
        self.update_kpi_val(self.card_damage, f"${int(final_snap.damage_val)}k")
        self.update_kpi_val(self.card_waves, str(final_snap.max_wave + 1))

        total_ballistic = 0
        total_shahed = 0
        for wave_missiles in self.engine.waves_history:
            for m in wave_missiles:
                if m.missile_type == 1:
                    total_ballistic += 1
                elif m.missile_type == 0:
                    total_shahed += 1

        destroyed_targets = 0
        destroyed_batteries = 0
        for t in final_snap.targets:
            if not t.is_alive:
                destroyed_targets += 1
                if t.battery_active is not None:
                    destroyed_batteries += 1

        sim_time_sec = final_snap.time_seconds
        vis_time_sec = (len(snapshots) - 1) * 0.05

        self.lbl_ballistic_count.setText(str(total_ballistic))
        self.lbl_shahed_count.setText(str(total_shahed))
        self.lbl_defender_effectors.setText(str(self.engine.used_defenders_ammunition))
        self.lbl_destroyed_targets.setText(str(destroyed_targets))
        self.lbl_destroyed_batteries.setText(str(destroyed_batteries))
        self.lbl_sim_time.setText(format_time(sim_time_sec))
        self.lbl_vis_time.setText(format_time(vis_time_sec))

        num_waves = final_snap.max_wave + 1
        self.table_waves.setRowCount(num_waves)

        destroyed_per_wave = [0] * num_waves
        efficiency_per_wave = [0.0] * num_waves
        previously_destroyed_ids = set()
        prev_snap = snapshots[0]

        for w_idx in range(num_waves):
            end_snap = None
            for snap in snapshots:
                if snap.wave_number > w_idx:
                    end_snap = snap
                    break
            if end_snap is None:
                end_snap = snapshots[-1]

            currently_destroyed_ids = {t.target_id for t in end_snap.targets if not t.is_alive}
            newly_destroyed = currently_destroyed_ids - previously_destroyed_ids
            destroyed_per_wave[w_idx] = len(newly_destroyed)
            previously_destroyed_ids = currently_destroyed_ids

            wave_damage = end_snap.damage_val - prev_snap.damage_val
            wave_def_cost = end_snap.def_cost - prev_snap.def_cost
            wave_atk_cost = end_snap.atk_cost - prev_snap.atk_cost
            efficiency_per_wave[w_idx] = (wave_damage + wave_def_cost) / (1.0 + wave_atk_cost)

            prev_snap = end_snap

        for w_idx in range(num_waves):
            ballistic = 0
            shahed = 0
            if w_idx < len(self.engine.waves_history):
                for m in self.engine.waves_history[w_idx]:
                    if m.missile_type == 1:
                        ballistic += 1
                    elif m.missile_type == 0:
                        shahed += 1

            wave_destroyed = destroyed_per_wave[w_idx]
            wave_eff = efficiency_per_wave[w_idx]

            item_fala = QTableWidgetItem(f"Fala {w_idx + 1}")
            item_bal = QTableWidgetItem(str(ballistic))
            item_shah = QTableWidgetItem(str(shahed))
            item_dest = QTableWidgetItem(str(wave_destroyed))
            item_eff = QTableWidgetItem(f"{wave_eff:.2f}")

            item_fala.setTextAlignment(Qt.AlignCenter)
            item_bal.setTextAlignment(Qt.AlignCenter)
            item_shah.setTextAlignment(Qt.AlignCenter)
            item_dest.setTextAlignment(Qt.AlignCenter)
            item_eff.setTextAlignment(Qt.AlignCenter)

            self.table_waves.setItem(w_idx, 0, item_fala)
            self.table_waves.setItem(w_idx, 1, item_bal)
            self.table_waves.setItem(w_idx, 2, item_shah)
            self.table_waves.setItem(w_idx, 3, item_dest)
            self.table_waves.setItem(w_idx, 4, item_eff)

    def update_kpi_val(self, card_frame: QFrame, new_text: str):
        labels = card_frame.findChildren(QLabel)
        if len(labels) >= 2:
            labels[1].setText(new_text)

    def on_proceed_clicked(self):
        if self.assignments_path:
            self.proceed_to_visualization_signal.emit(self.assignments_path)