# Copyright (c) 2024-2026 GokeShaolichen Liaoran Grade Analysis System Project
# Licensed under the Liaoran License (see LICENSE file for details)

# -*- coding: utf-8 -*-
"""
SSH 密钥配发工具 - 打包阶段

功能：
  1. 读取开发者本地的 SSH 私钥文件
  2. 使用 Fernet 对称加密，生成加密密钥包 ssh_key.bin
  3. 将密钥包放入 assets/ 目录，供 PyInstaller 打包时拾取
  4. 加密密钥由应用内置盐值派生，私钥本身不进入代码仓库

用法：
  cd h:\\Liaoran
  .venv\\Scripts\\python.exe tools\\prepare_ssh_key.py --private-key ~/.ssh/id_ed25519

  # 同时指定公钥（可选，明文存储到注册表供调试）
  .venv\\Scripts\\python.exe tools\\prepare_ssh_key.py --private-key ~/.ssh/id_ed25519 --public-key ~/.ssh/id_ed25519.pub

安全说明：
  - 加密密钥包中的私钥经过 Fernet 加密，非明文
  - 加密密钥由代码中的盐值 + 固定密钥派生，并非完美安全
  - 但满足「私钥不进入代码仓库、不在磁盘留明文文件」的要求
  - 部署到注册表后由 DPAPI 二次加密（绑定用户账户），安全性更高
  - 部署完成后密钥包文件会被安全删除
"""

import os
import sys
import base64
import hashlib
import argparse
from pathlib import Path

# ============================================================
# 加密密钥派生（与应用端 deploy_ssh_key.py 保持一致）
# ============================================================

# 内置盐值：不包含私钥本身，仅用于派生 Fernet 密钥
_SALT = b'LiaoranSSHKey2024_GokeShaolichen_DeployKey_v3'

# 固定密钥材料：与应用端代码一致
_KEY_MATERIAL = b'l1aoran_ssh_deploy_key_f8a2c6e4b9d1'


def _derive_fernet_key() -> bytes:
    """从内置盐值派生 Fernet 密钥"""
    raw = hashlib.pbkdf2_hmac('sha256', _KEY_MATERIAL, _SALT, iterations=100000, dklen=32)
    return base64.urlsafe_b64encode(raw)


def encrypt_key_bundle(private_key_data: bytes, public_key_data: bytes = b'') -> bytes:
    """
    加密 SSH 密钥对，生成密钥包。

    密钥包格式（JSON）：
    {
        "version": 1,
        "encrypted_priv": "<base64-Fernet-密文>",
        "public_key": "<明文公钥>"
    }

    Returns:
        JSON 格式的密钥包字节串
    """
    import json
    from cryptography.fernet import Fernet

    fernet_key = _derive_fernet_key()
    fernet = Fernet(fernet_key)

    encrypted_priv = fernet.encrypt(private_key_data)

    bundle = {
        'version': 1,
        'encrypted_priv': base64.b64encode(encrypted_priv).decode('ascii'),
        'public_key': public_key_data.decode('utf-8', errors='ignore') if public_key_data else '',
    }

    return json.dumps(bundle, ensure_ascii=False).encode('utf-8')


def main():
    parser = argparse.ArgumentParser(description='了然 SSH 密钥配发工具 - 打包阶段')
    parser.add_argument(
        '--private-key', required=True,
        help='SSH 私钥文件路径（如 ~/.ssh/id_ed25519）'
    )
    parser.add_argument(
        '--public-key', default=None,
        help='SSH 公钥文件路径（可选）'
    )
    parser.add_argument(
        '--output', default=None,
        help='输出密钥包路径（默认: assets/ssh_key.bin）'
    )

    args = parser.parse_args()

    # 读取私钥
    priv_path = os.path.expanduser(args.private_key)
    if not os.path.exists(priv_path):
        print(f'[错误] 私钥文件不存在: {priv_path}')
        sys.exit(1)

    with open(priv_path, 'rb') as f:
        priv_data = f.read()

    if not priv_data:
        print('[错误] 私钥文件为空')
        sys.exit(1)

    # 读取公钥（可选）
    pub_data = b''
    if args.public_key:
        pub_path = os.path.expanduser(args.public_key)
        if os.path.exists(pub_path):
            with open(pub_path, 'rb') as f:
                pub_data = f.read()

    # 加密
    bundle = encrypt_key_bundle(priv_data, pub_data)

    # 输出路径
    project_root = Path(os.getcwd()).resolve()
    if args.output:
        out_path = Path(args.output)
        if not out_path.is_absolute():
            out_path = project_root / out_path
    else:
        assets_dir = project_root / 'assets'
        assets_dir.mkdir(exist_ok=True)
        out_path = assets_dir / 'ssh_key.bin'

    with open(out_path, 'wb') as f:
        f.write(bundle)

    print(f'[成功] 密钥包已生成: {out_path}')
    print(f'        大小: {len(bundle)} 字节')
    print(f'        私钥: {len(priv_data)} 字节 -> Fernet 加密')
    if pub_data:
        print(f'        公钥: {len(pub_data)} 字节 -> 明文嵌入')
    print()
    print('下一步:')
    print(f'  1. 确认 {out_path.name} 已在 assets/ 目录中')
    print(f'  2. 运行 pack.bat 打包（密钥包会随 --add-data 进入构建）')
    print(f'  3. 用户首次运行时自动部署到注册表（DPAPI 加密）')
    print(f'  4. 部署完成后密钥包文件自动安全删除')


if __name__ == '__main__':
    main()
