@echo off
chcp 65001 >nul
echo ========================================
echo 了然 (Liaoran) - Windows 打包脚本
echo ========================================
echo.

REM 检查 Python 是否安装
python --version >nul 2>&1
if errorlevel 1 (
    echo [错误] 未找到 Python，请先安装 Python 3.13+
    exit /b 1
)

echo [信息] Python 版本:
python --version
echo.

REM 检查虚拟环境是否存在
if not exist "..\.venv" (
    echo [信息] 创建虚拟环境...
    python -m venv ..\.venv
)

echo [信息] 激活虚拟环境...
call ..\.venv\Scripts\activate.bat

echo [信息] 安装依赖...
pip install -r ..\requirements.txt
pip install pyinstaller

echo.
echo [信息] 开始打包...
pyinstaller --onefile ^
    --windowed ^
    --name "了然" ^
    --add-data "..\docs;docs" ^
    --add-data "..\config.py;." ^
    --add-data "..\utils;font_helpers.py" ^
    --hidden-import=PyQt6 ^
    --hidden-import=PyQt6.QtCore ^
    --hidden-import=PyQt6.QtGui ^
    --hidden-import=PyQt6.QtWidgets ^
    --hidden-import=pyecharts ^
    --hidden-import=pandas ^
    --hidden-import=openpyxl ^
    --hidden-import=PIL ^
    --hidden-import=docx ^
    --hidden-import=cryptography ^
    --hidden-import=requests ^
    --hidden-import=psutil ^
    ..\gui.py

if %errorlevel% == 0 (
    echo.
    echo ========================================
    echo [成功] 打包完成！
    echo 可执行文件位于: dist\了然.exe
    echo ========================================
) else (
    echo.
    echo [错误] 打包失败，请检查错误信息
)

echo.
pause
