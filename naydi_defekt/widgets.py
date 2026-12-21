# -*- coding: utf-8 -*-
"""Общие визуальные компоненты: карточки, схема шва, A-скан."""

from __future__ import annotations

import math
import random

import numpy as np
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure
from PySide6.QtCore import (
    QEasingCurve,
    QPointF,
    Property,
    QPropertyAnimation,
    QRectF,
    Qt,
    QTimer,
    Signal,
)
from PySide6.QtGui import (
    QColor,
    QFont,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QPolygonF,
    QRadialGradient,
)
from PySide6.QtWidgets import (
    QFrame,
    QGraphicsOpacityEffect,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from .theme import COLORS


# --------------------------------------------------------------------------
# Мелкие фабрики
# --------------------------------------------------------------------------
def label(
    text: str,
    role: str | None = None,
    size: int | None = None,
    color: str | None = None,
    wrap: bool = True,
) -> QLabel:
    w = QLabel(text)
    w.setWordWrap(wrap)
    if role:
        w.setObjectName(role)
    parts = []
    if size:
        parts.append(f"font-size:{size}pt")
    if color:
        parts.append(f"color:{color}")
    if parts:
        # Не затираем objectName-стили: задаём только то, что нужно.
        base = w.styleSheet()
        w.setStyleSheet(f"{base};{';'.join(parts)}")
    return w


def chip(text: str, kind: str = "accent") -> QLabel:
    names = {"accent": "chip", "warn": "chipWarn", "danger": "chipDanger"}
    w = QLabel(text)
    w.setObjectName(names.get(kind, "chip"))
    w.setAlignment(Qt.AlignCenter)
    w.setSizePolicy(QSizePolicy.Maximum, QSizePolicy.Fixed)
    return w


class AnimatedButton(QPushButton):
    """Кнопка с плавной подсветкой контура при наведении."""

    def __init__(self, text: str = "", parent: QWidget | None = None):
        super().__init__(text, parent)
        self._glow = 0.0
        self._glow_anim = QPropertyAnimation(self, b"glow", self)
        self._glow_anim.setDuration(150)
        self._glow_anim.setEasingCurve(QEasingCurve.OutCubic)
        self.setAttribute(Qt.WA_Hover, True)

    def _get_glow(self) -> float:
        return self._glow

    def _set_glow(self, value: float):
        self._glow = float(value)
        self.update()

    glow = Property(float, _get_glow, _set_glow)

    def _animate_glow(self, target: float):
        self._glow_anim.stop()
        self._glow_anim.setStartValue(self._glow)
        self._glow_anim.setEndValue(target)
        self._glow_anim.start()

    def _ring_color(self) -> QColor:
        name = self.objectName()
        if name == "danger":
            return QColor(COLORS["bad"])
        if name == "primary":
            return QColor(COLORS["accent_light"])
        return QColor(COLORS["accent"])

    def enterEvent(self, event):
        self._animate_glow(1.0)
        super().enterEvent(event)

    def leaveEvent(self, event):
        self._animate_glow(0.0)
        super().leaveEvent(event)

    def paintEvent(self, event):
        super().paintEvent(event)
        if not self.isEnabled():
            return
        strength = max(self._glow, 0.55 if self.isDown() else 0.0)
        if strength <= 0.01:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        color = self._ring_color()
        color.setAlphaF(min(0.75, 0.75 * strength))
        p.setPen(QPen(color, 1.5))
        p.setBrush(Qt.NoBrush)
        p.drawRoundedRect(QRectF(self.rect()).adjusted(1.0, 1.0, -1.0, -1.0), 9, 9)
        p.end()


def make_button(text: str, slot=None, kind: str = "", tooltip: str = "") -> QPushButton:
    b = AnimatedButton(text)
    b.setCursor(Qt.PointingHandCursor)
    if kind:
        b.setObjectName(kind)
    if slot:
        b.clicked.connect(slot)
    if tooltip:
        b.setToolTip(tooltip)
    return b


def hline() -> QFrame:
    line = QFrame()
    line.setFixedHeight(1)
    line.setStyleSheet(f"background:{COLORS['stroke_soft']};border:none")
    return line


class HoverCard(QFrame):
    """Карточка с плавной подсветкой контура при наведении."""

    def __init__(self, parent: QWidget | None = None, radius: int = 14, glow_color: str | None = None):
        super().__init__(parent)
        self._hover_radius = radius
        self._glow_value = 0.0
        self._glow_color = QColor(glow_color or COLORS["accent"])
        self._hover_anim = QPropertyAnimation(self, b"glow", self)
        self._hover_anim.setDuration(180)
        self._hover_anim.setEasingCurve(QEasingCurve.OutCubic)
        self.setAttribute(Qt.WA_Hover, True)

    def _get_glow(self) -> float:
        return self._glow_value

    def _set_glow(self, value: float):
        self._glow_value = float(value)
        self.update()

    glow = Property(float, _get_glow, _set_glow)

    def _animate_glow(self, target: float):
        self._hover_anim.stop()
        self._hover_anim.setStartValue(self._glow_value)
        self._hover_anim.setEndValue(target)
        self._hover_anim.start()

    def enterEvent(self, event):
        self._animate_glow(1.0)
        super().enterEvent(event)

    def leaveEvent(self, event):
        self._animate_glow(0.0)
        super().leaveEvent(event)

    def paintEvent(self, event):
        super().paintEvent(event)
        if self._glow_value > 0.01:
            p = QPainter(self)
            p.setRenderHint(QPainter.Antialiasing)
            color = QColor(self._glow_color)
            color.setAlphaF(min(0.85, 0.85 * self._glow_value))
            p.setPen(QPen(color, 1.5))
            p.setBrush(Qt.NoBrush)
            p.drawRoundedRect(
                QRectF(self.rect()).adjusted(0.8, 0.8, -0.8, -0.8),
                self._hover_radius,
                self._hover_radius,
            )
            p.end()


class Card(QFrame):
    def __init__(self, parent: QWidget | None = None, margins: tuple = (20, 18, 20, 18), spacing: int = 12):
        super().__init__(parent)
        self.setObjectName("card")
        self.body = QVBoxLayout(self)
        self.body.setContentsMargins(*margins)
        self.body.setSpacing(spacing)

    def add(self, widget: QWidget, stretch: int = 0):
        self.body.addWidget(widget, stretch)
        return widget

    def add_layout(self, layout, stretch: int = 0):
        self.body.addLayout(layout, stretch)
        return layout


class StatCard(HoverCard):
    def __init__(self, caption: str, value: str = "0", hint: str = "", accent: str | None = None):
        super().__init__(glow_color=accent or COLORS["accent"])
        self.setObjectName("card")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(18, 15, 18, 15)
        lay.setSpacing(6)
        self.caption = label(caption.upper(), "tiny")
        self.caption.setStyleSheet(
            f"color:{COLORS['muted2']};font-size:8pt;letter-spacing:1px;font-weight:600"
        )
        self.value = label(value, "bigNumber")
        if accent:
            self.value.setStyleSheet(f"color:{accent};font-size:25pt;font-weight:700")
        self.hint = label(hint, "tiny")
        lay.addWidget(self.caption)
        lay.addWidget(self.value)
        lay.addWidget(self.hint)

    def set_value(self, value: str, hint: str | None = None, animate: bool = False):
        changed = self.value.text() != value
        self.value.setText(value)
        if hint is not None:
            self.hint.setText(hint)
        if animate and changed:
            self._pop_value()

    def _pop_value(self):
        if getattr(self, "_pop_anim", None) is not None:
            try:
                self._pop_anim.stop()
            except RuntimeError:
                pass
        effect = QGraphicsOpacityEffect(self.value)
        self.value.setGraphicsEffect(effect)
        anim = QPropertyAnimation(effect, b"opacity", self)
        anim.setDuration(460)
        anim.setStartValue(0.2)
        anim.setEndValue(1.0)
        anim.setEasingCurve(QEasingCurve.OutBack)
        anim.finished.connect(lambda: self.value.setGraphicsEffect(None))
        self._pop_anim = anim
        anim.start()


class ScoreRing(QWidget):
    """Круговой индикатор процента правильных ответов."""

    def __init__(self, value: float = 0.0, caption: str = "средний результат"):
        super().__init__()
        self._value = max(0.0, min(100.0, value))
        self._caption = caption
        self.setMinimumSize(150, 150)
        self.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)

    def set_value(self, value: float, caption: str | None = None):
        self._value = max(0.0, min(100.0, float(value)))
        if caption is not None:
            self._caption = caption
        self.update()

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        side = min(self.width(), self.height()) - 18
        rect = QRectF((self.width() - side) / 2, (self.height() - side) / 2, side, side)
        p.setPen(QPen(QColor(COLORS["stroke_soft"]), 12, Qt.SolidLine, Qt.RoundCap))
        p.drawArc(rect, 0, 360 * 16)
        color = COLORS["accent"]
        if self._value >= 90:
            color = COLORS["ok"]
        elif self._value < 60:
            color = COLORS["bad"]
        elif self._value < 75:
            color = COLORS["warn"]
        p.setPen(QPen(QColor(color), 12, Qt.SolidLine, Qt.RoundCap))
        p.drawArc(rect, 90 * 16, -int(360 * 16 * self._value / 100))
        p.setPen(QColor(COLORS["text"]))
        f = QFont("Segoe UI", 20, QFont.Bold)
        p.setFont(f)
        p.drawText(rect.adjusted(0, -12, 0, -12), Qt.AlignCenter, f"{self._value:.0f}%")
        p.setPen(QColor(COLORS["muted"]))
        f2 = QFont("Segoe UI", 8)
        p.setFont(f2)
        p.drawText(rect.adjusted(0, 40, 0, 40), Qt.AlignCenter, self._caption)
        p.end()


