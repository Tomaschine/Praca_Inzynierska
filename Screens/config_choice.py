import os
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QFrame, QFileDialog, QMessageBox, QSizePolicy
)
from PySide6.QtGui import QPixmap
from PySide6.QtCore import Qt, Signal
from loader import validate_config_directory


class Screen2ConfigChoice(QWidget):
    """Screen 2: load config or create a new one"""

    create_new_signal = Signal()
    load_existing_signal = Signal(str)
    back_requested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)

        self.base_dir = os.path.dirname(
            os.path.dirname(os.path.abspath(__file__)))
        self.selected_mode = "new"
        self.selected_dir_path = None
        self.selected_map_name = "Zatoka Perska"
        self.selected_map_path = None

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

        step2 = QLabel("2  Konfiguracja >")
        step2.setFixedHeight(28)
        step2.setStyleSheet(step_style_active)

        step3 = QLabel("3  Rozwiązanie >")
        step3.setFixedHeight(28)
        step3.setStyleSheet(step_style_inactive)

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

        title_label = QLabel("Wybór konfiguracji")
        title_label.setStyleSheet(
            "font-size: 26px; font-weight: bold; color: #FFFFFF;")

        subtitle_label = QLabel(
            "Wczytaj istniejący zestaw mapy i parametrów pocisków lub przygotuj nową konfigurację.")
        subtitle_label.setStyleSheet("font-size: 14px; color: #cbd5e1;")

        header_layout.addWidget(title_label)
        header_layout.addWidget(subtitle_label)

        main_layout.addLayout(header_layout)

        self.map_banner = QFrame()
        self.map_banner.setObjectName("MapBanner")
        self.map_banner.setFixedHeight(70)
        self.map_banner.setStyleSheet("""
            QFrame#MapBanner {
                background-color: #181e2b;
                border: 1px solid #2d3748;
                border-radius: 10px;
            }
        """)
        banner_layout = QHBoxLayout(self.map_banner)
        banner_layout.setContentsMargins(12, 10, 16, 10)
        banner_layout.setSpacing(15)

        self.map_thumb = QLabel()
        self.map_thumb.setFixedSize(70, 48)
        self.map_thumb.setScaledContents(True)
        self.map_thumb.setStyleSheet(
            "border-radius: 6px; background-color: #0f172a;")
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

        banner_layout.addStretch()

        main_layout.addWidget(self.map_banner)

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

        load_title = QLabel("Wczytaj gotową konfigurację")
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
            "Użyj zapisanego zestawu z rozmieszczeniem obiektów i parametrami uzbrojenia dla wybranej mapy.")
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

        self.btn_browse = QPushButton("📁  Wybierz folder")
        self.btn_browse.setFixedWidth(160)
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
        self.btn_browse.clicked.connect(self.browse_csv_directory)

        dropzone_layout.addWidget(self.btn_browse, alignment=Qt.AlignCenter)

        load_layout.addWidget(self.dropzone, stretch=1)

        info_fmt = QLabel("CSV UTF-8, separator: przecinek")
        info_fmt.setStyleSheet(
            "font-size: 11px; font-weight: bold; color: #94a3b8; background: transparent;")

        self.file_status_lbl = QLabel(
            "Nie wybrano plików - oczekiwanie na zestaw")
        self.file_status_lbl.setWordWrap(True)
        self.file_status_lbl.setStyleSheet(
            "font-size: 12px; font-weight: 500; color: #94a3b8; background: transparent;")

        load_layout.addWidget(info_fmt)
        load_layout.addWidget(self.file_status_lbl)

        panels_layout.addWidget(self.panel_load, stretch=1)

        # Create --------------------------------------------------------------

        self.panel_new = QFrame()
        self.panel_new.setObjectName("PanelNew")
        self.panel_new.setCursor(Qt.PointingHandCursor)
        self.panel_new.setSizePolicy(
            QSizePolicy.Expanding, QSizePolicy.Expanding)

        new_layout = QVBoxLayout(self.panel_new)
        new_layout.setContentsMargins(20, 20, 20, 20)
        new_layout.setSpacing(12)

        new_hdr_row = QHBoxLayout()
        self.radio_new = QLabel()
        self.radio_new.setFixedSize(18, 18)

        new_title = QLabel("Stwórz nową konfigurację")
        new_title.setStyleSheet(
            "font-size: 18px; font-weight: bold; color: #FFFFFF; background: transparent;")

        self.badge_new = QLabel("Wybrano")
        self.badge_new.setFixedHeight(22)
        self.badge_new.setStyleSheet(badge_style)

        new_hdr_row.addWidget(self.radio_new, alignment=Qt.AlignVCenter)
        new_hdr_row.addWidget(new_title, alignment=Qt.AlignVCenter)
        new_hdr_row.addStretch()
        new_hdr_row.addWidget(self.badge_new, alignment=Qt.AlignVCenter)
        new_layout.addLayout(new_hdr_row)

        self.new_desc = QLabel(
            "Rozmieść obiekty na mapie Zatoka Perska i ustaw parametry pocisków.")
        self.new_desc.setWordWrap(True)
        self.new_desc.setStyleSheet(
            "font-size: 13px; color: #cbd5e1; background: transparent;")
        new_layout.addWidget(self.new_desc)

        step_card1 = self.create_substep_card(
            "📍", "Rozmieszczenie obiektów", "Cele, baterie obrony i wyrzutnie atakującego.")
        step_card2 = self.create_substep_card(
            "🎛️", "Parametry pocisków", "Dron Bojowy, Pocisk Balistyczny i Pociski Obrońcy.")
        step_card3 = self.create_substep_card(
            "📥", "Pobranie konfiguracji", "Opcjonalne pobranie konfiguracji.")

        new_layout.addWidget(step_card1)
        new_layout.addWidget(step_card2)
        new_layout.addWidget(step_card3)

        new_layout.addStretch()

        panels_layout.addWidget(self.panel_new, stretch=1)

        main_layout.addLayout(panels_layout, stretch=1)

        self.panel_load.mousePressEvent = lambda e: self.select_mode("load")
        self.panel_new.mousePressEvent = lambda e: self.select_mode("new")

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

        self.confirm_button = QPushButton("✓  Zatwierdź")
        self.confirm_button.setFixedWidth(180)
        self.confirm_button.setFixedHeight(42)
        self.confirm_button.clicked.connect(self.confirm_choice)
        bottom_bar.addWidget(self.confirm_button, alignment=Qt.AlignVCenter)

        main_layout.addLayout(bottom_bar)

        self.select_mode("new")

    def update_confirm_button_state(self):
        """Checks if file has been uploaded."""
        if self.selected_mode == "load":
            has_dir = self.selected_dir_path is not None and os.path.exists(
                self.selected_dir_path)
            self.confirm_button.setEnabled(has_dir)
            if has_dir:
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

    def create_substep_card(self, icon: str, title: str, desc: str) -> QFrame:
        card = QFrame()
        card.setObjectName("SubstepCard")
        card.setStyleSheet("""
            QFrame#SubstepCard {
                background-color: #0f172a;
                border: 1px solid #1e293b;
                border-radius: 8px;
            }
        """)
        layout = QHBoxLayout(card)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(12)

        icon_lbl = QLabel(icon)
        icon_lbl.setFixedWidth(24)
        icon_lbl.setAlignment(Qt.AlignCenter)
        icon_lbl.setStyleSheet(
            "font-size: 16px; color: #94a3b8; background: transparent;")
        layout.addWidget(icon_lbl, alignment=Qt.AlignVCenter)

        txt_layout = QVBoxLayout()
        txt_layout.setSpacing(2)

        t_lbl = QLabel(title)
        t_lbl.setStyleSheet(
            "font-size: 13px; font-weight: bold; color: #FFFFFF; background: transparent;")

        d_lbl = QLabel(desc)
        d_lbl.setStyleSheet(
            "font-size: 11px; color: #cbd5e1; background: transparent;")

        txt_layout.addWidget(t_lbl)
        txt_layout.addWidget(d_lbl)

        layout.addLayout(txt_layout)
        layout.addStretch()

        return card

    def set_selected_map(self, map_name: str, map_path: str):
        """main.py method for setting a chosen map"""
        self.selected_map_name = map_name
        self.selected_map_path = map_path
        self.map_name_lbl.setText(map_name)

        self.new_desc.setText(
            f"Rozmieść obiekty na mapie {map_name} i ustaw parametry pocisków."
        )

        if map_path and os.path.exists(map_path):
            pixmap = QPixmap(map_path)
            self.map_thumb.setPixmap(pixmap)

    def select_mode(self, mode: str):
        self.selected_mode = mode

        if mode == "new":
            self.panel_new.setStyleSheet("""
                QFrame#PanelNew {
                    background-color: #172033;
                    border: 2px solid #00E5FF;
                    border-radius: 12px;
                }
            """)
            self.radio_new.setStyleSheet("""
                background-color: #00E5FF;
                border: 4px solid #172033;
                border-radius: 9px;
            """)
            self.badge_new.setVisible(True)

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

            self.panel_new.setStyleSheet("""
                QFrame#PanelNew {
                    background-color: #181e2b;
                    border: 1px solid #2d3748;
                    border-radius: 12px;
                }
            """)
            self.radio_new.setStyleSheet("""
                background-color: transparent;
                border: 2px solid #64748b;
                border-radius: 9px;
            """)
            self.badge_new.setVisible(False)

        self.update_confirm_button_state()

    def browse_csv_directory(self):
        data_dir = os.path.join(self.base_dir, "Data")
        selected_dir = QFileDialog.getExistingDirectory(
            self, "Wybierz folder z plikami CSV", data_dir)

        if selected_dir:
            is_valid, error_msg = validate_config_directory(selected_dir)

            if not is_valid:
                self.selected_dir_path = None
                self.file_status_lbl.setText(
                    "Błąd walidacji danych - wybierz poprawny zestaw")
                self.file_status_lbl.setStyleSheet(
                    "font-size: 12px; font-weight: bold; color: #EF4444; background: transparent;")
                self.update_confirm_button_state()
                QMessageBox.warning(
                    self,
                    "Błąd wczytywania danych",
                    error_msg
                )
            else:
                self.selected_dir_path = selected_dir
                self.file_status_lbl.setText(
                    f"✓ Załadowano folder: {selected_dir}")
                self.file_status_lbl.setStyleSheet(
                    "font-size: 12px; font-weight: bold; color: #10B981; background: transparent;")
                self.select_mode("load")

    def confirm_choice(self):
        if self.selected_mode == "new":
            self.create_new_signal.emit()
        else:
            if self.selected_dir_path and os.path.exists(self.selected_dir_path):
                self.load_existing_signal.emit(self.selected_dir_path)
            else:
                QMessageBox.warning(
                    self, "Wybierz zestaw", "Przed zatwierdzeniem wskaż folder z plikami CSV przyciskiem 'Wybierz folder'.")

    def on_back_clicked(self):
        self.back_requested.emit()