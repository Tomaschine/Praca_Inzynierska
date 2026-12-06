# rl_params.py

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QSpinBox, QDoubleSpinBox, QFrame
)
from PySide6.QtCore import Qt


class HyperparamsDialog(QDialog):
    """Window for setting RL hyperparameters."""

    DEFAULT_DQN_PARAMS = {
        "episodes": 1000,
        "lr": 0.00015,
        "gamma": 0.95,
        "batch_size": 128,
        "buffer_size": 200000,
        "epsilon_decay": 0.9915
    }

    DEFAULT_PPO_PARAMS = {
        "episodes": 1000,
        "batch_size": 64,
        "lr": 0.0003,
        "gamma": 0.99,
        "clip_eps": 0.20,
        "ppo_epochs": 10,
        "gae_lambda": 0.95,
        "entropy_coef": 0.01,
        "value_coef": 0.50
    }

    def __init__(self, method_name: str = "DQN", parent=None):
        super().__init__(parent)
        self.method_name = method_name.upper()
        self.setWindowTitle(f"Konfiguracja uczenia {self.method_name}")
        
        dialog_height = 580 if self.method_name == "PPO" else 480
        self.resize(520, dialog_height)
        self.setMinimumWidth(460)
        self.setStyleSheet("background-color: #181e2b; color: #FFFFFF;")

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(24, 20, 24, 20)
        main_layout.setSpacing(14)

        hdr_layout = QVBoxLayout()
        hdr_layout.setSpacing(2)

        title = QLabel(f"Parametry uczenia {self.method_name}")
        title.setStyleSheet("font-size: 18px; font-weight: bold; color: #FFFFFF;")

        subtitle = QLabel("Dostosuj wartości hiperparametrów dla procesu uczenia.")
        subtitle.setStyleSheet("font-size: 12px; color: #cbd5e1;")

        hdr_layout.addWidget(title)
        hdr_layout.addWidget(subtitle)
        main_layout.addLayout(hdr_layout)

        self.custom_box = QFrame()
        self.custom_box.setStyleSheet("""
            QFrame {
                background-color: #0f172a;
                border: 1px solid #1e293b;
                border-radius: 8px;
            }
        """)
        box_layout = QVBoxLayout(self.custom_box)
        box_layout.setContentsMargins(16, 14, 16, 14)
        box_layout.setSpacing(8)

        if self.method_name == "PPO":
            params = self.DEFAULT_PPO_PARAMS
            box_layout.addLayout(self.create_spin_row("Liczba epizodów:", 10, 50000, params["episodes"], 100, is_float=False, spin_attr="spin_episodes"))
            box_layout.addLayout(self.create_spin_row("Wielkość wsadu:", 16, 1024, params["batch_size"], 16, is_float=False, spin_attr="spin_batch"))
            box_layout.addLayout(self.create_spin_row("Współczynnik uczenia:", 0.00001, 0.1, params["lr"], 0.0001, is_float=True, decimals=6, spin_attr="spin_lr"))
            box_layout.addLayout(self.create_spin_row("Współczynnik dyskontowania:", 0.50, 0.9999, params["gamma"], 0.01, is_float=True, decimals=4, spin_attr="spin_gamma"))
            box_layout.addLayout(self.create_spin_row("Zakres przycięcia PPO:", 0.01, 0.50, params["clip_eps"], 0.01, is_float=True, decimals=2, spin_attr="spin_clip_eps"))
            box_layout.addLayout(self.create_spin_row("Liczba epok PPO:", 1, 50, params["ppo_epochs"], 1, is_float=False, spin_attr="spin_ppo_epochs"))
            box_layout.addLayout(self.create_spin_row("Współczynnik GAE:", 0.50, 0.9999, params["gae_lambda"], 0.01, is_float=True, decimals=4, spin_attr="spin_gae_lambda"))
            box_layout.addLayout(self.create_spin_row("Współczynnik entropii:", 0, 0.20, params["entropy_coef"], 0.005, is_float=True, decimals=4, spin_attr="spin_entropy_coef"))
            box_layout.addLayout(self.create_spin_row("Współczynnik wartości:", 0.1, 2, params["value_coef"], 0.05, is_float=True, decimals=2, spin_attr="spin_value_coef"))
        else:
            params = self.DEFAULT_DQN_PARAMS
            box_layout.addLayout(self.create_spin_row("Liczba epizodów:", 10, 50000, params["episodes"], 100, is_float=False, spin_attr="spin_episodes"))
            box_layout.addLayout(self.create_spin_row("Wielkość wsadu:", 16, 1024, params["batch_size"], 16, is_float=False, spin_attr="spin_batch"))
            box_layout.addLayout(self.create_spin_row("Współczynnik uczenia:", 0.00001, 0.1, params["lr"], 0.0001, is_float=True, decimals=6, spin_attr="spin_lr"))
            box_layout.addLayout(self.create_spin_row("Współczynnik dyskontowania:", 0.50, 0.9999, params["gamma"], 0.01, is_float=True, decimals=4, spin_attr="spin_gamma"))
            box_layout.addLayout(self.create_spin_row("Pojemność pamięci:", 1000, 1000000, params["buffer_size"], 10000, is_float=False, spin_attr="spin_buffer"))
            box_layout.addLayout(self.create_spin_row("Współczynnik wygaszania eksploracji:", 0.80, 0.9999, params["epsilon_decay"], 0.001, is_float=True, decimals=4, spin_attr="spin_eps_decay"))

        main_layout.addWidget(self.custom_box)
        main_layout.addStretch()

        btn_bar = QHBoxLayout()
        btn_bar.setSpacing(12)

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
        self.btn_cancel.clicked.connect(self.reject)

        self.btn_start = QPushButton("✓  Uruchom uczenie")
        self.btn_start.setFixedHeight(38)
        self.btn_start.setCursor(Qt.PointingHandCursor)
        self.btn_start.setStyleSheet("""
            QPushButton {
                background-color: #00E5FF; color: #0f172a; font-weight: bold;
                border-radius: 6px; padding: 0 20px;
            }
            QPushButton:hover { background-color: #38bdf8; }
        """)
        self.btn_start.clicked.connect(self.on_start_clicked)

        btn_bar.addWidget(self.btn_cancel)
        btn_bar.addStretch()
        btn_bar.addWidget(self.btn_start)

        main_layout.addLayout(btn_bar)

    def create_spin_row(self, label_text, min_v, max_v, default_v, step, is_float=False, decimals=4, spin_attr=""):
        row = QHBoxLayout()
        lbl = QLabel(label_text)
        lbl.setStyleSheet("font-size: 11px; color: #cbd5e1; background: transparent;")

        if is_float:
            spin = QDoubleSpinBox()
            spin.setDecimals(decimals)
            spin.setRange(min_v, max_v)
            spin.setSingleStep(step)
            spin.setValue(float(default_v))
        else:
            spin = QSpinBox()
            spin.setRange(min_v, max_v)
            spin.setSingleStep(step)
            spin.setValue(int(default_v))

        spin.setFixedHeight(30)
        spin.setFixedWidth(155)
        spin.setStyleSheet("""
            QSpinBox, QDoubleSpinBox {
                background-color: #181e2b;
                color: #FFFFFF;
                border: 1px solid #334155;
                border-radius: 4px;
                padding: 2px 48px 2px 6px;
                font-size: 12px;
                font-weight: bold;
            }
        """)

        setattr(self, spin_attr, spin)

        row.addWidget(lbl)
        row.addStretch()
        row.addWidget(spin)
        return row

    def on_start_clicked(self):
        self.accept()

    def get_params(self) -> dict:
        if self.method_name == "PPO":
            return {
                "episodes": self.spin_episodes.value(),
                "batch_size": self.spin_batch.value(),
                "lr": self.spin_lr.value(),
                "gamma": self.spin_gamma.value(),
                "clip_eps": self.spin_clip_eps.value(),
                "ppo_epochs": self.spin_ppo_epochs.value(),
                "gae_lambda": self.spin_gae_lambda.value(),
                "entropy_coef": self.spin_entropy_coef.value(),
                "value_coef": self.spin_value_coef.value()
            }
        else:
            return {
                "episodes": self.spin_episodes.value(),
                "batch_size": self.spin_batch.value(),
                "lr": self.spin_lr.value(),
                "gamma": self.spin_gamma.value(),
                "buffer_size": self.spin_buffer.value(),
                "epsilon_decay": self.spin_eps_decay.value()
            }