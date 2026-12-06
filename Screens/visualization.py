import os
import math
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QGraphicsView,
    QGraphicsScene, QMessageBox, QLabel, QFrame, QProgressBar, QSlider
)
from PySide6.QtGui import QBrush, QColor, QPen, QPixmap, QPainter
from PySide6.QtCore import QTimer, Qt, Signal, QPoint, QRectF
from simulation_engine import SimulationEngine, FrameSnapshot


class VisualizationGraphicsView(QGraphicsView):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setStyleSheet("border: 1px solid #2d3748; border-radius: 10px; background-color: #0f172a;")
        self.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
        self.setTransformationAnchor(QGraphicsView.AnchorUnderMouse)
        self.setResizeAnchor(QGraphicsView.AnchorUnderMouse)

        self._is_panning = False
        self._pan_start_pos = QPoint()

    def wheelEvent(self, event):
        """Zoom with middle mouse."""
        zoom_in_factor = 1.15
        zoom_out_factor = 1 / zoom_in_factor

        if event.angleDelta().y() > 0:
            zoom_factor = zoom_in_factor
        else:
            zoom_factor = zoom_out_factor

        self.scale(zoom_factor, zoom_factor)

    def mousePressEvent(self, event):
        """Change of the cursor icon while moving the view."""
        if event.button() == Qt.RightButton:
            self._is_panning = True
            self._pan_start_pos = event.pos()
            self.setCursor(Qt.ClosedHandCursor)
            event.accept()
        else:
            super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        """Moving the view with right mouse."""
        if self._is_panning:
            delta = event.pos() - self._pan_start_pos
            self._pan_start_pos = event.pos()
            self.horizontalScrollBar().setValue(self.horizontalScrollBar().value() - delta.x())
            self.verticalScrollBar().setValue(self.verticalScrollBar().value() - delta.y())
            event.accept()
        else:
            super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        """Change of the cursor icon to default when finished moving the view."""
        if event.button() == Qt.RightButton and self._is_panning:
            self._is_panning = False
            self.setCursor(Qt.ArrowCursor)
            event.accept()
        else:
            super().mouseReleaseEvent(event)

    def reset_view(self):
        """Full screen view."""
        if self.scene():
            self.resetTransform()
            self.fitInView(self.scene().sceneRect(), Qt.IgnoreAspectRatio)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if self.transform().isIdentity() and self.scene():
            self.fitInView(self.scene().sceneRect(), Qt.IgnoreAspectRatio)


