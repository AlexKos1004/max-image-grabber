@echo off
chcp 65001 >nul
setlocal EnableDelayedExpansion

cd /d "%~dp0"

echo [MAX Image Grabber] Проверка окружения...

where python >nul 2>&1
if errorlevel 1 (
    echo Ошибка: Python не найден. Установите Python и добавьте его в PATH.
    pause
    exit /b 1
)

echo Python найден.
echo Проверка зависимостей...

python -c "import PyQt5; import requests" >nul 2>&1
if errorlevel 1 (
    echo Зависимости не установлены. Установка...
    python -m pip install --upgrade pip -q
    python -m pip install -r requirements.txt
    if errorlevel 1 (
        echo Ошибка при установке зависимостей.
        pause
        exit /b 1
    )
    echo Зависимости установлены.
) else (
    echo Зависимости на месте.
)

echo Запуск приложения...
python main.py
if errorlevel 1 (
    echo Приложение завершилось с ошибкой.
    pause
)
endlocal
