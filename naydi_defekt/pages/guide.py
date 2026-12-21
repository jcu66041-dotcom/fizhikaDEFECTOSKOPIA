# -*- coding: utf-8 -*-
"""Раздел «Справочник дефектов»."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QGridLayout, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from ..content import DEFECT_ORDER, DEFECTS
from ..widgets import Card, WeldDiagram, chip, label
from .base import BasePage


class GuidePage(BasePage):
    def __init__(self):
        super().__init__(
            "Справочник дефектов",
            "Четыре типовые несплошности сварного шва: причины, последствия и признаки при УЗК",
        )
        self.add_header_action(chip("4 карточки"))
        for name in DEFECT_ORDER:
            self.add(self._defect_card(name, DEFECTS[name]))

    def _defect_card(self, name: str, info: dict) -> QFrame:
        card = Card(margins=(20, 18, 20, 18), spacing=12)

        header = QHBoxLayout()
        header.setSpacing(10)
        dot = QLabel("●")
        dot.setStyleSheet(f"color:{info['color']};font-size:12pt")
        dot.setFixedWidth(18)
        header.addWidget(dot)
        header.addWidget(label(name, "cardTitle"))
        header.addWidget(chip(info["danger"], "danger" if info["danger"] in ("Критическая", "Высокая") else "warn"))
        header.addWidget(chip(f"типичная глубина: {info['depth']}"))
        header.addStretch()
        header.addWidget(label("учебная схема", "tiny"))
        card.add_layout(header)

        body = QHBoxLayout()
        body.setSpacing(18)

        left = QVBoxLayout()
        left.setSpacing(6)
        picture = WeldDiagram()
        picture.setFixedSize(360, 250)
        picture.set_state(name, self._representative_depth(info["depth"]), show_label=True)
        left.addWidget(picture)
        left.addWidget(label("Условная схема. Реальное расположение зависит от геометрии шва.", "tiny"))
        left.addStretch()
        body.addLayout(left, 0)

        right = QVBoxLayout()
        right.setSpacing(9)
        right.addWidget(label(info["description"], size=9.5))

        columns = QGridLayout()
        columns.setHorizontalSpacing(18)
        columns.setVerticalSpacing(4)
        columns.addWidget(self._mini_header("ПРИЧИНЫ", "#f59e0b"), 0, 0)
        columns.addWidget(self._mini_header("ПОСЛЕДСТВИЯ", "#ef4444"), 0, 1)
        columns.addWidget(self._bullets(info["causes"]), 1, 0)
        columns.addWidget(self._bullets(info["consequences"]), 1, 1)
        columns.setColumnStretch(0, 1)
        columns.setColumnStretch(1, 1)
        right.addLayout(columns)

        right.addWidget(self._mini_header("ОБНАРУЖЕНИЕ УЛЬТРАЗВУКОМ", "#2dd4bf"))
        right.addWidget(self._bullets(info["detection"], color="#c8d6e4"))
        right.addWidget(label(info["signs"], "chip"))
        right.addWidget(label("Рекомендация: " + info["recommendation"], "tiny"))

        body.addLayout(right, 1)
        card.add_layout(body)
        return card

    def _mini_header(self, text: str, color: str) -> QLabel:
        return label(
            text,
            size=8,
            color=color,
        )

    @staticmethod
    def _representative_depth(text: str) -> float:
        parts = text.replace("–", "-").split("-")
        try:
            values = [float(part.strip()) for part in parts if part.strip()]
        except ValueError:
            return 18.0
        return sum(values) / len(values) if values else 18.0

    def _bullets(self, items, color: str = "#c8d6e4") -> QWidget:
        host = QWidget()
        lay = QVBoxLayout(host)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(3)
        for text in items:
            row = QWidget()
            line = QHBoxLayout(row)
            line.setContentsMargins(0, 0, 0, 0)
            line.setSpacing(6)
            dot = QLabel("•")
            dot.setStyleSheet(f"color:{'#2dd4bf'}")
            dot.setFixedWidth(10)
            dot.setAlignment(Qt.AlignTop)
            line.addWidget(dot)
            line.addWidget(label(text, size=9, color=color), 1)
            lay.addWidget(row)
        return host
