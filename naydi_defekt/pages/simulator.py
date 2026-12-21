# -*- coding: utf-8 -*-
"""Раздел «Симулятор ультразвуковых сигналов»."""

import random

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QButtonGroup,
    QFrame,
    QHBoxLayout,
    QLabel,
    QSlider,
    QSplitter,
    QVBoxLayout,
    QWidget,
)

from ..content import DEFECT_ORDER, DEFECTS, DISCLAIMER
from ..widgets import (
    Card,
    LiveScan,
    ScanLegend,
    WeldTrack,
    chip,
    label,
    make_button,
    scan_strength,
)
from .base import BasePage

BASE_DEPTH = {"Трещина": 18, "Поры": 15, "Непровар": 35, "Шлаковое включение": 22}


class SimulatorPage(BasePage):
    def __init__(self):
        super().__init__(
            "Симулятор ультразвуковых сигналов",
            "Интерактивная учебная модель A-scan: тип дефекта, глубина и усиление",
        )
        self.add_header_action(chip("синтетические сигналы", "warn"))
        self.defect = "Трещина"
        self.depth = BASE_DEPTH[self.defect]
        self.gain = 1.0
        self.variant = 0
        self.defect_x = 0.62
        self.probe_x = 0.08

        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self.redraw)

        self.add(self._controls())

        splitter = QSplitter(Qt.Horizontal)
        splitter.setChildrenCollapsible(False)
        splitter.setHandleWidth(8)

        left = Card(margins=(16, 14, 16, 14), spacing=8)
        left.add(label("ИНТЕРАКТИВНЫЙ КОНТРОЛЬ ШВА", "tiny"))
        self.weld = WeldTrack()
        self.weld.setMinimumHeight(240)
        self.weld.probeMoved.connect(self._on_probe)
        left.add(self.weld, 1)
        self.scan_status = label("", "tiny")
        self.scan_status.setStyleSheet("color:#94a8bc;font-size:8.5pt")
        left.add(self.scan_status)
        self.defect_text = label("", "mutedSmall")
        left.add(self.defect_text)

        right = Card(margins=(16, 14, 16, 14), spacing=8)
        head = QHBoxLayout()
        head.addWidget(label("A-СКАН · ЖИВАЯ МОДЕЛЬ", "tiny", wrap=False))
        head.addStretch()
        head.addWidget(label("глубина эха и амплитуда условны", "tiny", wrap=False))
        right.add_layout(head)
        self.scan = LiveScan()
        self.scan.setMinimumHeight(260)
        right.add(self.scan, 1)
        right.add(ScanLegend())

        splitter.addWidget(left)
        splitter.addWidget(right)
        splitter.setStretchFactor(0, 2)
        splitter.setStretchFactor(1, 3)
        splitter.setSizes([380, 580])
        self.add(splitter)

        self.add(self._reference())
        note = label("ⓘ  " + DISCLAIMER, "tiny")
        note.setStyleSheet("color:#e0b36a;font-size:8.5pt")
        self.add(note)

        self._select_defect("Трещина")

    # ------------------------------------------------------------------
    def _controls(self) -> QFrame:
        card = Card(margins=(18, 14, 18, 14), spacing=12)

        row = QHBoxLayout()
        row.setSpacing(8)
        row.addWidget(label("Тип дефекта", "muted"))
        self.type_group = QButtonGroup(self)
        self.type_group.setExclusive(True)
        self.type_buttons = {}
        for name in DEFECT_ORDER:
            btn = make_button(name)
            btn.setObjectName("simChoice")
            btn.setCheckable(True)
            btn.setCursor(Qt.PointingHandCursor)
            btn.clicked.connect(lambda _=False, n=name: self._select_defect(n))
            self.type_group.addButton(btn)
            self.type_buttons[name] = btn
            row.addWidget(btn)
        row.addStretch()
        row.addWidget(make_button("Другой учебный пример", self.next_example, "ghost"))
        card.add_layout(row)

        sliders = QHBoxLayout()
        sliders.setSpacing(18)

        depth_box = QVBoxLayout()
        depth_head = QHBoxLayout()
        depth_head.addWidget(label("Условная глубина", "muted"))
        depth_head.addStretch()
        self.depth_value = label(f"{self.depth} мм", "accentText")
        self.depth_value.setStyleSheet("color:#2dd4bf;font-weight:700")
        depth_head.addWidget(self.depth_value)
        depth_box.addLayout(depth_head)
        self.depth_slider = QSlider(Qt.Horizontal)
        self.depth_slider.setRange(5, 38)
        self.depth_slider.setValue(self.depth)
        self.depth_slider.valueChanged.connect(self._on_depth)
        depth_box.addWidget(self.depth_slider)

        gain_box = QVBoxLayout()
        gain_head = QHBoxLayout()
        gain_head.addWidget(label("Усиление", "muted"))
        gain_head.addStretch()
        self.gain_value = label("100 %", "accentText")
        self.gain_value.setStyleSheet("color:#2dd4bf;font-weight:700")
        gain_head.addWidget(self.gain_value)
        gain_box.addLayout(gain_head)
        self.gain_slider = QSlider(Qt.Horizontal)
        self.gain_slider.setRange(70, 140)
        self.gain_slider.setValue(100)
        self.gain_slider.valueChanged.connect(self._on_gain)
        gain_box.addWidget(self.gain_slider)

        sliders.addLayout(depth_box, 1)
        sliders.addLayout(gain_box, 1)
        sliders.addWidget(make_button("Сбросить", self.reset, "ghost"))
        card.add_layout(sliders)
        return card

    def _reference(self) -> QFrame:
        card = Card(margins=(18, 14, 18, 14), spacing=8)
        head = QHBoxLayout()
        head.addWidget(label("На что смотреть", "sectionTitle"))
        head.addStretch()
        self.reference_chip = chip("")
        head.addWidget(self.reference_chip)
        card.add_layout(head)
        self.hint_label = label("", "muted", size=9.5)
        card.add(self.hint_label)
        bullets = QHBoxLayout()
        bullets.setSpacing(18)
        for number, text, color in (
            ("1", "Зондирующий импульс — начало развёртки, не дефект.", "#5eead4"),
            ("2", "Эхо дефекта — положение и форма зависят от отражателя.", "#fbbf24"),
            ("3", "Донный сигнал — может ослабевать за крупным дефектом.", "#93c5fd"),
        ):
            item = QWidget()
            lay = QHBoxLayout(item)
            lay.setContentsMargins(0, 0, 0, 0)
            lay.setSpacing(7)
            badge = QLabel(number)
            badge.setFixedSize(20, 20)
            badge.setAlignment(Qt.AlignCenter)
            badge.setStyleSheet(
                f"background:rgba(45,212,191,0.10);border:1px solid {color};"
                f"border-radius:10px;color:{color};font-weight:700;font-size:8pt"
            )
            lay.addWidget(badge, 0, Qt.AlignTop)
            lay.addWidget(label(text, "mutedSmall"), 1)
            bullets.addWidget(item, 1)
        card.add_layout(bullets)
        return card

    # ------------------------------------------------------------------
    def _select_defect(self, name: str):
        self.defect = name
        self.depth = BASE_DEPTH[name]
        self.variant = 0
        self.defect_x = random.uniform(0.22, 0.78)
        self.probe_x = 0.07 if self.defect_x > 0.5 else 0.93
        self.depth_slider.blockSignals(True)
        self.depth_slider.setValue(self.depth)
        self.depth_slider.blockSignals(False)
        self.depth_value.setText(f"{self.depth} мм")
        for btn_name, btn in self.type_buttons.items():
            btn.setChecked(btn_name == name)
        info = DEFECTS[name]
        self.defect_text.setText(
            f"<b style='color:{info['color']}'>{name}.</b> {info['short']}<br>"
            f"<span style='color:#8093a7'>{info['signs']}</span>"
        )
        self.defect_text.setTextFormat(Qt.RichText)
        self.reference_chip.setText(info["danger"] + " опасность")
        self.hint_label.setText(info["detection"][0] + " " + info["detection"][1])
        self.weld.set_probe(self.probe_x, emit=False)
        self.weld.set_defect(name, self.defect_x, self.depth, reveal=True, show_name=True)
        self.redraw()

    def _on_probe(self, value: float):
        self.probe_x = value
        self._apply_scan()

    def _strength(self) -> float:
        return scan_strength(self.probe_x, self.defect_x)

    def _apply_scan(self):
        strength = self._strength()
        self.weld.set_echo(strength)
        self.scan.set_echo(strength)
        self._update_status(strength)

    def _update_status(self, strength: float):
        self.scan_status.setText(
            f"ПЭП {self.probe_x * 100:.0f} % шва · эхо {strength * 100:.0f} % · "
            "ведите преобразователь мышью"
        )
        if strength > 0.8:
            color = "#4ade80"
        elif strength > 0.15:
            color = "#fbbf24"
        else:
            color = "#8093a7"
        self.scan_status.setStyleSheet(f"color:{color};font-size:8.5pt")

    def _on_depth(self, value: int):
        self.depth = value
        self.depth_value.setText(f"{value} мм")
        self._schedule()

    def _on_gain(self, value: int):
        self.gain = value / 100.0
        self.gain_value.setText(f"{value} %")
        self._schedule()

    def _schedule(self):
        self._timer.start(35)

    def next_example(self):
        self.variant += 1
        depths = (0, -3, 4, -1, 2)
        base = BASE_DEPTH[self.defect]
        self.depth = max(5, min(38, base + depths[self.variant % len(depths)]))
        self.defect_x = random.uniform(0.2, 0.8)
        self.probe_x = 0.07 if self.defect_x > 0.5 else 0.93
        self.depth_slider.blockSignals(True)
        self.depth_slider.setValue(self.depth)
        self.depth_slider.blockSignals(False)
        self.depth_value.setText(f"{self.depth} мм")
        self.weld.set_probe(self.probe_x, emit=False)
        self.redraw()

    def reset(self):
        self.gain = 1.0
        self.gain_slider.blockSignals(True)
        self.gain_slider.setValue(100)
        self.gain_slider.blockSignals(False)
        self.gain_value.setText("100 %")
        self.variant = 0
        self._select_defect(self.defect)

    def redraw(self):
        strength = self._strength()
        self.weld.set_defect(self.defect, self.defect_x, self.depth, reveal=True, show_name=True)
        self.weld.set_echo(strength)
        index = DEFECT_ORDER.index(self.defect)
        seed = 320 + self.variant * 17 + index * 5
        self.scan.plot(
            self.defect,
            self.depth,
            seed=seed,
            gain=self.gain,
            variant=self.variant,
            echo=strength,
        )
        self._update_status(strength)

