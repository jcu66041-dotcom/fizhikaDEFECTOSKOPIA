@echo off
chcp 65001 >nul
cd /d "%~dp0"
title Сборка «НАЙДИ ДЕФЕКТ»

where py >nul 2>nul
if errorlevel 1 (
    set "PY=python"
) else (
    set "PY=py -3"
)

if not exist ".venv\Scripts\python.exe" (
    echo [1/5] Создание виртуального окружения...
    %PY% -m venv .venv || goto err
) else (
    echo [1/5] Виртуальное окружение уже существует.
)

call ".venv\Scripts\activate.bat" || goto err

echo [2/5] Установка зависимостей...
python -m pip install --upgrade pip || goto err
python -m pip install -r requirements.txt || goto err

echo [3/5] Генерация иконки...
python main.py --make-icon || goto err

echo [4/5] Сборка EXE (это может занять несколько минут)...
python -m PyInstaller --noconfirm --clean NaydiDefekt.spec || goto err

echo.
echo [5/5] Готово: dist\NaydiDefekt.exe
echo Программа не требует Python и интернета на компьютере пользователя.
echo.
pause
exit /b 0

:err
echo.
echo Ошибка сборки. Просмотрите сообщения выше.
pause
exit /b 1