class Screen5Visualization(QWidget):
    """Visualization of the solution using pre-calculated simulation snapshots."""
    back_to_solver_signal = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)

        self.base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.engine = SimulationEngine(dt=0.05)

        self.snapshots = []
        self.current_frame_idx = 0
        self._is_user_dragging_slider = False
        self._was_playing_before_drag = False

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(20, 16, 20, 16)
        main_layout.setSpacing(12)

        # Step Bar ------------------------------------------------------------

        top_bar = QHBoxLayout()

        self.btn_reset_view = QPushButton("Reset widoku")
        self.btn_reset_view.setFixedWidth(120)
        self.btn_reset_view.setFixedHeight(32)
        self.btn_reset_view.setCursor(Qt.PointingHandCursor)
        self.btn_reset_view.setStyleSheet("""
            QPushButton {
                background-color: #1e293b;
                color: #FFFFFF;
                font-size: 12px;
                font-weight: bold;
                border: 1px solid #334155;
                border-radius: 6px;
            }
            QPushButton:hover { background-color: #334155; }
        """)
        self.btn_reset_view.clicked.connect(self.reset_map_view)
        top_bar.addWidget(self.btn_reset_view, alignment=Qt.AlignVCenter)

        top_bar.addStretch()

        steps_layout = QHBoxLayout()
        steps_layout.setSpacing(12)

        step_style_completed = "font-size: 13px; font-weight: bold; color: #cbd5e1; background-color: #1e293b; padding: 4px 12px; border-radius: 6px;"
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

        step4 = QLabel("✓  Raport >")
        step4.setFixedHeight(28)
        step4.setStyleSheet(step_style_completed)

        step5 = QLabel("5  Wizualizacja")
        step5.setFixedHeight(28)
        step5.setStyleSheet(step_style_active)

        steps_layout.addWidget(step1, alignment=Qt.AlignVCenter)
        steps_layout.addWidget(step2, alignment=Qt.AlignVCenter)
        steps_layout.addWidget(step3, alignment=Qt.AlignVCenter)
        steps_layout.addWidget(step4, alignment=Qt.AlignVCenter)
        steps_layout.addWidget(step5, alignment=Qt.AlignVCenter)

        top_bar.addLayout(steps_layout)
        top_bar.addStretch()

        right_spacer = QWidget()
        right_spacer.setFixedWidth(120)
        top_bar.addWidget(right_spacer)

        main_layout.addLayout(top_bar)

        # Main part -----------------------------------------------------------

        content_layout = QHBoxLayout()
        content_layout.setSpacing(16)

        self.view = VisualizationGraphicsView()
        self.scene = QGraphicsScene(0, 0, 1350, 700)
        self.scene.setSceneRect(0, 0, 1350, 700)
        self.view.setScene(self.scene)
        content_layout.addWidget(self.view, stretch=3)

        sidebar = QFrame()
        sidebar.setObjectName("Sidebar")
        sidebar.setFixedWidth(340)
        sidebar.setStyleSheet("""
            QFrame#Sidebar {
                background-color: #181e2b;
                border: 1px solid #2d3748;
                border-radius: 10px;
            }
        """)
        sidebar_layout = QVBoxLayout(sidebar)
        sidebar_layout.setContentsMargins(16, 16, 16, 16)
        sidebar_layout.setSpacing(16)

        self.sim_phase_lbl = QLabel("Gotowa do startu")
        self.sim_phase_lbl.setStyleSheet("font-size: 18px; font-weight: bold; color: #FFFFFF; background: transparent;")
        sidebar_layout.addWidget(self.sim_phase_lbl)

        wave_prog_row = QHBoxLayout()
        self.wave_text_lbl = QLabel("Fala 1 z 1")
        self.wave_text_lbl.setStyleSheet("font-size: 11px; color: #cbd5e1; background: transparent;")

        self.wave_pct_lbl = QLabel("0%")
        self.wave_pct_lbl.setStyleSheet("font-size: 11px; font-weight: bold; color: #00E5FF; background: transparent;")

        wave_prog_row.addWidget(self.wave_text_lbl)
        wave_prog_row.addStretch()
        wave_prog_row.addWidget(self.wave_pct_lbl)
        sidebar_layout.addLayout(wave_prog_row)

        self.progress_bar = QProgressBar()
        self.progress_bar.setFixedHeight(6)
        self.progress_bar.setTextVisible(False)
        self.progress_bar.setStyleSheet("""
            QProgressBar {
                background-color: #0f172a;
                border-radius: 3px;
                border: none;
            }
            QProgressBar::chunk {
                background-color: #00E5FF;
                border-radius: 3px;
            }
        """)
        sidebar_layout.addWidget(self.progress_bar)

        cost_hdr = QLabel("KOSZTY I EFEKTYWNOŚĆ")
        cost_hdr.setStyleSheet("font-size: 10px; font-weight: bold; color: #94a3b8; background: transparent; margin-top: 8px;")
        sidebar_layout.addWidget(cost_hdr)

        cost_box = QFrame()
        cost_box.setStyleSheet("background: transparent;")
        cost_box_layout = QVBoxLayout(cost_box)
        cost_box_layout.setContentsMargins(0, 0, 0, 0)
        cost_box_layout.setSpacing(10)

        self.val_atk_cost = self.add_cost_row(cost_box_layout, "Koszt Ataku", "$0k")
        self.val_def_cost = self.add_cost_row(cost_box_layout, "Koszt Obrony", "$0k")
        self.val_damage = self.add_cost_row(cost_box_layout, "Wartość zniszczeń", "$0k")
        self.val_efficiency = self.add_cost_row(cost_box_layout, "Efektywność", "0.00", is_accent=True)

        sidebar_layout.addWidget(cost_box)

        legend_hdr = QLabel("LEGENDA")
        legend_hdr.setStyleSheet("font-size: 10px; font-weight: bold; color: #94a3b8; background: transparent; margin-top: 8px;")
        sidebar_layout.addWidget(legend_hdr)

        self.legend_box = QFrame()
        self.legend_box.setStyleSheet("background: transparent;")
        self.legend_box_layout = QVBoxLayout(self.legend_box)
        self.legend_box_layout.setContentsMargins(0, 0, 0, 0)
        self.legend_box_layout.setSpacing(10)

        sidebar_layout.addWidget(self.legend_box)
        sidebar_layout.addStretch()

        info_hint_lbl = QLabel("Scroll: Przybliżenie   PPM: Przesuń mapę")
        info_hint_lbl.setStyleSheet("font-size: 11px; color: #64748b; background: transparent; line-height: 1.3;")
        sidebar_layout.addWidget(info_hint_lbl)

        content_layout.addWidget(sidebar)
        main_layout.addLayout(content_layout, stretch=1)

        # YT bar --------------------------------------------------------------

        player_frame = QFrame()
        player_frame.setStyleSheet("""
            QFrame {
                background-color: #181e2b;
                border: 1px solid #2d3748;
                border-radius: 10px;
            }
        """)
        player_layout = QHBoxLayout(player_frame)
        player_layout.setContentsMargins(14, 8, 16, 8)
        player_layout.setSpacing(12)

        self.btn_back = QPushButton("←  Cofnij")
        self.btn_back.setFixedHeight(34)
        self.btn_back.setCursor(Qt.PointingHandCursor)
        self.btn_back.setStyleSheet("""
            QPushButton {
                background-color: #1e293b; color: #FFFFFF; font-size: 12px; font-weight: bold;
                border: 1px solid #334155; border-radius: 6px; padding: 0 14px;
            }
            QPushButton:hover { background-color: #334155; }
        """)
        self.btn_back.clicked.connect(self.handle_back)
        player_layout.addWidget(self.btn_back)

        self.btn_play_pause = QPushButton("▶")
        self.btn_play_pause.setFixedSize(34, 34)
        self.btn_play_pause.setCursor(Qt.PointingHandCursor)
        self.set_play_button_style(active=False)
        self.btn_play_pause.setEnabled(False)
        self.btn_play_pause.clicked.connect(self.on_play_pause_clicked)
        player_layout.addWidget(self.btn_play_pause)

        self.time_lbl = QLabel("00:00 / 00:00")
        self.time_lbl.setFixedWidth(105)
        self.time_lbl.setStyleSheet("font-size: 12px; font-weight: bold; color: #cbd5e1; background: transparent;")
        player_layout.addWidget(self.time_lbl)

        self.timeline_slider = QSlider(Qt.Horizontal)
        self.timeline_slider.setEnabled(False)
        self.timeline_slider.setCursor(Qt.PointingHandCursor)
        self.timeline_slider.setStyleSheet("""
            QSlider::groove:horizontal {
                border: none;
                height: 6px;
                background: #2d3748;
                border-radius: 3px;
            }
            QSlider::sub-page:horizontal {
                background: #00E5FF;
                border-radius: 3px;
            }
            QSlider::handle:horizontal {
                background: #FFFFFF;
                border: 2px solid #00E5FF;
                width: 14px;
                height: 14px;
                margin: -4px 0;
                border-radius: 7px;
            }
            QSlider::handle:horizontal:hover {
                background: #00E5FF;
                width: 16px;
                height: 16px;
                margin: -5px 0;
                border-radius: 8px;
            }
        """)
        self.timeline_slider.sliderPressed.connect(self.on_slider_pressed)
        self.timeline_slider.sliderReleased.connect(self.on_slider_released)
        self.timeline_slider.valueChanged.connect(self.on_slider_value_changed)
        player_layout.addWidget(self.timeline_slider, stretch=1)

        main_layout.addWidget(player_frame)

        self.target_icons = {}
        self.icon_cache = {
            "targets": {},
            "launcher": None,
            "defense": None,
            "missiles": {}
        }

        self.timer = QTimer()
        self.timer.timeout.connect(self.update_simulation)

        self.started = False
        self.finish = False
        self.is_paused = False

        self.map_pixmap = QPixmap(1350, 700)
        self.map_pixmap.fill(QColor("#0f172a"))

        self.preload_icons()

        default_map_path = os.path.join(self.base_dir, "Icons_Map", "map6_1350_700.png")
        self.set_map(default_map_path)

    def set_play_button_style(self, active: bool):
        if active:
            self.btn_play_pause.setStyleSheet("""
                QPushButton {
                    background-color: #00E5FF;
                    color: #0f172a;
                    font-size: 14px;
                    font-weight: bold;
                    border-radius: 17px;
                    border: none;
                }
                QPushButton:hover { background-color: #38bdf8; }
                QPushButton:disabled { background-color: #334155; color: #64748b; }
            """)
        else:
            self.btn_play_pause.setStyleSheet("""
                QPushButton {
                    background-color: #334155;
                    color: #cbd5e1;
                    font-size: 14px;
                    font-weight: bold;
                    border-radius: 17px;
                    border: none;
                }
                QPushButton:hover {
                    background-color: #00E5FF;
                    color: #0f172a;
                }
                QPushButton:disabled { background-color: #1e293b; color: #475569; }
            """)

    def clear_layout(self, layout):
        """Clearing layout helper."""
        while layout.count():
            item = layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()
            elif item.layout():
                self.clear_layout(item.layout())

    def update_legend(self):
        """Removes unused targets icons."""
        self.clear_layout(self.legend_box_layout)

        active_target_icons = []
        for target in self.engine.targets:
            if getattr(target, 'defensive_battery_object', None) is None:
                icon_id = self.target_icons.get(id(target), getattr(target, 'icon_id', 1))
                if icon_id not in active_target_icons:
                    active_target_icons.append(icon_id)

        active_target_icons.sort()

        if active_target_icons:
            targets_row = QHBoxLayout()
            targets_label = QLabel("Cele")
            targets_label.setStyleSheet("font-size: 12px; color: #cbd5e1; background: transparent;")
            targets_row.addWidget(targets_label)
            targets_row.addStretch()

            for icon_id in active_target_icons:
                if icon_id in self.icon_cache["targets"]:
                    lbl = QLabel()
                    lbl.setStyleSheet("background: transparent;")
                    lbl.setPixmap(self.icon_cache["targets"][icon_id].scaled(25, 25, Qt.KeepAspectRatio, Qt.SmoothTransformation))
                    targets_row.addWidget(lbl)

            self.legend_box_layout.addLayout(targets_row)

        if self.engine.defenses and self.icon_cache["defense"]:
            def_row = QHBoxLayout()
            def_label = QLabel("Baterie obronne")
            def_label.setStyleSheet("font-size: 12px; color: #cbd5e1; background: transparent;")
            def_row.addWidget(def_label)
            def_row.addStretch()

            legend_def_label = QLabel()
            legend_def_label.setStyleSheet("background: transparent;")
            legend_def_label.setPixmap(self.icon_cache["defense"].scaled(40, 40, Qt.KeepAspectRatio, Qt.SmoothTransformation))
            def_row.addWidget(legend_def_label)

            self.legend_box_layout.addLayout(def_row)

        if self.engine.launchers and self.icon_cache["launcher"]:
            atk_row = QHBoxLayout()
            atk_label = QLabel("Wyrzutnie atakującego")
            atk_label.setStyleSheet("font-size: 12px; color: #cbd5e1; background: transparent;")
            atk_row.addWidget(atk_label)
            atk_row.addStretch()

            legend_atk_label = QLabel()
            legend_atk_label.setStyleSheet("background: transparent;")
            legend_atk_label.setPixmap(self.icon_cache["launcher"].scaled(25, 25, Qt.KeepAspectRatio, Qt.SmoothTransformation))
            atk_row.addWidget(legend_atk_label)

            self.legend_box_layout.addLayout(atk_row)

    def format_time(self, seconds: float) -> str:
        """Formats time into mm:ss"""
        m = int(seconds // 60)
        s = int(seconds % 60)
        return f"{m:02d}:{s:02d}"

    def showEvent(self, event):
        """Triggers fitting view to the objects on the map"""
        super().showEvent(event)
        self.fit_view_to_objects(margin=100)

    def fit_view_to_objects(self, margin: float = 100):
        """Fitting view to the objects on the map."""
        all_positions = []
        for obj in self.engine.targets + self.engine.launchers + self.engine.defenses:
            if hasattr(obj, 'position'):
                all_positions.append(obj.position)

        if not all_positions:
            self.view.reset_view()
            return

        xs = [pos[0] for pos in all_positions]
        ys = [pos[1] for pos in all_positions]

        min_x = min(xs) - margin
        max_x = max(xs) + margin
        min_y = min(ys) - margin
        max_y = max(ys) + margin

        width = max_x - min_x
        height = max_y - min_y

        if width > 0 and height > 0:
            target_rect = QRectF(min_x, min_y, width, height)
            self.view.resetTransform()
            self.view.fitInView(target_rect, Qt.KeepAspectRatio)

    def reset_map_view(self):
        """Resets view to the fitted to the objects on the map."""
        self.fit_view_to_objects(margin=100)

    def add_cost_row(self, layout: QVBoxLayout, name: str, default_val: str, is_accent: bool = False) -> QLabel:
        row = QHBoxLayout()
        n_lbl = QLabel(name)
        n_lbl.setStyleSheet("font-size: 12px; color: #cbd5e1; background: transparent;")

        v_lbl = QLabel(default_val)
        if is_accent:
            v_lbl.setStyleSheet("font-size: 14px; font-weight: bold; color: #00E5FF; background: transparent;")
        else:
            v_lbl.setStyleSheet("font-size: 12px; font-weight: bold; color: #FFFFFF; background: transparent;")

        row.addWidget(n_lbl)
        row.addStretch()
        row.addWidget(v_lbl)
        layout.addLayout(row)

        return v_lbl

    def on_play_pause_clicked(self):
        if not self.started:
            self.start_wave_simulation()
        else:
            self.toggle_pause()

    def toggle_pause(self):
        if not self.started:
            return

        if self.is_paused:
            if self.current_frame_idx >= len(self.snapshots) - 1:
                self.current_frame_idx = 0
                self.finish = False

            self.timer.start(50)
            self.is_paused = False
            self.btn_play_pause.setText("||")
            self.set_play_button_style(active=True)
        else:
            self.timer.stop()
            self.is_paused = True
            self.btn_play_pause.setText("▶")
            self.set_play_button_style(active=False)

    def reset_simulation(self):
        """Resets simulation to the starting position."""
        self.timer.stop()
        self.started = False
        self.finish = False
        self.is_paused = False
        self.current_frame_idx = 0
        self.snapshots.clear()

        self.engine.reset()

        has_data = bool(self.engine.assignments)
        if has_data:
            self.snapshots = self.engine.run_full_simulation()

        self.btn_play_pause.setEnabled(bool(self.snapshots))
        self.btn_play_pause.setText("▶")
        self.set_play_button_style(active=False)

        self.timeline_slider.setEnabled(bool(self.snapshots))
        if self.snapshots:
            self.timeline_slider.setRange(0, len(self.snapshots) - 1)
            total_time_sec = (len(self.snapshots) - 1) * self.engine.step_duration_sec
            self.time_lbl.setText(f"00:00 / {self.format_time(total_time_sec)}")
        else:
            self.timeline_slider.setRange(0, 0)
            self.time_lbl.setText("00:00 / 00:00")

        self.timeline_slider.blockSignals(True)
        self.timeline_slider.setValue(0)
        self.timeline_slider.blockSignals(False)

        self.val_atk_cost.setText("$0k")
        self.val_def_cost.setText("$0k")
        self.val_damage.setText("$0k")
        self.val_efficiency.setText("0.00")

        self.draw_base_map()
        self.fit_view_to_objects(margin=100)
        self.update_analytics_ui_initial()
        self.update_legend()

    def handle_back(self):
        """Resets simulation and goes back to the previous screen."""
        self.reset_simulation()
        self.back_to_solver_signal.emit()

    def set_map(self, map_path):
        if map_path and os.path.exists(map_path):
            self.map_pixmap = QPixmap(map_path).scaled(1350, 700, Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
            self.draw_base_map()
            self.fit_view_to_objects(margin=100)

    def preload_icons(self):
        icons_dir = os.path.join(self.base_dir, "Icons_Map")

        for i in range(1, 5):
            path = os.path.join(icons_dir, f"cel{i}.png")
            pix = QPixmap(path)
            self.icon_cache["targets"][i] = pix.scaled(
                20, 20, Qt.KeepAspectRatio, Qt.SmoothTransformation
            )

        self.icon_cache["launcher"] = QPixmap(
            os.path.join(icons_dir, "wyrzutnia_atak_prawo.png")
        ).scaled(25, 25, Qt.KeepAspectRatio, Qt.SmoothTransformation)

        self.icon_cache["defense"] = QPixmap(
            os.path.join(icons_dir, "wyrzutnia_obrona.png")
        ).scaled(35, 35, Qt.KeepAspectRatio, Qt.SmoothTransformation)

        self.icon_cache["missiles"][0] = QPixmap(
            os.path.join(icons_dir, "pocisk_shahed.png")
        ).scaled(16, 16, Qt.KeepAspectRatio, Qt.SmoothTransformation)

        self.icon_cache["missiles"][1] = QPixmap(
            os.path.join(icons_dir, "pocisk_balistyczny.png")
        ).scaled(16, 16, Qt.KeepAspectRatio, Qt.SmoothTransformation)

        self.icon_cache["missiles"][2] = QPixmap(
            os.path.join(icons_dir, "pocisk_obrona.png")
        ).scaled(28, 28, Qt.KeepAspectRatio, Qt.SmoothTransformation)

        self.update_legend()

    def load_simulation_data(self, targets_file, launchers_file, defense_file, assignments_file):
        if os.path.exists(targets_file) and os.path.exists(launchers_file) and os.path.exists(defense_file) and os.path.exists(assignments_file):
            self.engine.load_scenario(targets_file, launchers_file, defense_file, assignments_file)
            for target in self.engine.targets:
                self.target_icons[id(target)] = getattr(target, 'icon_id', 1)

            self.reset_simulation()

    def start_wave_simulation(self):
        if not self.engine.assignments:
            QMessageBox.warning(self, "Brak danych", "Wczytaj najpierw pliki konfiguracji i przypisania broni")
            return

        if not self.snapshots:
            self.snapshots = self.engine.run_full_simulation()
            if not self.snapshots:
                QMessageBox.warning(self, "Błąd", "Nie udało się przeliczyć symulacji.")
                return

        self.btn_play_pause.setEnabled(True)
        self.btn_play_pause.setText("||")
        self.set_play_button_style(active=True)

        self.timeline_slider.setEnabled(True)
        self.timeline_slider.setRange(0, len(self.snapshots) - 1)
        if self.current_frame_idx >= len(self.snapshots) - 1:
            self.current_frame_idx = 0

        self.started = True
        self.finish = False
        self.is_paused = False

        self.timer.start(50)

    # Slider ------------------------------------------------------------------

    def on_slider_pressed(self):
        self._is_user_dragging_slider = True
        self._was_playing_before_drag = self.started and not self.is_paused
        self.timer.stop()

    def on_slider_released(self):
        self._is_user_dragging_slider = False
        idx = self.timeline_slider.value()
        self.current_frame_idx = idx
        self.started = True

        if self._was_playing_before_drag and idx < len(self.snapshots) - 1:
            self.is_paused = False
            self.btn_play_pause.setText("||")
            self.set_play_button_style(active=True)
            self.timer.start(50)
        else:
            self.is_paused = True
            self.btn_play_pause.setText("▶")
            self.set_play_button_style(active=False)

    def on_slider_value_changed(self, value):
        if self._is_user_dragging_slider and 0 <= value < len(self.snapshots):
            self.current_frame_idx = value
            self.render_snapshot(self.snapshots[value])

    # Main graphics -----------------------------------------------------------

    def draw_cross(self, x, y):
        pen = QPen(QColor("#ef4444"))
        pen.setWidth(3)
        size = 10
        line1 = self.scene.addLine(x - size, y - size, x + size, y + size, pen)
        line2 = self.scene.addLine(x - size, y + size, x + size, y - size, pen)
        line1.setZValue(21)
        line2.setZValue(21)

    def draw_base_map(self):
        """Draws background, launchers, defense and targets."""
        self.scene.clear()
        map_item = self.scene.addPixmap(self.map_pixmap)
        map_item.setZValue(0)

        for l in self.engine.launchers:
            item = self.scene.addPixmap(self.icon_cache["launcher"])
            item.setZValue(10)
            item.setPos(l.position[0] - 12, l.position[1] - 12)

        for d in self.engine.defenses:
            item = self.scene.addPixmap(self.icon_cache["defense"])
            item.setZValue(10)
            item.setPos(d.position[0] - 17, d.position[1] - 17)

        for target in self.engine.targets:
            if target.defensive_battery_object is None:
                tid = id(target)
                icon_number = self.target_icons.get(tid, getattr(target, 'icon_id', 1))
                pixmap = self.icon_cache["targets"].get(icon_number, self.icon_cache["targets"][1])
                item = self.scene.addPixmap(pixmap)
                item.setZValue(10)
                item.setPos(target.position[0] - 10, target.position[1] - 10)

    def render_snapshot(self, snapshot: FrameSnapshot):
        """Prepares map view based on snapshots."""
        self.draw_base_map()

        explosion_duration = 0.5
        for m in snapshot.missiles:
            if m.status == 1:
                pixmap = self.icon_cache["missiles"].get(m.missile_type)
                if not pixmap:
                    continue
                item = self.scene.addPixmap(pixmap)
                item.setZValue(15)
                scale = max(1, min(2, 1 + (m.altitude_m / 1000.0) * 0.12))
                item.setScale(scale)

                item.setTransformOriginPoint(pixmap.width() / 2, pixmap.height() / 2)
                item.setPos(m.position[0] - pixmap.width() / 2, m.position[1] - pixmap.height() / 2)

                dx = m.target_position[0] - m.position[0]
                dy = m.target_position[1] - m.position[1]
                angle = math.degrees(math.atan2(dy, dx))
                rotation_offsets = {0: 90, 1: 45, 2: 90}
                item.setRotation(angle + rotation_offsets.get(m.missile_type, 0))

            elif m.status == 2:
                progress = min(1, m.explosion_time / explosion_duration)
                radius = 5 + 30 * progress

                self.scene.addEllipse(
                    m.position[0] - radius / 2, m.position[1] - radius / 2, radius, radius,
                    QPen(QColor(255, 200, 0)),
                    QBrush(QColor(255, 120, 0, int(255 * (1 - progress))))
                )

        for t in snapshot.targets:
            if not t.is_alive:
                if t.battery_active is None:
                    self.draw_cross(t.position[0], t.position[1])

        for d in snapshot.defenses:
            if not d.active:
                self.draw_cross(d.position[0], d.position[1])

        self.sim_phase_lbl.setText(snapshot.sim_phase_text)
        tot_waves = snapshot.max_wave + 1
        curr_w = min(snapshot.wave_number + 1, tot_waves)
        self.wave_text_lbl.setText(f"Fala {curr_w} z {tot_waves}")

        total_frames = len(self.snapshots)
        pct = int(((snapshot.frame_index + 1) / total_frames) * 100) if total_frames > 0 else 0
        self.wave_pct_lbl.setText(f"{pct}%")
        self.progress_bar.setValue(pct)

        self.val_atk_cost.setText(f"${int(snapshot.atk_cost)}k")
        self.val_def_cost.setText(f"${int(snapshot.def_cost)}k")
        self.val_damage.setText(f"${int(snapshot.damage_val)}k")
        self.val_efficiency.setText(f"{snapshot.efficiency:.2f}")

        total_time_sec = (total_frames - 1) * self.engine.step_duration_sec if total_frames > 0 else 0
        self.time_lbl.setText(f"{self.format_time(snapshot.time_seconds)} / {self.format_time(total_time_sec)}")

        if not self._is_user_dragging_slider:
            self.timeline_slider.blockSignals(True)
            self.timeline_slider.setValue(snapshot.frame_index)
            self.timeline_slider.blockSignals(False)

    def update_analytics_ui_initial(self):
        self.sim_phase_lbl.setText("Gotowa do startu")
        tot_waves = self.engine.max_wave + 1 if self.engine.max_wave >= 0 else 1
        self.wave_text_lbl.setText(f"Fala 1 z {tot_waves}")
        self.wave_pct_lbl.setText("0%")
        self.progress_bar.setValue(0)

    def update_simulation(self):
        if not self.started or self.is_paused or not self.snapshots:
            return

        if self.current_frame_idx < len(self.snapshots):
            snapshot = self.snapshots[self.current_frame_idx]
            self.render_snapshot(snapshot)
            self.current_frame_idx += 1
        else:
            self.timer.stop()
            self.finish = True
            self.is_paused = True
            self.btn_play_pause.setText("▶")
            self.set_play_button_style(active=False)
            self.sim_phase_lbl.setText("Zakończono")