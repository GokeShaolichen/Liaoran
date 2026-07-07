#!/bin/bash
echo "========================================"
echo "了然 (Liaoran) - Linux 打包脚本"
echo "========================================"
echo ""

# 检查 Python 是否安装
if ! command -v python3 &> /dev/null; then
    echo "[错误] 未找到 Python3，请先安装 Python 3.13+"
    exit 1
fi

PYTHON_VERSION=$(python3 -c "import sys; print('.'.join(map(str, sys.version_info[:2])))")
echo "[信息] Python 版本: $PYTHON_VERSION"
echo ""

# 检查虚拟环境是否存在
if [ ! -d "../.venv" ]; then
    echo "[信息] 创建虚拟环境..."
    python3 -m venv ../.venv
fi

echo "[信息] 激活虚拟环境..."
source ../.venv/bin/activate

echo "[信息] 安装依赖..."
pip install -r ../requirements.txt
pip install pyinstaller

echo ""
echo "[信息] 开始打包..."
pyinstaller --onefile \
    --windowed \
    --name "liaoran" \
    --add-data "../docs:docs" \
    --add-data "../config.py:." \
    --hidden-import=PyQt6 \
    --hidden-import=PyQt6.QtCore \
    --hidden-import=PyQt6.QtGui \
    --hidden-import=PyQt6.QtWidgets \
    --hidden-import=pyecharts \
    --hidden-import=pandas \
    --hidden-import=openpyxl \
    --hidden-import=PIL \
    --hidden-import=docx \
    --hidden-import=cryptography \
    --hidden-import=requests \
    --hidden-import=psutil \
    ../gui.py

if [ $? -eq 0 ]; then
    echo ""
    echo "========================================"
    echo "[成功] 打包完成！"
    echo "可执行文件位于: dist/liaoran"
    echo "========================================"
else
    echo ""
    echo "[错误] 打包失败，请检查错误信息"
fi

echo ""
