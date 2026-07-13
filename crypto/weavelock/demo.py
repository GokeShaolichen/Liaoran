# Copyright (c) 2024-2026 GokeShaolichen Liaoran Grade Analysis System Project
# Licensed under the Liaoran License (see LICENSE file for details)
# 本项目由 Trae SOLO CN 辅助完成
# 算法来源: https://gitcode.com/awic6688/joys/tree/crypto-algos

"""
织锁(WeaveLock) - 功能演示

演示多密钥加密/解密的核心行为：
1. 全部密钥 → 正确解密
2. 部分密钥 → 不同错误结果
3. 空密钥 → 不同结果
4. 不同子集 → 不同输出
"""


def demo():
    """运行织锁演示"""
    from ..weavelock import WeaveLock

    print("=" * 60)
    print("织锁(WeaveLock) - 多密钥渐进解密演示")
    print("=" * 60)

    # 定义密钥组
    keys = [b"red-key-Alpha", b"blue-key-Beta", b"green-key-Gamma"]
    plaintext = "这是一条需要多重密钥保护的机密信息。".encode('utf-8')

    print(f"\n密钥数量: {len(keys)}")
    print(f"明文: {plaintext.decode('utf-8')}")
    print(f"明文长度: {len(plaintext)} 字节")

    # 加密
    wl = WeaveLock(keys)
    ciphertext = wl.encrypt(plaintext)
    print(f"\n--- 加密结果 ---")
    print(f"密文长度: {len(ciphertext)} 字节")
    print(f"密文(十六进制前32字节): {ciphertext[:32].hex()}")

    # 全部密钥解密
    print(f"\n--- 全部密钥解密 ---")
    result = wl.decrypt(ciphertext, keys)
    print(f"解密结果: {result.decode('utf-8', errors='replace')}")
    print(f"是否正确: {result == plaintext}")

    # 缺失1个密钥
    print(f"\n--- 缺失1个密钥 (缺少K3) ---")
    result_missing_one = wl.decrypt(ciphertext, [keys[0], keys[1]])
    print(f"解密结果: {result_missing_one.decode('utf-8', errors='replace')}")
    print(f"与全密钥不同: {result_missing_one != result}")

    # 空密钥
    print(f"\n--- 空密钥解密 ---")
    result_empty = wl.decrypt(ciphertext, [])
    print(f"解密结果(前50字节): {result_empty[:50].decode('utf-8', errors='replace')}")
    print(f"与全密钥不同: {result_empty != result}")

    # 不同子集
    print(f"\n--- 不同子集对比 ---")
    subset_12 = wl.decrypt(ciphertext, [keys[0], keys[1]])
    subset_13 = wl.decrypt(ciphertext, [keys[0], keys[2]])
    subset_23 = wl.decrypt(ciphertext, [keys[1], keys[2]])
    print(f"子集{{K1,K2}}: {subset_12[:30].hex()}...")
    print(f"子集{{K1,K3}}: {subset_13[:30].hex()}...")
    print(f"子集{{K2,K3}}: {subset_23[:30].hex()}...")
    print(f"{{K1,K2}} != {{K1,K3}}: {subset_12 != subset_13}")
    print(f"{{K1,K2}} != {{K2,K3}}: {subset_12 != subset_23}")
    print(f"{{K1,K3}} != {{K2,K3}}: {subset_13 != subset_23}")

    print(f"\n{'=' * 60}")
    print("演示完成")
    print("=" * 60)


if __name__ == '__main__':
    demo()
