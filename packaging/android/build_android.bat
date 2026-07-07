@echo off
echo ========================================
echo 了然 (Liaoran) - Android 打包脚本
echo ========================================
echo.

REM 检查 Python 是否安装
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [错误] 未找到 Python，请先安装 Python 3.12+
    pause
    exit /b 1
)

echo [信息] Python 检查通过
echo.

REM 检查虚拟环境是否存在
if not exist "venv" (
    echo [信息] 创建虚拟环境...
    python -m venv venv
)

echo [信息] 激活虚拟环境...
call venv\Scripts\activate.bat

echo [信息] 安装 Buildozer 和依赖...
pip install buildozer cython

echo.
echo [信息] 开始构建 Android APK...
echo 注意：首次构建会下载 Android SDK/NDK，需要较长时间，请耐心等待
echo.

buildozer android debug

if %errorlevel% equ 0 (
    echo.
    echo ========================================
    echo [成功] Android 打包完成！
    echo APK 文件位于: bin\liaoran-*-debug.apk
    echo ========================================
) else (
    echo.
    echo [错误] Android 打包失败，请检查错误信息
    echo 常见问题：
    echo   1. 确保网络连接正常
    echo   2. 首次构建需要下载大量文件
    echo   3. 如遇权限问题，请以管理员身份运行
)

echo.
pause
