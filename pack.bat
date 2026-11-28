@echo off
chcp 65001 >nul 2>nul
setlocal

echo ==========================================
echo  了然 - 第三代 - PyInstaller 打包
echo ==========================================
echo.

cd /d "%~dp0"

:: ============================================================
:: 环境检查
:: ============================================================
if not exist ".venv\Scripts\python.exe" (
    echo [错误] 虚拟环境不存在，请先创建 .venv
    echo        python -m venv .venv
    echo        .venv\Scripts\pip install -r requirements.txt
    exit /b 1
)

if not exist "main.py" (
    echo [错误] 未找到 main.py，请在项目根目录运行
    exit /b 1
)

:: ============================================================
:: [1/5] 清理旧构建
:: ============================================================
echo [1/5] 清理旧构建...
if exist "dist\3.2" rmdir /s /q "dist\3.2" 2>nul
if exist "build" rmdir /s /q "build" 2>nul
if exist "Liaoran.spec" del /f /q "Liaoran.spec" 2>nul

:: ============================================================
:: [2/5] 确保 PyInstaller 已安装
:: ============================================================
echo [2/5] 确保 PyInstaller 已安装...
.venv\Scripts\pip.exe install "pyinstaller>=6.0.0" --quiet 2>nul

:: ============================================================
:: [3/5] 生成版本信息文件
:: ============================================================
echo [3/5] 生成版本信息文件...
.venv\Scripts\python.exe gen_version_info.py

:: ============================================================
:: [4/5] 检查 SSH 密钥包和 Token 包
:: ============================================================
set "SSH_KEY_DATA="
if exist "assets\ssh_key.bin" (
    echo [提示] 检测到 SSH 密钥包，将打包到构建中
    set "SSH_KEY_DATA=--add-data=%~dp0assets\ssh_key.bin;assets"
) else (
    echo [提示] 未检测到 SSH 密钥包（可选，不影响打包）
)

set "TOKEN_BUNDLE_DATA="
if exist "assets\token_bundle.bin" (
    echo [提示] 检测到 Token 包，将打包到构建中
    set "TOKEN_BUNDLE_DATA=--add-data=%~dp0assets\token_bundle.bin;assets"
) else (
    echo [提示] 未检测到 Token 包（可选，不影响打包）
)

:: ============================================================
:: [5/5] 执行 PyInstaller 打包（所有参数直接写死）
:: ============================================================
echo [5/5] 执行 PyInstaller 打包...
echo.

