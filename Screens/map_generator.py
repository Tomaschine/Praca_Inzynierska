import os
import csv
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel,
    QGraphicsView, QGraphicsScene, QGraphicsItem, QGraphicsItemGroup,
    QGraphicsEllipseItem, QGraphicsPixmapItem, QMessageBox, QDialog,
    QSpinBox, QDoubleSpinBox, QFrame, QScrollArea
)
from PySide6.QtGui import QPixmap, QPen, QBrush, QColor, QPainterPath
from PySide6.QtCore import Qt, Signal, QPointF
from math import sqrt, sin, cos, asin, radians


def range_for_alpha(alpha_rad: float, v_cruise: float, a: float) -> float:
    """Computes ballistic missile range."""
    g = 35.316

    cos_a = cos(alpha_rad)
    sin_a = sin(alpha_rad)

    k = g / a
    if sin_a <= k:
        return 0.0

    return (v_cruise**2 / g) * cos_a * (sin_a - 0.5 * k + sqrt(sin_a**2 - k * sin_a))


def compute_ballistic_range(v_cruise: float, a: float) -> float:
    """Computes maximum ballistic missile range with Golden-section search."""
    g = 35.316
    accuracy = 1e-5

    if a <= g:
        return 0.0

    min_sin = g / a
    alpha_min = asin(min_sin) + 1e-4
    alpha_max = radians(85.0)

    if alpha_min >= alpha_max:
        return 0.0

    phi = (sqrt(5) - 1) / 2

    low = alpha_min
    high = alpha_max

    c = high - phi * (high - low)
    d = low + phi * (high - low)

    range_c = range_for_alpha(c, v_cruise, a)
    range_d = range_for_alpha(d, v_cruise, a)

    while (high - low) > accuracy:
        if range_c < range_d:
            low = c
            c = d
            range_c = range_d
            d = low + phi * (high - low)
            range_d = range_for_alpha(d, v_cruise, a)
        else:
            high = d
            d = c
            range_d = range_c
            c = high - phi * (high - low)
            range_c = range_for_alpha(c, v_cruise, a)
    opt_alpha = (low + high) / 2

    return range_for_alpha(opt_alpha, v_cruise, a)


class TargetValueDialog(QDialog):
    """Window for setting target value"""

    def __init__(self, default_value=1000, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Wartość celu")
        self.resize(400, 220)
        self.setStyleSheet("background-color: #181e2b; color: #FFFFFF;")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 18, 20, 18)
        layout.setSpacing(14)

        title = QLabel("Określ wartość celu")
        title.setStyleSheet("font-size: 16px; font-weight: bold; color: #FFFFFF;")
        layout.addWidget(title)

        input_row = QHBoxLayout()
        self.spin_val = QSpinBox()
        self.spin_val.setRange(1000, 20000)
        self.spin_val.setSingleStep(100)
        self.spin_val.setValue(default_value)
        self.spin_val.setFixedHeight(36)
        self.spin_val.setStyleSheet("""
            QSpinBox {
                background-color: #0f172a;
                color: #FFFFFF;
                border: 1px solid #334155;
                border-radius: 6px;
                padding-left: 8px;
                padding-right: 48px;
                font-size: 14px;
                font-weight: bold;
            }
        """)

        unit_lbl = QLabel("tys. USD")
        unit_lbl.setStyleSheet("font-size: 13px; color: #00E5FF; font-weight: bold;")

        input_row.addWidget(self.spin_val, stretch=1)
        input_row.addWidget(unit_lbl)
        layout.addLayout(input_row)

        layout.addStretch()

        btn_bar = QHBoxLayout()
        self.btn_cancel = QPushButton("Anuluj")
        self.btn_cancel.setFixedHeight(36)
        self.btn_cancel.setCursor(Qt.PointingHandCursor)
        self.btn_cancel.setStyleSheet("""
            QPushButton {
                background-color: #334155; color: #FFFFFF; font-weight: bold;
                border-radius: 6px; padding: 0 16px;
            }
            QPushButton:hover { background-color: #475569; }
        """)
        self.btn_cancel.clicked.connect(self.reject)

        self.btn_ok = QPushButton("✓  Zatwierdź")
        self.btn_ok.setFixedHeight(36)
        self.btn_ok.setCursor(Qt.PointingHandCursor)
        self.btn_ok.setStyleSheet("""
            QPushButton {
                background-color: #00E5FF; color: #0f172a; font-weight: bold;
                border-radius: 6px; padding: 0 20px;
            }
            QPushButton:hover { background-color: #38bdf8; }
        """)
        self.btn_ok.clicked.connect(self.accept)

        btn_bar.addWidget(self.btn_cancel)
        btn_bar.addStretch()
        btn_bar.addWidget(self.btn_ok)
        layout.addLayout(btn_bar)

    def get_value(self) -> int:
        return self.spin_val.value()


