@echo off
chcp 65001 >nul
title 了然 v3.0.0 (Windows 7)

echo ============================================================
echo   了然 v3.0.0 - Windows 7 版本
echo ============================================================
echo.

python --version 2>nul
if errorlevel 1 (
    echo [错误] 未找到 Python
    echo 请安装 Python 3.8: https://www.python.org/downloads/release/python-3810/
    pause
    exit /b 1
)

python -c "import PyQt5" 2>nul
if errorlevel 1 (
    echo [提示] 正在安装依赖...
    pip install -r requirements_win7.txt
    if errorlevel 1 (
        echo [错误] 依赖安装失败
        pause
        exit /b 1
    )
)

echo [启动] 正在启动了然...
python main_win7.py
pause
