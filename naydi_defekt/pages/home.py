# -*- coding: utf-8 -*-
"""Главное меню."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QGridLayout, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from ..content import DEFECTS, DISCLAIMER, TASKS
from ..database import ResultsStore
from ..theme import app_icon
from ..widgets import HeroWeld, HoverCard, StatCard, chip, label, make_button
from .base import BasePage


class FeatureCard(HoverCard):
    def __init__(self, glyph: str, title: str, text: str, button_text: str, slot, accent: str):
        super().__init__(glow_color=accent)
        self.setObjectName("feature")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(20, 18, 20, 18)
        lay.setSpacing(9)

        top = QHBoxLayout()
        icon = QLabel(glyph)
        icon.setStyleSheet(f"color:{accent};font-size:22pt;font-weight:700")
        icon.setFixedWidth(38)
        top.addWidget(icon, 0, Qt.AlignTop)
        top.addWidget(label(title, "sectionTitle"), 1)
        lay.addLayout(top)
        lay.addWidget(label(text, "mutedSmall"))
        lay.addStretch()
        lay.addWidget(make_button(button_text, slot, "ghost"))


class HomePage(BasePage):
    def __init__(self, store: ResultsStore, navigate):
        super().__init__(
            "Главное меню",
            "Учебный тренажёр по ультразвуковой дефектоскопии сварных соединений",
        )
        self.store = store
        self.navigate = navigate

        self.add(self._hero())
        self.add(self._section_caption("Сводка по тренировкам", "Данные сохраняются локально на этом компьютере"))
        self.add(self._stats_row())
        self.add(self._section_caption("Быстрый доступ", "Выберите раздел, чтобы продолжить"))
        self.add(self._features())
        self.add(self._footer())

    # ------------------------------------------------------------------
    def _hero(self) -> QFrame:
        hero = QFrame()
        hero.setObjectName("hero")
        h = QHBoxLayout(hero)
        h.setContentsMargins(30, 26, 28, 26)
        h.setSpacing(20)

        col = QVBoxLayout()
        col.setSpacing(10)
        kicker = QHBoxLayout()
        kicker.setSpacing(8)
        mini = QLabel()
        mini.setPixmap(app_icon().pixmap(22, 22))
        mini.setStyleSheet("background:transparent")
        kicker.addWidget(mini)
        kicker.addWidget(label("УЧЕБНЫЙ ТРЕНАЖЁР · УЛЬТРАЗВУКОВОЙ КОНТРОЛЬ", "heroKicker"))
        kicker.addStretch()
        col.addLayout(kicker)
        title = label("НАЙДИ ДЕФЕКТ", "heroTitle")
        title.setStyleSheet(
            f"color:{'#e8eef6'};font-size:27pt;font-weight:700;letter-spacing:1px"
        )
        col.addWidget(title)
        text = label(
            "Изучайте теорию, разбирайте типы несплошностей и учитесь читать A-scan. "
            f"В игре — {len(TASKS)} учебных задач, в симуляторе — настройка глубины, усиления и типа дефекта.",
            "heroText",
        )
        text.setMaximumWidth(650)
        col.addWidget(text)
        chips = QHBoxLayout()
        chips.setSpacing(8)
        chips.addWidget(chip(f"{len(TASKS)} заданий"))
        chips.addWidget(chip(f"{len(DEFECTS)} типа дефектов", "warn"))
        chips.addWidget(chip("A-scan симулятор"))
        chips.addStretch()
        col.addLayout(chips)

        buttons = QHBoxLayout()
        buttons.setSpacing(10)
        buttons.addWidget(make_button("Начать тренировку  →", lambda: self.navigate(3), "primary"))
        buttons.addWidget(make_button("Изучить теорию", lambda: self.navigate(1), "ghost"))
        buttons.addStretch()
        col.addLayout(buttons)
        h.addLayout(col, 3)

        self.hero_scene = HeroWeld()
        self.hero_scene.setMinimumHeight(212)
        h.addWidget(self.hero_scene, 2)
        return hero

    def _section_caption(self, title: str, hint: str) -> QWidget:
        w = QWidget()
        row = QHBoxLayout(w)
        row.setContentsMargins(2, 6, 2, 0)
        row.addWidget(label(title, "sectionTitle", wrap=False))
        row.addStretch()
        row.addWidget(label(hint, "tiny"))
        return w

    def _stats_row(self) -> QWidget:
        w = QWidget()
        row = QHBoxLayout(w)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(12)
        self.stat_runs = StatCard("Тренировок", "0", "завершённых прохождений")
        self.stat_best = StatCard("Лучший результат", "0", f"из {len(TASKS) * 10} баллов")
        self.stat_avg = StatCard("Средний процент", "0%", "правильных ответов")
        self.stat_answers = StatCard("Ответов", "0 / 0", "верно / ошибок")
        for card in (self.stat_runs, self.stat_best, self.stat_avg, self.stat_answers):
            row.addWidget(card, 1)
        return w

    def _features(self) -> QWidget:
        w = QWidget()
        grid = QGridLayout(w)
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setSpacing(12)
        items = [
            ("◎", "Игра «Найди дефект»", "Схема шва, A-scan и четыре варианта ответа. 10 баллов за верный выбор и разбор ошибки.", "Играть", lambda: self.navigate(3), "#2dd4bf"),
            ("▤", "Обучение", "Шесть разделов: от физики ультразвука до чтения осциллограмм и ограничений метода.", "Открыть теорию", lambda: self.navigate(1), "#67e8f9"),
            ("◈", "Справочник дефектов", "Трещины, поры, непровары и шлак: причины, последствия и признаки при УЗ-контроле.", "Смотреть карточки", lambda: self.navigate(2), "#f59e0b"),
            ("∿", "Симулятор сигналов", "Меняйте тип дефекта, глубину и усиление — график перестраивается динамически.", "Открыть симулятор", lambda: self.navigate(4), "#a78bfa"),
        ]
        for i, (glyph, title, text, btn, slot, accent) in enumerate(items):
            grid.addWidget(FeatureCard(glyph, title, text, btn, slot, accent), i // 2, i % 2)
        return w

    def _footer(self) -> QFrame:
        card = QFrame()
        card.setObjectName("cardSoft")
        lay = QHBoxLayout(card)
        lay.setContentsMargins(16, 12, 16, 12)
        lay.addWidget(label("ⓘ", size=12, color="#2dd4bf"))
        note = label(DISCLAIMER, "tiny")
        note.setStyleSheet(f"color:{'#8fa3b8'};font-size:8.5pt")
        lay.addWidget(note, 1)
        return card

    # ------------------------------------------------------------------
    def refresh(self):
        stats = self.store.stats()
        self.stat_runs.set_value(str(stats["runs"]), animate=True)
        self.stat_best.set_value(str(stats["best"]), f"из {len(TASKS) * 10} баллов", animate=True)
        self.stat_avg.set_value(f"{stats['avg_percent']:.0f}%", animate=True)
        self.stat_answers.set_value(
            f"{stats['correct']} / {stats['wrong']}", "верно / ошибок", animate=True
        )