class DefenseVisibilityDialog(QDialog):
    """Window for setting if attacker can destroy this def. battery"""

    def __init__(self, default_hidden=0, default_value=1000, default_range=120, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Parametry baterii obronnej")
        self.resize(440, 290)
        self.setStyleSheet("background-color: #181e2b; color: #FFFFFF;")

        self.chosen_hidden = default_hidden

        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 20, 22, 20)
        layout.setSpacing(12)

        val_hdr = QLabel("Wartość baterii obronnej:")
        val_hdr.setStyleSheet("font-size: 13px; font-weight: bold; color: #FFFFFF;")
        layout.addWidget(val_hdr)

        val_row = QHBoxLayout()
        self.spin_val = QSpinBox()
        self.spin_val.setRange(1000, 20000)
        self.spin_val.setSingleStep(100)
        self.spin_val.setValue(max(1000, min(20000, int(default_value))))
        self.spin_val.setFixedHeight(34)
        self.spin_val.setStyleSheet("""
            QSpinBox {
                background-color: #0f172a; color: #FFFFFF;
                border: 1px solid #334155; border-radius: 6px;
                padding-left: 8px; padding-right: 48px;
                font-size: 13px; font-weight: bold;
            }
        """)
        val_unit = QLabel("tys. USD")
        val_unit.setStyleSheet("font-size: 12px; color: #00E5FF; font-weight: bold;")
        val_row.addWidget(self.spin_val, stretch=1)
        val_row.addWidget(val_unit)
        layout.addLayout(val_row)

        range_hdr = QLabel("Zasięg baterii obronnej:")
        range_hdr.setStyleSheet("font-size: 13px; font-weight: bold; color: #FFFFFF;")
        layout.addWidget(range_hdr)

        range_row = QHBoxLayout()
        self.spin_range = QSpinBox()
        self.spin_range.setRange(100, 200)
        self.spin_range.setSingleStep(5)
        clamped_range = max(100, min(200, int(default_range)))
        self.spin_range.setValue(clamped_range)
        self.spin_range.setFixedHeight(34)
        self.spin_range.setStyleSheet("""
            QSpinBox {
                background-color: #0f172a; color: #FFFFFF;
                border: 1px solid #334155; border-radius: 6px;
                padding-left: 8px; padding-right: 48px;
                font-size: 13px; font-weight: bold;
            }
        """)
        range_unit = QLabel("km")
        range_unit.setStyleSheet("font-size: 12px; color: #00E5FF; font-weight: bold;")
        range_row.addWidget(self.spin_range, stretch=1)
        range_row.addWidget(range_unit)
        layout.addLayout(range_row)

        q_title = QLabel("Czy atakujący mogą zniszczyć tą baterię obronną?")
        q_title.setWordWrap(True)
        q_title.setStyleSheet("font-size: 13px; font-weight: bold; color: #FFFFFF; margin-top: 4px;")
        layout.addWidget(q_title)

        layout.addStretch()

        btn_bar = QHBoxLayout()
        btn_bar.setSpacing(10)

        self.btn_cancel = QPushButton("Anuluj")
        self.btn_cancel.setFixedHeight(36)
        self.btn_cancel.setCursor(Qt.PointingHandCursor)
        self.btn_cancel.setStyleSheet("""
            QPushButton {
                background-color: #334155; color: #FFFFFF; font-weight: bold;
                border-radius: 6px; padding: 0 16px;
            }
            QPushButton:hover { background-color: #475569; }
        """)
        self.btn_cancel.clicked.connect(self.reject)

        self.btn_no = QPushButton("Nie")
        self.btn_no.setFixedHeight(36)
        self.btn_no.setCursor(Qt.PointingHandCursor)
        self.btn_no.setStyleSheet("""
            QPushButton {
                background-color: #1e293b; color: #FFFFFF; font-weight: bold;
                border: 1px solid #334155; border-radius: 6px; padding: 0 22px;
            }
            QPushButton:hover { background-color: #334155; }
        """)
        self.btn_no.clicked.connect(self.on_no_clicked)

        self.btn_yes = QPushButton("Tak")
        self.btn_yes.setFixedHeight(36)
        self.btn_yes.setCursor(Qt.PointingHandCursor)
        self.btn_yes.setStyleSheet("""
            QPushButton {
                background-color: #00E5FF; color: #0f172a; font-weight: bold;
                border-radius: 6px; padding: 0 22px;
            }
            QPushButton:hover { background-color: #38bdf8; }
        """)
        self.btn_yes.clicked.connect(self.on_yes_clicked)

        btn_bar.addWidget(self.btn_cancel)
        btn_bar.addStretch()
        btn_bar.addWidget(self.btn_no)
        btn_bar.addWidget(self.btn_yes)

        layout.addLayout(btn_bar)

    def on_yes_clicked(self):
        self.chosen_hidden = 0
        self.accept()

    def on_no_clicked(self):
        self.chosen_hidden = 1
        self.accept()

    def get_hidden(self) -> int:
        return self.chosen_hidden

    def get_value(self) -> int:
        return self.spin_val.value()

    def get_range(self) -> int:
        return self.spin_range.value()


