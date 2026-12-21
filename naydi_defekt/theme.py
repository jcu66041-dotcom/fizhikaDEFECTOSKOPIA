# -*- coding: utf-8 -*-
"""Тема оформления, стили и иконка приложения."""

import struct
from string import Template

from PySide6.QtCore import QByteArray, QBuffer, QIODevice, QRectF, Qt
from PySide6.QtGui import (
    QColor,
    QIcon,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
    QPolygonF,
)
from PySide6.QtCore import QPointF

COLORS = {
    "bg": "#0e1319",
    "bg2": "#0a0f14",
    "panel": "#132235",
    "panel2": "#182b40",
    "panel3": "#0f1c2b",
    "stroke": "#243a51",
    "stroke_soft": "#1c3044",
    "accent": "#2dd4bf",
    "accent_light": "#7ff3e4",
    "accent_dark": "#0f766e",
    "text": "#e8eef6",
    "muted": "#94a8bc",
    "muted2": "#6f8399",
    "ok": "#22c55e",
    "ok_bg": "#123524",
    "bad": "#ef4444",
    "bad_bg": "#3a171d",
    "warn": "#f59e0b",
    "warn_bg": "#3a2c12",
    "plot": "#0b1622",
    "plot_grid": "#20374d",
}

_STYLE = Template(
    """
* { outline: none; }
QMainWindow, QWidget#root { background: $bg; }
QStackedWidget { background: $bg; }
QSplitter::handle { background: transparent; }
QWidget { color: $text; font-family: "Segoe UI"; font-size: 10.5pt; }
QWidget#pageContent { background: $bg; }
QLabel { background: transparent; }
QToolTip {
    background: $panel2; color: $text; border: 1px solid $stroke;
    border-radius: 6px; padding: 6px 8px;
}

QFrame#sidebar {
    background: $bg2;
    border-right: 1px solid $stroke_soft;
}
QLabel#logoTitle { color: $text; font-size: 16pt; font-weight: 700; letter-spacing: 1px; }
QLabel#logoSub { color: $accent; font-size: 8pt; font-weight: 600; letter-spacing: 2px; }
QLabel#sideCaption { color: $muted2; font-size: 8pt; letter-spacing: 1px; }
QLabel#sideVersion { color: $muted2; font-size: 8pt; }

QPushButton {
    background: $panel; color: $text; border: 1px solid $stroke;
    border-radius: 9px; padding: 9px 16px; font-weight: 600;
}
QPushButton:hover { background: $panel2; border-color: $accent_dark; }
QPushButton:pressed { background: $panel3; }
QPushButton:disabled { color: $muted2; border-color: $stroke_soft; background: $panel3; }
QPushButton#primary {
    background: $accent; color: #06211e; border: 1px solid $accent;
    padding: 11px 20px; font-weight: 700;
}
QPushButton#primary:hover { background: $accent_light; border-color: $accent_light; }
QPushButton#primary:disabled { background: #1b4b46; color: #6f948e; border-color: #1b4b46; }
QPushButton#ghost {
    background: transparent; border: 1px solid $stroke; color: $text;
}
QPushButton#ghost:hover { border-color: $accent; color: $accent; background: rgba(45,212,191,0.06); }
QPushButton#danger {
    background: transparent; color: #ff8b8b; border: 1px solid #5a2a30;
}
QPushButton#danger:hover { background: $bad_bg; border-color: $bad; }
QPushButton#link {
    background: transparent; border: none; color: $accent; padding: 4px 2px;
    font-weight: 600; text-align: left;
}
QPushButton#link:hover { color: $accent_light; }
QPushButton#simChoice {
    background: $panel3; border: 1px solid $stroke; color: $muted;
    border-radius: 8px; padding: 7px 12px; font-size: 9pt;
}
QPushButton#simChoice:hover { border-color: $accent_dark; color: $text; }
QPushButton#simChoice:checked {
    background: #10313a; border: 1px solid $accent; color: $accent_light;
}

QPushButton#nav {
    background: transparent; border: none; border-left: 3px solid transparent;
    border-radius: 8px; text-align: left; padding: 11px 14px; color: $muted;
    font-weight: 600;
}
QPushButton#nav:hover { background: rgba(45,212,191,0.06); color: $text; }
QPushButton#nav:checked {
    background: rgba(45,212,191,0.12); color: $accent_light;
    border-left: 3px solid $accent;
}

QFrame#card {
    background: $panel; border: 1px solid $stroke_soft; border-radius: 14px;
}
QFrame#cardSoft {
    background: $panel3; border: 1px solid $stroke_soft; border-radius: 12px;
}
QFrame#hero {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
        stop:0 #10283a, stop:0.55 #12303c, stop:1 #0c1d2b);
    border: 1px solid #24505a; border-radius: 18px;
}
QFrame#feature {
    background: $panel; border: 1px solid $stroke_soft; border-radius: 14px;
}
QFrame#feature:hover { border-color: $accent_dark; }
QFrame#verdictOk {
    background: $ok_bg; border: 1px solid #2f7d4f; border-radius: 12px;
}
QFrame#verdictBad {
    background: $bad_bg; border: 1px solid #8a343c; border-radius: 12px;
}
QFrame#verdictWarn {
    background: $warn_bg; border: 1px solid #7a5a1f; border-radius: 12px;
}

QLabel#pageTitle { color: $text; font-size: 23pt; font-weight: 700; }
QLabel#pageSubtitle { color: $muted; font-size: 10.5pt; }
QLabel#heroKicker { color: $accent; font-size: 8.5pt; font-weight: 700; letter-spacing: 2px; }
QLabel#heroTitle { color: $text; font-size: 26pt; font-weight: 700; }
QLabel#heroText { color: #b9c9d8; font-size: 11pt; }
QLabel#cardTitle { color: $text; font-size: 14pt; font-weight: 700; }
QLabel#sectionTitle { color: $text; font-size: 13pt; font-weight: 700; }
QLabel#accentText { color: $accent; }
QLabel#okText { color: $ok; }
QLabel#badText { color: $bad; }
QLabel#warnText { color: $warn; }
QLabel#muted { color: $muted; }
QLabel#mutedSmall { color: $muted; font-size: 9pt; }
QLabel#tiny { color: $muted2; font-size: 8.5pt; }
QLabel#bigNumber { color: $accent_light; font-size: 25pt; font-weight: 700; }
QLabel#chip {
    background: rgba(45,212,191,0.12); color: $accent_light;
    border: 1px solid rgba(45,212,191,0.35); border-radius: 11px;
    padding: 4px 10px; font-size: 8.5pt; font-weight: 600;
}
QLabel#chipWarn {
    background: rgba(245,158,11,0.12); color: #fbbf24;
    border: 1px solid rgba(245,158,11,0.35); border-radius: 11px;
    padding: 4px 10px; font-size: 8.5pt; font-weight: 600;
}
QLabel#chipDanger {
    background: rgba(239,68,68,0.12); color: #ff9b9b;
    border: 1px solid rgba(239,68,68,0.35); border-radius: 11px;
    padding: 4px 10px; font-size: 8.5pt; font-weight: 600;
}
QLabel#rule { color: $muted2; }

QRadioButton#choice {
    background: #122235; border: 1px solid $stroke; border-radius: 11px;
    padding: 13px 15px; font-weight: 600; spacing: 10px;
}
QRadioButton#choice:hover { background: $panel2; border-color: $accent_dark; }
QRadioButton#choice:checked { background: #10313a; border: 1px solid $accent; }
QRadioButton#choice:disabled {
    color: #7c90a4; border-color: $stroke_soft; background: $panel3;
}
QRadioButton#choice[answer="correct"] {
    background: $ok_bg; border: 2px solid $ok; color: #c9f7d8;
}
QRadioButton#choice[answer="wrong"] {
    background: $bad_bg; border: 2px solid $bad; color: #ffd0d0;
}
QRadioButton[answer="correct"]::indicator { background: $ok; border-color: $ok; }
QRadioButton[answer="wrong"]::indicator { background: $bad; border-color: $bad; }
QRadioButton#choice[answer="correct"]::indicator:checked {
    background: $ok; border-color: $ok;
}
QRadioButton#choice[answer="wrong"]::indicator:checked {
    background: $bad; border-color: $bad;
}
QRadioButton::indicator {
    width: 15px; height: 15px; border-radius: 8px;
    border: 2px solid #5a7188; background: $bg2;
}
QRadioButton::indicator:checked { background: $accent; border-color: $accent; }

QProgressBar {
    background: $bg2; border: 1px solid $stroke_soft; border-radius: 7px;
    height: 12px; text-align: center; color: transparent;
}
QProgressBar::chunk { background: $accent; border-radius: 6px; }

QSlider::groove:horizontal {
    height: 6px; background: $bg2; border: 1px solid $stroke_soft;
    border-radius: 3px;
}
QSlider::sub-page:horizontal { background: $accent_dark; border-radius: 3px; }
QSlider::handle:horizontal {
    width: 18px; height: 18px; margin: -7px 0; border-radius: 9px;
    background: $accent; border: 2px solid #0b2b28;
}
QSlider::handle:horizontal:hover { background: $accent_light; }

QScrollArea { border: none; background: transparent; }
QScrollArea > QWidget > QWidget { background: transparent; }
QScrollBar:vertical {
    background: transparent; width: 11px; margin: 3px 1px 3px 1px;
}
QScrollBar::handle:vertical {
    background: #2b4258; min-height: 30px; border-radius: 5px;
}
QScrollBar::handle:vertical:hover { background: #3b5b76; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: transparent; }
QScrollBar:horizontal { background: transparent; height: 11px; }
QScrollBar::handle:horizontal { background: #2b4258; min-width: 30px; border-radius: 5px; }
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal { width: 0; }

QTableWidget {
    background: $panel; alternate-background-color: #16283c;
    border: 1px solid $stroke_soft; border-radius: 10px;
    gridline-color: $stroke_soft; selection-background-color: #1b4b4a;
    selection-color: $text;
}
QTableWidget::item { padding: 9px 8px; border: none; }
QHeaderView::section {
    background: $panel3; color: $muted; border: none;
    border-bottom: 1px solid $stroke; padding: 9px 8px;
    font-weight: 700;
}
QTableCornerButton::section { background: $panel3; border: none; }

QComboBox {
    background: $panel; border: 1px solid $stroke; border-radius: 9px;
    padding: 9px 14px; min-width: 180px;
}
QComboBox:hover { border-color: $accent_dark; }
QComboBox::drop-down { border: none; width: 28px; }
QComboBox QAbstractItemView {
    background: $panel2; border: 1px solid $stroke; selection-background-color: #1b4b4a;
    padding: 4px; outline: none;
}
QMessageBox, QDialog { background: $bg; }
QMessageBox QLabel { color: $text; }
"""
)


