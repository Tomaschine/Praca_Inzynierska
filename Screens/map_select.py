import os
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QFrame, QGraphicsDropShadowEffect, QSizePolicy
)
from PySide6.QtGui import QPixmap, QColor
from PySide6.QtCore import Qt, Signal


class MapCard(QFrame):
    """Map picture for picking"""

    clicked = Signal(str, str)

    def __init__(self, title: str, image_path: str, parent=None):
        super().__init__(parent)
        self.title = title
        self.image_path = image_path
        self.is_selected = False

        self.setObjectName("MapCard")
        self.setMinimumSize(300, 220)
        self.setMaximumSize(600, 320)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.setCursor(Qt.PointingHandCursor)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(8)

        self.image_label = QLabel()
        self.image_label.setAlignment(Qt.AlignCenter)
        self.image_label.setScaledContents(True)
        self.image_label.setSizePolicy(
            QSizePolicy.Ignored, QSizePolicy.Expanding)
        self.image_label.setMinimumHeight(130)
        self.image_label.setStyleSheet(
            "border-radius: 6px; background-color: #0f172a;")

        if os.path.exists(self.image_path):
            pixmap = QPixmap(self.image_path)
            self.image_label.setPixmap(pixmap)
        else:
            self.image_label.setText("Brak podglądu mapy")
            self.image_label.setStyleSheet(
                "background-color: #0f172a; color: #94a3b8; border-radius: 6px; font-weight: bold;")

        layout.addWidget(self.image_label)

        header_row = QHBoxLayout()
        header_row.setSpacing(8)
        header_row.setContentsMargins(0, 4, 0, 0)

        self.radio_indicator = QLabel()
        self.radio_indicator.setFixedSize(16, 16)

        self.title_label = QLabel(title)
        self.title_label.setStyleSheet(
            "font-size: 16px; font-weight: bold; color: #FFFFFF; background: transparent;")

        self.badge_label = QLabel("Wybrana")
        self.badge_label.setFixedHeight(22)
        self.badge_label.setStyleSheet("""
            QLabel {
                background-color: #083344;
                color: #00E5FF;
                font-size: 11px;
                font-weight: bold;
                padding: 2px 8px;
                border-radius: 4px;
                border: 1px solid #0891b2;
            }
        """)
        self.badge_label.setVisible(False)

        header_row.addWidget(self.radio_indicator, alignment=Qt.AlignVCenter)
        header_row.addWidget(self.title_label, alignment=Qt.AlignVCenter)
        header_row.addStretch()
        header_row.addWidget(self.badge_label, alignment=Qt.AlignVCenter)

        layout.addLayout(header_row)

        self.shadow = QGraphicsDropShadowEffect(self)
        self.shadow.setBlurRadius(20)
        self.shadow.setColor(QColor(0, 229, 255, 180))
        self.shadow.setOffset(0, 0)
        self.shadow.setEnabled(False)
        self.setGraphicsEffect(self.shadow)

        self.set_selected(False)

    def set_selected(self, selected: bool):
        self.is_selected = selected
        if selected:
            self.setStyleSheet("""
                QFrame#MapCard {
                    background-color: #172033;
                    border: 2px solid #00E5FF;
                    border-radius: 10px;
                }
            """)
            self.radio_indicator.setStyleSheet("""
                background-color: #00E5FF;
                border: 4px solid #172033;
                border-radius: 8px;
            """)
            self.badge_label.setVisible(True)
            self.shadow.setEnabled(True)
        else:
            self.setStyleSheet("""
                QFrame#MapCard {
                    background-color: #181e2b;
                    border: 1px solid #2d3748;
                    border-radius: 10px;
                }
                QFrame#MapCard:hover {
                    border: 1px solid #475569;
                    background-color: #1e293b;
                }
            """)
            self.radio_indicator.setStyleSheet("""
                background-color: transparent;
                border: 2px solid #64748b;
                border-radius: 8px;
            """)
            self.badge_label.setVisible(False)
            self.shadow.setEnabled(False)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.clicked.emit(self.title, self.image_path)
        super().mousePressEvent(event)


