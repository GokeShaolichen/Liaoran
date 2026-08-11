# -*- coding: utf-8 -*-
r"""
API Token 录入工具

将 GitCode / Gitee 的 Personal Access Token 安全存储到 Windows 注册表
（HKCU\Software\Liaoran\Token），使用 DPAPI 加密绑定当前用户。

用法：
  python tools/store_token.py              # 交互式录入
  python tools/store_token.py --check      # 查看已存储状态
  python tools/store_token.py --delete gitcode  # 删除指定平台 Token

获取 Token 的方法：
  ── GitCode ──
    1. 登录 https://gitcode.com
    2. 右上角头像 → 「设置」→「私人令牌」
    3. 创建令牌，勾选权限：projects（读写）、repos（读写）
    4. 复制生成的令牌

  ── Gitee ──
    1. 登录 https://gitee.com
    2. 右上角头像 → 「设置」→「私人令牌」
    3. 生成新令牌，勾选权限：projects（读写）、pull_requests
    4. 复制生成的令牌
"""

import sys
import os
import getpass

# 添加项目根目录到路径
_project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _project_root)

from utils.token_registry import (
    store_token,
    load_token,
    has_token,
    delete_token,
)

# 支持的平台
PLATFORMS = [
    ('gitcode', 'GitCode', 'https://gitcode.com'),
    ('gitee', 'Gitee', 'https://gitee.com'),
]


def mask_token(token):
    """将 Token 部分隐藏，只显示前4位和后4位"""
    if not token or len(token) < 12:
        return '****'
    return f'{token[:4]}...{token[-4:]}'


def interactive_store():
    """交互式录入 Token"""
    print('=' * 60)
    print('  API Token 录入工具')
    print('  Token 将以 DPAPI 加密存储在注册表中，不上云不落盘')
    print('=' * 60)

    for platform_id, platform_name, platform_url in PLATFORMS:
        print(f'\n── {platform_name} ({platform_url}) ──')

        # 显示当前状态
        if has_token(platform_id):
            existing = load_token(platform_id)
            print(f'  当前已存储: {mask_token(existing)}')
            choice = input('  是否覆盖? [y/N]: ').strip().lower()
            if choice != 'y':
                print(f'  跳过 {platform_name}')
                continue

        # 获取 Token
        print(f'  请前往 {platform_url} 设置页面生成 Personal Access Token')
        print(f'  需要权限: projects(读写), repos(读写)')
        token = getpass.getpass(f'  请输入 {platform_name} Token（输入不可见）: ').strip()

        if not token:
            print(f'  未输入，跳过 {platform_name}')
            continue

        # 存储
        if store_token(platform_id, token):
            # 验证
            loaded = load_token(platform_id)
            if loaded == token:
                print(f'  [成功] {platform_name} Token 已加密存储并验证通过')
            else:
                print(f'  [警告] {platform_name} Token 已存储但验证不匹配')
        else:
            print(f'  [失败] {platform_name} Token 存储失败')

    # 汇总
    print('\n' + '=' * 60)
    print('  存储状态汇总')
    print('=' * 60)
    for platform_id, platform_name, _ in PLATFORMS:
        if has_token(platform_id):
            token = load_token(platform_id)
            print(f'  {platform_name}: 已存储 ({mask_token(token)})')
        else:
            print(f'  {platform_name}: 未存储')
    print()


def check_status():
    """查看已存储的 Token 状态"""
    print('=' * 60)
    print('  API Token 存储状态')
    print('=' * 60)
    for platform_id, platform_name, _ in PLATFORMS:
        if has_token(platform_id):
            token = load_token(platform_id)
            print(f'  {platform_name}: 已存储 ({mask_token(token)})')
        else:
            print(f'  {platform_name}: 未存储')
    print()


def delete_platform_token(platform_id):
    """删除指定平台的 Token"""
    for pid, pname, _ in PLATFORMS:
        if pid == platform_id.lower():
            if delete_token(pid):
                print(f'  [成功] {pname} Token 已删除')
            else:
                print(f'  [提示] {pname} Token 不存在或删除失败')
            return
    print(f'  [错误] 不支持的平台: {platform_id}（支持: gitcode, gitee）')


def main():
    if len(sys.argv) < 2:
        interactive_store()
        return

    cmd = sys.argv[1].lower()

    if cmd == '--check' or cmd == '-c':
        check_status()
    elif cmd == '--delete' or cmd == '-d':
        if len(sys.argv) < 3:
            print('用法: python tools/store_token.py --delete <gitcode|gitee>')
            return
        delete_platform_token(sys.argv[2])
    elif cmd == '--help' or cmd == '-h':
        print(__doc__)
    else:
        print(f'未知命令: {cmd}')
        print('用法: python tools/store_token.py [--check|--delete <platform>|--help]')
        print(__doc__)


if __name__ == '__main__':
    main()
