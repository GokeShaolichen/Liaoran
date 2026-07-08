@echo off
chcp 65001 >nul
setlocal enabledelayedexpansion

echo ==========================================
echo  了然 v3.1.0 - Windows 打包脚本
echo ==========================================
echo.

:: 获取脚本所在目录
cd /d "%~dp0"
cd /d "\..\.."

:: 检查虚拟环境
if not exist ".venv\Scripts\python.exe" (
    echo [错误] 虚拟环境不存在，请先创建 .venv
    exit /b 1
)

:: 获取项目根目录
set PROJECT_ROOT=%CD%

echo [1/4] 清理旧构建...
if exist "dist" rmdir /s /q "dist"
if exist "build" rmdir /s /q "build"
if exist "*.spec" del /q "*.spec"

echo [2/4] 安装打包依赖...
.venv\Scripts\pip.exe install pyinstaller --quiet

echo [3/4] 开始打包...
.venv\Scripts\pyinstaller.exe ^
    --name "Liaoran" ^
    --noconfirm ^
    --clean ^
    --windowed ^
    --icon "assets\icon.ico" ^
    --add-data "config.py;." ^
    --add-data "ui;ui" ^
    --add-data "data;data" ^
    --add-data "charts;charts" ^
    --add-data "ai;ai" ^
    --add-data "utils;utils" ^
    --add-data "dev_toolkit;dev_toolkit" ^
    --add-data "docs;docs" ^
    --add-data "assets;assets" ^
    --add-data "liaoran-analysis;liaoran-analysis" ^
    --add-data "packaging;packaging" ^
    --hidden-import "PyQt6.QtSvg" ^
    --hidden-import "PyQt6.QtCore" ^
    --hidden-import "PyQt6.QtGui" ^
    --hidden-import "PyQt6.QtWidgets" ^
    --hidden-import "dulwich" ^
    --hidden-import "dulwich.porcelain" ^
    --hidden-import "dulwich.repo" ^
    --hidden-import "bcrypt" ^
    --hidden-import "numpy" ^
    --hidden-import "PIL" ^
    --hidden-import "PIL.Image" ^
    --hidden-import "openpyxl" ^
    --hidden-import "lxml" ^
    --hidden-import "docx" ^
    --hidden-import "jinja2" ^
    --hidden-import "cryptography" ^
    --hidden-import "cryptography.fernet" ^
    --hidden-import "matplotlib" ^
    --hidden-import "matplotlib.backends.backend_qtagg" ^
    --hidden-import "matplotlib.pyplot" ^
    main.py

if errorlevel 1 (
    echo [错误] 打包失败
    exit /b 1
)

echo [4/4] 打包完成！
echo 输出目录: dist\Liaoran\
echo.
pause
