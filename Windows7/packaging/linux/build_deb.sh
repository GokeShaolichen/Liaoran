#!/bin/bash
echo "========================================"
echo "了然 (Liaoran) - DEB 打包脚本 (KylinOS)"
echo "========================================"
echo ""

# 检查是否在 KylinOS 上运行
if [ ! -f "/etc/lsb-release" ] && [ ! -f "/etc/kylin-release" ]; then
    echo "[警告] 未检测到 KylinOS，但继续尝试打包..."
fi

# 首先运行基础打包脚本
./build_linux.sh

if [ $? -ne 0 ]; then
    echo "[错误] 基础打包失败"
    exit 1
fi

# 创建 DEB 包结构
echo "[信息] 创建 DEB 包结构..."
mkdir -p deb_build/usr/local/bin
mkdir -p deb_build/usr/share/applications
mkdir -p deb_build/usr/share/doc/liaoran
mkdir -p deb_build/DEBIAN

# 复制可执行文件
cp dist/liaoran deb_build/usr/local/bin/
chmod +x deb_build/usr/local/bin/liaoran

# 创建桌面文件
cat > deb_build/usr/share/applications/liaoran.desktop << 'EOF'
[Desktop Entry]
Type=Application
Name=了然
Name[zh_CN]=了然
Comment=成绩分析系统
Comment[zh_CN]=成绩分析系统
Exec=/usr/local/bin/liaoran
Icon=liaoran
Terminal=false
Categories=Education;
EOF

# 创建控制文件
cat > deb_build/DEBIAN/control << 'EOF'
Package: liaoran
Version: 1.0.0
Section: education
Priority: optional
Architecture: amd64
Maintainer: Liaoran Team
Description: 了然 - 成绩分析系统
  一个功能强大的成绩分析系统，支持多种图表生成、AI分析等功能。
EOF

# 创建版权文件
cp ../../LICENSE deb_build/usr/share/doc/liaoran/copyright

# 构建 DEB 包
echo "[信息] 构建 DEB 包..."
dpkg-deb --build deb_build liaoran_1.0.0_amd64.deb

if [ $? -eq 0 ]; then
    echo ""
    echo "========================================"
    echo "[成功] DEB 包打包完成！"
    echo "安装包: liaoran_1.0.0_amd64.deb"
    echo "========================================"
else
    echo ""
    echo "[错误] DEB 包打包失败"
fi

echo ""
