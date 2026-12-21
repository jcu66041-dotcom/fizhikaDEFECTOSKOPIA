# -*- coding: utf-8 -*-
"""Короткие синтетические сигналы обратной связи.

Звук генерируется в памяти и проигрывается средствами Windows
(``winsound``), поэтому приложению не нужны внешние аудиофайлы.
На других ОС модуль работает молча.
"""

from __future__ import annotations

import math
import struct
from io import BytesIO

try:  # Windows-only, но импорт не должен ломать приложение.
    import winsound
except ImportError:  # pragma: no cover - не Windows
    winsound = None

_SAMPLE_RATE = 22050
_muted = False


def set_muted(value: bool):
    global _muted
    _muted = bool(value)


def is_muted() -> bool:
    return _muted


def _render(notes: list[tuple[float, float]], volume: float = 0.32) -> bytes:
    """Собирает WAV из списка пар (частота, длительность в секундах)."""
    frames = bytearray()
    for freq, duration in notes:
        count = max(1, int(_SAMPLE_RATE * duration))
        fade = max(1, int(_SAMPLE_RATE * 0.012))
        for i in range(count):
            env = 1.0
            if i < fade:
                env = i / fade
            elif count - i < fade:
                env = (count - i) / fade
            value = int(32767 * volume * env * math.sin(2 * math.pi * freq * i / _SAMPLE_RATE))
            frames += struct.pack("<h", value)

    data = bytes(frames)
    buffer = BytesIO()
    buffer.write(b"RIFF")
    buffer.write(struct.pack("<I", 36 + len(data)))
    buffer.write(b"WAVEfmt ")
    buffer.write(struct.pack("<IHHIIHH", 16, 1, 1, _SAMPLE_RATE, _SAMPLE_RATE * 2, 2, 16))
    buffer.write(b"data")
    buffer.write(struct.pack("<I", len(data)))
    buffer.write(data)
    return buffer.getvalue()


_SOUNDS = {
    "found": _render([(660.0, 0.07), (880.0, 0.08)], 0.28),
    "correct": _render([(740.0, 0.09), (988.0, 0.1), (1245.0, 0.12)], 0.3),
    "wrong": _render([(320.0, 0.11), (240.0, 0.16)], 0.3),
    "click": _render([(520.0, 0.045)], 0.18),
    "rankup": _render([(523.0, 0.08), (659.0, 0.08), (784.0, 0.08), (1047.0, 0.16)], 0.3),
}


def play(name: str):
    """Проигрывает короткий сигнал, если звук не отключён."""
    if _muted or winsound is None:
        return
    data = _SOUNDS.get(name)
    if not data:
        return
    try:
        winsound.PlaySound(data, winsound.SND_MEMORY | winsound.SND_ASYNC | winsound.SND_NODEFAULT)
    except Exception:  # pragma: no cover - аудиоустройство недоступно
        pass
