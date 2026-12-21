# -*- coding: utf-8 -*-
"""Раздел «Мои результаты»."""

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QBrush, QColor
from PySide6.QtWidgets import (
    QAbstractItemView,
    QFileDialog,
    QHeaderView,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ..database import ResultsStore, format_date, grade
from ..content import TASKS, rank_for
from ..widgets import Card, ScoreRing, StatCard, chip, label, make_button
from .base import BasePage


class ResultsPage(BasePage):
    def __init__(self, store: ResultsStore, navigate):
        super().__init__(
            "Мои результаты",
            "Статистика тренировок и история прохождений, сохранённые в SQLite",
        )
        self.store = store
        self.navigate = navigate

        self.add_header_action(make_button("Обновить", self.refresh, "ghost"))

        self.stats_row = QWidget()
        row = QHBoxLayout(self.stats_row)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(12)
        self.card_runs = StatCard("Тренировок", "0", "завершённых прохождений")
        self.card_best = StatCard("Лучший результат", "0", f"из {len(TASKS) * 10} баллов")
        self.card_avg = StatCard("Средний процент", "0%", "верных ответов")
        self.card_answers = StatCard("Ответы", "0 / 0", "верно / ошибок")
        for card in (self.card_runs, self.card_best, self.card_avg, self.card_answers):
            row.addWidget(card, 1)
        self.add(self.stats_row)

        self.add(self._overview())

        self.history_card = Card(margins=(18, 16, 18, 16), spacing=10)
        head = QHBoxLayout()
        head.addWidget(label("История прохождений", "sectionTitle", wrap=False))
        head.addStretch()
        self.count_label = label("", "tiny")
        head.addWidget(self.count_label)
        head.addWidget(make_button("Экспорт CSV", self.export_csv, "ghost"))
        head.addWidget(make_button("Очистить", self.clear_history, "danger"))
        self.history_card.add_layout(head)

        self.empty_label = label(
            "Пока нет завершённых тренировок.\n"
            "Пройдите игру «Найди дефект» до конца — результат появится здесь автоматически.",
            "muted",
        )
        self.empty_label.setAlignment(Qt.AlignCenter)
        self.empty_label.setMinimumHeight(120)
        self.history_card.add(self.empty_label)

        self.table = QTableWidget(0, 7)
        self.table.setHorizontalHeaderLabels(
            ["№", "Дата", "Баллы", "Правильных", "Ошибок", "Процент", "Оценка"]
        )
        self.table.verticalHeader().setVisible(False)
        self.table.setAlternatingRowColors(True)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.setShowGrid(False)
        self.table.setMinimumHeight(260)
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.Fixed)
        self.table.setColumnWidth(0, 52)
        header.setSectionResizeMode(1, QHeaderView.Stretch)
        for col in range(2, 7):
            header.setSectionResizeMode(col, QHeaderView.ResizeToContents)
        self.table.verticalHeader().setDefaultSectionSize(40)
        self.history_card.add(self.table)

        path_label = label(
            f"База данных: {self.store.path}",
            "tiny",
        )
        path_label.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.history_card.add(path_label)

        self.add(self.history_card)
        self.add_stretch()

    # ------------------------------------------------------------------
    def _overview(self) -> QWidget:
        host = QWidget()
        row = QHBoxLayout(host)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(12)

        ring_card = Card(margins=(18, 16, 18, 16), spacing=6)
        ring_card.add(label("Средний результат", "sectionTitle"))
        ring_row = QHBoxLayout()
        self.ring = ScoreRing(0, "верных ответов")
        ring_row.addWidget(self.ring, 0, Qt.AlignCenter)
        ring_text = QVBoxLayout()
        ring_text.setSpacing(5)
        self.grade_label = QLabel("Нет данных")
        self.grade_label.setStyleSheet("font-size:15pt;font-weight:700;color:#94a8bc")
        ring_text.addWidget(self.grade_label)
        self.grade_hint = label(
            "Оценка рассчитывается по проценту правильных ответов во всех завершённых тренировках.",
            "mutedSmall",
        )
        ring_text.addWidget(self.grade_hint)
        ring_text.addStretch()
        ring_row.addLayout(ring_text, 1)
        ring_card.add_layout(ring_row)
        row.addWidget(ring_card, 1)

        last_card = Card(margins=(18, 16, 18, 16), spacing=8)
        last_head = QHBoxLayout()
        last_head.addWidget(label("Последняя тренировка", "sectionTitle", wrap=False))
        last_head.addStretch()
        self.last_chip = chip("—")
        last_head.addWidget(self.last_chip)
        last_card.add_layout(last_head)
        self.last_date = label("Ещё нет завершённых прохождений", "muted")
        last_card.add(self.last_date)
        last_row = QHBoxLayout()
        last_row.setSpacing(20)
        self.last_score = label("—", size=22, color="#e8eef6")
        self.last_score.setStyleSheet("font-size:24pt;font-weight:700;color:#e8eef6")
        last_row.addWidget(self.last_score)
        self.last_detail = label("", "mutedSmall")
        last_row.addWidget(self.last_detail, 1)
        last_card.add_layout(last_row)
        last_card.body.addStretch()
        last_card.add(
            make_button("Пройти тренировку  →", lambda: self.navigate(3), "primary")
        )
        row.addWidget(last_card, 1)
        return host

    # ------------------------------------------------------------------
    def refresh(self):
        stats = self.store.stats()
        rows = self.store.history()
        self.card_runs.set_value(str(stats["runs"]))
        best_hint = f"из {len(TASKS) * 10} баллов"
        self.card_best.set_value(str(stats["best"]), best_hint)
        self.card_avg.set_value(f"{stats['avg_percent']:.0f}%")
        self.card_answers.set_value(
            f"{stats['correct']} / {stats['wrong']}", "верно / ошибок"
        )
        self.ring.set_value(stats["avg_percent"])
        grade_text, grade_color = grade(stats["avg_percent"]) if rows else ("Нет данных", "#94a8bc")
        self.grade_label.setText(grade_text)
        self.grade_label.setStyleSheet(
            f"font-size:15pt;font-weight:700;color:{grade_color}"
        )

        if rows:
            last = rows[0]
            self.last_date.setText(format_date(last["finished_at"]))
            self.last_score.setText(f"{last['score']} баллов")
            self.last_detail.setText(
                f"{last['correct']} из {last['total']} верно · {last['percent']}% · "
                f"ошибок: {last['wrong']} · звание: {rank_for(last['correct'], last['total'])}"
            )
            last_grade, last_color = grade(last["percent"])
            self.last_chip.setText(last_grade)
            self.last_chip.setStyleSheet(
                f"background:rgba(45,212,191,0.10);border:1px solid {last_color};"
                f"border-radius:11px;padding:4px 10px;color:{last_color};"
                f"font-size:8.5pt;font-weight:600"
            )
        else:
            self.last_date.setText("Ещё нет завершённых прохождений")
            self.last_score.setText("—")
            self.last_detail.setText("")
            self.last_chip.setText("—")
            self.last_chip.setStyleSheet("")

        self.count_label.setText(f"записей: {len(rows)}")
        self.empty_label.setVisible(not rows)
        self.table.setVisible(bool(rows))
        self.table.setRowCount(len(rows))
        for index, row in enumerate(rows):
            values = [
                str(len(rows) - index),
                format_date(row["finished_at"]),
                str(row["score"]),
                str(row["correct"]),
                str(row["wrong"]),
                f"{row['percent']}%",
                grade(row["percent"])[0],
            ]
            for col, value in enumerate(values):
                item = QTableWidgetItem(value)
                item.setTextAlignment(Qt.AlignCenter if col != 1 else Qt.AlignVCenter | Qt.AlignLeft)
                if col == 6:
                    item.setForeground(QBrush(QColor(grade(row["percent"])[1])))
                elif col == 3:
                    item.setForeground(QBrush(QColor("#4ade80")))
                elif col == 4 and row["wrong"]:
                    item.setForeground(QBrush(QColor("#ff9b9b")))
                self.table.setItem(index, col, item)

    # ------------------------------------------------------------------
    def export_csv(self):
        rows = self.store.history(limit=1)
        if not rows:
            QMessageBox.information(self, "Экспорт", "Пока нет данных для экспорта.")
            return
        default = str(Path.home() / "Documents" / "NaydiDefekt_результаты.csv")
        path, _ = QFileDialog.getSaveFileName(
            self, "Сохранить результаты", default, "CSV-файл (*.csv)"
        )
        if not path:
            return
        try:
            self.store.export_csv(path)
        except OSError as exc:
            QMessageBox.critical(self, "Ошибка экспорта", f"Не удалось сохранить файл:\n{exc}")
            return
        QMessageBox.information(self, "Готово", f"Результаты сохранены:\n{path}")

    def clear_history(self):
        if not self.store.history(limit=1):
            QMessageBox.information(self, "Очистка", "История уже пуста.")
            return
        answer = QMessageBox.question(
            self,
            "Очистить историю?",
            "Все сохранённые тренировки будут удалены без возможности восстановления.\n"
            "Продолжить?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if answer == QMessageBox.Yes:
            self.store.clear()
            self.refresh()
