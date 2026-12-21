# -*- coding: utf-8 -*-
"""Раздел «Обучение»."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from ..content import THEORY
from ..widgets import Card, TheoryDiagram, label
from .base import BasePage


class TheoryPage(BasePage):
    def __init__(self):
        super().__init__(
            "Обучение",
            "Короткий курс по ультразвуковому контролю сварных соединений",
        )
        self.add(self._intro())
        for index, section in enumerate(THEORY):
            self.add(self._section_card(index, section))
        self.add_stretch()

    def _intro(self) -> QFrame:
        card = Card(margins=(22, 18, 22, 18), spacing=6)
        top = QHBoxLayout()
        mark = QLabel("✦")
        mark.setStyleSheet("color:#2dd4bf;font-size:18pt")
        mark.setFixedWidth(30)
        top.addWidget(mark)
        top.addWidget(label("Как устроен этот курс", "sectionTitle"), 1)
        top.addWidget(label("6 разделов · анимированные схемы", "tiny", wrap=False))
        card.add_layout(top)
        card.add(label(
            "Материал построен по принципу «от прибора к осциллограмме»: сначала физика и оборудование, "
            "затем чтение A-scan и ограничения метода. Слева в каждом разделе — живая учебная схема.",
            "muted",
        ))
        return card

    def _section_card(self, index: int, section: dict) -> QFrame:
        card = Card(margins=(18, 16, 18, 16), spacing=12)
        body = QHBoxLayout()
        body.setSpacing(18)

        # Анимированная схема слева.
        diagram = TheoryDiagram(index + 1)
        diagram.setFixedSize(320, 205)
        body.addWidget(diagram, 0, Qt.AlignTop)

        right = QVBoxLayout()
        right.setSpacing(8)

        head = QHBoxLayout()
        head.setSpacing(10)
        number = QLabel(section["number"])
        number.setStyleSheet(
            "color:#2dd4bf;font-size:15pt;font-weight:700;"
            "background:rgba(45,212,191,0.08);border-radius:8px;padding:2px 8px"
        )
        number.setFixedWidth(46)
        number.setAlignment(Qt.AlignCenter)
        head.addWidget(number, 0, Qt.AlignTop)
        head.addWidget(label(section["title"], "sectionTitle"), 1)
        right.addLayout(head)

        right.addWidget(label(section["lead"], size=9.5))

        if section.get("points"):
            for point in section["points"]:
                row = QWidget()
                line = QHBoxLayout(row)
                line.setContentsMargins(0, 0, 0, 0)
                line.setSpacing(8)
                dot = QLabel("—")
                dot.setStyleSheet("color:#2dd4bf")
                dot.setFixedWidth(14)
                dot.setAlignment(Qt.AlignTop)
                line.addWidget(dot)
                line.addWidget(label(point, size=9), 1)
                right.addWidget(row)

        if section.get("formula"):
            formula = label(section["formula"], size=9.5)
            formula.setStyleSheet(
                "background:#0f1c2b;border:1px solid #243a51;border-left:3px solid #2dd4bf;"
                "border-radius:8px;padding:9px 12px;color:#b8f5ec"
            )
            right.addWidget(formula)
        if section.get("note"):
            note = label("ⓘ  " + section["note"], "tiny")
            note.setStyleSheet("color:#8fa3b8;font-size:8.5pt")
            right.addWidget(note)

        body.addLayout(right, 1)
        card.add_layout(body)
        return card
