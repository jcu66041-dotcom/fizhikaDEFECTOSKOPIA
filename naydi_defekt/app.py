# -*- coding: utf-8 -*-
"""Главное окно приложения «НАЙДИ ДЕФЕКТ»."""

from PySide6.QtCore import QEasingCurve, QPropertyAnimation, QSettings, Qt, QVariantAnimation
from PySide6.QtGui import QFont, QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QFrame,
    QGraphicsOpacityEffect,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from .database import ResultsStore
from .pages.game import GamePage
from .pages.guide import GuidePage
from .pages.home import HomePage
from .pages.results import ResultsPage
from .pages.simulator import SimulatorPage
from .pages.theory import TheoryPage
from .theme import app_icon
from . import sound


NAV_ITEMS = [
    ("⌂", "Главное меню"),
    ("▤", "Обучение"),
    ("◈", "Справочник дефектов"),
    ("◎", "Игра «Найди дефект»"),
    ("∿", "Симулятор сигналов"),
    ("▦", "Мои результаты"),
]


class Sidebar(QFrame):
    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("sidebar")
        self.setFixedWidth(252)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(18, 22, 18, 18)
        lay.setSpacing(6)

        logo_row = QHBoxLayout()
        logo_row.setSpacing(11)
        logo = QLabel()
        logo.setPixmap(app_icon().pixmap(46, 46))
        logo.setFixedSize(46, 46)
        logo_row.addWidget(logo)
        titles = QVBoxLayout()
        titles.setSpacing(1)
        title = QLabel("НАЙДИ ДЕФЕКТ")
        title.setObjectName("logoTitle")
        title.setStyleSheet(
            "color:#e8eef6;font-size:13pt;font-weight:700;letter-spacing:0.5px"
        )
        sub = QLabel("УЛЬТРАЗВУКОВОЙ КОНТРОЛЬ")
        sub.setObjectName("logoSub")
        sub.setStyleSheet(
            "color:#2dd4bf;font-size:6.4pt;font-weight:600;letter-spacing:1.4px"
        )
        titles.addWidget(title)
        titles.addWidget(sub)
        logo_row.addLayout(titles, 1)
        lay.addLayout(logo_row)
        lay.addSpacing(18)

        caption = QLabel("РАЗДЕЛЫ")
        caption.setStyleSheet(
            "color:#6f8399;font-size:7.5pt;font-weight:600;letter-spacing:1.6px;padding-left:4px"
        )
        lay.addWidget(caption)
        lay.addSpacing(2)

        self.buttons: list[QPushButton] = []
        for glyph, text in NAV_ITEMS:
            btn = QPushButton(f"{glyph}    {text}")
            btn.setObjectName("nav")
            btn.setCheckable(True)
            btn.setCursor(Qt.PointingHandCursor)
            btn.setMinimumHeight(43)
            btn.setFont(QFont("Segoe UI", 10, QFont.DemiBold))
            self.buttons.append(btn)
            lay.addWidget(btn)

        lay.addStretch()

        self.sound_button = QPushButton("♪   Звук: вкл")
        self.sound_button.setObjectName("nav")
        self.sound_button.setCheckable(True)
        self.sound_button.setCursor(Qt.PointingHandCursor)
        self.sound_button.setMinimumHeight(38)
        self.sound_button.setFont(QFont("Segoe UI", 9, QFont.DemiBold))
        lay.addWidget(self.sound_button)
        lay.addSpacing(8)

        info = QFrame()
        info.setObjectName("cardSoft")
        info_lay = QVBoxLayout(info)
        info_lay.setContentsMargins(12, 10, 12, 10)
        info_lay.setSpacing(4)
        info_title = QLabel("УЧЕБНАЯ ВЕРСИЯ")
        info_title.setStyleSheet(
            "color:#2dd4bf;font-size:7pt;font-weight:700;letter-spacing:1.3px"
        )
        info_text = QLabel("Синтетические сигналы,\nне результаты измерений")
        info_text.setStyleSheet("color:#8093a7;font-size:8pt")
        info_text.setWordWrap(True)
        info_lay.addWidget(info_title)
        info_lay.addWidget(info_text)
        lay.addWidget(info)
        lay.addSpacing(6)
        version = QLabel("v1.0 · Python + PySide6")
        version.setObjectName("sideVersion")
        version.setStyleSheet("color:#586b7e;font-size:7.5pt")
        lay.addWidget(version)


