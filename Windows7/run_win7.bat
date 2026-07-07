@echo off
chcp 65001 >nul
title 了然 v3.0.0 (Windows7)

echo.
echo  ============================================================
echo    了然 v3.0.0 - Windows7 兼容版
echo    成绩分析系统
echo  ============================================================
echo.

REM ---- 检查 Python 版本 ----
python --version 2>nul
if errorlevel 1 (
    echo  [错误] 未找到 Python，请安装 Python 3.8
    echo  下载地址: https://www.python.org/ftp/python/3.8.10/python-3.8.10-amd64.exe
    echo.
    pause
    exit /b 1
)

REM ---- 检查 Python 版本是否为 3.8 ----
for /f "tokens=2 delims= " %%v in ('python --version 2^>^&1') do set PYVER=%%v
echo  Python 版本: %PYVER%

REM 验证是否为 Python 3.8.x
echo %PYVER% | findstr /r "^3\.8\." >nul
if errorlevel 1 (
    echo.
    echo  [错误] 本程序需要 Python 3.8.x，当前版本为 %PYVER%
    echo  请安装 Python 3.8.10:
    echo  https://www.python.org/ftp/python/3.8.10/python-3.8.10-amd64.exe
    echo.
    pause
    exit /b 1
)

REM ---- 检查 PyQt5 ----
python -c "import PyQt5; print('  PyQt5 版本: ' + PyQt5.QtCore.PYQT_VERSION_STR)" 2>nul
if errorlevel 1 (
    echo.
    echo  [提示] PyQt5 未安装，正在安装依赖...
    echo.
    pip install -r "%~dp0requirements_win7.txt"
    if errorlevel 1 (
        echo.
        echo  [错误] 依赖安装失败，请手动执行:
        echo    pip install -r requirements_win7.txt
        echo.
        pause
        exit /b 1
    )
    echo.
    echo  [提示] 依赖安装完成
)

echo.
echo  [提示] 正在启动...
echo.

REM ---- 启动 ----
cd /d "%~dp0.."
python "%~dp0main_win7.py"

if errorlevel 1 (
    echo.
    echo  [错误] 程序异常退出
    pause
)
