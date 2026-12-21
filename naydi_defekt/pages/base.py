# -*- coding: utf-8 -*-
"""Базовый каркас внутренней страницы."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from ..widgets import label


class BasePage(QScrollArea):
    def __init__(self, title: str, subtitle: str = "", parent: QWidget | None = None):
        super().__init__(parent)
        self.setWidgetResizable(True)
        self.setFrameShape(QFrame.NoFrame)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.viewport().setObjectName("pageViewport")

        self.container = QWidget()
        self.container.setObjectName("pageContent")
        self.body = QVBoxLayout(self.container)
        self.body.setContentsMargins(34, 28, 34, 34)
        self.body.setSpacing(18)

        header = QWidget()
        header_row = QHBoxLayout(header)
        header_row.setContentsMargins(0, 0, 0, 0)
        header_row.setSpacing(16)
        text_col = QVBoxLayout()
        text_col.setSpacing(4)
        self.title_label = label(title, "pageTitle")
        self.subtitle_label = label(subtitle, "pageSubtitle")
        self.subtitle_label.setVisible(bool(subtitle))
        text_col.addWidget(self.title_label)
        text_col.addWidget(self.subtitle_label)
        header_row.addLayout(text_col, 1)
        self.header_actions = QHBoxLayout()
        self.header_actions.setSpacing(8)
        header_row.addLayout(self.header_actions)
        self.body.addWidget(header)

        self.setWidget(self.container)

    def add(self, widget: QWidget, stretch: int = 0):
        self.body.addWidget(widget, stretch)
        return widget

    def add_layout(self, layout, stretch: int = 0):
        self.body.addLayout(layout, stretch)
        return layout

    def add_stretch(self):
        self.body.addStretch()

    def add_header_action(self, widget: QWidget):
        self.header_actions.addWidget(widget)
        return widget
