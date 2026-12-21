# -*- coding: utf-8 -*-
"""Хранение результатов тренировок в SQLite."""

import csv
import os
import sqlite3
from datetime import datetime
from pathlib import Path


def default_db_path() -> Path:
    override = os.getenv("NAYDI_DEFEKT_DATA")
    if override:
        folder = Path(override)
    else:
        folder = Path(os.getenv("APPDATA", str(Path.home()))) / "NaydiDefekt"
    folder.mkdir(parents=True, exist_ok=True)
    return folder / "results.db"


class ResultsStore:
    """Небольшое хранилище завершённых тренировок."""

    def __init__(self, path: Path | str | None = None):
        self.path = Path(path) if path else default_db_path()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        con = sqlite3.connect(self.path)
        con.row_factory = sqlite3.Row
        return con

    def _init_schema(self) -> None:
        with self._connect() as con:
            con.execute(
                """
                CREATE TABLE IF NOT EXISTS sessions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    finished_at TEXT NOT NULL,
                    correct INTEGER NOT NULL,
                    total INTEGER NOT NULL,
                    score INTEGER NOT NULL
                )
                """
            )
            # Мягкая миграция базы из первой версии приложения.
            has_runs = con.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name='runs'"
            ).fetchone()
            if has_runs:
                rows = con.execute("SELECT date, correct, total FROM runs").fetchall()
                for row in rows:
                    date_text = row["date"]
                    try:
                        dt = datetime.strptime(date_text, "%d.%m.%Y %H:%M")
                        date_text = dt.isoformat(timespec="minutes")
                    except (TypeError, ValueError):
                        pass
                    con.execute(
                        "INSERT INTO sessions(finished_at, correct, total, score) VALUES(?,?,?,?)",
                        (date_text, int(row["correct"]), int(row["total"]), int(row["correct"]) * 10),
                    )
                con.execute("DROP TABLE runs")

    def add_result(self, correct: int, total: int, score: int | None = None) -> int:
        correct = max(0, int(correct))
        total = max(1, int(total))
        score = correct * 10 if score is None else int(score)
        stamp = datetime.now().isoformat(timespec="seconds")
        with self._connect() as con:
            cur = con.execute(
                "INSERT INTO sessions(finished_at, correct, total, score) VALUES(?,?,?,?)",
                (stamp, correct, total, score),
            )
            return int(cur.lastrowid)

    def history(self, limit: int = 500) -> list[dict]:
        with self._connect() as con:
            rows = con.execute(
                "SELECT id, finished_at, correct, total, score "
                "FROM sessions ORDER BY id DESC LIMIT ?",
                (int(limit),),
            ).fetchall()
        result = []
        for row in rows:
            total = row["total"] or 1
            result.append(
                {
                    "id": row["id"],
                    "finished_at": row["finished_at"],
                    "correct": row["correct"],
                    "wrong": max(0, row["total"] - row["correct"]),
                    "total": row["total"],
                    "score": row["score"],
                    "percent": round(row["correct"] / total * 100),
                }
            )
        return result

    def stats(self) -> dict:
        with self._connect() as con:
            row = con.execute(
                """
                SELECT COUNT(*) AS runs,
                       COALESCE(MAX(score), 0) AS best,
                       COALESCE(SUM(correct), 0) AS correct,
                       COALESCE(SUM(total - correct), 0) AS wrong,
                       COALESCE(AVG(CASE WHEN total > 0
                            THEN CAST(correct AS REAL) / total * 100 ELSE 0 END), 0) AS avg_percent
                FROM sessions
                """
            ).fetchone()
        return {
            "runs": int(row["runs"]),
            "best": int(row["best"]),
            "correct": int(row["correct"]),
            "wrong": int(row["wrong"]),
            "avg_percent": float(row["avg_percent"]),
        }

    def clear(self) -> None:
        with self._connect() as con:
            con.execute("DELETE FROM sessions")

    def export_csv(self, path: Path | str) -> None:
        rows = self.history(limit=100000)
        with open(path, "w", newline="", encoding="utf-8-sig") as fh:
            writer = csv.writer(fh, delimiter=";")
            writer.writerow(["Дата", "Баллы", "Правильных", "Неправильных", "Всего", "Процент"])
            for row in reversed(rows):
                dt = format_date(row["finished_at"])
                writer.writerow(
                    [dt, row["score"], row["correct"], row["wrong"], row["total"], row["percent"]]
                )


def format_date(iso_text: str) -> str:
    try:
        return datetime.fromisoformat(iso_text).strftime("%d.%m.%Y  %H:%M")
    except (TypeError, ValueError):
        return str(iso_text)


def grade(percent: float) -> tuple[str, str]:
    """Возвращает подпись и цвет оценки."""
    if percent >= 90:
        return "Отлично", "#22c55e"
    if percent >= 75:
        return "Хорошо", "#2dd4bf"
    if percent >= 60:
        return "Заслуживает внимания", "#f59e0b"
    return "Нужно повторить", "#ef4444"