class Screen1MapSelect(QWidget):
    """Screen where user can pick the map"""

    map_selected = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)

        self.base_dir = os.path.dirname(
            os.path.dirname(os.path.abspath(__file__)))
        self.selected_map_path = None
        self.selected_map_title = "Brak wyboru"

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(30, 20, 30, 20)
        main_layout.setSpacing(16)

        # Step Bar ------------------------------------------------------------

        nav_bar = QHBoxLayout()
        nav_bar.addStretch()

        steps_layout = QHBoxLayout()
        steps_layout.setSpacing(12)

        step_style_inactive = "font-size: 13px; font-weight: 500; color: #94a3b8; padding: 4px 6px;"
        step_style_active = "font-size: 13px; font-weight: bold; color: #0f172a; background-color: #00E5FF; padding: 4px 12px; border-radius: 6px;"

        step1 = QLabel("1  Mapa >")
        step1.setFixedHeight(28)
        step1.setStyleSheet(step_style_active)

        step2 = QLabel("2  Konfiguracja >")
        step2.setFixedHeight(28)
        step2.setStyleSheet(step_style_inactive)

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

        # Main part -----------------------------------------------------------

        header_layout = QVBoxLayout()
        header_layout.setSpacing(4)

        title_label = QLabel("Wybór mapy")
        title_label.setStyleSheet(
            "font-size: 26px; font-weight: bold; color: #FFFFFF;")

        subtitle_label = QLabel(
            "Wybierz jeden z trzech obszarów. Na wybranej mapie przygotujesz konfigurację scenariusza.")
        subtitle_label.setStyleSheet("font-size: 14px; color: #cbd5e1;")

        header_layout.addWidget(title_label)
        header_layout.addWidget(subtitle_label)

        main_layout.addLayout(header_layout)

        main_layout.addStretch(1)

        cards_layout = QHBoxLayout()
        cards_layout.setSpacing(20)

        icons_dir = os.path.join(self.base_dir, "Icons_Map")
        self.maps_data = [
            ("Zatoka Perska", os.path.join(icons_dir, "map6_1350_700.png")),
            ("Cieśnina Gibraltarska", os.path.join(icons_dir, "map7_1350_700.png")),
            ("Wyżyna Abisyńska", os.path.join(icons_dir, "map8_1350_700.png")),
        ]

        self.cards = []
        for title, path in self.maps_data:
            card = MapCard(title, path)
            card.clicked.connect(self.on_card_clicked)
            cards_layout.addWidget(card, stretch=1)
            self.cards.append(card)

        main_layout.addLayout(cards_layout)

        main_layout.addStretch(2)

        # Bottom part ---------------------------------------------------------

        bottom_bar = QHBoxLayout()
        bottom_bar.addStretch()

        self.confirm_button = QPushButton("✓  Zatwierdź")
        self.confirm_button.setFixedWidth(180)
        self.confirm_button.setFixedHeight(42)
        self.confirm_button.setCursor(Qt.PointingHandCursor)
        self.confirm_button.setEnabled(False)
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
            QPushButton:disabled {
                background-color: #1e293b;
                color: #64748b;
            }
        """)
        self.confirm_button.clicked.connect(self.confirm_selection)
        bottom_bar.addWidget(self.confirm_button, alignment=Qt.AlignVCenter)

        main_layout.addLayout(bottom_bar)

        if self.cards:
            self.on_card_clicked(self.maps_data[0][0], self.maps_data[0][1])

    def on_card_clicked(self, title: str, selected_path: str):
        self.selected_map_title = title
        self.selected_map_path = selected_path

        for card in self.cards:
            if card.image_path == selected_path:
                card.set_selected(True)
            else:
                card.set_selected(False)

        self.confirm_button.setEnabled(True)

    def confirm_selection(self):
        if self.selected_map_path:
            self.map_selected.emit(self.selected_map_path)