# --------------------------------------------------------------------------
# Схема сварного соединения
# --------------------------------------------------------------------------
# --------------------------------------------------------------------------
# Мини-диаграммы для раздела «Обучение»
# --------------------------------------------------------------------------
class TheoryDiagram(QWidget):
    """Небольшая анимированная схема к тезису теории.

    ``kind`` — номер раздела (1–6). Все схемы условные и учебные.
    """

    def __init__(self, kind: int, parent: QWidget | None = None):
        super().__init__(parent)
        self.kind = max(1, min(6, int(kind)))
        self._phase = 0.0
        self.setMinimumSize(210, 122)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        self._timer = QTimer(self)
        self._timer.setInterval(33)
        self._timer.timeout.connect(self._tick)

    def _tick(self):
        self._phase += 0.033
        self.update()

    def showEvent(self, event):
        self._timer.start()
        super().showEvent(event)

    def hideEvent(self, event):
        self._timer.stop()
        super().hideEvent(event)

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        scale = min(w / 260.0, h / 150.0)
        p.translate((w - 260.0 * scale) / 2, (h - 150.0 * scale) / 2)
        p.scale(scale, scale)

        p.setPen(QPen(QColor(COLORS["stroke_soft"]), 1.1))
        p.setBrush(QColor(COLORS["plot"]))
        p.drawRoundedRect(QRectF(0.6, 0.6, 258.8, 148.8), 10, 10)
        {
            1: self._draw_echo,
            2: self._draw_tract,
            3: self._draw_contact,
            4: self._draw_waves,
            5: self._draw_ascan,
            6: self._draw_limits,
        }[self.kind](p)
        p.end()

    # ------------------------------------------------------------------
    @staticmethod
    def _pulse_dot(p: QPainter, a: QPointF, b: QPointF, phase: float, color: QColor):
        cycle = (phase * 0.7) % 1.0
        if cycle < 0.45:
            u = cycle / 0.45
        elif cycle < 0.9:
            u = 1.0 - (cycle - 0.45) / 0.45
        else:
            return
        u = u * u * (3 - 2 * u)
        head = QPointF(a.x() + (b.x() - a.x()) * u, a.y() + (b.y() - a.y()) * u)
        glow = QRadialGradient(head, 8)
        glow.setColorAt(0, QColor(color.red(), color.green(), color.blue(), 150))
        glow.setColorAt(1, QColor(color.red(), color.green(), color.blue(), 0))
        p.setPen(Qt.NoPen)
        p.setBrush(glow)
        p.drawEllipse(head, 8, 8)
        p.setBrush(QColor(235, 255, 252))
        p.drawEllipse(head, 1.8, 1.8)

    @staticmethod
    def _steel(p: QPainter, rect: QRectF):
        grad = QLinearGradient(0, rect.top(), 0, rect.bottom())
        grad.setColorAt(0, QColor("#46596b"))
        grad.setColorAt(1, QColor("#293845"))
        p.setPen(QPen(QColor("#5f7689"), 1.2))
        p.setBrush(grad)
        p.drawRoundedRect(rect, 5, 5)

    @staticmethod
    def _tiny(p: QPainter, x: float, y: float, text: str, color: str = None, align=Qt.AlignLeft):
        p.setPen(QColor(color or COLORS["muted2"]))
        p.setFont(QFont("Segoe UI", 7))
        p.drawText(QRectF(x, y, 246, 12), align, text)

    def _draw_echo(self, p: QPainter):
        self._steel(p, QRectF(14, 76, 232, 44))
        p.setPen(QPen(QColor(196, 132, 52, 60), 9))
        p.drawLine(64, 76, 64, 120)
        defect = QPointF(172, 96)
        p.setPen(QPen(QColor("#ef4444"), 2.2, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.drawPolyline(
            QPolygonF(
                [
                    QPointF(defect.x() - 6, defect.y() - 13),
                    QPointF(defect.x() + 2, defect.y() - 5),
                    QPointF(defect.x() - 4, defect.y() + 4),
                    QPointF(defect.x() + 5, defect.y() + 12),
                ]
            )
        )
        blink = 0.5 + 0.5 * math.sin(self._phase * 2.6)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(239, 68, 68, int(45 + 45 * blink)))
        p.drawEllipse(defect, 15, 15)

        probe = QPolygonF(
            [QPointF(46, 74), QPointF(88, 74), QPointF(80, 44), QPointF(54, 44)]
        )
        grad = QLinearGradient(0, 44, 0, 74)
        grad.setColorAt(0, QColor("#355a70"))
        grad.setColorAt(1, QColor("#17303f"))
        p.setPen(QPen(QColor(COLORS["accent"]), 1.4))
        p.setBrush(grad)
        p.drawPolygon(probe)
        p.setPen(QColor(COLORS["accent_light"]))
        p.setFont(QFont("Segoe UI", 7, QFont.DemiBold))
        p.drawText(QRectF(50, 30, 40, 12), Qt.AlignHCenter, "ПЭП")

        start = QPointF(67, 76)
        p.setPen(QPen(QColor(94, 234, 212, 95), 1.1, Qt.DashLine))
        p.drawLine(start, defect)
        self._pulse_dot(p, start, defect, self._phase, QColor(94, 234, 212))
        ring = (self._phase * 0.9) % 1.0
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(QColor(239, 68, 68, int(120 * (1 - ring))), 1.0))
        p.drawEllipse(defect, 5 + ring * 15, 5 + ring * 15)
        self._tiny(p, 14, 132, "импульс уходит в металл и возвращается эхом")

    def _draw_tract(self, p: QPainter):
        labels = ["ГЕН", "ПЭП", "ОБЪЕКТ", "ЭКРАН"]
        for i, name in enumerate(labels):
            x = 8 + i * 62
            p.setPen(QPen(QColor(COLORS["stroke"]), 1))
            p.setBrush(QColor("#14273a"))
            p.drawRoundedRect(QRectF(x, 22, 50, 26), 6, 6)
            p.setPen(QColor(COLORS["muted"] if i != 2 else "#d9b076"))
            p.setFont(QFont("Segoe UI", 7, QFont.DemiBold))
            p.drawText(QRectF(x, 22, 50, 26), Qt.AlignCenter, name)
            if i < 3:
                p.setPen(QPen(QColor(45, 212, 191, 80), 1))
                p.drawLine(QPointF(x + 50, 35), QPointF(x + 62, 35))

        cycle = (self._phase * 0.45) % 1.0
        x = 8 + cycle * 248
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(94, 234, 212, 190))
        p.drawEllipse(QPointF(x, 35), 2.6, 2.6)

        plot = QRectF(28, 64, 204, 62)
        p.setPen(QPen(QColor(COLORS["plot_grid"]), 0.8))
        p.setBrush(QColor("#081019"))
        p.drawRoundedRect(plot, 5, 5)
        p.setPen(QPen(QColor(COLORS["plot_grid"]), 0.6))
        for gx in range(48, 230, 26):
            p.drawLine(QPointF(gx, 66), QPointF(gx, 124))
        for gy in range(76, 124, 14):
            p.drawLine(QPointF(30, gy), QPointF(230, gy))

        base = 120.0
        for cx, amp, wd in ((52, 34, 2.4), (126, 22, 3.4), (204, 17, 4.4)):
            path = QPainterPath()
            path.moveTo(cx - 12, base)
            path.cubicTo(cx - wd, base - amp, cx + wd, base - amp, cx + 12, base)
            p.setPen(QPen(QColor(94, 234, 212, 220), 1.4))
            p.setBrush(Qt.NoBrush)
            p.drawPath(path)
        sweep = 28 + (self._phase * 120) % 204
        grad = QLinearGradient(sweep - 8, 0, sweep + 8, 0)
        grad.setColorAt(0, QColor(94, 234, 212, 0))
        grad.setColorAt(0.5, QColor(94, 234, 212, 70))
        grad.setColorAt(1, QColor(94, 234, 212, 0))
        p.fillRect(QRectF(sweep - 8, 64, 16, 62), grad)
        self._tiny(p, 14, 132, "генератор → преобразователь → приёмник → A-scan")

    def _draw_contact(self, p: QPainter):
        self._steel(p, QRectF(14, 76, 232, 44))
        # Шероховатая и подготовленная поверхность.
        rough = QPainterPath()
        rough.moveTo(14, 76)
        for i in range(14):
            rough.lineTo(14 + i * 7, 76 + (3 if i % 2 else -1))
        p.setPen(QPen(QColor("#ef4444"), 1.3))
        p.setBrush(Qt.NoBrush)
        p.drawPath(rough)
        p.setPen(QPen(QColor(45, 212, 191, 130), 3))
        p.drawLine(112, 75, 246, 75)

        probe = QPolygonF(
            [QPointF(142, 74), QPointF(184, 74), QPointF(176, 42), QPointF(150, 42)]
        )
        grad = QLinearGradient(0, 42, 0, 74)
        grad.setColorAt(0, QColor("#355a70"))
        grad.setColorAt(1, QColor("#17303f"))
        p.setPen(QPen(QColor(COLORS["accent"]), 1.4))
        p.setBrush(grad)
        p.drawPolygon(probe)
        p.setPen(QPen(QColor(94, 234, 212, 110), 1, Qt.DashLine))
        p.drawLine(QPointF(163, 75), QPointF(204, 112))

        p.setPen(QColor(COLORS["muted2"]))
        p.setFont(QFont("Segoe UI", 7))
        p.drawText(QRectF(16, 56, 92, 12), Qt.AlignLeft, "шероховатость")
        p.setPen(QColor(COLORS["accent_light"]))
        p.drawText(QRectF(188, 56, 58, 12), Qt.AlignLeft, "контакт")
        self._tiny(p, 14, 132, "чистая поверхность и контактная среда передают волну")

        wave = (self._phase * 1.1) % 1.0
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(QColor(94, 234, 212, int(120 * (1 - wave))), 1.0))
        p.drawEllipse(QPointF(163, 75), 8 + wave * 26, 4 + wave * 10)

    def _draw_waves(self, p: QPainter):
        p.setPen(QPen(QColor(COLORS["stroke"]), 1))
        p.drawLine(46, 46, 232, 46)
        p.drawLine(46, 104, 232, 104)
        p.setPen(QColor(COLORS["muted"]))
        p.setFont(QFont("Segoe UI", 7, QFont.DemiBold))
        p.drawText(QRectF(8, 34, 36, 24), Qt.AlignLeft | Qt.AlignVCenter, "прод.")
        p.drawText(QRectF(8, 92, 36, 24), Qt.AlignLeft | Qt.AlignVCenter, "попер.")

        p.setPen(Qt.NoPen)
        for i in range(8):
            dx = 5 * math.sin(self._phase * 4.2 - i * 0.8)
            p.setBrush(QColor(94, 234, 212, 190))
            p.drawEllipse(QPointF(54 + i * 23 + dx, 46), 3.4, 3.4)
            dy = 6 * math.sin(self._phase * 4.2 - i * 0.8)
            p.setBrush(QColor(245, 158, 11, 180))
            p.drawEllipse(QPointF(54 + i * 23, 104 + dy), 3.4, 3.4)

        arrow = (self._phase * 26) % 176
        p.setPen(QPen(QColor(94, 234, 212, 110), 1.2))
        p.drawLine(QPointF(48 + arrow, 32), QPointF(62 + arrow, 32))
        p.drawLine(QPointF(62 + arrow, 32), QPointF(57 + arrow, 29))
        p.drawLine(QPointF(62 + arrow, 32), QPointF(57 + arrow, 35))
        p.setPen(QPen(QColor(245, 158, 11, 110), 1.2))
        p.drawLine(QPointF(48 + arrow, 118), QPointF(62 + arrow, 118))
        p.drawLine(QPointF(62 + arrow, 118), QPointF(57 + arrow, 115))
        p.drawLine(QPointF(62 + arrow, 118), QPointF(57 + arrow, 121))
        self._tiny(p, 14, 132, "продольная — вдоль луча, поперечная — поперёк")

    def _draw_ascan(self, p: QPainter):
        plot = QRectF(20, 18, 220, 106)
        p.setPen(QPen(QColor(COLORS["plot_grid"]), 0.8))
        p.setBrush(QColor("#081019"))
        p.drawRoundedRect(plot, 6, 6)
        for gx in range(40, 232, 26):
            p.drawLine(QPointF(gx, 20), QPointF(gx, 122))
        for gy in range(30, 122, 18):
            p.drawLine(QPointF(22, gy), QPointF(238, gy))

        base = 116.0
        peaks = ((44, 78, 2.6, "1"), (122, 44, 3.0, "2"), (204, 34, 4.2, "3"))
        for cx, amp, wd, tag in peaks:
            path = QPainterPath()
            path.moveTo(cx - 10, base)
            path.cubicTo(cx - wd, base - amp, cx + wd, base - amp, cx + 10, base)
            p.setPen(QPen(QColor(94, 234, 212, 225), 1.5))
            p.setBrush(Qt.NoBrush)
            p.drawPath(path)
            p.setPen(QColor(COLORS["muted2"]))
            p.setFont(QFont("Segoe UI", 6.5, QFont.DemiBold))
            p.drawText(QRectF(cx - 6, 28, 12, 12), Qt.AlignCenter, tag)

        sweep = 22 + (self._phase * 100) % 216
        grad = QLinearGradient(sweep - 9, 0, sweep + 9, 0)
        grad.setColorAt(0, QColor(94, 234, 212, 0))
        grad.setColorAt(0.5, QColor(94, 234, 212, 65))
        grad.setColorAt(1, QColor(94, 234, 212, 0))
        p.fillRect(QRectF(sweep - 9, 18, 18, 106), grad)
        self._tiny(p, 22, 130, "1 — зондирующий · 2 — дефект · 3 — донный")

    def _draw_limits(self, p: QPainter):
        self._steel(p, QRectF(14, 66, 232, 54))
        weld = QLinearGradient(0, 62, 0, 120)
        weld.setColorAt(0, QColor("#b58a55"))
        weld.setColorAt(1, QColor("#7c5b38"))
        p.setPen(QPen(QColor("#d4a76b"), 1.1))
        p.setBrush(weld)
        p.drawPolygon(
            QPolygonF(
                [
                    QPointF(114, 66),
                    QPointF(146, 66),
                    QPointF(136, 120),
                    QPointF(124, 120),
                ]
            )
        )
        p.setPen(QPen(QColor("#ef4444"), 2.2, Qt.SolidLine, Qt.RoundCap))
        p.drawLine(QPointF(130, 76), QPointF(130, 108))

        for x, sgn in ((44, 1), (216, -1)):
            probe = QPolygonF(
                [
                    QPointF(x - 18, 42),
                    QPointF(x + 18, 42),
                    QPointF(x + 12, 66),
                    QPointF(x - 12, 66),
                ]
            )
            grad = QLinearGradient(0, 42, 0, 66)
            grad.setColorAt(0, QColor("#355a70"))
            grad.setColorAt(1, QColor("#17303f"))
            p.setPen(QPen(QColor(COLORS["accent"]), 1.2))
            p.setBrush(grad)
            p.drawPolygon(probe)
            p.setPen(QPen(QColor(94, 234, 212, 95), 1, Qt.DashLine))
            p.drawLine(QPointF(x + sgn * 6, 66), QPointF(130 - sgn * 6, 92))

        p.setPen(QColor("#ff9b9b"))
        p.setFont(QFont("Segoe UI", 7))
        p.drawText(QRectF(152, 74, 96, 12), Qt.AlignLeft, "нужен второй угол")
        self._tiny(p, 14, 132, "один луч может не увидеть плоский дефект")