class MissileParamsDialog(QDialog):
    """Window with missiles' parameters"""

    DEFAULT_PARAMS = {
        "shahed": {"speed": 10, "acc": 9, "cost": 500, "eff": 2, "amount": 40},
        "balistic": {"speed": 200, "acc": 288, "cost": 3, "eff": 4, "amount": 20},
        "defense": {"speed": 50, "cost": 1000, "cooldown": 15, "reload_time": 15, "ammo": 40}
    }

    def __init__(self, current_params=None, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Edycja Parametrów Pocisków")
        self.resize(780, 530)
        self.setMinimumWidth(680)
        self.setStyleSheet("background-color: #181e2b; color: #FFFFFF;")

        self.params = current_params if current_params else self.DEFAULT_PARAMS.copy()

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(14)

        hdr_layout = QVBoxLayout()
        hdr_layout.setSpacing(2)

        title = QLabel("Edycja parametrów pocisków")
        title.setStyleSheet("font-size: 20px; font-weight: bold; color: #FFFFFF;")

        hdr_layout.addWidget(title)
        layout.addLayout(hdr_layout)

        cards_layout = QHBoxLayout()
        cards_layout.setSpacing(14)

        sh = self.params.get("shahed", self.DEFAULT_PARAMS["shahed"])
        card1, sp1, _ = self.create_param_card(
            "Dron Bojowy", [
                ("Prędkość przelotowa", round(sh["speed"] * 60, 2), "km/h", 300.0, 1200.0),
                ("Koszt", sh["cost"], "tys. USD", 50, 1000),
                ("Maks. liczba efektorów", sh["eff"], "szt.", 1, 5),
                ("Liczba dronów", sh.get("amount", 48), "szt.", 0, 100)
            ], None
        )
        self.shahed_speed, self.shahed_cost, self.shahed_eff, self.shahed_amount = sp1

        ba = self.params.get("balistic", self.DEFAULT_PARAMS["balistic"])
        card2, sp2, self.bal_range_label = self.create_param_card(
            "Pocisk Balistyczny", [
                ("Prędkość przelotowa", round(ba["speed"] * 60, 2), "km/h", 12000.0, 18000.0),
                ("Przyspieszenie", round(ba["acc"] / 3.6, 2), "m/s²", 77.78, 111.11),
                ("Koszt", ba["cost"], "mln USD", 1, 5),
                ("Maks. liczba efektorów", ba["eff"], "szt.", 1, 5),
                ("Liczba rakiet", ba.get("amount", 20), "szt.", 0, 100)
            ], "Zasięg pocisku: 0 km"
        )
        self.bal_speed, self.bal_acc, self.bal_cost, self.bal_eff, self.bal_amount = sp2

        df = self.params.get("defense", self.DEFAULT_PARAMS["defense"])
        card3, sp3, _ = self.create_param_card(
            "Pocisk Obrony", [
                ("Maks. prędkość", round(df["speed"] * 60, 2), "km/h", 900.0, 3000.0),
                ("Wartość", df["cost"], "tys. USD", 500, 3000),
                ("Czas odnowienia", int(df["cooldown"]), "sekund", 15, 60),
                ("Czas przeładowania", int(df.get("reload_time", 10)), "min", 5, 15),
                ("Amunicja obrońcy", df.get("ammo", 40), "szt.", 0, 100)
            ], None
        )
        self.def_speed, self.def_cost, self.def_cooldown, self.def_reload, self.def_ammo = sp3

        cards_layout.addWidget(card1)
        cards_layout.addWidget(card2)
        cards_layout.addWidget(card3)

        layout.addLayout(cards_layout)

        self.bal_speed.valueChanged.connect(self.update_ballistic_range_label)
        self.bal_acc.valueChanged.connect(self.update_ballistic_range_label)
        self.update_ballistic_range_label()

        btn_bar = QHBoxLayout()

        self.btn_reset = QPushButton("🔄  Przywróć Domyślne")
        self.btn_reset.setFixedHeight(38)
        self.btn_reset.setCursor(Qt.PointingHandCursor)
        self.btn_reset.setStyleSheet("""
            QPushButton {
                background-color: #1e293b; color: #FFFFFF; font-weight: bold;
                border: 1px solid #334155; border-radius: 6px; padding: 0 14px;
            }
            QPushButton:hover { background-color: #334155; }
        """)
        self.btn_reset.clicked.connect(self.restore_defaults)

        self.btn_cancel = QPushButton("Anuluj")
        self.btn_cancel.setFixedHeight(38)
        self.btn_cancel.setCursor(Qt.PointingHandCursor)
        self.btn_cancel.setStyleSheet("""
            QPushButton {
                background-color: #334155; color: #FFFFFF; font-weight: bold;
                border-radius: 6px; padding: 0 16px;
            }
            QPushButton:hover { background-color: #475569; }
        """)

        self.btn_save = QPushButton("✓  Zatwierdź")
        self.btn_save.setFixedHeight(38)
        self.btn_save.setCursor(Qt.PointingHandCursor)
        self.btn_save.setStyleSheet("""
            QPushButton {
                background-color: #00E5FF; color: #0f172a; font-weight: bold;
                border-radius: 6px; padding: 0 20px;
            }
            QPushButton:hover { background-color: #38bdf8; }
        """)

        btn_bar.addWidget(self.btn_reset)
        btn_bar.addStretch()
        btn_bar.addWidget(self.btn_cancel)
        btn_bar.addWidget(self.btn_save)

        layout.addLayout(btn_bar)

        self.btn_cancel.clicked.connect(self.reject)
        self.btn_save.clicked.connect(self.accept)

    def create_param_card(self, title: str, fields: list, footer: str):
        card = QFrame()
        card.setStyleSheet("""
            QFrame {
                background-color: #0f172a;
                border: 1px solid #1e293b;
                border-radius: 8px;
            }
        """)
        layout = QVBoxLayout(card)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(8)

        lbl_title = QLabel(title)
        lbl_title.setStyleSheet("font-size: 14px; font-weight: bold; color: #FFFFFF; background: transparent;")
        layout.addWidget(lbl_title)

        spinboxes = []
        for name, val, unit, min_v, max_v in fields:
            f_lbl = QLabel(name)
            f_lbl.setStyleSheet("font-size: 11px; color: #94a3b8; background: transparent;")
            layout.addWidget(f_lbl)

            row = QHBoxLayout()
            if unit in ("km/h", "m/s²"):
                spin = QDoubleSpinBox()
                spin.setRange(float(min_v), float(max_v))
                spin.setDecimals(2)
                spin.setSingleStep(1.0)
                spin.setValue(max(float(min_v), min(float(max_v), float(val))))
            else:
                spin = QSpinBox()
                spin.setRange(int(min_v), int(max_v))
                spin.setValue(max(int(min_v), min(int(max_v), int(val))))

            spin.setFixedHeight(30)
            spin.setStyleSheet("""
                QSpinBox, QDoubleSpinBox {
                    background-color: #181e2b;
                    color: #FFFFFF;
                    border: 1px solid #334155;
                    border-radius: 4px;
                    padding-left: 6px;
                    padding-right: 48px;
                }
            """)
            u_lbl = QLabel(unit)
            u_lbl.setStyleSheet("font-size: 11px; color: #cbd5e1; background: transparent;")

            row.addWidget(spin)
            row.addWidget(u_lbl)
            layout.addLayout(row)
            spinboxes.append(spin)

        layout.addStretch()

        foot_lbl = None
        if footer:
            foot_lbl = QLabel(footer)
            foot_lbl.setStyleSheet("font-size: 10px; color: #10B981; background: transparent;")
            layout.addWidget(foot_lbl)

        return card, spinboxes, foot_lbl

    def restore_defaults(self):
        sh = self.DEFAULT_PARAMS["shahed"]
        self.shahed_speed.setValue(round(sh["speed"] * 60, 2))
        self.shahed_cost.setValue(sh["cost"])
        self.shahed_eff.setValue(sh["eff"])
        self.shahed_amount.setValue(sh["amount"])

        ba = self.DEFAULT_PARAMS["balistic"]
        self.bal_speed.setValue(round(ba["speed"] * 60, 2))
        self.bal_acc.setValue(round(ba["acc"] / 3.6, 2))
        self.bal_cost.setValue(ba["cost"])
        self.bal_eff.setValue(ba["eff"])
        self.bal_amount.setValue(ba["amount"])

        df = self.DEFAULT_PARAMS["defense"]
        self.def_speed.setValue(round(df["speed"] * 60, 2))
        self.def_cost.setValue(df["cost"])
        self.def_cooldown.setValue(int(df["cooldown"]))
        self.def_reload.setValue(int(df["reload_time"]))
        self.def_ammo.setValue(df["ammo"])

        self.update_ballistic_range_label()

    def get_params(self) -> dict:
        return {
            "shahed": {
                "speed": round(self.shahed_speed.value() / 60, 2),
                "cost": int(self.shahed_cost.value()),
                "eff": int(self.shahed_eff.value()),
                "amount": int(self.shahed_amount.value())
            },
            "balistic": {
                "speed": round(self.bal_speed.value() / 60, 2),
                "acc": round(self.bal_acc.value() * 3.6, 2),
                "cost": int(self.bal_cost.value()),
                "eff": int(self.bal_eff.value()),
                "amount": int(self.bal_amount.value())
            },
            "defense": {
                "speed": round(self.def_speed.value() / 60, 2),
                "cost": int(self.def_cost.value()),
                "cooldown": int(self.def_cooldown.value()),
                "reload_time": int(self.def_reload.value()),
                "ammo": int(self.def_ammo.value())
            }
        }

    def update_ballistic_range_label(self):
        """Actualizes ballistic missiles range label."""
        v_cruise = self.bal_speed.value() / 60.0
        a = self.bal_acc.value() * 3.6
        max_r = compute_ballistic_range(v_cruise, a)
        self.bal_range_label.setText(f"Zasięg pocisku: {round(max_r, 2)} km")


class ConfirmConfigDialog(QDialog):
    def __init__(self, map_name: str, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Zatwierdzenie konfiguracji")
        self.resize(540, 320)
        self.setStyleSheet("background-color: #181e2b; color: #FFFFFF;")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(16)

        hdr_row = QHBoxLayout()
        icon_lbl = QLabel("📥")
        icon_lbl.setStyleSheet("font-size: 24px; background: transparent;")

        title = QLabel("Zatwierdzenie konfiguracji")
        title.setStyleSheet(
            "font-size: 18px; font-weight: bold; color: #FFFFFF; background: transparent;")

        badge = QLabel("Gotowa")
        badge.setStyleSheet(
            "background-color: #083344; color: #00E5FF; font-size: 11px; font-weight: bold; padding: 2px 8px; border-radius: 4px; border: 1px solid #0891b2;")

        hdr_row.addWidget(icon_lbl)
        hdr_row.addWidget(title)
        hdr_row.addStretch()
        hdr_row.addWidget(badge)
        layout.addLayout(hdr_row)

        q_title = QLabel("Czy chcesz pobrać stworzoną konfigurację?")
        q_title.setStyleSheet(
            "font-size: 16px; font-weight: bold; color: #FFFFFF;")
        layout.addWidget(q_title)

        desc = QLabel(
            "Tak - pobierz konfigurację i kontynuuj.\n"
            "Nie - kontynuuj bez pobierania.\n"
            "Cofnij - wróć do edycji konfiguracji."
        )
        desc.setWordWrap(True)
        desc.setStyleSheet(
            "font-size: 12px; color: #cbd5e1; line-height: 1.4;")
        layout.addWidget(desc)

        layout.addStretch()

        btn_bar = QHBoxLayout()

        self.btn_cancel = QPushButton("Cofnij")
        self.btn_cancel.setFixedHeight(38)
        self.btn_cancel.setFixedWidth(90)
        self.btn_cancel.setCursor(Qt.PointingHandCursor)
        self.btn_cancel.setStyleSheet("""
            QPushButton {
                background-color: #334155; color: #FFFFFF; font-weight: bold;
                border-radius: 6px;
            }
            QPushButton:hover { background-color: #475569; }
        """)

        self.btn_no = QPushButton("Nie")
        self.btn_no.setFixedHeight(38)
        self.btn_no.setFixedWidth(90)
        self.btn_no.setCursor(Qt.PointingHandCursor)
        self.btn_no.setStyleSheet("""
            QPushButton {
                background-color: #334155; color: #FFFFFF; font-weight: bold;
                border-radius: 6px;
            }
            QPushButton:hover { background-color: #475569; }
        """)

        self.btn_yes = QPushButton("✓  Tak")
        self.btn_yes.setFixedHeight(38)
        self.btn_yes.setFixedWidth(110)
        self.btn_yes.setCursor(Qt.PointingHandCursor)
        self.btn_yes.setStyleSheet("""
            QPushButton {
                background-color: #00E5FF; color: #0f172a; font-weight: bold;
                border-radius: 6px;
            }
            QPushButton:hover { background-color: #38bdf8; }
        """)

        btn_bar.addWidget(self.btn_cancel)
        btn_bar.addStretch()
        btn_bar.addWidget(self.btn_no)
        btn_bar.addWidget(self.btn_yes)

        layout.addLayout(btn_bar)

        self.choice = None

        self.btn_cancel.clicked.connect(self.reject)
        self.btn_no.clicked.connect(self.on_no)
        self.btn_yes.clicked.connect(self.on_yes)

    def on_no(self):
        self.choice = "no"
        self.accept()

    def on_yes(self):
        self.choice = "yes"
        self.accept()


class MapObjectItem(QGraphicsItemGroup):
    def __init__(self, obj_type, data, parent_screen):
        super().__init__()
        self.obj_type = obj_type
        self.obj_data = data
        self.generator_screen = parent_screen

        self.setFlags(
            QGraphicsItem.ItemIsMovable |
            QGraphicsItem.ItemIsSelectable |
            QGraphicsItem.ItemSendsGeometryChanges
        )

        self.setup_visuals()

    def shape(self):
        path = QPainterPath()
        path.addRect(-16, -16, 32, 32)
        return path

    def setup_visuals(self):
        curr_pos = QPointF(self.pos())
        if curr_pos.x() == 0 and curr_pos.y() == 0 and 'x' in self.obj_data and 'y' in self.obj_data:
            curr_pos = QPointF(self.obj_data['x'], self.obj_data['y'])

        self.setPos(0, 0)
        for child in list(self.childItems()):
            scene = child.scene()
            self.removeFromGroup(child)
            if scene:
                scene.removeItem(child)

        icon_path = self.obj_data.get('icon_path', '')

        if self.obj_type == 'target':
            pix = QPixmap(icon_path).scaled(
                26, 26, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            icon_item = QGraphicsPixmapItem(pix)
            icon_item.setPos(-16, -16)
            self.addToGroup(icon_item)

        elif self.obj_type == 'defense':
            pix = QPixmap(icon_path).scaled(
                34, 34, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            icon_item = QGraphicsPixmapItem(pix)
            icon_item.setPos(-16, -16)
            range_radius = self.obj_data.get('range', 80)
            range_circle = QGraphicsEllipseItem(
                -range_radius, -range_radius, range_radius * 2, range_radius * 2)
            range_circle.setBrush(QBrush(QColor(59, 130, 246, 30)))
            range_circle.setPen(
                QPen(QColor(59, 130, 246, 180), 1, Qt.DashLine))
            range_circle.setAcceptedMouseButtons(Qt.NoButton)
            range_circle.setData(0, "range_circle")
            self.addToGroup(range_circle)

            self.addToGroup(icon_item)

        elif self.obj_type == 'launcher':
            pix = QPixmap(icon_path).scaled(
                26, 26, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            icon_item = QGraphicsPixmapItem(pix)
            icon_item.setPos(-16, -16)
            self.addToGroup(icon_item)

        self.setPos(curr_pos)

    def itemChange(self, change, value):
        if change == QGraphicsItem.ItemPositionHasChanged:
            self.obj_data['x'] = round(value.x(), 2)
            self.obj_data['y'] = round(value.y(), 2)
        return super().itemChange(change, value)


class GeneratorGraphicsView(QGraphicsView):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.generator_screen = None
        self.setMouseTracking(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setStyleSheet(
            "border: 2px solid #2d3748; border-radius: 10px; background-color: #0f172a;")

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if self.scene():
            self.fitInView(self.scene().sceneRect(), Qt.IgnoreAspectRatio)

    def showEvent(self, event):
        super().showEvent(event)
        if self.scene():
            self.fitInView(self.scene().sceneRect(), Qt.IgnoreAspectRatio)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton and self.generator_screen:
            scene_pos = self.mapToScene(event.pos())
            items = self.scene().items(scene_pos)

            top_item = None
            for item in items:
                if item.data(0) != "range_circle":
                    top_item = item
                    break

            if top_item is None or top_item == self.generator_screen.map_pixmap_item:
                x = round(scene_pos.x(), 2)
                y = round(scene_pos.y(), 2)
                self.generator_screen.handle_map_click(x, y)

        super().mousePressEvent(event)

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Delete and self.generator_screen:
            for item in self.scene().selectedItems():
                if isinstance(item, MapObjectItem):
                    self.generator_screen.remove_object(item)
        super().keyPressEvent(event)


class Screen3Generator(QWidget):
    config_finished_signal = Signal(str)
    back_requested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)

        self.base_dir = os.path.dirname(
            os.path.dirname(os.path.abspath(__file__)))
        self.icons_dir = os.path.join(self.base_dir, "Icons_Map")
        self.selected_map_name = "Zatoka Perska"
        self.selected_map_path = None
        self.current_mode = "target_1"

        self.missile_params = MissileParamsDialog.DEFAULT_PARAMS.copy()
        self.objects = []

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

        content_layout = QHBoxLayout()
        content_layout.setSpacing(20)

        map_container = QFrame()
        map_container.setObjectName("MapContainer")
        map_container.setStyleSheet(
            "QFrame#MapContainer { background-color: transparent; }")
        map_container_layout = QVBoxLayout(map_container)
        map_container_layout.setContentsMargins(0, 0, 0, 0)

        self.view = GeneratorGraphicsView()
        self.view.generator_screen = self
        self.scene = QGraphicsScene()
        self.view.setScene(self.scene)
        self.scene.setSceneRect(0, 0, 1350, 700)
        self.view.setScene(self.scene)

        map_container_layout.addWidget(self.view)
        content_layout.addWidget(map_container, stretch=3)

        sidebar = QFrame()
        sidebar.setObjectName("Sidebar")
        sidebar.setMinimumWidth(320)
        sidebar.setMaximumWidth(420)
        sidebar.setStyleSheet("""
            QFrame#Sidebar {
                background-color: #181e2b;
                border: 1px solid #2d3748;
                border-radius: 12px;
            }
        """)
        sidebar_layout = QVBoxLayout(sidebar)
        sidebar_layout.setContentsMargins(12, 12, 12, 12)
        sidebar_layout.setSpacing(8)

        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setFrameShape(QFrame.NoFrame)
        scroll_area.setStyleSheet("background: transparent; border: none;")

        scroll_content = QWidget()
        scroll_content.setStyleSheet("background: transparent;")
        scroll_layout = QVBoxLayout(scroll_content)
        scroll_layout.setContentsMargins(0, 0, 4, 0)
        scroll_layout.setSpacing(10)

        sb_hdr_row = QHBoxLayout()
        sb_cat = QLabel("KONFIGURACJA WŁASNA")
        sb_cat.setStyleSheet("font-size: 11px; font-weight: bold; color: #94a3b8; background: transparent;")

        sb_hdr_row.addWidget(sb_cat)
        sb_hdr_row.addStretch()
        scroll_layout.addLayout(sb_hdr_row)

        sb_title = QLabel("Rozmieszczenie obiektów")
        sb_title.setStyleSheet("font-size: 18px; font-weight: bold; color: #FFFFFF; background: transparent;")
        scroll_layout.addWidget(sb_title)

        targets_hdr = QLabel("Cele")
        targets_hdr.setStyleSheet("font-size: 12px; font-weight: bold; color: #FFFFFF; background: transparent;")
        scroll_layout.addWidget(targets_hdr)

        targets_grid = QHBoxLayout()
        targets_grid.setSpacing(6)

        t1_path = os.path.join(self.icons_dir, "cel1.png")
        t2_path = os.path.join(self.icons_dir, "cel2.png")
        t3_path = os.path.join(self.icons_dir, "cel3.png")
        t4_path = os.path.join(self.icons_dir, "cel4.png")
        def_path = os.path.join(self.icons_dir, "wyrzutnia_obrona.png")
        atk_path = os.path.join(self.icons_dir, "wyrzutnia_atak_prawo.png")

        self.btn_t1 = self.create_palette_card("Fabryka", t1_path, "target_1")
        self.btn_t2 = self.create_palette_card("Elektrownia", t2_path, "target_2")
        self.btn_t3 = self.create_palette_card("Port", t3_path, "target_3")
        self.btn_t4 = self.create_palette_card("Okręt", t4_path, "target_4")

        targets_grid.addWidget(self.btn_t1)
        targets_grid.addWidget(self.btn_t2)
        targets_grid.addWidget(self.btn_t3)
        targets_grid.addWidget(self.btn_t4)
        scroll_layout.addLayout(targets_grid)

        def_hdr = QLabel("Baterie obrony")
        def_hdr.setStyleSheet("font-size: 12px; font-weight: bold; color: #FFFFFF; background: transparent;")
        scroll_layout.addWidget(def_hdr)

        self.card_def = self.create_wide_palette_card("Bateria obronna", def_path, "defense")
        scroll_layout.addWidget(self.card_def)

        atk_hdr = QLabel("Wyrzutnie atakującego")
        atk_hdr.setStyleSheet("font-size: 12px; font-weight: bold; color: #FFFFFF; background: transparent;")
        scroll_layout.addWidget(atk_hdr)

        self.card_atk = self.create_wide_palette_card("Wyrzutnia atakującego", atk_path, "launcher")
        scroll_layout.addWidget(self.card_atk)

        self.btn_params = QPushButton("Edycja parametrów pocisków")
        self.btn_params.setFixedHeight(36)
        self.btn_params.setCursor(Qt.PointingHandCursor)
        self.btn_params.setStyleSheet("""
            QPushButton {
                background-color: #0f172a;
                color: #FFFFFF;
                font-size: 12px;
                font-weight: bold;
                border: 1px solid #334155;
                border-radius: 6px;
            }
            QPushButton:hover {
                background-color: #1e293b;
                border: 1px solid #00E5FF;
            }
        """)
        self.btn_params.clicked.connect(self.open_missile_params)
        scroll_layout.addWidget(self.btn_params)

        summary_box = QFrame()
        summary_box.setObjectName("SummaryBox")
        summary_box.setStyleSheet("""
            QFrame#SummaryBox {
                background-color: #0f172a;
                border: 1px solid #1e293b;
                border-radius: 8px;
                padding: 8px;
            }
        """)
        sum_layout = QVBoxLayout(summary_box)
        sum_layout.setSpacing(4)

        sum_title = QLabel("PODSUMOWANIE KONFIGURACJI")
        sum_title.setStyleSheet("font-size: 10px; font-weight: bold; color: #94a3b8; background: transparent;")
        sum_layout.addWidget(sum_title)

        cnt_layout = QHBoxLayout()

        col1 = QVBoxLayout()
        l1 = QLabel("Cele")
        l1.setStyleSheet("font-size: 10px; color: #cbd5e1; background: transparent;")
        self.cnt_targets_lbl = QLabel("0")
        self.cnt_targets_lbl.setStyleSheet("font-size: 18px; font-weight: bold; color: #FFFFFF; background: transparent;")
        col1.addWidget(l1)
        col1.addWidget(self.cnt_targets_lbl)

        col2 = QVBoxLayout()
        l2 = QLabel("Baterie obrony")
        l2.setStyleSheet("font-size: 10px; color: #cbd5e1; background: transparent;")
        self.cnt_defenses_lbl = QLabel("0")
        self.cnt_defenses_lbl.setStyleSheet("font-size: 18px; font-weight: bold; color: #FFFFFF; background: transparent;")
        col2.addWidget(l2)
        col2.addWidget(self.cnt_defenses_lbl)

        col3 = QVBoxLayout()
        l3 = QLabel("Wyrzutnie atakującego")
        l3.setStyleSheet("font-size: 10px; color: #cbd5e1; background: transparent;")
        self.cnt_launchers_lbl = QLabel("0")
        self.cnt_launchers_lbl.setStyleSheet("font-size: 18px; font-weight: bold; color: #FFFFFF; background: transparent;")
        col3.addWidget(l3)
        col3.addWidget(self.cnt_launchers_lbl)

        cnt_layout.addLayout(col1)
        cnt_layout.addLayout(col2)
        cnt_layout.addLayout(col3)

        sum_layout.addLayout(cnt_layout)
        scroll_layout.addWidget(summary_box)
        scroll_layout.addStretch()

        scroll_area.setWidget(scroll_content)
        sidebar_layout.addWidget(scroll_area, stretch=1)

        content_layout.addWidget(sidebar, stretch=1)
        main_layout.addLayout(content_layout, stretch=1)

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

        self.btn_confirm = QPushButton("✓  Zatwierdź")
        self.btn_confirm.setFixedWidth(180)
        self.btn_confirm.setFixedHeight(42)
        self.btn_confirm.setCursor(Qt.PointingHandCursor)
        self.btn_confirm.setStyleSheet("""
            QPushButton {
                background-color: #00E5FF;
                color: #0f172a;
                font-size: 15px;
                font-weight: bold;
                border-radius: 8px;
            }
            QPushButton:hover { background-color: #38bdf8; }
        """)
        self.btn_confirm.clicked.connect(self.finish_configuration)
        bottom_bar.addWidget(self.btn_confirm, alignment=Qt.AlignVCenter)

        main_layout.addLayout(bottom_bar)

        self.map_pixmap_item = None
        default_map_path = os.path.join(
            self.base_dir, "Icons_Map", "map6_1350_700.png")
        self.set_map(default_map_path, "Zatoka Perska")

        self.set_mode("target_1")

    def create_palette_card(self, title: str, icon_input: str, mode_key: str) -> QFrame:
        card = QFrame()
        card.setObjectName(f"PalCard_{mode_key}")
        card.setCursor(Qt.PointingHandCursor)
        card.setFixedHeight(65)

        layout = QVBoxLayout(card)
        layout.setContentsMargins(6, 6, 6, 6)
        layout.setSpacing(2)
        layout.setAlignment(Qt.AlignCenter)

        i_lbl = QLabel()
        i_lbl.setAlignment(Qt.AlignCenter)

        if os.path.exists(icon_input):
            pix = QPixmap(icon_input).scaled(
                24, 24, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            i_lbl.setPixmap(pix)
            i_lbl.setStyleSheet("background: transparent;")
        else:
            i_lbl.setText(icon_input)
            i_lbl.setStyleSheet("font-size: 18px; background: transparent;")

        t_lbl = QLabel(title)
        t_lbl.setAlignment(Qt.AlignCenter)
        t_lbl.setStyleSheet(
            "font-size: 10px; font-weight: bold; color: #FFFFFF; background: transparent;")

        layout.addWidget(i_lbl)
        layout.addWidget(t_lbl)

        card.mousePressEvent = lambda e: self.set_mode(mode_key)
        return card

    def create_wide_palette_card(self, title: str, icon_input: str, mode_key: str) -> QFrame:
        card = QFrame()
        card.setObjectName(f"PalCard_{mode_key}")
        card.setCursor(Qt.PointingHandCursor)
        card.setFixedHeight(55)

        layout = QHBoxLayout(card)
        layout.setContentsMargins(10, 8, 10, 8)
        layout.setSpacing(10)

        i_lbl = QLabel()

        if os.path.exists(icon_input):
            pix = QPixmap(icon_input).scaled(
                28, 28, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            i_lbl.setPixmap(pix)
            i_lbl.setStyleSheet("background: transparent;")
        else:
            i_lbl.setText(icon_input)
            i_lbl.setStyleSheet("font-size: 20px; background: transparent;")

        txt_lay = QVBoxLayout()
        txt_lay.setSpacing(1)

        t_lbl = QLabel(title)
        t_lbl.setStyleSheet(
            "font-size: 12px; font-weight: bold; color: #FFFFFF; background: transparent;")

        txt_lay.addWidget(t_lbl)

        layout.addWidget(i_lbl, alignment=Qt.AlignVCenter)
        layout.addLayout(txt_lay)

        card.mousePressEvent = lambda e: self.set_mode(mode_key)
        return card

    def set_map(self, map_path: str, map_name: str = "Zatoka Perska"):
        self.selected_map_name = map_name
        self.selected_map_path = map_path

        if os.path.exists(map_path):
            pixmap = QPixmap(map_path).scaled(
                1350, 700, Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
        else:
            pixmap = QPixmap(1350, 700)
            pixmap.fill(QColor("#0f172a"))

        if self.map_pixmap_item and self.map_pixmap_item.scene() == self.scene:
            self.scene.removeItem(self.map_pixmap_item)

        self.map_pixmap_item = self.scene.addPixmap(pixmap)
        self.map_pixmap_item.setZValue(-100)
        self.view.fitInView(self.scene.sceneRect(), Qt.IgnoreAspectRatio)

    def set_mode(self, mode: str):
        self.current_mode = mode

        palette_cards = [
            ("target_1", self.btn_t1), ("target_2", self.btn_t2),
            ("target_3", self.btn_t3), ("target_4", self.btn_t4),
            ("defense", self.card_def), ("launcher", self.card_atk)
        ]

        for key, card in palette_cards:
            if key == mode:
                card.setStyleSheet(f"""
                    QFrame#PalCard_{key} {{
                        background-color: #172033;
                        border: 2px solid #00E5FF;
                        border-radius: 8px;
                    }}
                """)
            else:
                card.setStyleSheet(f"""
                    QFrame#PalCard_{key} {{
                        background-color: #0f172a;
                        border: 1px solid #1e293b;
                        border-radius: 8px;
                    }}
                """)

    def handle_map_click(self, x: float, y: float):
        if self.current_mode.startswith("target"):
            t_num_str = self.current_mode.replace("target_", "")
            icon_id = int(t_num_str) if t_num_str.isdigit() else 1
            icon_path = os.path.join(self.icons_dir, f"cel{icon_id}.png")

            labels_map = {1: "Fabryka", 2: "Elektrownia", 3: "Port", 4: "Okręt"}
            lbl_name = labels_map.get(icon_id, f"Cel {icon_id}")

            dlg = TargetValueDialog(default_value=1000, parent=self)
            if dlg.exec():
                target_value = dlg.get_value()
                data = {
                    "x": x, "y": y, "label": lbl_name,
                    "value": target_value, "icon_path": icon_path, "icon_id": icon_id
                }
                item = MapObjectItem('target', data, self)
                self.scene.addItem(item)
                self.objects.append(item)

        elif self.current_mode == "defense":
            default_range = self.missile_params.get("defense", {}).get("range", 120)
            dlg = DefenseVisibilityDialog(
                default_hidden=0,
                default_value=1000,
                default_range=default_range,
                parent=self
            )
            if dlg.exec():
                hidden_val = dlg.get_hidden()
                def_value = dlg.get_value()
                def_range = dlg.get_range()
                icon_path = os.path.join(self.icons_dir, "wyrzutnia_obrona.png")
                data = {
                    "x": x, "y": y,
                    "range": def_range,
                    "value": def_value,
                    "hidden": hidden_val,
                    "icon_path": icon_path
                }
                item = MapObjectItem('defense', data, self)
                self.scene.addItem(item)
                self.objects.append(item)

        elif self.current_mode == "launcher":
            icon_path = os.path.join(self.icons_dir, "wyrzutnia_atak_prawo.png")
            data = {"x": x, "y": y, "icon_path": icon_path}
            item = MapObjectItem('launcher', data, self)
            self.scene.addItem(item)
            self.objects.append(item)

        self.update_counts()

    def remove_object(self, item: MapObjectItem):
        if item in self.objects:
            self.objects.remove(item)
            self.scene.removeItem(item)
            self.update_counts()

    def update_defenses_range(self, new_range: int):
        for obj in self.objects:
            if obj.obj_type == 'defense':
                obj.obj_data['range'] = new_range
                obj.setup_visuals()

    def update_counts(self):
        c_targets = len([o for o in self.objects if o.obj_type == 'target'])
        c_defenses = len([o for o in self.objects if o.obj_type == 'defense'])
        c_launchers = len([o for o in self.objects if o.obj_type == 'launcher'])

        self.cnt_targets_lbl.setText(str(c_targets))
        self.cnt_defenses_lbl.setText(str(c_defenses))
        self.cnt_launchers_lbl.setText(str(c_launchers))

    def open_missile_params(self):
        dlg = MissileParamsDialog(current_params=self.missile_params, parent=self)
        if dlg.exec():
            self.missile_params = dlg.get_params()

    def finish_configuration(self):
        c_targets = len([o for o in self.objects if o.obj_type == 'target'])
        c_launchers = len([o for o in self.objects if o.obj_type == 'launcher'])

        if c_targets < 1 or c_launchers < 1:
            missing = []
            if c_targets < 1:
                missing.append("co najmniej 1 cel")
            if c_launchers < 1:
                missing.append("co najmniej 1 wyrzutnia atakującego")

            QMessageBox.warning(
                self,
                "Brak wymaganych obiektów",
                "Przed zatwierdzeniem konfiguracji na mapie musi być " +
                " oraz ".join(missing) + "."
            )
            return
        dlg = ConfirmConfigDialog(self.selected_map_name, self)
        if dlg.exec():
            if dlg.choice == "yes":
                data_dir = self.save_to_csv()
                self.config_finished_signal.emit(data_dir)
            elif dlg.choice == "no":
                data_dir = self.save_to_csv()
                self.config_finished_signal.emit(data_dir)

    def save_to_csv(self) -> str:
        data_dir = os.path.join(self.base_dir, "Data")
        os.makedirs(data_dir, exist_ok=True)

        targets = [o.obj_data for o in self.objects if o.obj_type == 'target']
        defenses = [o.obj_data for o in self.objects if o.obj_type == 'defense']
        launchers = [o.obj_data for o in self.objects if o.obj_type == 'launcher']

        with open(os.path.join(data_dir, "targets.csv"), "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["x", "y", "value", "icon_id"])
            for t in targets:
                writer.writerow([t["x"], t["y"], t.get("value", 1000), t.get("icon_id", 1)])

        with open(os.path.join(data_dir, "defense.csv"), "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["x", "y", "hidden", "value", "range"])
            for d in defenses:
                writer.writerow([
                    d["x"], d["y"],
                    d.get("hidden", 0),
                    d.get("value", 1000),
                    d.get("range", 120)
                ])

        with open(os.path.join(data_dir, "launchers.csv"), "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["x", "y"])
            for l in launchers:
                writer.writerow([l["x"], l["y"]])

        sh_cost = self.missile_params.get("shahed", {}).get("cost", 50)
        bal_cost_raw = self.missile_params.get("balistic", {}).get("cost", 3)
        bal_cost = bal_cost_raw * 1000 if bal_cost_raw < 1000 else bal_cost_raw
        def_cost = self.missile_params.get("defense", {}).get("cost", 1500)

        sh_speed = self.missile_params.get("shahed", {}).get("speed", 10)
        bal_speed = self.missile_params.get("balistic", {}).get("speed", 180)
        bal_acc = self.missile_params.get("balistic", {}).get("acc", 288)
        def_speed = self.missile_params.get("defense", {}).get("speed", 90)

        sh_eff = self.missile_params.get("shahed", {}).get("eff", 2)
        bal_eff = self.missile_params.get("balistic", {}).get("eff", 4)

        amount_drones = self.missile_params.get("shahed", {}).get("amount", 48)
        amount_ballistic = self.missile_params.get("balistic", {}).get("amount", 20)
        defenders_ammo = self.missile_params.get("defense", {}).get("ammo", 40)
        def_cooldown = self.missile_params.get("defense", {}).get("cooldown", 15)
        def_reload_time = self.missile_params.get("defense", {}).get("reload_time", 30)

        with open(os.path.join(data_dir, "missile_settings.csv"), "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow([
                "shahed_cost", "ballistic_cost", "defensive_missile_cost",
                "amount_of_drones", "amount_of_ballistic_missiles",
                "defenders_ammunition", "defense_cooldown", "defense_reload_time", "defense_speed",
                "shahed_speed", "shahed_effectors",
                "ballistic_speed", "ballistic_acc", "ballistic_effectors",
            ])
            writer.writerow([
                sh_cost, bal_cost, def_cost,
                amount_drones, amount_ballistic,
                defenders_ammo, def_cooldown, def_reload_time,
                def_speed, sh_speed, sh_eff,
                bal_speed, bal_acc, bal_eff
            ])

        return data_dir

    def on_back_clicked(self):
        self.back_requested.emit()