.venv\Scripts\python.exe -m PyInstaller ^
  main.py ^
  --name Liaoran ^
  --onedir ^
  --windowed ^
  --icon "%~dp0assets\icon.ico" ^
  --version-file "%~dp0build\version_info.txt" ^
  --distpath "dist\3.2" ^
  --workpath "build\temp" ^
  --specpath "build\spec" ^
  --noconfirm ^
  --clean ^
  --optimize 2 ^
  --paths "." ^
  --hidden-import=PyQt6 ^
  --hidden-import=PyQt6.QtCore ^
  --hidden-import=PyQt6.QtGui ^
  --hidden-import=PyQt6.QtWidgets ^
  --hidden-import=PyQt6.QtNetwork ^
  --hidden-import=PyQt6.sip ^
  --hidden-import=pyecharts ^
  --hidden-import=pyecharts.charts ^
  --hidden-import=pyecharts.options ^
  --hidden-import=pyecharts.commons ^
  --hidden-import=pyecharts.globals ^
  --hidden-import=pyecharts.components ^
  --hidden-import=pandas ^
  --hidden-import=pandas._libs ^
  --hidden-import=pandas._libs.tslibs.timedeltas ^
  --hidden-import=pandas._libs.tslibs.nattype ^
  --hidden-import=pandas._libs.tslibs.np_datetime ^
  --hidden-import=numpy ^
  --hidden-import=numpy._core ^
  --hidden-import=numpy._core._methods ^
  --hidden-import=numpy.random ^
  --hidden-import=openpyxl ^
  --hidden-import=xlrd ^
  --hidden-import=cryptography ^
  --hidden-import=cryptography.fernet ^
  --hidden-import=cryptography.hazmat ^
  --hidden-import=cryptography.hazmat.primitives ^
  --hidden-import=cryptography.hazmat.primitives.ciphers ^
  --hidden-import=cryptography.hazmat.backends ^
  --hidden-import=requests ^
  --hidden-import=requests.adapters ^
  --hidden-import=requests.packages ^
  --hidden-import=requests.packages.urllib3 ^
  --hidden-import=urllib3 ^
  --hidden-import=urllib3.util ^
  --hidden-import=urllib3.connection ^
  --hidden-import=urllib3.connectionpool ^
  --hidden-import=certifi ^
  --hidden-import=charset_normalizer ^
  --hidden-import=idna ^
  --hidden-import=psutil ^
  --hidden-import=bcrypt ^
  --hidden-import=lxml ^
  --hidden-import=lxml._elementpath ^
  --hidden-import=lxml.etree ^
  --hidden-import=jinja2 ^
  --hidden-import=matplotlib ^
  --hidden-import=matplotlib.backends ^
  --hidden-import=PIL ^
  --hidden-import=PIL.Image ^
  --hidden-import=PIL.ImageDraw ^
  --hidden-import=PIL.ImageFont ^
  --hidden-import=docx ^
  --hidden-import=appdirs ^
  --hidden-import=zstandard ^
  --hidden-import=sqlite3 ^
  --hidden-import=zipfile ^
  --hidden-import=json ^
  --hidden-import=re ^
  --hidden-import=unicodedata ^
  --hidden-import=hashlib ^
  --hidden-import=zlib ^
  --hidden-import=struct ^
  --hidden-import=config ^
  --hidden-import=remote_config ^
  --hidden-import=utils.activation ^
  --hidden-import=utils.git_http_api ^
  --hidden-import=utils.ssh_registry ^
  --hidden-import=utils.token_registry ^
  --hidden-import=utils.encryption ^
  --hidden-import=tools.deploy_ssh_key ^
  --hidden-import=tools.deploy_token ^
  --hidden-import=tools.prepare_ssh_key ^
  --hidden-import=tools.prepare_token ^
  --hidden-import=utils.security ^
  --hidden-import=utils.sync_manager ^
  --hidden-import=utils.user_manager ^
  --hidden-import=utils.log_uploader ^
  --hidden-import=utils.logger ^
  --hidden-import=utils.font_helpers ^
  --hidden-import=utils.excel_reader ^
  --hidden-import=utils.export_helper ^
  --hidden-import=utils.report_generator ^
  --hidden-import=utils.progress ^
  --hidden-import=utils.split_pack ^
  --hidden-import=utils.database ^
  --hidden-import=data.database ^
  --hidden-import=data.importer ^
  --hidden-import=ai.ai_module ^
  --hidden-import=ai.ollama_manager ^
  --hidden-import=charts.chart_generator ^
  --hidden-import=updater.updater ^
  --hidden-import=updater.version_checker ^
  --hidden-import=updater.gui_integration ^
  --hidden-import=updater.update_worker ^
  --hidden-import=crypto.tidermark ^
  --exclude-module=tkinter ^
  --exclude-module=matplotlib.backends.backend_tkagg ^
  --exclude-module=matplotlib.backends.backend_gtk3agg ^
  --exclude-module=matplotlib.backends.backend_gtk4agg ^
  --exclude-module=matplotlib.backends.backend_wxagg ^
  --exclude-module=matplotlib.backends.backend_qt5agg ^
  --exclude-module=PyQt5 ^
  --exclude-module=PySide2 ^
  --exclude-module=PySide6 ^
  --exclude-module=IPython ^
  --exclude-module=jupyter ^
  --exclude-module=notebook ^
  --exclude-module=pytest ^
  --exclude-module=auto_py_to_exe ^
  --exclude-module=setuptools ^
  --collect-all=pyecharts ^
  --collect-all=matplotlib ^
  --collect-all=certifi ^
  --add-data="%~dp0assets\icon.ico;assets" ^
  --add-data="%~dp0assets\icon_splash.jpg;assets" ^
  --add-data="%~dp0config.py;." ^
  --add-data="%~dp0remote_config.py;." ^
  --add-data="%~dp0docs\EULA.rtf;docs" ^
  --add-data="%~dp0docs\LICENSE.rtf;docs" ^
  --add-data="%~dp0docs\PRIVACY.rtf;docs" ^
  --add-data="%~dp0docs\SECURITY.rtf;docs" ^
  --add-data="%~dp0docs\OSS_DECLARATION.rtf;docs" ^
  --add-data="%~dp0LICENSE;." ^
  --add-data="%~dp0NOTICE;." ^
  --add-data="%~dp0updater\version.json;updater" ^
  %SSH_KEY_DATA% ^
  %TOKEN_BUNDLE_DATA%

if errorlevel 1 (
    echo.
    echo [错误] PyInstaller 打包失败
    exit /b 1
)

:: ============================================================
:: 后处理：复制文档到输出目录
:: ============================================================
echo.
echo [后处理] 复制文档...

set "OUT_DIR=dist\3.2\Liaoran"
if not exist "%OUT_DIR%\docs" mkdir "%OUT_DIR%\docs"

for %%F in (
    "docs\EULA.rtf"
    "docs\PRIVACY.rtf"
    "docs\LICENSE.rtf"
    "docs\SECURITY.rtf"
    "docs\OSS_DECLARATION.rtf"
) do (
    if exist %%F copy /Y %%F "%OUT_DIR%\docs\" >nul 2>nul
)

if exist "LICENSE" copy /Y "LICENSE" "%OUT_DIR%\" >nul 2>nul
if exist "NOTICE" copy /Y "NOTICE" "%OUT_DIR%\" >nul 2>nul

:: 统计输出
set FILE_COUNT=0
set TOTAL_SIZE=0
for /r "%OUT_DIR%" %%F in (*) do (
    set /a FILE_COUNT+=1
    set /a TOTAL_SIZE+=%%~zF
)
set /a SIZE_MB=TOTAL_SIZE/1048576

echo.
echo ==========================================
echo  打包成功！
echo  可执行文件: %OUT_DIR%\Liaoran.exe
echo  输出目录:   %OUT_DIR%
echo  文件数量:   %FILE_COUNT%
echo  总大小:     %SIZE_MB% MB
echo ==========================================
echo.
echo  下一步：
echo    1. 运行 packaging\windows\build_installer.bat 构建安装包
echo    2. 或直接运行 dist\3.2\Liaoran\Liaoran.exe 测试
echo.

endlocal
pause