class WeldDiagram(QWidget):
    """Условная схема стыкового соединения с преобразователем и лучом."""

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.defect: str | None = None
        self.depth = 20.0
        self.show_label = False
        self.caption = True
        self.setMinimumSize(300, 210)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self._phase = 0.0
        self._timer = QTimer(self)
        self._timer.setInterval(40)
        self._timer.timeout.connect(self._tick)

    def _tick(self):
        self._phase += 0.04
        self.update()

    def showEvent(self, event):
        self._timer.start()
        super().showEvent(event)

    def hideEvent(self, event):
        self._timer.stop()
        super().hideEvent(event)

    def set_state(
        self,
        defect: str | None,
        depth: float = 20.0,
        *,
        show_label: bool = False,
        caption: bool = True,
    ):
        self.defect = defect
        self.depth = float(depth)
        self.show_label = show_label
        self.caption = caption
        self.update()

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        scale = min(w / 660.0, h / 380.0)
        p.translate((w - 660 * scale) / 2, (h - 380 * scale) / 2)
        p.scale(scale, scale)

        if self.caption:
            p.setPen(QColor(COLORS["muted2"]))
            p.setFont(QFont("Segoe UI", 8, QFont.DemiBold))
            p.drawText(24, 26, "СХЕМА СВАРНОГО СОЕДИНЕНИЯ · УСЛОВНО")

        self._draw_grid(p)
        self._draw_plates(p)
        self._draw_scan_sweep(p)
        self._draw_dimension(p)
        self._draw_probe_and_beam(p)
        if self.defect:
            self._draw_defect(p)
        else:
            self._draw_control_zone(p)
        self._draw_travelling_pulse(p)
        p.end()

    def _draw_grid(self, p: QPainter):
        p.setPen(QPen(QColor(35, 58, 81, 80), 1))
        for x in range(30, 660, 40):
            p.drawLine(x, 48, x, 340)
        for y in range(60, 350, 40):
            p.drawLine(20, y, 640, y)

    def _draw_plates(self, p: QPainter):
        plate = QLinearGradient(0, 180, 0, 310)
        plate.setColorAt(0, QColor("#536578"))
        plate.setColorAt(1, QColor("#3a4858"))
        left = QPolygonF([QPointF(70, 185), QPointF(285, 185), QPointF(323, 305), QPointF(70, 305)])
        right = QPolygonF([QPointF(375, 185), QPointF(590, 185), QPointF(590, 305), QPointF(337, 305)])
        p.setPen(QPen(QColor("#6d8297"), 2))
        p.setBrush(plate)
        p.drawPolygon(left)
        p.drawPolygon(right)

        # Зона термического влияния
        p.setPen(QPen(QColor(196, 132, 52, 70), 13))
        p.drawLine(285, 185, 323, 305)
        p.drawLine(375, 185, 337, 305)

        # Шов
        weld_grad = QLinearGradient(0, 170, 0, 310)
        weld_grad.setColorAt(0, QColor("#b58a55"))
        weld_grad.setColorAt(1, QColor("#7c5b38"))
        p.setBrush(weld_grad)
        p.setPen(QPen(QColor("#d4a76b"), 1.6))
        p.drawPolygon(
            QPolygonF([QPointF(285, 185), QPointF(375, 185), QPointF(337, 305), QPointF(323, 305)])
        )
        cap = QPainterPath()
        cap.moveTo(264, 187)
        cap.cubicTo(294, 166, 362, 166, 396, 187)
        cap.lineTo(378, 197)
        cap.cubicTo(354, 184, 306, 184, 282, 197)
        cap.closeSubpath()
        p.setBrush(weld_grad)
        p.setPen(QPen(QColor("#d4a76b"), 1.4))
        p.drawPath(cap)

        root = QPainterPath()
        root.moveTo(321, 305)
        root.cubicTo(326, 318, 346, 318, 350, 305)
        root.lineTo(337, 305)
        p.setBrush(QColor("#8b6744"))
        p.drawPath(root)

        p.setPen(QColor(COLORS["muted"]))
        p.setFont(QFont("Segoe UI", 9))
        p.drawText(88, 325, "Основной металл")
        p.drawText(QRectF(267, 320, 80, 20), Qt.AlignHCenter, "шов")
        p.drawText(QRectF(66, 156, 100, 20), Qt.AlignLeft, "t = 40 мм")
        if not self.defect:
            p.setPen(QColor(COLORS["muted2"]))
            p.drawText(300, 325, "корень шва")

    def _draw_dimension(self, p: QPainter):
        p.setPen(QPen(QColor(COLORS["muted2"]), 1.2))
        p.drawLine(50, 185, 50, 305)
        p.drawLine(43, 185, 57, 185)
        p.drawLine(43, 305, 57, 305)
        p.setBrush(QColor(COLORS["muted2"]))
        p.setPen(Qt.NoPen)
        p.drawPolygon(
            QPolygonF([QPointF(50, 196), QPointF(45, 186), QPointF(55, 186)])
        )
        p.drawPolygon(
            QPolygonF([QPointF(50, 294), QPointF(45, 304), QPointF(55, 304)])
        )
        p.save()
        p.translate(28, 245)
        p.rotate(-90)
        p.setPen(QColor(COLORS["muted"]))
        p.setFont(QFont("Segoe UI", 8))
        p.drawText(-16, 0, "40 мм")
        p.restore()

    def _draw_probe_and_beam(self, p: QPainter):
        # Призма преобразователя
        wedge = QPolygonF(
            [QPointF(438, 118), QPointF(552, 118), QPointF(536, 78), QPointF(454, 78)]
        )
        grad = QLinearGradient(0, 78, 0, 118)
        grad.setColorAt(0, QColor("#2b4a5f"))
        grad.setColorAt(1, QColor("#173244"))
        p.setBrush(grad)
        p.setPen(QPen(QColor(COLORS["accent"]), 1.8))
        p.drawPolygon(wedge)
        p.setBrush(QColor("#2dd4bf"))
        p.setPen(Qt.NoPen)
        p.drawRoundedRect(QRectF(470, 58, 50, 20), 5, 5)
        blink = 0.55 + 0.45 * math.sin(self._phase * 3.4)
        p.setBrush(QColor(45, 212, 191, int(110 + 120 * blink)))
        p.drawRoundedRect(QRectF(476, 63, 38, 8), 3, 3)
        p.setPen(QColor(COLORS["accent_light"]))
        p.setFont(QFont("Segoe UI", 9, QFont.DemiBold))
        p.drawText(462, 102, "ПЭП")
        p.setPen(QColor(COLORS["muted"]))
        p.setFont(QFont("Segoe UI", 9))
        p.drawText(556, 104, "α ≈ 60°")

        depth = min(max(self.depth, 2), 39)
        y = 185 + depth / 40 * 110
        start = QPointF(493, 119)
        target = QPointF(337, y)
        if not self.defect:
            target = QPointF(337, 305)

        beam_alpha = int(68 + 34 * (0.5 + 0.5 * math.sin(self._phase * 2.1)))
        p.setPen(QPen(QColor(45, 212, 191, beam_alpha), 10, Qt.SolidLine, Qt.RoundCap))
        p.drawLine(start, target)
        p.setPen(QPen(QColor(COLORS["accent"]), 1.4, Qt.DashLine))
        p.drawLine(start, target)
        p.setBrush(QColor(COLORS["accent"]))
        p.setPen(Qt.NoPen)
        p.drawEllipse(target, 4.5, 4.5)

    def _draw_scan_sweep(self, p: QPainter):
        """Бегущая зона контроля вдоль шва."""
        sweep = 268 + (self._phase * 58) % 148
        grad = QLinearGradient(sweep - 20, 0, sweep + 20, 0)
        grad.setColorAt(0.0, QColor(94, 234, 212, 0))
        grad.setColorAt(0.5, QColor(94, 234, 212, 24))
        grad.setColorAt(1.0, QColor(94, 234, 212, 0))
        p.fillRect(QRectF(sweep - 20, 160, 40, 160), grad)
        p.setPen(QPen(QColor(94, 234, 212, 75), 1))
        p.drawLine(QPointF(sweep, 168), QPointF(sweep, 312))

    def _draw_travelling_pulse(self, p: QPainter):
        """Импульс, бегущий от преобразователя к отражателю."""
        depth = min(max(self.depth, 2), 39)
        start = QPointF(493, 119)
        target = QPointF(337, 185 + depth / 40 * 110 if self.defect else 305)

        t = (self._phase * 0.55) % 1.0
        ease = t * t * (3 - 2 * t)
        prev_t = max(0.0, t - 0.055)
        prev_ease = prev_t * prev_t * (3 - 2 * prev_t)

        head = QPointF(
            start.x() + (target.x() - start.x()) * ease,
            start.y() + (target.y() - start.y()) * ease,
        )
        tail = QPointF(
            start.x() + (target.x() - start.x()) * prev_ease,
            start.y() + (target.y() - start.y()) * prev_ease,
        )
        p.setPen(QPen(QColor(180, 255, 245, 210), 2.4, Qt.SolidLine, Qt.RoundCap))
        p.drawLine(tail, head)

        glow = QRadialGradient(head, 16)
        glow.setColorAt(0, QColor(94, 234, 212, 150))
        glow.setColorAt(1, QColor(94, 234, 212, 0))
        p.setPen(Qt.NoPen)
        p.setBrush(glow)
        p.drawEllipse(head, 16, 16)
        p.setBrush(QColor(220, 255, 250))
        p.drawEllipse(head, 2.6, 2.6)

        # Кольца у отражателя в момент прихода импульса.
        if t < 0.22:
            radius = 3 + (t / 0.22) * 26
            alpha = int(130 * (1 - t / 0.22))
            p.setBrush(Qt.NoBrush)
            p.setPen(QPen(QColor(94, 234, 212, alpha), 1.3))
            p.drawEllipse(target, radius, radius)

    def _defect_y(self) -> float:
        return 185 + min(max(self.depth, 2), 39) / 40 * 110

    def _draw_control_zone(self, p: QPainter):
        p.setPen(QPen(QColor(148, 168, 188, 95), 1.2, Qt.DashLine))
        p.setBrush(Qt.NoBrush)
        rect = QRectF(294, 196, 86, 96)
        p.drawRoundedRect(rect, 8, 8)
        p.setPen(QColor(COLORS["muted2"]))
        p.setFont(QFont("Segoe UI", 8))
        p.drawText(rect.adjusted(0, -16, 0, 0), Qt.AlignHCenter, "зона контроля")

    def _draw_defect(self, p: QPainter):
        x, y = 337.0, self._defect_y()
        color = QColor("#ef4444")
        breath = 0.72 + 0.28 * (0.5 + 0.5 * math.sin(self._phase * 2.6))
        glow = QRadialGradient(QPointF(x, y), 38)
        glow.setColorAt(0, QColor(239, 68, 68, int(120 * breath)))
        glow.setColorAt(1, QColor(239, 68, 68, 0))
        p.setPen(Qt.NoPen)
        p.setBrush(glow)
        p.drawEllipse(QPointF(x, y), 34 + 3 * breath, 34 + 3 * breath)

        # Расходящееся кольцо, подчёркивающее отражатель.
        ring_t = (self._phase * 0.85) % 1.0
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(QColor(239, 68, 68, int(95 * (1 - ring_t))), 1.2))
        p.drawEllipse(QPointF(x, y), 18 + ring_t * 30, 18 + ring_t * 30)
        p.setPen(Qt.NoPen)

        p.setPen(QPen(color, 3.2, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.setBrush(Qt.NoBrush)
        name = self.defect
        if name == "Трещина":
            path = QPolygonF(
                [
                    QPointF(x - 6, y - 18), QPointF(x + 2, y - 8),
                    QPointF(x - 6, y - 1), QPointF(x + 5, y + 8),
                    QPointF(x - 2, y + 17),
                ]
            )
            p.drawPolyline(path)
        elif name == "Поры":
            p.setBrush(QColor(20, 30, 40))
            for dx, dy, r in ((-15, -6, 6), (2, -14, 4.5), (12, 1, 7), (-7, 9, 5), (3, 15, 3.5)):
                p.drawEllipse(QPointF(x + dx, y + dy), r, r)
        elif name == "Непровар":
            p.setPen(QPen(color, 4, Qt.SolidLine, Qt.RoundCap))
            p.drawLine(QPointF(x - 20, y - 2), QPointF(x + 20, y + 1))
            p.setPen(QPen(color, 1.6))
            for dx in (-15, -7, 1, 9, 16):
                p.drawLine(QPointF(x + dx, y - 5), QPointF(x + dx + 2, y + 4))
        else:
            p.setBrush(QColor(120, 85, 180, 80))
            p.drawPolygon(
                QPolygonF(
                    [
                        QPointF(x - 20, y - 3), QPointF(x - 9, y - 13),
                        QPointF(x + 4, y - 8), QPointF(x + 18, y - 12),
                        QPointF(x + 12, y + 4), QPointF(x + 19, y + 12),
                        QPointF(x - 2, y + 9), QPointF(x - 13, y + 13),
                    ]
                )
            )

        p.setPen(QColor("#ff9b9b"))
        p.setFont(QFont("Segoe UI", 9.5, QFont.DemiBold))
        p.drawText(150, y + 4, name)
        p.setPen(QPen(QColor(239, 68, 68, 160), 1))
        p.drawLine(218, y + 1, x - 24, y)
        if self.show_label:
            p.setPen(QColor(COLORS["warn"]))
            p.setFont(QFont("Segoe UI", 8.5))
            p.drawText(150, y + 19, f"h ≈ {self.depth:.0f} мм")


# --------------------------------------------------------------------------
# Живая сцена для главного экрана
# --------------------------------------------------------------------------
class HeroWeld(QWidget):
    """Декоративная схема: импульс идёт от ПЭП к дефекту и возвращается эхом.

    Виджет полностью декоративный — он не связан с оценкой ответов и
    показывает лишь принцип «излучение → отражение → приём».
    """

    _START = QPointF(420.0, 128.0)
    _TARGET = QPointF(300.0, 206.0)

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self._phase = 0.0
        self.setMinimumSize(360, 210)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self._timer = QTimer(self)
        self._timer.setInterval(33)
        self._timer.timeout.connect(self._tick)

    def _tick(self):
        self._phase += 0.033
        self.update()

    def showEvent(self, event):
        self._timer.start()
        super().showEvent(event)

    def hideEvent(self, event):
        self._timer.stop()
        super().hideEvent(event)

    # ------------------------------------------------------------------
    @staticmethod
    def _lerp(a: QPointF, b: QPointF, u: float) -> QPointF:
        return QPointF(a.x() + (b.x() - a.x()) * u, a.y() + (b.y() - a.y()) * u)

    @staticmethod
    def _ease(u: float) -> float:
        return u * u * (3.0 - 2.0 * u)

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        scale = min(w / 560.0, h / 300.0)
        p.translate((w - 560.0 * scale) / 2, (h - 300.0 * scale) / 2)
        p.scale(scale, scale)

        self._draw_background(p)
        self._draw_sweep(p)
        self._draw_weld(p)
        self._draw_beam(p)
        self._draw_defect(p)
        self._draw_pulse(p)
        self._draw_probe(p)
        self._draw_badges(p)
        p.end()

    # ------------------------------------------------------------------
    def _draw_background(self, p: QPainter):
        bg = QLinearGradient(0, 0, 0, 300)
        bg.setColorAt(0, QColor("#0d1b29"))
        bg.setColorAt(1, QColor("#0a141d"))
        p.setPen(QPen(QColor(COLORS["stroke_soft"]), 1.2))
        p.setBrush(bg)
        p.drawRoundedRect(QRectF(0.6, 0.6, 558.8, 298.8), 15, 15)

        p.setPen(Qt.NoPen)
        p.setBrush(QColor(94, 234, 212, 14))
        for gx in range(24, 552, 22):
            for gy in range(24, 292, 22):
                p.drawEllipse(QPointF(gx, gy), 0.8, 0.8)

    def _draw_sweep(self, p: QPainter):
        sweep = 22.0 + (self._phase * 86.0) % 520.0
        grad = QLinearGradient(sweep - 32, 0, sweep + 32, 0)
        grad.setColorAt(0.0, QColor(94, 234, 212, 0))
        grad.setColorAt(0.5, QColor(94, 234, 212, 20))
        grad.setColorAt(1.0, QColor(94, 234, 212, 0))
        p.fillRect(QRectF(sweep - 32, 10, 64, 280), grad)

    def _draw_weld(self, p: QPainter):
        plate = QLinearGradient(0, 138, 0, 276)
        plate.setColorAt(0, QColor("#4a5f73"))
        plate.setColorAt(1, QColor("#273643"))
        p.setPen(QPen(QColor("#6d8297"), 1.6))
        p.setBrush(plate)
        p.drawPolygon(
            QPolygonF(
                [
                    QPointF(26, 150),
                    QPointF(233, 150),
                    QPointF(261, 276),
                    QPointF(26, 276),
                ]
            )
        )
        p.drawPolygon(
            QPolygonF(
                [
                    QPointF(327, 150),
                    QPointF(534, 150),
                    QPointF(534, 276),
                    QPointF(299, 276),
                ]
            )
        )

        # Зона термического влияния.
        p.setPen(QPen(QColor(196, 132, 52, 52), 11))
        p.drawLine(233, 150, 261, 276)
        p.drawLine(327, 150, 299, 276)

        # Собственно шов.
        weld = QLinearGradient(0, 138, 0, 276)
        weld.setColorAt(0, QColor("#c39a62"))
        weld.setColorAt(0.5, QColor("#a87c4a"))
        weld.setColorAt(1, QColor("#7d5935"))
        p.setBrush(weld)
        p.setPen(QPen(QColor("#d9b076"), 1.4))
        p.drawPolygon(
            QPolygonF(
                [
                    QPointF(233, 150),
                    QPointF(327, 150),
                    QPointF(299, 276),
                    QPointF(261, 276),
                ]
            )
        )

        cap = QPainterPath()
        cap.moveTo(210, 152)
        cap.cubicTo(250, 124, 310, 124, 350, 152)
        cap.lineTo(331, 163)
        cap.cubicTo(300, 145, 260, 145, 229, 163)
        cap.closeSubpath()
        p.setBrush(weld)
        p.setPen(QPen(QColor("#d9b076"), 1.4))
        p.drawPath(cap)

        # Чешуйки.
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(QColor(88, 58, 30, 120), 1.5))
        for i, x in enumerate(range(228, 336, 18)):
            wobble = 1.6 * math.sin(i * 0.9)
            p.drawArc(QRectF(x - 11, 158 + wobble, 22, 24), 15 * 16, 150 * 16)
        p.setPen(QPen(QColor(255, 226, 180, 55), 1.2))
        p.drawArc(QRectF(222, 158, 116, 22), 10 * 16, 160 * 16)

        # Корень шва.
        root = QPainterPath()
        root.moveTo(281, 276)
        root.cubicTo(284, 288, 316, 288, 319, 276)
        root.lineTo(299, 276)
        p.setBrush(QColor("#8b6744"))
        p.setPen(Qt.NoPen)
        p.drawPath(root)

        # Подписи.
        p.setPen(QColor(COLORS["muted2"]))
        p.setFont(QFont("Segoe UI", 8))
        p.drawText(38, 292, "основной металл")
        p.setPen(QColor("#d9b076"))
        p.drawText(QRectF(252, 282, 56, 14), Qt.AlignHCenter, "шов")

    def _draw_beam(self, p: QPainter):
        start, target = self._START, self._TARGET
        glow = int(26 + 14 * (0.5 + 0.5 * math.sin(self._phase * 2.0)))
        p.setPen(QPen(QColor(45, 212, 191, glow), 16, Qt.SolidLine, Qt.RoundCap))
        p.drawLine(start, target)
        p.setPen(QPen(QColor(94, 234, 212, 120), 1.3, Qt.DashLine))
        p.drawLine(start, target)

    def _draw_defect(self, p: QPainter):
        x, y = self._TARGET.x(), self._TARGET.y()
        breath = 0.7 + 0.3 * (0.5 + 0.5 * math.sin(self._phase * 2.4))
        glow = QRadialGradient(QPointF(x, y), 46)
        glow.setColorAt(0, QColor(239, 68, 68, int(120 * breath)))
        glow.setColorAt(1, QColor(239, 68, 68, 0))
        p.setPen(Qt.NoPen)
        p.setBrush(glow)
        p.drawEllipse(QPointF(x, y), 40, 40)

        ring_t = (self._phase * 0.8) % 1.0
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(QColor(239, 68, 68, int(110 * (1 - ring_t))), 1.2))
        p.drawEllipse(QPointF(x, y), 13 + ring_t * 30, 13 + ring_t * 30)

        p.setPen(QPen(QColor("#ef4444"), 2.6, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.drawPolyline(
            QPolygonF(
                [
                    QPointF(x - 11, y - 17),
                    QPointF(x + 2, y - 8),
                    QPointF(x - 6, y - 1),
                    QPointF(x + 6, y + 9),
                    QPointF(x - 2, y + 18),
                ]
            )
        )

    def _draw_pulse(self, p: QPainter):
        start, target = self._START, self._TARGET
        cycle = (self._phase * 0.42) % 1.0
        if cycle < 0.40:
            u = self._ease(cycle / 0.40)
            head = self._lerp(start, target, u)
            tail = self._lerp(start, target, self._ease(max(0.0, cycle / 0.40 - 0.09)))
            alpha = 235
        elif cycle < 0.80:
            raw = (cycle - 0.40) / 0.40
            u = self._ease(raw)
            head = self._lerp(target, start, u)
            tail = self._lerp(target, start, self._ease(max(0.0, raw - 0.09)))
            alpha = 200
        else:
            return

        p.setPen(QPen(QColor(180, 255, 245, alpha), 2.6, Qt.SolidLine, Qt.RoundCap))
        p.drawLine(tail, head)
        glow = QRadialGradient(head, 15)
        glow.setColorAt(0, QColor(94, 234, 212, 160))
        glow.setColorAt(1, QColor(94, 234, 212, 0))
        p.setPen(Qt.NoPen)
        p.setBrush(glow)
        p.drawEllipse(head, 15, 15)
        p.setBrush(QColor(224, 255, 250))
        p.drawEllipse(head, 2.6, 2.6)

        # Кольца в точке отражения.
        if 0.36 <= cycle <= 0.58:
            t = (cycle - 0.36) / 0.22
            p.setBrush(Qt.NoBrush)
            p.setPen(QPen(QColor(255, 210, 210, int(150 * (1 - t))), 1.4))
            p.drawEllipse(target, 6 + t * 34, 6 + t * 34)

    def _draw_probe(self, p: QPainter):
        body = QPolygonF(
            [
                QPointF(392, 128),
                QPointF(488, 128),
                QPointF(471, 86),
                QPointF(409, 86),
            ]
        )
        grad = QLinearGradient(0, 86, 0, 128)
        grad.setColorAt(0, QColor("#4a6b80"))
        grad.setColorAt(0.5, QColor("#2b4a5e"))
        grad.setColorAt(1, QColor("#17303f"))
        p.setBrush(grad)
        p.setPen(QPen(QColor(COLORS["accent"]), 1.6))
        p.drawPolygon(body)
        p.setBrush(QColor("#132a38"))
        p.setPen(QPen(QColor(45, 212, 191, 120), 1.0))
        p.drawRoundedRect(QRectF(398, 121, 84, 8), 3, 3)

        cable = QPainterPath()
        cable.moveTo(472, 88)
        cable.cubicTo(506, 58, 524, 46, 542, 38)
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(QColor(9, 17, 25), 4.5, Qt.SolidLine, Qt.RoundCap))
        p.drawPath(cable)
        p.setPen(QPen(QColor(45, 212, 191, 150), 2.0, Qt.SolidLine, Qt.RoundCap))
        p.drawPath(cable)

        blink = 0.5 + 0.5 * math.sin(self._phase * 3.6)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(45, 212, 191, int(110 + 120 * blink)))
        p.drawEllipse(QPointF(458, 103), 2.8, 2.8)

        p.setPen(QColor(COLORS["accent_light"]))
        p.setFont(QFont("Segoe UI", 9, QFont.DemiBold))
        p.drawText(QRectF(398, 68, 84, 16), Qt.AlignHCenter, "ПЭП")

    def _draw_badges(self, p: QPainter):
        badge = QRectF(18, 16, 132, 25)
        p.setPen(QPen(QColor(45, 212, 191, 90), 1))
        p.setBrush(QColor(10, 27, 36, 220))
        p.drawRoundedRect(badge, 8, 8)
        blink = 0.45 + 0.55 * (0.5 + 0.5 * math.sin(self._phase * 3.2))
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(45, 212, 191, int(120 + 120 * blink)))
        p.drawEllipse(QPointF(32, 28.5), 3.2, 3.2)
        p.setPen(QColor(COLORS["accent_light"]))
        p.setFont(QFont("Segoe UI", 7.5, QFont.DemiBold))
        p.drawText(QRectF(41, 21, 104, 15), Qt.AlignLeft | Qt.AlignVCenter, "A-СКАН · LIVE")

        # Мини-индикатор амплитуды.
        base_x, base_y = 470, 46
        for i in range(5):
            level = 0.5 + 0.5 * math.sin(self._phase * 2.6 - i * 0.7)
            height = 4 + level * 16
            p.setPen(Qt.NoPen)
            color = QColor(94, 234, 212, int(70 + 120 * level))
            p.setBrush(color)
            p.drawRoundedRect(QRectF(base_x + i * 8, base_y + (20 - height), 4, height), 1.5, 1.5)

        p.setPen(QColor(COLORS["muted2"]))
        p.setFont(QFont("Segoe UI", 8))
        p.drawText(QRectF(300, 283, 244, 14), Qt.AlignRight, "излучение → отражение → эхо")
        p.setPen(QColor("#ff9b9b"))
        p.setFont(QFont("Segoe UI", 8, QFont.DemiBold))
        p.drawText(QRectF(320, 208, 92, 14), Qt.AlignLeft, "отражатель")