class MainWindow(QMainWindow):
    def __init__(self, store: ResultsStore | None = None):
        super().__init__()
        self.store = store or ResultsStore()
        self.setWindowTitle("НАЙДИ ДЕФЕКТ — ультразвуковая дефектоскопия")
        self.setWindowIcon(app_icon())
        self.resize(1280, 860)
        self.setMinimumSize(1080, 700)

        root = QWidget()
        root.setObjectName("root")
        self.setCentralWidget(root)
        row = QHBoxLayout(root)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(0)

        self.sidebar = Sidebar()
        row.addWidget(self.sidebar)

        settings = QSettings("NaydiDefekt", "NaydiDefekt")
        muted = bool(settings.value("sound/muted", False, type=bool))
        sound.set_muted(muted)
        self.sidebar.sound_button.setChecked(not muted)
        self.sidebar.sound_button.setText(
            "♪   Звук: вкл" if not muted else "♪   Звук: выкл"
        )
        self.sidebar.sound_button.toggled.connect(self._toggle_sound)

        self.stack = QStackedWidget()
        row.addWidget(self.stack, 1)

        self.home = HomePage(self.store, self.navigate)
        self.theory = TheoryPage()
        self.guide = GuidePage()
        self.game = GamePage(self.store, self.navigate)
        self.simulator = SimulatorPage()
        self.results = ResultsPage(self.store, self.navigate)
        self.pages = [
            self.home,
            self.theory,
            self.guide,
            self.game,
            self.simulator,
            self.results,
        ]
        for page in self.pages:
            self.stack.addWidget(page)

        for index, btn in enumerate(self.sidebar.buttons):
            btn.clicked.connect(lambda _=False, i=index: self.navigate(i))
        for index in range(len(NAV_ITEMS)):
            shortcut = QShortcut(QKeySequence(f"Ctrl+{index + 1}"), self)
            shortcut.activated.connect(lambda i=index: self.navigate(i))

        self._current = -1
        self._transition = []
        self.navigate(0)

        settings = QSettings("NaydiDefekt", "NaydiDefekt")
        geometry = settings.value("window/geometry")
        if geometry:
            self.restoreGeometry(geometry)

    def navigate(self, index: int):
        index = max(0, min(index, len(self.pages) - 1))
        page = self.pages[index]
        if index == 0:
            self.home.refresh()
        elif index == 5:
            self.results.refresh()

        self.stack.setCurrentIndex(index)
        for i, btn in enumerate(self.sidebar.buttons):
            btn.setChecked(i == index)

        if self._current == index:
            return
        first = self._current < 0
        self._current = index
        if not first:
            sound.play("click")
        self._stop_transition()

        # Плавный переход: страница сдвигается вверх и растворяется.
        for other in self.pages:
            if other is not page and other.graphicsEffect() is not None:
                other.setGraphicsEffect(None)
                other.move(0, 0)
        effect = QGraphicsOpacityEffect(page)
        effect.setOpacity(0.0)
        page.setGraphicsEffect(effect)
        page.move(0, 18)

        opacity = QPropertyAnimation(effect, b"opacity", self)
        opacity.setDuration(240)
        opacity.setStartValue(0.0)
        opacity.setEndValue(1.0)
        opacity.setEasingCurve(QEasingCurve.OutCubic)

        slide = QVariantAnimation(self)
        slide.setDuration(260)
        slide.setStartValue(18.0)
        slide.setEndValue(0.0)
        slide.setEasingCurve(QEasingCurve.OutCubic)
        slide.valueChanged.connect(lambda v, p=page: p.move(0, int(round(v))))

        def _finish():
            page.setGraphicsEffect(None)
            page.move(0, 0)

        opacity.finished.connect(_finish)
        self._transition = [opacity, slide]
        opacity.start()
        slide.start()

    def _stop_transition(self):
        for anim in self._transition:
            try:
                anim.stop()
            except RuntimeError:
                pass
        self._transition = []

    def _toggle_sound(self, enabled: bool):
        sound.set_muted(not enabled)
        self.sidebar.sound_button.setText(
            "♪   Звук: вкл" if enabled else "♪   Звук: выкл"
        )
        if enabled:
            sound.play("click")
        QSettings("NaydiDefekt", "NaydiDefekt").setValue("sound/muted", not enabled)

    def closeEvent(self, event):
        settings = QSettings("NaydiDefekt", "NaydiDefekt")
        settings.setValue("window/geometry", self.saveGeometry())
        super().closeEvent(event)
