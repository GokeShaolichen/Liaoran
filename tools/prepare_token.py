# -*- coding: utf-8 -*-
"""
API Token 配发工具 - 打包阶段

功能：
  1. 从注册表读取已存储的 GitCode / Gitee API Token
  2. 使用 Fernet 对称加密，生成加密 Token 包 token_bundle.bin
  3. 将 Token 包放入 assets/ 目录，供 PyInstaller 打包时拾取
  4. 加密密钥由应用内置盐值派生，Token 本身不进入代码仓库

用法：
  cd h:\\Liaoran
  .venv\\Scripts\\python.exe tools\\prepare_token.py

  # 也可以直接传入 Token 值（不推荐，建议先用 store_token.py 存入注册表）
  .venv\\Scripts\\python.exe tools\\prepare_token.py --gitcode-token <token> --gitee-token <token>

安全说明：
  - Token 包经过 Fernet 加密，非明文
  - 加密密钥由代码中的盐值 + 固定密钥派生
  - 部署到注册表后由 DPAPI 二次加密（绑定用户账户）
  - 部署完成后 Token 包文件会被安全删除
"""

import os
import sys
import json
import base64
import hashlib
import argparse
from pathlib import Path

# 添加项目根目录到路径
_project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _project_root)

# ============================================================
# 加密密钥派生（与 deploy_token.py 保持一致）
# ============================================================

_SALT = b'LiaoranToken2024_GokeShaolichen_DeployToken_v1'
_KEY_MATERIAL = b'l1aoran_token_deploy_key_a3b7c9d2e5f8'


def _derive_fernet_key() -> bytes:
    """从内置盐值派生 Fernet 密钥"""
    raw = hashlib.pbkdf2_hmac('sha256', _KEY_MATERIAL, _SALT, iterations=100000, dklen=32)
    return base64.urlsafe_b64encode(raw)


def encrypt_token_bundle(tokens: dict) -> bytes:
    """
    加密 API Token，生成 Token 包。

    Args:
        tokens: {'gitcode': 'token_str', 'gitee': 'token_str'}

    Returns:
        JSON 格式的 Token 包字节串
    """
    from cryptography.fernet import Fernet

    fernet_key = _derive_fernet_key()
    fernet = Fernet(fernet_key)

    bundle = {'version': 1, 'tokens': {}}
    for platform, token in tokens.items():
        if token:
            encrypted = fernet.encrypt(token.encode('utf-8'))
            bundle['tokens'][platform] = base64.b64encode(encrypted).decode('ascii')

    return json.dumps(bundle, ensure_ascii=False).encode('utf-8')


def main():
    parser = argparse.ArgumentParser(description='了然 API Token 配发工具 - 打包阶段')
    parser.add_argument('--gitcode-token', default=None, help='GitCode API Token（不传则从注册表读取）')
    parser.add_argument('--gitee-token', default=None, help='Gitee API Token（不传则从注册表读取）')
    parser.add_argument('--output', default=None, help='输出路径（默认: assets/token_bundle.bin）')

    args = parser.parse_args()

    # 收集 Token
    tokens = {}
    
    if args.gitcode_token:
        tokens['gitcode'] = args.gitcode_token
    if args.gitee_token:
        tokens['gitee'] = args.gitee_token

    # 从注册表读取未通过命令行传入的 Token
    if 'gitcode' not in tokens or 'gitee' not in tokens:
        try:
            from utils.token_registry import load_token, has_token
            if 'gitcode' not in tokens and has_token('gitcode'):
                tokens['gitcode'] = load_token('gitcode')
            if 'gitee' not in tokens and has_token('gitee'):
                tokens['gitee'] = load_token('gitee')
        except ImportError:
            pass

    if not tokens:
        print('[错误] 未找到任何 Token，请先运行 tools/store_token.py 录入')
        sys.exit(1)

    # 加密
    bundle = encrypt_token_bundle(tokens)

    # 输出路径
    project_root = Path(os.getcwd()).resolve()
    if args.output:
        out_path = Path(args.output)
        if not out_path.is_absolute():
            out_path = project_root / out_path
    else:
        assets_dir = project_root / 'assets'
        assets_dir.mkdir(exist_ok=True)
        out_path = assets_dir / 'token_bundle.bin'

    with open(out_path, 'wb') as f:
        f.write(bundle)

    print(f'[成功] Token 包已生成: {out_path}')
    print(f'        大小: {len(bundle)} 字节')
    print(f'        包含平台: {", ".join(tokens.keys())}')
    print()
    print('下一步:')
    print(f'  1. 确认 {out_path.name} 已在 assets/ 目录中')
    print(f'  2. 运行 pack.bat 打包（Token 包会随 --add-data 进入构建）')
    print(f'  3. 用户首次运行时自动部署到注册表（DPAPI 加密）')
    print(f'  4. 部署完成后 Token 包文件自动安全删除')


if __name__ == '__main__':
    main()
