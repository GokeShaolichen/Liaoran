========================================
了然 (Liaoran) - 第三代 - Windows 打包说明
========================================

打包环境要求：
- 操作系统：Windows 10 或更高版本
- Python 版本：3.13 或更高
- Advanced Installer 21.6（本机已安装）
- 内存：建议 4GB 以上
- 磁盘空间：至少 2GB 可用空间

脚本说明：
- pack.bat                      项目根目录，直接写死 pyinstaller 命令（主打包脚本）
- build_windows.bat             调用 pack.bat 的便捷入口
- build_installer.bat           一键构建：pack.bat + 同步 + Advanced Installer

快速开始：
  双击运行 pack.bat 即可完成 PyInstaller 打包。
  双击运行 build_installer.bat 可完成从源码到安装包的全流程构建。

SSH 密钥配发流程（可选）：
  1. 开发者生成 SSH 密钥对：
     ssh-keygen -t ed25519 -f ~/.ssh/liaoran_deploy_key
  2. 将公钥添加到 Gitee/GitCode 仓库的 Deploy Keys
  3. 加密私钥生成密钥包：
     .venv\Scripts\python.exe tools\prepare_ssh_key.py --private-key ~/.ssh/liaoran_deploy_key
  4. 运行 pack.bat（自动检测 assets\ssh_key.bin 并打包）
  5. 用户首次运行时自动部署到注册表（DPAPI 加密），密钥包安全删除

PyInstaller 打包参数：
  所有 --hidden-import、--exclude-module、--collect-all、--add-data
  参数直接写在 pack.bat 中，不依赖外部 Python 脚本。
  版本信息文件由 gen_version_info.py 生成。

Advanced Installer 项目文件：
  aips\了然.aip
  - 已备份为 了然_backup_*.aip
  - 源文件目录指向 A3100\main\（由 build_installer.bat 自动同步）

注意事项：
- 首次打包可能需要较长时间（依赖收集）
- 确保网络连接正常，以便下载依赖
- 如遇杀毒软件拦截，请添加信任
- Advanced Installer 构建失败时可尝试用 GUI 手动打开 .aip 构建
- .aip 文件修改前务必备份

========================================
