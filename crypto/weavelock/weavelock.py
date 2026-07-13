# Copyright (c) 2024-2026 GokeShaolichen Liaoran Grade Analysis System Project
# Licensed under the Liaoran License (see LICENSE file for details)
# 本项目由 Trae SOLO CN 辅助完成
# 算法来源: https://gitcode.com/awic6688/joys/tree/crypto-algos

"""
织锁(WeaveLock) - 多密钥渐进解密主算法

织锁是一种自创的多密钥加密算法，具有以下特性：
- 加密：输入密钥组{K1...Kn}+明文P → 密文C
- 解密：输入密文C + 任意密钥子集 → 一定有输出
- 全部密钥 → 原文P
- 部分密钥 → 不同子集产生不同错误结果
- 不返回"密钥不完整"错误

五层架构：
L1 - 密钥派生：每个密钥生成子密钥流
L2 - 字节交织：明文轮询拆分为N条流
L3 - 跨流扩散：流间字节扩散混合
L4 - 全局置换：所有密钥联合派生置换表
L5 - 误差放大：确保部分密钥偏差被放大
"""

from .core import (
    KeyStreamGenerator,
    ByteTransform,
    GlobalPermutation,
    DiffusionMixer,
)


class WeaveLock:
    """
    织锁(WeaveLock)主类

    用法:
        wl = WeaveLock(keys=[b"key1", b"key2", b"key3"])
        ciphertext = wl.encrypt(b"secret message")
        # 全部密钥解密
        plaintext = wl.decrypt(ciphertext, [b"key1", b"key2", b"key3"])
        # 部分密钥解密 → 得到不同结果
        wrong = wl.decrypt(ciphertext, [b"key1", b"key2"])
    """

    def __init__(self, keys: list[bytes]):
        """
        初始化织锁算法

        参数:
            keys: 密钥组列表，至少需要1个密钥
        """
        if not keys:
            raise ValueError("至少需要一个密钥")
        self.keys = keys
        self.key_count = len(keys)

    def encrypt(self, plaintext: bytes) -> bytes:
        """
        加密明文

        处理流程:
        L1 - 密钥派生：每个密钥生成子密钥流
        L2 - 字节交织：明文轮询拆分为N条流
        L3 - 字节变换：每条流用子密钥独立变换
        L4 - 跨流扩散：流间字节扩散混合
        L5 - 全局置换：所有密钥联合派生置换表

        参数:
            plaintext: 明文字节数据

        返回:
            密文字节数据
        """
        if not plaintext:
            return b''

        n = self.key_count
        plaintext_len = len(plaintext)

        # L1: 密钥派生 - 每个密钥生成子密钥流
        key_streams = []
        byte_transforms = []
        for key in self.keys:
            ks = KeyStreamGenerator(key)
            key_streams.append(ks)
            bt = ByteTransform(key)
            byte_transforms.append(bt)

        # L2: 字节交织 - 明文轮询拆分为N条流
        # 计算每条流的长度（向上取整）
        stream_lengths = [0] * n
        for i in range(plaintext_len):
            stream_lengths[i % n] += 1

        streams = [bytearray(stream_lengths[j]) for j in range(n)]
        stream_indices = [0] * n
        for i, byte in enumerate(plaintext):
            j = i % n
            streams[j][stream_indices[j]] = byte
            stream_indices[j] += 1

        # L3: 每条流用子密钥独立字节变换
        transformed_streams = []
        for j in range(n):
            ks_bytes = key_streams[j].next_bytes(stream_lengths[j])
            bt = byte_transforms[j]
            transformed = bytearray(stream_lengths[j])
            for i in range(stream_lengths[j]):
                transformed[i] = bt.encrypt_byte(streams[j][i], ks_bytes[i])
            transformed_streams.append(bytes(transformed))

        # L4: 跨流扩散混合
        # 使用所有密钥联合种子派生扩散参数
        combined_seed = self._combine_keys(self.keys)
        mixer = DiffusionMixer(combined_seed, n)
        mixed_streams = mixer.mix(transformed_streams)

        # L5: 全局置换 - 所有密钥联合派生置换表
        # 先将所有流拼接为单一数据
        merged = bytearray()
        total_len = sum(len(s) for s in mixed_streams)
        merged.extend(total_len.to_bytes(4, 'big'))  # 前4字节记录每条流长度信息
        for stream in mixed_streams:
            stream_len = len(stream)
            merged.extend(stream_len.to_bytes(4, 'big'))  # 每条流前4字节记录长度
        for stream in mixed_streams:
            merged.extend(stream)

        perm = GlobalPermutation(combined_seed, len(merged))
        permuted = perm.permute(bytes(merged))

        return permuted

    def decrypt(self, ciphertext: bytes, key_subset: list[bytes]) -> bytes:
        """
        解密密文

        总是返回结果，不抛出异常。不同密钥子集产生不同结果。

        处理流程（逆序）:
        L5逆 - 用给定子集密钥派生置换表（缺失密钥则置换表错误）
        L4逆 - 逆扩散
        L3逆 - 各流逆字节变换
        L2逆 - 流合并还原明文

        参数:
            ciphertext: 密文字节数据
            key_subset: 用于解密的密钥子集（可为空列表或部分密钥）

        返回:
            解密结果（全密钥→原文，部分密钥→不同错误结果）
        """
        if not ciphertext:
            return b''

        # 用给定子集密钥派生置换表（与加密时全密钥派生的不同 → 置换错误）
        combined_seed = self._combine_keys(key_subset)

        # L5逆: 逆向全局置换
        perm = GlobalPermutation(combined_seed, len(ciphertext))
        unpermuted = perm.unpermute(ciphertext)

        # 解析流长度信息
        if len(unpermuted) < 4:
            return b''

        # 从合并数据中提取流长度信息
        # 前4字节是总长度信息（可以忽略，用实际数据长度）
        try:
            header_offset = 4  # 跳过总长度字段
            stream_lengths = []
            for _ in range(self.key_count):
                if header_offset + 4 > len(unpermuted):
                    stream_lengths.append(0)
                else:
                    sl = int.from_bytes(unpermuted[header_offset:header_offset + 4], 'big')
                    stream_lengths.append(sl)
                    header_offset += 4

            # 提取各流数据
            streams = []
            data_offset = header_offset
            for sl in stream_lengths:
                end = min(data_offset + sl, len(unpermuted))
                stream_data = unpermuted[data_offset:end]
                streams.append(stream_data)
                data_offset = end
        except (ValueError, OverflowError):
            # 解析失败时返回空
            return b''

        # L4逆: 逆向扩散混合
        mixer = DiffusionMixer(combined_seed, len(streams))
        unmixed_streams = mixer.unmix(streams)

        # L3逆: 各流逆字节变换（使用子集密钥）
        restored_streams = []
        for j in range(len(streams)):
            if j < len(key_subset):
                # 有对应密钥时做逆变换
                ks = KeyStreamGenerator(key_subset[j])
                bt = ByteTransform(key_subset[j])
                ks_bytes = ks.next_bytes(len(unmixed_streams[j]))
                restored = bytearray(len(unmixed_streams[j]))
                for i in range(len(unmixed_streams[j])):
                    if i < len(ks_bytes):
                        restored[i] = bt.decrypt_byte(unmixed_streams[j][i], ks_bytes[i])
                    else:
                        restored[i] = unmixed_streams[j][i]
                restored_streams.append(bytes(restored))
            else:
                # 缺少对应密钥时，直接使用扩散后的数据（错误数据）
                restored_streams.append(unmixed_streams[j])

        # L2逆: 流合并还原明文（轮询合并）
        # 正确的逆交织：原始交织是按 plaintext[i] → stream[i%n][i//n]
        # 所以逆交织是 stream[j][k] → plaintext[k*n + j]
        plaintext = bytearray()
        if restored_streams:
            # 找到最长的流长度
            max_k = max(len(s) for s in restored_streams)
            n = len(restored_streams)
            for k in range(max_k):
                for j in range(n):
                    if k < len(restored_streams[j]):
                        plaintext.append(restored_streams[j][k])

        return bytes(plaintext)

    def _combine_keys(self, keys: list[bytes]) -> bytes:
        """
        将多个密钥联合为一个种子

        联合方式：将所有密钥按序拼接后做一次非线性混合。

        参数:
            keys: 密钥列表

        返回:
            联合种子字节
        """
        if not keys:
            return b'\x00'

        # 拼接所有密钥
        combined = bytearray()
        for key in keys:
            combined.extend(key)

        # 非线性混合增强
        mixed = bytearray(len(combined))
        for i in range(len(combined)):
            left = combined[(i - 1 + len(combined)) % len(combined)]
            center = combined[i]
            right = combined[(i + 1) % len(combined)]
            mixed[i] = (center * 3 + left + right + i) % 256

        return bytes(mixed)
