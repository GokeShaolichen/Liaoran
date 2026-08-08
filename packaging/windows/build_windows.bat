@echo off
chcp 65001 >nul 2>nul

echo ==========================================
echo  了然 - 第三代 - PyInstaller 打包
echo  (调用项目根目录 pack.bat)
echo ==========================================
echo.

:: 获取脚本所在目录，切到项目根目录
cd /d "%~dp0"
cd /d "..\.."

:: 调用项目根目录的 pack.bat
call pack.bat