# --------------------------------------------------------------------------
# Интерактивный контроль шва (вид сверху)
# --------------------------------------------------------------------------
def scan_strength(probe_x: float, defect_x: float, width: float = 0.085) -> float:
    """Учебная модель эха: 1.0 точно над дефектом, 0.0 — луч мимо."""
    distance = abs(float(probe_x) - float(defect_x))
    if distance >= width:
        return 0.0
    return max(0.0, 1.0 - (distance / width) ** 2)


class WeldTrack(QWidget):
    """Вид сверху на сварной шов с подвижным преобразователем.

    Пользователь ведёт ПЭП мышью вдоль шва; страница получает сигнал
    ``probeMoved`` и перестраивает A-scan. Положение дефекта можно
    показывать отдельно от его названия, чтобы не выдавать ответ.
    """

    probeMoved = Signal(float)

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self._probe = 0.5
        self._defect: str | None = None
        self._defect_x = 0.5
        self._depth = 18.0
        self._reveal = False
        self._show_name = False
        self._echo = 0.0
        self._interactive = True
        self._hover_follow = True
        self._auto = False
        self._caption = True
        self._phase = 0.0
        self.setMinimumSize(300, 200)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.setCursor(Qt.OpenHandCursor)
        self.setMouseTracking(True)

        rng = random.Random(41)
        self._texture: list[tuple[float, float, float, float, int]] = []
        for _ in range(120):
            top = rng.random() < 0.5
            y0 = rng.uniform(74, 128) if top else rng.uniform(212, 266)
            x0 = rng.uniform(42, 560)
            length = rng.uniform(18, 70)
            self._texture.append((x0, y0, x0 + length, y0 + rng.uniform(-2, 2), rng.randint(8, 22)))

        self._timer = QTimer(self)
        self._timer.setInterval(33)
        self._timer.timeout.connect(self._tick)

    # ------------------------------------------------------------------
    def _tick(self):
        self._phase += 0.033
        if self._auto:
            self._probe = 0.5 + 0.4 * math.sin(self._phase * 0.62 - 1.1)
            self._probe = min(max(self._probe, 0.06), 0.94)
        self.update()

    def showEvent(self, event):
        self._timer.start()
        super().showEvent(event)

    def hideEvent(self, event):
        self._timer.stop()
        super().hideEvent(event)

    # ------------------------------------------------------------------
    def probe(self) -> float:
        return self._probe

    def set_probe(self, value: float, emit: bool = True):
        value = min(max(float(value), 0.03), 0.97)
        if abs(value - self._probe) < 1e-4:
            return
        self._probe = value
        self.update()
        if emit:
            self.probeMoved.emit(self._probe)

    def set_defect(
        self,
        defect: str | None,
        x: float,
        depth: float = 18.0,
        *,
        reveal: bool = False,
        show_name: bool = False,
    ):
        self._defect = defect
        self._defect_x = min(max(float(x), 0.05), 0.95)
        self._depth = float(depth)
        self._reveal = bool(reveal)
        self._show_name = bool(show_name)
        self.update()

    def set_reveal(self, value: bool = True, show_name: bool | None = None):
        self._reveal = bool(value)
        if show_name is not None:
            self._show_name = bool(show_name)
        self.update()

    def set_echo(self, value: float):
        self._echo = min(max(float(value), 0.0), 1.0)
        self.update()

    def set_interactive(self, value: bool):
        self._interactive = bool(value)
        self.setCursor(Qt.OpenHandCursor if value else Qt.ArrowCursor)

    def set_auto(self, value: bool):
        self._auto = bool(value)

    def set_caption(self, value: bool):
        self._caption = bool(value)
        self.update()

    # ------------------------------------------------------------------
    def _map_x(self, fraction: float) -> float:
        return 36 + min(max(fraction, 0.0), 1.0) * 588

    def _set_from_mouse(self, pos):
        scale, ox, _ = self._transform()
        virtual_x = (pos.x() - ox) / scale
        self.set_probe((virtual_x - 36) / 588)

    def _transform(self) -> tuple[float, float, float]:
        w, h = self.width(), self.height()
        scale = min(w / 660.0, h / 300.0)
        return scale, (w - 660.0 * scale) / 2, (h - 300.0 * scale) / 2

    def mousePressEvent(self, event):
        if self._interactive and event.button() == Qt.LeftButton:
            self._set_from_mouse(event.position())
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self._interactive and (self._hover_follow or event.buttons() & Qt.LeftButton):
            self._set_from_mouse(event.position())
            event.accept()
            return
        super().mouseMoveEvent(event)

    def leaveEvent(self, event):
        super().leaveEvent(event)

    # ------------------------------------------------------------------
    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.fillRect(self.rect(), QColor(COLORS["bg"]))
        scale, ox, oy = self._transform()
        p.translate(ox, oy)
        p.scale(scale, scale)

        p.setPen(QPen(QColor(COLORS["stroke_soft"]), 1.4))
        p.setBrush(QColor(COLORS["plot"]))
        p.drawRoundedRect(QRectF(0.8, 0.8, 658.4, 298.4), 12, 12)

        if self._caption:
            p.setPen(QColor(COLORS["muted2"]))
            p.setFont(QFont("Segoe UI", 8, QFont.DemiBold))
            p.drawText(22, 26, "ПОВЕРХНОСТЬ ШВА · ВИД СВЕРХУ · УСЛОВНО")

        self._draw_metal(p)
        self._draw_beam(p)
        self._draw_probe(p)
        if self._reveal and self._defect:
            self._draw_defect(p)
            self._draw_reflection(p)

        if self._caption:
            p.setPen(QColor(COLORS["muted2"]))
            p.setFont(QFont("Segoe UI", 8))
            p.drawText(22, 286, "ведите мышью вдоль шва" if self._interactive else "положение зафиксировано")
            p.drawText(QRectF(470, 272, 166, 16), Qt.AlignRight, f"ПЭП · {self._probe * 100:.0f} %")
        p.end()

    def _draw_metal(self, p: QPainter):
        # Основной металл: две плиты с фактурой.
        grad = QLinearGradient(0, 64, 0, 276)
        grad.setColorAt(0, QColor("#3b4d5f"))
        grad.setColorAt(0.48, QColor("#314253"))
        grad.setColorAt(0.52, QColor("#344556"))
        grad.setColorAt(1, QColor("#2a3948"))
        p.setPen(QPen(QColor("#51697e"), 1.4))
        p.setBrush(grad)
        p.drawRoundedRect(QRectF(36, 64, 588, 212), 8, 8)

        p.setPen(Qt.NoPen)
        for x0, y0, x1, y1, alpha in self._texture:
            p.setPen(QPen(QColor(180, 205, 225, alpha), 0.8))
            p.drawLine(QPointF(x0, y0), QPointF(x1, y1))

        # Зона термического влияния.
        p.setPen(QPen(QColor(196, 132, 52, 55), 14))
        p.drawLine(36, 132, 624, 132)
        p.drawLine(36, 208, 624, 208)

        # Шов с волнистыми границами.
        seam = QPainterPath()
        top = [(x, 136 + 2.4 * math.sin(x / 33.0)) for x in range(36, 625, 8)]
        bottom = [(x, 204 + 2.4 * math.sin(x / 37.0 + 1.2)) for x in range(624, 35, -8)]
        seam.moveTo(top[0][0], top[0][1])
        for x, y in top[1:]:
            seam.lineTo(x, y)
        for x, y in bottom:
            seam.lineTo(x, y)
        seam.closeSubpath()
        weld_grad = QLinearGradient(0, 134, 0, 206)
        weld_grad.setColorAt(0, QColor("#c39a62"))
        weld_grad.setColorAt(0.5, QColor("#a87c4a"))
        weld_grad.setColorAt(1, QColor("#8a6238"))
        p.setPen(QPen(QColor("#d9b076"), 1.2))
        p.setBrush(weld_grad)
        p.drawPath(seam)

        # Чешуйки шва.
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(QColor(88, 58, 30, 125), 1.6))
        for i, x in enumerate(range(52, 620, 24)):
            wobble = 2.0 * math.sin(i * 0.8)
            p.drawArc(QRectF(x - 14, 146 + wobble, 28, 32), 15 * 16, 150 * 16)
        p.setPen(QPen(QColor(255, 226, 180, 55), 1.2))
        p.drawArc(QRectF(48, 150, 544, 26), 10 * 16, 160 * 16)
        # Продольная ось шва.
        p.setPen(QPen(QColor(70, 45, 22, 70), 0.9, Qt.DashLine))
        p.drawLine(QPointF(40, 170), QPointF(620, 170))

    def _draw_beam(self, p: QPainter):
        x = self._map_x(self._probe)
        strength = 0.35 + 0.65 * self._echo
        footprint_rect = QRectF(x - 32, 158, 64, 24)
        cone = QPolygonF(
            [
                QPointF(x - 20, 120),
                QPointF(x + 20, 120),
                QPointF(x + 34, 172),
                QPointF(x - 34, 172),
            ]
        )
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(45, 212, 191, int(18 + 30 * strength)))
        p.drawPolygon(cone)
        p.setPen(QPen(QColor(94, 234, 212, int(70 + 80 * strength)), 1.1, Qt.DashLine))
        p.drawLine(QPointF(x - 20, 120), QPointF(x - 34, 172))
        p.drawLine(QPointF(x + 20, 120), QPointF(x + 34, 172))

        p.save()
        p.translate(footprint_rect.center())
        p.scale(1.0, 0.42)
        glow = QRadialGradient(QPointF(0, 0), 34)
        glow.setColorAt(0, QColor(94, 234, 212, int(45 + 65 * strength)))
        glow.setColorAt(1, QColor(94, 234, 212, 0))
        p.setPen(Qt.NoPen)
        p.setBrush(glow)
        p.drawEllipse(QPointF(0, 0), 34, 34)
        p.restore()

        # Бегущие волны от пятна контакта.
        wave = (self._phase * 0.9) % 1.0
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(QColor(94, 234, 212, int(90 * (1 - wave))), 1.2))
        p.drawEllipse(QPointF(x, 170), 10 + wave * 34, 4 + wave * 13)

    def _draw_probe(self, p: QPainter):
        x = self._map_x(self._probe)
        # Тень на поверхности.
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(0, 0, 0, 90))
        p.drawEllipse(QPointF(x + 4, 126), 30, 8)

        # Кабель.
        cable = QPainterPath()
        cable.moveTo(x - 18, 84)
        cable.cubicTo(x - 54, 56, x - 74, 44, x - 92, 34)
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(QColor(10, 19, 28), 5, Qt.SolidLine, Qt.RoundCap))
        p.drawPath(cable)
        p.setPen(QPen(QColor(45, 212, 191, 150), 2.4, Qt.SolidLine, Qt.RoundCap))
        p.drawPath(cable)

        # Корпус преобразователя.
        body = QPolygonF(
            [
                QPointF(x - 26, 121),
                QPointF(x + 26, 121),
                QPointF(x + 19, 85),
                QPointF(x - 19, 85),
            ]
        )
        grad = QLinearGradient(0, 85, 0, 121)
        grad.setColorAt(0, QColor("#4a6b80"))
        grad.setColorAt(0.45, QColor("#2c4a5e"))
        grad.setColorAt(1, QColor("#17303f"))
        p.setBrush(grad)
        p.setPen(QPen(QColor(COLORS["accent"]), 1.6))
        p.drawPolygon(body)

        # Передняя грань и блик.
        p.setBrush(QColor("#132a38"))
        p.setPen(QPen(QColor(45, 212, 191, 120), 1))
        p.drawRoundedRect(QRectF(x - 21, 114, 42, 9), 3, 3)
        p.setPen(QPen(QColor(160, 255, 240, 115), 1.2))
        p.drawLine(QPointF(x - 14, 92), QPointF(x + 8, 112))

        # Индикатор.
        blink = 0.5 + 0.5 * math.sin(self._phase * 3.6)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(45, 212, 191, int(120 + 120 * blink)))
        p.drawEllipse(QPointF(x + 13, 104), 3.2, 3.2)

        p.setPen(QColor(COLORS["accent_light"]))
        p.setFont(QFont("Segoe UI", 9, QFont.DemiBold))
        p.drawText(QRectF(x - 30, 64, 60, 16), Qt.AlignHCenter, "ПЭП")

    def _draw_defect(self, p: QPainter):
        x = self._map_x(self._defect_x)
        name = self._defect or ""
        color = QColor("#ef4444")
        breath = 0.72 + 0.28 * (0.5 + 0.5 * math.sin(self._phase * 2.6))
        glow = QRadialGradient(QPointF(x, 170), 46)
        glow.setColorAt(0, QColor(239, 68, 68, int(125 * breath)))
        glow.setColorAt(1, QColor(239, 68, 68, 0))
        p.setPen(Qt.NoPen)
        p.setBrush(glow)
        p.drawEllipse(QPointF(x, 170), 20 + 5 * breath, 12 + 3 * breath)

        ring_t = (self._phase * 0.85) % 1.0
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(QColor(239, 68, 68, int(110 * (1 - ring_t))), 1.2))
        p.drawEllipse(QPointF(x, 170), 14 + ring_t * 38, 8 + ring_t * 22)

        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(color, 2.4, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        if name == "Трещина":
            p.drawPolyline(
                QPolygonF(
                    [
                        QPointF(x - 17, 166),
                        QPointF(x - 6, 173),
                        QPointF(x + 4, 165),
                        QPointF(x + 15, 171),
                        QPointF(x + 22, 167),
                    ]
                )
            )
        elif name == "Поры":
            p.setBrush(QColor(20, 30, 40))
            for dx, dy, r in ((-12, -3, 4), (0, 2, 5), (11, -4, 3.2), (19, 3, 2.6)):
                p.drawEllipse(QPointF(x + dx, 170 + dy), r, r)
        elif name == "Непровар":
            p.setPen(QPen(color, 3.2, Qt.SolidLine, Qt.RoundCap))
            p.drawLine(QPointF(x - 22, 170), QPointF(x + 22, 170))
            p.setPen(QPen(color, 1.4))
            for dx in (-16, -7, 2, 11, 18):
                p.drawLine(QPointF(x + dx, 165), QPointF(x + dx + 2, 175))
        else:
            p.setBrush(QColor(120, 85, 180, 95))
            p.drawPolygon(
                QPolygonF(
                    [
                        QPointF(x - 18, 166),
                        QPointF(x - 9, 163),
                        QPointF(x + 2, 167),
                        QPointF(x + 16, 164),
                        QPointF(x + 12, 174),
                        QPointF(x - 3, 176),
                        QPointF(x - 15, 174),
                    ]
                )
            )

        if self._show_name:
            label_w = 150.0
            label_x = min(max(x - label_w / 2, 44), 660 - label_w - 22)
            box = QRectF(label_x, 218, label_w, 40)
            p.setPen(QPen(QColor(239, 68, 68, 160), 1))
            p.setBrush(QColor(24, 14, 18, 225))
            p.drawRoundedRect(box, 7, 7)
            p.setPen(QColor("#ffb4b4"))
            p.setFont(QFont("Segoe UI", 9.5, QFont.DemiBold))
            p.drawText(box.adjusted(8, 3, -8, -18), Qt.AlignLeft | Qt.AlignVCenter, name)
            p.setPen(QColor("#c98a8f"))
            p.setFont(QFont("Segoe UI", 8))
            p.drawText(box.adjusted(8, 19, -8, -2), Qt.AlignLeft | Qt.AlignVCenter, f"h ≈ {self._depth:.0f} мм · условно")
            p.setPen(QPen(QColor(239, 68, 68, 120), 1, Qt.DashLine))
            p.drawLine(QPointF(x, 182), QPointF(x, 218))
        else:
            p.setPen(QColor("#ff9b9b"))
            p.setFont(QFont("Segoe UI", 8.5, QFont.DemiBold))
            p.drawText(QRectF(x - 48, 186, 96, 16), Qt.AlignHCenter, "максимум эха")

    def _draw_reflection(self, p: QPainter):
        """Видимое отражение волны от дефекта обратно к преобразователю."""
        strength = self._echo
        if strength < 0.03:
            return
        x = self._map_x(self._probe)
        dx = self._map_x(self._defect_x)

        # Возвратный луч — отразившаяся часть волны (янтарный, усиливается с эхом).
        cone = QPolygonF(
            [
                QPointF(dx - 12 * strength, 176),
                QPointF(dx + 12 * strength, 176),
                QPointF(x + 24, 124),
                QPointF(x - 24, 124),
            ]
        )
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(251, 191, 36, int(14 + 30 * strength)))
        p.drawPolygon(cone)
        p.setPen(QPen(QColor(251, 191, 36, int(80 + 120 * strength)), 1.1, Qt.DashLine))
        p.drawLine(QPointF(dx, 170), QPointF(x, 122))

        # Возвратный импульс, бегущий от дефекта к ПЭП.
        u = (self._phase * (0.5 + 0.3 * strength)) % 1.0
        head = QPointF(dx + (x - dx) * u, 170 + (122 - 170) * u)
        glow = QRadialGradient(head, 11)
        glow.setColorAt(0, QColor(251, 191, 36, int(150 * strength)))
        glow.setColorAt(1, QColor(251, 191, 36, 0))
        p.setPen(Qt.NoPen)
        p.setBrush(glow)
        p.drawEllipse(head, 11, 11)
        p.setBrush(QColor(255, 232, 170))
        p.drawEllipse(head, 2.2, 2.2)