def build_stylesheet() -> str:
    return _STYLE.substitute(COLORS)


def _draw_icon(pm: QPixmap) -> None:
    """Рисует фирменную иконку в квадратный pixmap."""
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)

    rect = QRectF(8, 8, pm.width() - 16, pm.height() - 16)
    grad = QLinearGradient(rect.topLeft(), rect.bottomRight())
    grad.setColorAt(0.0, QColor("#123145"))
    grad.setColorAt(0.55, QColor("#0c1c2a"))
    grad.setColorAt(1.0, QColor("#081018"))
    path = QPainterPath()
    path.addRoundedRect(rect, 46, 46)
    p.fillPath(path, grad)
    p.setPen(QPen(QColor("#2dd4bf"), max(2, int(pm.width() / 64))))
    p.drawPath(path)

    # Сетка прибора
    p.setPen(QPen(QColor(45, 212, 191, 28), max(1, int(pm.width() / 128))))
    step = pm.width() / 8
    for i in range(1, 8):
        p.drawLine(int(i * step), int(30), int(i * step), int(pm.height() - 30))
        p.drawLine(int(30), int(i * step), int(pm.width() - 30), int(i * step))

    # Линия A-скана
    scale = pm.width() / 256.0
    pts = [
        (34, 170), (58, 170), (72, 162), (86, 174), (100, 170), (112, 170),
        (124, 72), (136, 170), (156, 170), (172, 128), (186, 170),
        (202, 170), (214, 158), (226, 170),
    ]
    poly = QPolygonF([QPointF(x * scale, y * scale) for x, y in pts])
    p.setPen(QPen(QColor("#2dd4bf"), max(3, int(11 * scale)), Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    p.drawPolyline(poly)

    # Красный дефект и увеличительное стекло
    cx, cy, r = 180 * scale, 146 * scale, 34 * scale
    p.setPen(QPen(QColor("#ef4444"), max(2, int(7 * scale)), Qt.SolidLine, Qt.RoundCap))
    defect = QPolygonF([
        QPointF(170 * scale, 132 * scale), QPointF(178 * scale, 144 * scale),
        QPointF(171 * scale, 151 * scale), QPointF(182 * scale, 160 * scale),
        QPointF(190 * scale, 149 * scale), QPointF(184 * scale, 140 * scale),
    ])
    p.drawPolyline(defect)
    p.setPen(QPen(QColor(45, 212, 191, 210), max(2, int(8 * scale))))
    p.setBrush(Qt.NoBrush)
    p.drawEllipse(QPointF(cx, cy), r, r)
    p.drawLine(QPointF(cx + r * 0.72, cy + r * 0.72), QPointF(232 * scale, 232 * scale))
    p.end()


def icon_pixmap(size: int) -> QPixmap:
    pm = QPixmap(size, size)
    _draw_icon(pm)
    return pm


def app_icon() -> QIcon:
    icon = QIcon()
    for size in (16, 24, 32, 48, 64, 128, 256):
        icon.addPixmap(icon_pixmap(size))
    return icon


def _png_bytes(pm: QPixmap) -> bytes:
    data = QByteArray()
    buf = QBuffer(data)
    buf.open(QIODevice.WriteOnly)
    pm.save(buf, "PNG")
    buf.close()
    return bytes(data)


def save_ico(path: str) -> None:
    """Сохраняет многоразмерный .ico без сторонних библиотек."""
    sizes = (16, 24, 32, 48, 64, 128, 256)
    images = [(s, _png_bytes(icon_pixmap(s))) for s in sizes]
    header = struct.pack("<HHH", 0, 1, len(images))
    offset = 6 + 16 * len(images)
    entries = b""
    payload = b""
    for size, png in images:
        b = 0 if size >= 256 else size
        entries += struct.pack("<BBBBHHII", b, b, 0, 0, 1, 32, len(png), offset)
        payload += png
        offset += len(png)
    with open(path, "wb") as fh:
        fh.write(header + entries + payload)
