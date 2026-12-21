# -*- coding: utf-8 -*-
"""НАЙДИ ДЕФЕКТ — настольное учебное приложение по ультразвуковой дефектоскопии.

Запуск:  python main.py
Сборка:  build.bat  (PyInstaller → dist\\NaydiDefekt.exe)
"""

import os
import sys
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

os.environ.setdefault("MPLBACKEND", "QtAgg")


def _set_windows_app_id():
    if sys.platform == "win32":
        try:
            import ctypes

            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
                "NaydiDefekt.UltrasonicTrainer.1"
            )
        except Exception:
            pass


def main() -> int:
    _set_windows_app_id()

    from PySide6.QtCore import Qt
    from PySide6.QtGui import QGuiApplication
    from PySide6.QtWidgets import QApplication, QMessageBox

    QGuiApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )

    from naydi_defekt.theme import app_icon, build_stylesheet, save_ico

    app = QApplication(sys.argv)
    app.setApplicationName("НАЙДИ ДЕФЕКТ")
    app.setApplicationDisplayName("НАЙДИ ДЕФЕКТ")
    app.setOrganizationName("NaydiDefekt")
    app.setStyle("Fusion")
    app.setStyleSheet(build_stylesheet())
    app.setWindowIcon(app_icon())

    if "--make-icon" in sys.argv:
        assets = ROOT / "assets"
        assets.mkdir(parents=True, exist_ok=True)
        target = assets / "icon.ico"
        save_ico(str(target))
        print(f"Иконка сохранена: {target}")
        return 0

    def excepthook(exc_type, exc, tb):
        text = "".join(traceback.format_exception(exc_type, exc, tb))
        sys.stderr.write(text)
        QMessageBox.critical(
            None,
            "Непредвиденная ошибка",
            "Приложение столкнулось с ошибкой.\n\n"
            + "".join(traceback.format_exception_only(exc_type, exc)),
        )

    sys.excepthook = excepthook

    from naydi_defekt.app import MainWindow

    window = MainWindow()
    window.show()
    if "--smoke-test" in sys.argv:
        app.processEvents()
        print("SMOKE OK")
        return 0
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
