from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QCheckBox, QComboBox, QDialog, QHBoxLayout,
                               QLabel, QPushButton, QSlider, QVBoxLayout)
from .audio import BANDS, PRESETS, kernel


class Preferences(QDialog):
    def __init__(self, window):
        super().__init__(window)
        self.setWindowTitle("Sound and settings")
        self.setMinimumWidth(390)
        self.settings = window.settings
        self.audio = window.audio
        layout = QVBoxLayout(self)
        layout.setContentsMargins(26, 22, 26, 22)
        layout.setSpacing(14)
        header = QHBoxLayout()
        layout.addLayout(header)
        header.addWidget(QLabel("Equalizer", objectName="title"))
        header.addStretch()
        self.preset = QComboBox()
        self.preset.addItems([*PRESETS, "Custom"])
        header.addWidget(self.preset)
        bands = QHBoxLayout()
        layout.addLayout(bands)
        self.sliders, self.labels = [], []
        for freq in BANDS:
            column = QVBoxLayout()
            bands.addLayout(column)
            value = QLabel()
            self.labels.append(value)
            column.addWidget(value, alignment=Qt.AlignmentFlag.AlignCenter)
            slider = QSlider(Qt.Orientation.Vertical)
            slider.setAccessibleName(f"{freq} Hz")
            slider.setRange(-12, 12)
            slider.setFixedHeight(154)
            slider.setValue(self.settings.value(f"eq/{freq}", 0, type=int))
            slider.valueChanged.connect(self.apply)
            self.sliders.append(slider)
            column.addWidget(slider, alignment=Qt.AlignmentFlag.AlignCenter)
            name = str(freq) if freq < 1000 else f"{freq//1000}k"
            column.addWidget(QLabel(name + " Hz"), alignment=Qt.AlignmentFlag.AlignCenter)
        self.enabled = self.option(layout, "Enable equalizer", "eq/enabled")
        self.enabled.toggled.connect(self.apply)
        self.advance = self.option(layout, "Play next track automatically", "advance")
        self.colors = self.option(layout, "Match colors to artwork", "colors")
        self.colors.toggled.connect(window.recolor)
        self.remember = self.option(layout, "Remember volume on exit", "remember")
        buttons = QHBoxLayout()
        layout.addLayout(buttons)
        reset = QPushButton("Reset EQ")
        reset.clicked.connect(lambda: self.choose("Flat"))
        buttons.addWidget(reset)
        buttons.addStretch()
        done = QPushButton("Done", objectName="done")
        done.clicked.connect(self.accept)
        buttons.addWidget(done)
        self.preset.activated.connect(lambda _: self.choose(self.preset.currentText()))
        self.setStyleSheet("""
            QDialog {background:#1d1b29;}
            QLabel, QCheckBox, QPushButton, QComboBox {color:#f7f3ff; font-size:14px;}
            QLabel#title {font-size:24px; font-weight:bold;}
            QCheckBox {spacing:10px;}
            QCheckBox::indicator {width:15px;height:15px;border:1px solid #827a94;border-radius:5px;}
            QCheckBox::indicator:checked {background:#ffb18e;border:2px solid #ffb18e;}
            QSlider::groove:vertical {width:5px;background:#494359;border-radius:2px;}
            QSlider::add-page:vertical {background:#ffb18e;}
            QSlider::handle:vertical {height:16px;margin:0 -6px;border-radius:8px;background:white;}
            QPushButton, QComboBox {padding:9px 16px;background:#393447;border-radius:9px;}
            QComboBox QAbstractItemView {background:#393447;color:white;selection-background-color:#70495b;}
            QPushButton#done {background:#ffb18e;color:#171421;}
        """)
        self.apply()

    def option(self, layout, title, key):
        box = QCheckBox(title)
        box.setChecked(self.settings.value(key, True, type=bool))
        box.toggled.connect(lambda checked: self.settings.setValue(key, checked))
        layout.addWidget(box)
        return box

    def choose(self, name):
        if name in PRESETS:
            for slider, gain in zip(self.sliders, PRESETS[name]):
                slider.blockSignals(True)
                slider.setValue(gain)
                slider.blockSignals(False)
            self.apply()

    def apply(self):
        gains = tuple(slider.value() for slider in self.sliders)
        for freq, label, gain in zip(BANDS, self.labels, gains):
            label.setText(f"{gain:+d} dB" if gain else "0 dB")
            self.settings.setValue(f"eq/{freq}", gain)
        self.preset.setCurrentText(next((n for n, g in PRESETS.items() if g == gains), "Custom"))
        self.audio.filter = kernel(gains) if self.enabled.isChecked() else None
