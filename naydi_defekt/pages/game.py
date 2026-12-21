# -*- coding: utf-8 -*-
"""Интерактивная игра «Найди дефект»."""

import random

from PySide6.QtCore import (
    QEasingCurve,
    QPropertyAnimation,
    Qt,
    QTimer,
    QVariantAnimation,
)
from PySide6.QtWidgets import (
    QButtonGroup,
    QFrame,
    QGraphicsOpacityEffect,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QRadioButton,
    QSplitter,
    QVBoxLayout,
    QWidget,
)

from ..content import DEFECTS, DEFECT_ORDER, DISCLAIMER, RANKS, TASKS, rank_for
from ..database import ResultsStore
from .. import sound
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


class GamePage(BasePage):
    def __init__(self, store: ResultsStore, navigate):
        super().__init__(
            "Игра «Найди дефект»",
            "Определите наиболее вероятный дефект по схеме и учебной осциллограмме",
        )
        self.store = store
        self.navigate = navigate
        self.order: list[dict] = []
        self.option_orders: list[list[str]] = []
        self.spots: list[float] = []
        self.index = 0
        self.correct = 0
        self.streak = 0
        self.best_streak = 0
        self.answered = False
        self.saved = False
        self.phase = "search"
        self.probe_x = 0.08
        self._verdict_anim: QPropertyAnimation | None = None
        self._score_anim: QPropertyAnimation | None = None
        self._card_anim: QPropertyAnimation | None = None
        self._progress_anim: QPropertyAnimation | None = None
        self._score_count_anim = None
        self._rank_anim: QPropertyAnimation | None = None
        self._streak_anim: QPropertyAnimation | None = None
        self._score_value = 0
        self._last_rank: str | None = None

        self.add_header_action(chip("+10 баллов за верный ответ"))

        self.status_label = label("Поиск", "sectionTitle", wrap=False)
        self.streak_label = label("Серия: 0", "tiny", wrap=False)
        self.streak_label.setStyleSheet("color:#94a8bc;font-size:8.5pt")
        self.rank_chip = chip("Стажёр")
        self.score_label = label("Баллы: 0", "accentText")
        self.score_label.setStyleSheet("color:#2dd4bf;font-size:12pt;font-weight:700")
        self.progress = QProgressBar()
        self.progress.setFixedHeight(12)
        self.progress.setTextVisible(False)
        status = QFrame()
        status.setObjectName("cardSoft")
        st = QHBoxLayout(status)
        st.setContentsMargins(16, 12, 16, 12)
        st.setSpacing(14)
        st.addWidget(self.status_label)
        st.addWidget(self.progress, 1)
        st.addWidget(self.streak_label)
        st.addWidget(self.rank_chip)
        st.addWidget(self.score_label)
        self.add(status)

        splitter = QSplitter(Qt.Horizontal)
        splitter.setChildrenCollapsible(False)
        splitter.setHandleWidth(8)

        left = Card(margins=(16, 14, 16, 14), spacing=8)
        left.add(label("ПОИСК ДЕФЕКТА · ВЕДИТЕ ПЭП", "tiny"))
        self.weld = WeldTrack()
        self.weld.setMinimumHeight(230)
        self.weld.setMaximumHeight(300)
        self.weld.probeMoved.connect(self._on_probe)
        left.add(self.weld, 1)
        self.weld_hint = label("Положение дефекта скрыто до проверки ответа.", "tiny")
        left.add(self.weld_hint)

        right = Card(margins=(16, 14, 16, 14), spacing=8)
        right.add(label("УЧЕБНЫЙ A-СКАН · LIVE", "tiny"))
        self.scan = LiveScan()
        self.scan.setMinimumHeight(230)
        self.scan.setMaximumHeight(300)
        right.add(self.scan, 1)
        right.add(ScanLegend())

        splitter.addWidget(left)
        splitter.addWidget(right)
        splitter.setStretchFactor(0, 2)
        splitter.setStretchFactor(1, 3)
        splitter.setSizes([380, 570])
        self.add(splitter)

        self.question_card = Card(margins=(20, 18, 20, 18), spacing=12)
        qhead = QHBoxLayout()
        qhead.addWidget(label("ВОПРОС", "tiny"))
        qhead.addStretch()
        qhead.addWidget(label("один правильный вариант", "tiny", wrap=False))
        self.question_card.add_layout(qhead)
        self.question_label = label("Какой дефект наиболее вероятен?", "sectionTitle")
        self.question_card.add(self.question_label)

        clue_frame = QFrame()
        clue_frame.setObjectName("cardSoft")
        clue_lay = QHBoxLayout(clue_frame)
        clue_lay.setContentsMargins(14, 11, 14, 11)
        clue_lay.setSpacing(10)
        clue_icon = QLabel("⌕")
        clue_icon.setStyleSheet("color:#2dd4bf;font-size:16pt;font-weight:700")
        clue_icon.setFixedWidth(24)
        clue_icon.setAlignment(Qt.AlignTop)
        clue_lay.addWidget(clue_icon)
        self.clue_label = label("", size=9.5)
        clue_lay.addWidget(self.clue_label, 1)
        self.question_card.add(clue_frame)

        self.group = QButtonGroup(self)
        self.group.setExclusive(True)
        self.options: list[QRadioButton] = []
        options_grid = QGridLayout()
        options_grid.setSpacing(10)
        for i in range(4):
            radio = QRadioButton("")
            radio.setObjectName("choice")
            radio.setCursor(Qt.PointingHandCursor)
            radio.setMinimumHeight(54)
            self.group.addButton(radio, i)
            self.options.append(radio)
            options_grid.addWidget(radio, i // 2, i % 2)
        self.question_card.add_layout(options_grid)

        self.verdict = QFrame()
        self.verdict.setObjectName("verdictOk")
        self.verdict.setVisible(False)
        verdict_lay = QVBoxLayout(self.verdict)
        verdict_lay.setContentsMargins(16, 13, 16, 13)
        verdict_lay.setSpacing(6)
        self.verdict_title = label("", size=11)
        self.verdict_title.setStyleSheet("font-weight:700;font-size:11.5pt")
        self.verdict_text = label("", size=9.5)
        verdict_lay.addWidget(self.verdict_title)
        verdict_lay.addWidget(self.verdict_text)
        self.question_card.add(self.verdict)

        actions = QHBoxLayout()
        actions.setSpacing(10)
        self.check_btn = make_button("Проверить", self.check, "primary")
        self.next_btn = make_button("Следующее задание  →", self.next_task, "ghost")
        self.restart_btn = make_button("Начать заново", self.restart, "ghost")
        actions.addWidget(self.check_btn)
        actions.addWidget(self.next_btn)
        actions.addStretch()
        actions.addWidget(self.restart_btn)
        self.question_card.add_layout(actions)
        self.add(self.question_card)

        note = label("ⓘ  " + DISCLAIMER, "tiny")
        note.setStyleSheet("color:#8093a7;font-size:8.5pt")
        self.add(note)

        self.restart()

    # ------------------------------------------------------------------
    def restart(self):
        self.order = random.sample(TASKS, len(TASKS))
        self.option_orders = []
        self.spots = []
        for task in self.order:
            options = list(DEFECT_ORDER)
            correct = task["defect"]
            others = [name for name in options if name != correct]
            random.shuffle(others)
            pos = random.randrange(4)
            options = others[:]
            options.insert(pos, correct)
            self.option_orders.append(options)
            self.spots.append(random.uniform(0.18, 0.82))
        self.index = 0
        self.correct = 0
        self.streak = 0
        self.best_streak = 0
        self.saved = False
        self._last_rank = None
        self.load()

    def load(self):
        self.answered = False
        self.phase = "search"
        task = self.order[self.index]
        spot = self.spots[self.index]
        self.probe_x = 0.07 if spot > 0.5 else 0.93
        self.status_label.setText(f"Поиск · {self.index + 1} / {len(self.order)}")
        self._score_value = self.correct * 10
        self.score_label.setText(f"Баллы: {self.correct * 10}")
        self._refresh_meta()
        self.progress.setMaximum(len(self.order))
        if self._progress_anim is not None:
            self._progress_anim.stop()
        self.progress.setValue(self.index)
        self.verdict.setVisible(False)
        self.question_label.setText("Сначала найдите дефект")
        self.clue_label.setText(
            "Ведите преобразователь мышью вдоль шва. Когда эхо на A-скане достигнет "
            "максимума, зафиксируйте дефект — и определите его тип."
        )

        for btn, text in zip(self.options, self.option_orders[self.index]):
            btn.setText(text)
            btn.setEnabled(False)
            btn.setChecked(False)
            self._set_answer_state(btn, "")

        self.weld.set_defect(task["defect"], spot, task["depth"], reveal=False, show_name=False)
        self.weld.set_probe(self.probe_x, emit=False)
        self.weld.set_echo(0.0)
        self.weld.set_interactive(True)
        self.weld_hint.setText("Эхо: 0 % · перемещайте ПЭП вдоль шва.")
        self.scan.plot(
            task["defect"], task["depth"], seed=self.index + 11, variant=self.index, echo=0.0
        )
        self.check_btn.setEnabled(True)
        self.check_btn.setText("Зафиксировать дефект")
        self.next_btn.setEnabled(False)
        self.next_btn.setText(
            "Следующее задание  →" if self.index + 1 < len(self.order) else "Мои результаты  →"
        )
        self.restart_btn.setEnabled(True)
        self._fade_in(self.question_card, 200)
        QTimer.singleShot(0, lambda: self.verticalScrollBar().setValue(0))

    def _refresh_meta(self):
        if self.best_streak > self.streak:
            self.streak_label.setText(f"Серия: {self.streak} · лучшая: {self.best_streak}")
        else:
            self.streak_label.setText(f"Серия: {self.streak}")
        rank = rank_for(self.correct, len(self.order) or 12)
        self.rank_chip.setText(rank)
        if self._last_rank is not None and rank != self._last_rank:
            try:
                prev = RANKS.index(self._last_rank)
                curr = RANKS.index(rank)
            except ValueError:
                prev, curr = -1, 0
            if curr > prev:
                self._celebrate_rank(rank)
        self._last_rank = rank

    def _strength(self) -> float:
        if not self.spots:
            return 0.0
        return scan_strength(self.probe_x, self.spots[self.index])

    def _on_probe(self, value: float):
        if self.phase != "search":
            return
        self.probe_x = value
        strength = self._strength()
        self.weld.set_echo(strength)
        self.scan.set_echo(strength)
        self.weld_hint.setText(f"Эхо: {strength * 100:.0f} % · {self._echo_advice(strength)}")
        color = "#4ade80" if strength > 0.8 else "#fbbf24" if strength > 0.1 else "#8093a7"
        self.weld_hint.setStyleSheet(f"color:{color};font-size:8.5pt")

    @staticmethod
    def _echo_advice(strength: float) -> str:
        if strength > 0.8:
            return "максимум. Можно фиксировать дефект."
        if strength > 0.25:
            return "сигнал растёт, продолжайте поиск."
        return "перемещайте преобразователь вдоль шва."

    def check(self):
        if self.answered:
            return
        if self.phase == "search":
            strength = self._strength()
            if strength < 0.8:
                self.verdict.setObjectName("verdictWarn")
                self._repolish(self.verdict)
                self.verdict_title.setText("Эхо слишком слабое")
                self.verdict_title.setStyleSheet(
                    f"color:{'#fbbf24'};font-weight:700;font-size:11.5pt"
                )
                self.verdict_text.setText(
                    "Перемещайте преобразователь вдоль шва, пока сигнал на A-скане не станет "
                    "максимальным. Только затем фиксируйте дефект."
                )
                self.verdict_text.setStyleSheet(f"color:{'#d6e2ee'};font-size:9.5pt")
                self._show_verdict()
                return
            self._fix_defect()
            return

        chosen = self.group.checkedButton()
        if chosen is None:
            self.verdict.setObjectName("verdictWarn")
            self._repolish(self.verdict)
            self.verdict_title.setText("Ответ не выбран")
            self.verdict_title.setStyleSheet(f"color:{'#fbbf24'};font-weight:700;font-size:11.5pt")
            self.verdict_text.setText("Выберите один из четырёх вариантов, затем нажмите «Проверить».")
            self.verdict_text.setStyleSheet(f"color:{'#d6e2ee'};font-size:9.5pt")
            self._show_verdict()
            return

        self.answered = True
        task = self.order[self.index]
        correct_name = task["defect"]
        is_correct = chosen.text() == correct_name
        if is_correct:
            self.correct += 1
            self.streak += 1
            self.best_streak = max(self.best_streak, self.streak)
            sound.play("correct")
        else:
            self.streak = 0
            sound.play("wrong")

        for btn in self.options:
            btn.setEnabled(False)
            if btn.text() == correct_name:
                self._set_answer_state(btn, "correct")
            elif btn is chosen:
                self._set_answer_state(btn, "wrong")

        self.weld.set_defect(
            correct_name,
            self.spots[self.index],
            task["depth"],
            reveal=True,
            show_name=True,
        )
        self.weld.set_echo(1.0)
        self.weld_hint.setText(f"Выявлен дефект: {correct_name} (условно).")
        self.weld_hint.setStyleSheet("color:#ff9b9b;font-size:8.5pt")
        self.scan.set_reveal(True)
        self.scan.set_echo(1.0)
        self._animate_progress(self.index + 1)
        self._refresh_meta()
        if is_correct:
            self._animate_score(self.correct * 10)
            self._bump_score()
            if self.streak > 1:
                self._pop_widget(self.streak_label, "_streak_anim")
        else:
            self.score_label.setText(f"Баллы: {self.correct * 10}")
        self.check_btn.setEnabled(False)

        detail = DEFECTS[correct_name]["detection"][0]
        if is_correct:
            self.verdict.setObjectName("verdictOk")
            streak_note = f" · серия {self.streak}" if self.streak > 1 else ""
            self.verdict_title.setText(f"Верно!  +10 баллов{streak_note}")
            self.verdict_title.setStyleSheet(f"color:{'#4ade80'};font-weight:700;font-size:11.5pt")
            self.verdict_text.setText(f"{task['why']}\n\n{detail}")
        else:
            self.verdict.setObjectName("verdictBad")
            self.verdict_title.setText(f"Неверно. Правильный ответ: {correct_name}")
            self.verdict_title.setStyleSheet(f"color:{'#ff9b9b'};font-weight:700;font-size:11.5pt")
            self.verdict_text.setText(
                f"{task['why']}\n\nПочему не «{chosen.text()}»: типичные признаки — "
                f"{DEFECTS[chosen.text()]['signs']}. В условии этой задачи таких признаков нет.\n"
                f"На что опираться: {detail}"
            )
        self.verdict_text.setStyleSheet(f"color:{'#d6e2ee'};font-size:9.5pt")
        self._repolish(self.verdict)
        self._show_verdict()

        if self.index + 1 < len(self.order):
            self.next_btn.setEnabled(True)
        else:
            self.finish()

    # ------------------------------------------------------------------
    def _fix_defect(self):
        self.phase = "answer"
        sound.play("found")
        task = self.order[self.index]
        spot = self.spots[self.index]
        self.probe_x = spot
        self.weld.set_probe(spot, emit=False)
        self.weld.set_interactive(False)
        self.weld.set_echo(1.0)
        self.weld.set_defect(
            task["defect"], spot, task["depth"], reveal=True, show_name=False
        )
        self.weld_hint.setText("Дефект зафиксирован. Определите его тип по форме эха.")
        self.weld_hint.setStyleSheet("color:#4ade80;font-size:8.5pt")
        self.scan.set_echo(1.0)
        self.scan.set_reveal(True)
        self.question_label.setText("Какой дефект наиболее вероятен?")
        self.clue_label.setText(task["clue"])
        for btn in self.options:
            btn.setEnabled(True)
        self.check_btn.setText("Проверить")
        self.status_label.setText(
            f"Найден · {self.index + 1} / {len(self.order)}"
        )
        QTimer.singleShot(
            90, lambda: self.ensureWidgetVisible(self.question_card, 20, 40)
        )

    @staticmethod
    def _stop_anim(anim: QPropertyAnimation | None):
        if anim is not None:
            try:
                anim.stop()
            except RuntimeError:
                pass

    def _fade_in(self, widget: QWidget, duration: int = 220):
        self._stop_anim(self._card_anim)
        effect = QGraphicsOpacityEffect(widget)
        widget.setGraphicsEffect(effect)
        anim = QPropertyAnimation(effect, b"opacity", self)
        anim.setDuration(duration)
        anim.setStartValue(0.0)
        anim.setEndValue(1.0)
        anim.setEasingCurve(QEasingCurve.OutCubic)
        anim.finished.connect(lambda: widget.setGraphicsEffect(None))
        if widget is self.question_card:
            self._card_anim = anim
        anim.start()

    def _show_verdict(self):
        self._stop_anim(self._verdict_anim)
        self.verdict.setVisible(True)
        effect = QGraphicsOpacityEffect(self.verdict)
        self.verdict.setGraphicsEffect(effect)
        anim = QPropertyAnimation(effect, b"opacity", self)
        anim.setDuration(240)
        anim.setStartValue(0.0)
        anim.setEndValue(1.0)
        anim.setEasingCurve(QEasingCurve.OutCubic)
        anim.finished.connect(lambda: self.verdict.setGraphicsEffect(None))
        self._verdict_anim = anim
        anim.start()
        QTimer.singleShot(90, lambda: self.ensureWidgetVisible(self.verdict, 20, 70))

    def _bump_score(self):
        self._stop_anim(self._score_anim)
        effect = QGraphicsOpacityEffect(self.score_label)
        self.score_label.setGraphicsEffect(effect)
        anim = QPropertyAnimation(effect, b"opacity", self)
        anim.setDuration(420)
        anim.setStartValue(0.15)
        anim.setEndValue(1.0)
        anim.setEasingCurve(QEasingCurve.OutBack)
        anim.finished.connect(lambda: self.score_label.setGraphicsEffect(None))
        self._score_anim = anim
        anim.start()

    def _animate_score(self, target: int):
        """Плавный отсчёт баллов от старого значения к новому."""
        start = self._score_value
        self._score_value = target
        self._stop_anim(self._score_count_anim)
        anim = QVariantAnimation(self)
        anim.setDuration(520)
        anim.setStartValue(float(start))
        anim.setEndValue(float(target))
        anim.setEasingCurve(QEasingCurve.OutCubic)
        anim.valueChanged.connect(lambda v: self.score_label.setText(f"Баллы: {int(round(v))}"))
        self._score_count_anim = anim
        anim.start()

    def _pop_widget(self, widget: QWidget, slot_name: str):
        anim = getattr(self, slot_name, None)
        self._stop_anim(anim)
        effect = QGraphicsOpacityEffect(widget)
        widget.setGraphicsEffect(effect)
        a = QPropertyAnimation(effect, b"opacity", self)
        a.setDuration(500)
        a.setStartValue(0.2)
        a.setEndValue(1.0)
        a.setEasingCurve(QEasingCurve.OutBack)
        a.finished.connect(lambda: widget.setGraphicsEffect(None))
        setattr(self, slot_name, a)
        a.start()

    def _celebrate_rank(self, rank: str):
        sound.play("rankup")
        self._pop_widget(self.rank_chip, "_rank_anim")

    def _animate_progress(self, value: int):
        self._stop_anim(self._progress_anim)
        anim = QPropertyAnimation(self.progress, b"value", self)
        anim.setDuration(420)
        anim.setStartValue(self.progress.value())
        anim.setEndValue(int(value))
        anim.setEasingCurve(QEasingCurve.OutCubic)
        self._progress_anim = anim
        anim.start()

    def finish(self):
        if self.saved:
            return
        self.saved = True
        rank = rank_for(self.correct, len(self.order))
        self.store.add_result(self.correct, len(self.order), self.correct * 10)
        self.next_btn.setEnabled(True)
        self.next_btn.setText("Мои результаты  →")
        self.verdict_text.setText(
            self.verdict_text.text()
            + f"\n\nТренировка завершена: {self.correct} из {len(self.order)} · "
            f"{self.correct * 10} баллов. Лучшая серия: {self.best_streak}. "
            f"Звание: {rank}. Результат сохранён в разделе «Мои результаты»."
        )
        self.status_label.setText(f"Итог · {self.correct} / {len(self.order)}")
        self.rank_chip.setText(rank)
        self._animate_progress(len(self.order))

    def next_task(self):
        if not self.answered:
            return
        if self.index + 1 >= len(self.order):
            self.navigate(5)
            return
        self.index += 1
        self.load()

    # ------------------------------------------------------------------
    @staticmethod
    def _set_answer_state(button: QRadioButton, state: str):
        button.setProperty("answer", state)
        GamePage._repolish(button)

    @staticmethod
    def _repolish(widget: QWidget):
        widget.style().unpolish(widget)
        widget.style().polish(widget)
        widget.update()