# --------------------------------------------------------------------------
# A-скан
# --------------------------------------------------------------------------
def _gauss(x: np.ndarray, center: float, amp: float, width: float) -> np.ndarray:
    return amp * np.exp(-((x - center) / width) ** 2)


class ScanLegend(QWidget):
    """Компактная расшифровка сигналов под графиком."""

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(2, 0, 2, 0)
        lay.setSpacing(14)
        for color, text in (
            ("#5eead4", "1 · зондирующий"),
            ("#fbbf24", "2 · эхо дефекта"),
            ("#93c5fd", "3 · донный"),
        ):
            item = QLabel(f"<span style='color:{color}'>●</span>&nbsp; {text}")
            item.setTextFormat(Qt.RichText)
            item.setStyleSheet("color:#94a8bc;font-size:8pt")
            lay.addWidget(item)
        lay.addStretch()


class ScanCanvas(FigureCanvasQTAgg):
    """Синтетическая учебная осциллограмма A-scan."""

    def __init__(self, parent: QWidget | None = None):
        self.fig = Figure(figsize=(5.4, 3.3), facecolor=COLORS["plot"])
        super().__init__(self.fig)
        if parent is not None:
            self.setParent(parent)
        self.setMinimumHeight(285)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.setStyleSheet(f"background:{COLORS['plot']};border:none")
        self.fig.patch.set_facecolor(COLORS["plot"])
        self.fig.patch.set_edgecolor(COLORS["plot"])
        self.fig.patch.set_linewidth(0)
        self.ax = self.fig.add_subplot(111)
        self._last = None

    def plot(
        self,
        defect: str,
        depth: float,
        seed: int = 0,
        gain: float = 1.0,
        variant: int = 0,
    ):
        self._last = (defect, depth, seed, gain, variant)
        depth = float(min(max(depth, 4), 41))
        rng = np.random.default_rng(seed)
        x = np.linspace(0, 52, 2200)
        gain = max(0.5, min(1.5, float(gain)))

        defect_signal = np.zeros_like(x)
        if defect == "Трещина":
            amp = 74 * gain + rng.uniform(-4, 5)
            defect_signal = _gauss(x, depth, amp, 0.40)
            defect_signal += _gauss(x, depth + 1.1, amp * 0.22, 0.33)
            bottom_factor = 0.74
        elif defect == "Поры":
            spread = 1.6 + variant * 0.35
            amps = (30, 39, 27) if variant % 2 == 0 else (34, 24, 37, 21)
            for i, a in enumerate(amps):
                offset = (i - (len(amps) - 1) / 2) * spread * 0.9
                defect_signal += _gauss(x, depth + offset, a * gain, 0.36)
            bottom_factor = 0.88
        elif defect == "Непровар":
            amp = 62 * gain + rng.uniform(-4, 4)
            defect_signal = _gauss(x, depth, amp, 0.95)
            defect_signal += _gauss(x, depth - 0.4, amp * 0.25, 1.4)
            bottom_factor = 0.55
        else:  # Шлаковое включение
            base = 34 * gain
            for i, offset in enumerate((-2.6, -1.1, 0.5, 2.1)):
                a = base * (0.8 + 0.16 * ((i + variant) % 3))
                defect_signal += _gauss(x, depth + offset, a, 0.60)
            bottom_factor = 0.72

        initial = _gauss(x, 1.25, 96, 0.56)
        bottom = _gauss(x, 46.0, 56 * gain * bottom_factor, 0.95)
        noise = rng.normal(0, 0.95, x.size) + np.abs(rng.normal(0, 0.35, x.size))
        signal = np.clip(initial + defect_signal + bottom + noise, 0, 108)

        a = self.ax
        a.clear()
        a.set_facecolor(COLORS["plot"])
        self.fig.set_facecolor(COLORS["plot"])
        a.fill_between(x, signal, color=COLORS["accent"], alpha=0.10, linewidth=0)
        a.plot(x, signal, color=COLORS["accent"], linewidth=1.35)
        a.axhline(18, color="#54708a", linewidth=0.8, linestyle=(0, (2, 3)), alpha=0.75)
        a.text(51.3, 21.5, "порог", color=COLORS["muted2"], fontsize=7, ha="right")

        peak = float(np.interp(depth, x, signal))
        bottom_peak = float(np.interp(46.0, x, signal))
        if peak > 20:
            a.axvline(depth, color="#f59e0b", linewidth=0.7, linestyle=":", alpha=0.45)

        # Номера сигналов; расшифровка — в легенде.
        a.text(2.4, 112, "1", color="#5eead4", fontsize=9, fontweight="bold")
        if peak > 21:
            a.text(depth, min(peak + 7, 119), "2", color="#fbbf24", ha="center", fontsize=9, fontweight="bold")
        a.text(46, min(bottom_peak + 7, 119), "3", color="#93c5fd", ha="center", fontsize=9, fontweight="bold")

        a.set_xlim(0, 52)
        a.set_ylim(0, 132)
        a.set_xlabel("Условная глубина, мм", color=COLORS["muted"], fontsize=8, labelpad=4)
        a.set_ylabel("Амплитуда, %", color=COLORS["muted"], fontsize=7.5, labelpad=4)
        a.tick_params(colors=COLORS["muted2"], labelsize=7.5, length=3)
        for spine in a.spines.values():
            spine.set_color("#2a4258")
            spine.set_linewidth(0.8)
        a.grid(color=COLORS["plot_grid"], alpha=0.45, linewidth=0.6)
        a.set_axisbelow(True)
        self.fig.subplots_adjust(left=0.18, right=0.985, top=0.95, bottom=0.175)
        self.draw_idle()

    def redraw(self):
        if self._last:
            self.plot(*self._last)


