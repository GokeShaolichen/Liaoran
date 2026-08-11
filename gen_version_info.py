# -*- coding: utf-8 -*-
"""
版本信息文件生成器（供 pack.bat 调用）

生成 PyInstaller 使用的 version_info.txt，
为 Windows 可执行文件提供「文件属性 → 详细信息」中的版本元数据。
"""
import os
from pathlib import Path

APP_VERSION = "3.1.2"
APP_AUTHOR = "GokeShaolichen"
APP_DESCRIPTION = "了然成绩分析系统 - 全面的教育数据分析工具"

def main():
    Path("build").mkdir(exist_ok=True)
    parts = APP_VERSION.split(".")
    while len(parts) < 4:
        parts.append("0")
    try:
        v1, v2, v3, v4 = (int(p) for p in parts[:4])
    except ValueError:
        v1, v2, v3, v4 = 3, 1, 2, 0

    content = f"""# UTF-8
#
# 了然成绩分析系统 - Windows 版本信息文件
# 由 gen_version_info.py 自动生成，请勿手动修改
#

VSVersionInfo(
  ffi=FixedFileInfo(
    filevers=({v1}, {v2}, {v3}, {v4}),
    prodvers=({v1}, {v2}, {v3}, {v4}),
    mask=0x3f,
    flags=0x0,
    OS=0x40004,
    fileType=0x1,
    subtype=0x0,
  ),
  kids=[
    StringFileInfo(
      [
        StringTable(
          u'080403B0',
          [
            StringStruct(u'CompanyName', u'{APP_AUTHOR}'),
            StringStruct(u'FileDescription', u'{APP_DESCRIPTION}'),
            StringStruct(u'FileVersion', u'{APP_VERSION}'),
            StringStruct(u'InternalName', u'Liaoran'),
            StringStruct(u'LegalCopyright', u'Copyright 2024-2026 {APP_AUTHOR}'),
            StringStruct(u'OriginalFilename', u'Liaoran.exe'),
            StringStruct(u'ProductName', u'了然'),
            StringStruct(u'ProductVersion', u'{APP_VERSION}'),
          ]
        ),
        StringTable(
          u'040904B0',
          [
            StringStruct(u'CompanyName', u'{APP_AUTHOR}'),
            StringStruct(u'FileDescription', u'Liaoran Grade Analysis System'),
            StringStruct(u'FileVersion', u'{APP_VERSION}'),
            StringStruct(u'InternalName', u'Liaoran'),
            StringStruct(u'LegalCopyright', u'Copyright 2024-2026 {APP_AUTHOR}'),
            StringStruct(u'OriginalFilename', u'Liaoran.exe'),
            StringStruct(u'ProductName', u'Liaoran'),
            StringStruct(u'ProductVersion', u'{APP_VERSION}'),
          ]
        ),
      ]
    ),
    VarFileInfo([VarStruct(u'Translation', [0x0804, 1200, 0x0409, 1200])])
  ]
)
"""
    Path("build/version_info.txt").write_text(content, encoding="utf-8")
    print("[版本] 已生成: build/version_info.txt")

if __name__ == "__main__":
    main()