class LiveScan(QWidget):
    """Анимированная учебная осциллограмма A-скан.

    Рисуется через QPainter, поэтому развёртка, шум и эхо двигаются плавно
    и почти не нагружают процессор.
    """

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.defect = "Трещина"
        self.depth = 18.0
        self.gain = 1.0
        self.seed = 0
        self.variant = 0
        self.reveal = False
        self.echo = 1.0
        self._phase = 0.0
        self._noise: list[float] = []
        self._build_noise()
        self.setMinimumHeight(230)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self._timer = QTimer(self)
        self._timer.setInterval(33)
        self._timer.timeout.connect(self._tick)

    # ------------------------------------------------------------------
    def _tick(self):
        self._phase += 0.033
        self.update()

    def showEvent(self, event):
        self._timer.start()
        super().showEvent(event)

    def hideEvent(self, event):
        self._timer.stop()
        super().hideEvent(event)

    def plot(
        self,
        defect: str,
        depth: float,
        seed: int = 0,
        gain: float = 1.0,
        variant: int = 0,
        echo: float = 1.0,
    ):
        self.defect = defect
        self.depth = float(min(max(depth, 4), 41))
        self.seed = int(seed)
        self.gain = float(max(0.5, min(1.5, gain)))
        self.variant = int(variant)
        self.echo = min(max(float(echo), 0.0), 1.0)
        self.reveal = False
        self._build_noise()
        self.update()

    def set_reveal(self, value: bool = True):
        self.reveal = bool(value)
        self.update()

    def set_echo(self, value: float):
        value = min(max(float(value), 0.0), 1.0)
        if abs(value - self.echo) < 0.002:
            return
        self.echo = value
        self.update()

    def _build_noise(self):
        rng = random.Random(self.seed * 7919 + 17)
        self._noise = [rng.uniform(0.35, 2.0) for _ in range(320)]

    @staticmethod
    def _bell(x: float, center: float, amp: float, width: float) -> float:
        return amp * math.exp(-((x - center) / width) ** 2)

    def _signal(self, x: float) -> float:
        ph = self._phase
        idx = min(len(self._noise) - 1, int(x / 52.0 * (len(self._noise) - 1)))
        value = 1.0 + self._noise[idx] * (0.55 + 0.45 * math.sin(ph * 2.2 + idx * 0.57))
        value += 0.4 * math.sin(x * 2.7 - ph * 3.1)

        value += self._bell(x, 1.2, 97 + 3 * math.sin(ph * 2.4), 0.58)

        depth = self.depth
        gain = self.gain
        echo = self.echo
        breath = 1.0 + 0.035 * math.sin(ph * 2.6)
        if self.defect == "Трещина":
            value += self._bell(x, depth, 76 * gain * breath * echo, 0.42)
            value += self._bell(x, depth + 1.1, 20 * gain * echo, 0.34)
            bottom_factor = 0.74
        elif self.defect == "Поры":
            spread = 1.6 + (self.variant % 3) * 0.3
            amps = (30, 39, 27) if self.variant % 2 == 0 else (34, 24, 37, 21)
            for k, amp in enumerate(amps):
                offset = (k - (len(amps) - 1) / 2) * spread * 0.9
                wobble = 0.97 + 0.03 * math.sin(ph * 2.0 + k * 1.1)
                value += self._bell(x, depth + offset, amp * gain * wobble * echo, 0.38)
            bottom_factor = 0.88
        elif self.defect == "Непровар":
            value += self._bell(x, depth, 63 * gain * breath * echo, 0.95)
            value += self._bell(x, depth - 0.4, 16 * gain * echo, 1.35)
            bottom_factor = 0.55
        else:  # Шлаковое включение
            for k, offset in enumerate((-2.6, -1.1, 0.5, 2.1)):
                amp = 34 * gain * (0.8 + 0.16 * ((k + self.variant) % 3))
                wobble = 0.96 + 0.04 * math.sin(ph * 2.1 + k * 1.3)
                value += self._bell(x, depth + offset, amp * wobble * echo, 0.62)
            bottom_factor = 0.72

        value += self._bell(x, 46.0, 56 * gain * bottom_factor * (1 - 0.4 * echo), 0.95)
        return min(value, 112.0)

    # ------------------------------------------------------------------
    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        p.fillRect(self.rect(), QColor(COLORS["plot"]))

        left, right, top, bottom = 46.0, 12.0, 10.0, 40.0
        plot = QRectF(left, top, max(80.0, w - left - right), max(80.0, h - top - bottom))

        p.setPen(QPen(QColor(COLORS["plot_grid"]), 1))
        for i in range(6):
            x = plot.left() + plot.width() * i / 5
            p.drawLine(QPointF(x, plot.top()), QPointF(x, plot.bottom()))
        for i in range(7):
            y = plot.bottom() - plot.height() * i / 6
            p.drawLine(QPointF(plot.left(), y), QPointF(plot.right(), y))

        p.setFont(QFont("Segoe UI", 7.5))
        p.setPen(QColor(COLORS["muted2"]))
        for i in range(6):
            x = plot.left() + plot.width() * i / 5
            p.drawText(QRectF(x - 16, plot.bottom() + 2, 32, 14), Qt.AlignHCenter, str(i * 10))
        for i in range(7):
            y = plot.bottom() - plot.height() * i / 6
            p.drawText(
                QRectF(0, y - 7, plot.left() - 8, 14),
                Qt.AlignRight | Qt.AlignVCenter,
                str(i * 20),
            )

        p.setFont(QFont("Segoe UI", 8))
        p.setPen(QColor(COLORS["muted"]))
        p.drawText(
            QRectF(plot.left(), h - 16, plot.width(), 14),
            Qt.AlignHCenter,
            "Условная глубина, мм",
        )
        p.save()
        p.translate(12, plot.center().y())
        p.rotate(-90)
        p.drawText(
            QRectF(-plot.height() / 2, -8, plot.height(), 14),
            Qt.AlignHCenter,
            "Амплитуда, %",
        )
        p.restore()

        threshold_y = plot.bottom() - 18 / 132 * plot.height()
        p.setPen(QPen(QColor("#54708a"), 0.9, Qt.DashLine))
        p.drawLine(QPointF(plot.left(), threshold_y), QPointF(plot.right(), threshold_y))
        p.setFont(QFont("Segoe UI", 7))
        p.setPen(QColor(COLORS["muted2"]))
        p.drawText(
            QRectF(plot.right() - 48, threshold_y - 14, 44, 12),
            Qt.AlignRight,
            "порог",
        )

        points = []
        for i in range(301):
            x = 52.0 * i / 300
            amp = self._signal(x)
            points.append(
                QPointF(
                    plot.left() + x / 52 * plot.width(),
                    plot.bottom() - amp / 132 * plot.height(),
                )
            )

        trace = QPainterPath()
        trace.moveTo(points[0])
        for point in points[1:]:
            trace.lineTo(point)

        fill = QPainterPath(trace)
        fill.lineTo(plot.right(), plot.bottom())
        fill.lineTo(plot.left(), plot.bottom())
        fill.closeSubpath()
        gradient = QLinearGradient(0, plot.top(), 0, plot.bottom())
        gradient.setColorAt(0, QColor(45, 212, 191, 52))
        gradient.setColorAt(1, QColor(45, 212, 191, 4))
        p.setPen(Qt.NoPen)
        p.setBrush(gradient)
        p.drawPath(fill)

        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(QColor(45, 212, 191, 80), 1.1))
        p.drawPath(trace)

        # Бегущая развёртка: яркая часть слева от луча.
        sweep = 52.0 * ((self._phase * 0.19) % 1.0)
        sweep_x = plot.left() + sweep / 52 * plot.width()
        p.save()
        p.setClipRect(QRectF(plot.left(), plot.top(), max(0.0, sweep_x - plot.left()), plot.height()))
        p.setPen(QPen(QColor(94, 234, 212, 205), 1.6))
        p.drawPath(trace)
        p.restore()

        glow = QLinearGradient(sweep_x - 11, 0, sweep_x + 11, 0)
        glow.setColorAt(0, QColor(94, 234, 212, 0))
        glow.setColorAt(0.5, QColor(94, 234, 212, 22))
        glow.setColorAt(1, QColor(94, 234, 212, 0))
        p.fillRect(QRectF(sweep_x - 11, plot.top(), 22, plot.height()), glow)
        p.setPen(QPen(QColor(94, 234, 212, 85), 1))
        p.drawLine(QPointF(sweep_x, plot.top()), QPointF(sweep_x, plot.bottom()))

        dot_y = plot.bottom() - self._signal(sweep) / 132 * plot.height()
        dot_glow = QRadialGradient(QPointF(sweep_x, dot_y), 9)
        dot_glow.setColorAt(0, QColor(180, 255, 245, 125))
        dot_glow.setColorAt(1, QColor(180, 255, 245, 0))
        p.setPen(Qt.NoPen)
        p.setBrush(dot_glow)
        p.drawEllipse(QPointF(sweep_x, dot_y), 9, 9)
        p.setBrush(QColor(220, 255, 250))
        p.drawEllipse(QPointF(sweep_x, dot_y), 1.9, 1.9)

        # Номера сигналов.
        p.setFont(QFont("Segoe UI", 9, QFont.Bold))

        def marker(x: float, amp: float, text: str, color: str):
            if amp < 18:
                return
            px = plot.left() + x / 52 * plot.width()
            py = plot.bottom() - min(amp + 9, 126) / 132 * plot.height()
            p.setPen(QColor(color))
            p.drawText(QRectF(px - 10, py - 8, 20, 16), Qt.AlignCenter, text)

        marker(1.2, 100, "1", "#5eead4")
        marker(self.depth, self._signal(self.depth), "2", "#fbbf24")
        marker(46.0, self._signal(46.0), "3", "#93c5fd")

        if self.reveal:
            px = plot.left() + self.depth / 52 * plot.width()
            py = plot.bottom() - self._signal(self.depth) / 132 * plot.height()
            halo = QRadialGradient(QPointF(px, py), 24)
            halo.setColorAt(0, QColor(251, 191, 36, 95))
            halo.setColorAt(1, QColor(251, 191, 36, 0))
            p.setPen(Qt.NoPen)
            p.setBrush(halo)
            p.drawEllipse(QPointF(px, py), 24, 24)
            ring_t = (self._phase * 0.9) % 1.0
            p.setBrush(Qt.NoBrush)
            p.setPen(QPen(QColor(251, 191, 36, int(170 * (1 - ring_t))), 1.5))
            p.drawEllipse(QPointF(px, py), 5 + ring_t * 28, 5 + ring_t * 28)
            p.setPen(QPen(QColor(251, 191, 36, 80), 0.9, Qt.DashLine))
            p.drawLine(QPointF(px, py + 4), QPointF(px, plot.bottom()))

        p.end()
