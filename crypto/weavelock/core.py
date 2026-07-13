# Copyright (c) 2024-2026 GokeShaolichen Liaoran Grade Analysis System Project
# Licensed under the Liaoran License (see LICENSE file for details)
# 本项目由 Trae SOLO CN 辅助完成
# 算法来源: https://gitcode.com/awic6688/joys/tree/crypto-algos

"""
织锁(WeaveLock)算法 - 核心变换原语

本模块实现织锁算法所需的所有底层变换原语：
1. 密钥流生成器(KeyStreamGenerator) - 基于改进LCG的伪随机字节流
2. 字节变换(ByteTransform) - 单字节加密/解密变换
3. 全局置换(GlobalPermutation) - 基于种子的字节位置置换
4. 扩散混合器(DiffusionMixer) - 跨流字节扩散混合

所有变换均为自创，不使用任何现有加密/哈希算法。
"""


class KeyStreamGenerator:
    """
    密钥流生成器(Key Stream Generator)

    使用改进的线性同余生成器(LCG)作为基础，加入非线性混合：
        state = (state * 1664525 + 1013904223) mod 2^32
        lcg_out = (state >> 16) mod 256
        output = (lcg_out XOR (lcg_out >> 4)) mod 256

    非线性混合步骤增强了输出的随机性特征。
    """

    # LCG常数（经典数值）
    LCG_MULTIPLIER = 1664525
    LCG_INCREMENT = 1013904223
    LCG_MODULUS = 2 ** 32

    def __init__(self, seed: bytes):
        """
        初始化密钥流生成器

        参数:
            seed: 种子字节，用于初始化LCG内部状态
        """
        self.seed = seed
        # 从种子初始化内部状态
        self._state = self._init_state(seed)

    def _init_state(self, seed: bytes) -> int:
        """
        从种子字节初始化LCG状态

        使用种子的字节进行混合，生成32位初始状态。
        """
        if not seed:
            return 12345  # 默认状态

        # 多轮混合种子字节
        state = 0
        for i, b in enumerate(seed):
            state = (state * 31 + b * (i + 1) + 0x9E3779B9) & 0xFFFFFFFF
        # 额外混合轮次增强雪崩效应
        for _ in range(4):
            state = (state ^ (state >> 16)) & 0xFFFFFFFF
            state = (state * self.LCG_MULTIPLIER + self.LCG_INCREMENT) & 0xFFFFFFFF

        return state

    def next_bytes(self, n: int) -> bytes:
        """
        生成n字节密钥流

        参数:
            n: 需要生成的字节数

        返回:
            n字节的伪随机密钥流
        """
        result = bytearray(n)
        state = self._state

        for i in range(n):
            # LCG步进
            state = (state * self.LCG_MULTIPLIER + self.LCG_INCREMENT) % self.LCG_MODULUS
            # 提取中间位
            lcg_out = (state >> 16) % 256
            # 非线性混合：与自身右移4位异或
            output = (lcg_out ^ (lcg_out >> 4)) % 256
            result[i] = output

        # 更新内部状态以支持连续生成
        self._state = state
        return bytes(result)


class ByteTransform:
    """
    字节变换(Byte Transform)

    加密: out[i] = (in[i] XOR key[i] + rotation(key[i])) mod 256
    解密: in[i] = (out[i] - rotation(key[i]) mod 256) XOR key[i]

    其中 rotation(x) = ((x << s) | (x >> (8-s))) mod 256，s由种子决定。
    """

    def __init__(self, seed: bytes):
        """
        初始化字节变换

        参数:
            seed: 种子字节，用于确定旋转位数
        """
        self.seed = seed
        # 从种子计算旋转位数 (0~7)
        self._shift = self._compute_shift(seed)

    def _compute_shift(self, seed: bytes) -> int:
        """从种子计算旋转位数"""
        if not seed:
            return 3
        return sum(seed) % 8

    def _rotate(self, x: int) -> int:
        """
        8位循环左移

        rotation(x) = ((x << s) | (x >> (8-s))) mod 256
        """
        s = self._shift % 8
        if s == 0:
            return x % 256
        return ((x << s) | (x >> (8 - s))) % 256

    def encrypt_byte(self, data_byte: int, key_byte: int) -> int:
        """
        加密单字节

        out = (in XOR key + rotate(key)) mod 256

        参数:
            data_byte: 明文字节 (0~255)
            key_byte: 密钥字节 (0~255)

        返回:
            密文字节 (0~255)
        """
        xor_result = (data_byte ^ key_byte) % 256
        rotated_key = self._rotate(key_byte)
        return (xor_result + rotated_key) % 256

    def decrypt_byte(self, data_byte: int, key_byte: int) -> int:
        """
        解密单字节

        in = (out - rotate(key) mod 256) XOR key

        参数:
            data_byte: 密文字节 (0~255)
            key_byte: 密钥字节 (0~255)

        返回:
            明文字节 (0~255)
        """
        rotated_key = self._rotate(key_byte)
        subtracted = (data_byte - rotated_key) % 256
        return (subtracted ^ key_byte) % 256


class GlobalPermutation:
    """
    全局置换(Global Permutation)

    从种子生成置换表，使用Fisher-Yates洗牌算法，
    但使用自创PRNG(KeyStreamGenerator)而非系统随机数。

    支持正向置换和逆向置换。
    """

    def __init__(self, seed: bytes, length: int):
        """
        初始化全局置换

        参数:
            seed: 种子字节，用于派生置换表
            length: 待置换数据的长度
        """
        self.seed = seed
        self.length = length
        # 预计算置换表
        self._forward_table = self._generate_permutation(seed, length)
        self._reverse_table = self._invert_table(self._forward_table)

    def _generate_permutation(self, seed: bytes, length: int) -> list[int]:
        """
        使用Fisher-Yates算法生成置换表

        使用KeyStreamGenerator作为PRNG确保可重复性。

        参数:
            seed: 种子
            length: 置换表长度

        返回:
            置换表 (table[i] 表示位置i的元素移到位置table[i])
        """
        if length <= 1:
            return list(range(length))

        # 初始化为恒等置换
        table = list(range(length))
        # 使用密钥流生成器作为PRNG
        ks = KeyStreamGenerator(seed)

        # Fisher-Yates洗牌（从后向前）
        for i in range(length - 1, 0, -1):
            # 生成 [0, i] 范围内的随机索引
            rand_bytes = ks.next_bytes(4)
            rand_val = 0
            for b in rand_bytes:
                rand_val = (rand_val << 8) | b
            j = rand_val % (i + 1)
            # 交换
            table[i], table[j] = table[j], table[i]

        return table

    def _invert_table(self, forward: list[int]) -> list[int]:
        """
        计算逆置换表

        如果 forward[i] = j，则 reverse[j] = i
        """
        reverse = [0] * len(forward)
        for i, j in enumerate(forward):
            reverse[j] = i
        return reverse

    def get_forward_table(self) -> list[int]:
        """获取正向置换表"""
        return self._forward_table[:]

    def get_reverse_table(self) -> list[int]:
        """获取逆向置换表"""
        return self._reverse_table[:]

    def permute(self, data: bytes) -> bytes:
        """
        正向置换：按置换表重新排列字节

        参数:
            data: 输入数据（长度必须与初始化时的length一致）

        返回:
            置换后的数据
        """
        if not data or len(data) != self.length:
            return data

        result = bytearray(self.length)
        for i in range(self.length):
            result[self._forward_table[i]] = data[i]
        return bytes(result)

    def unpermute(self, data: bytes) -> bytes:
        """
        逆向置换：按逆置换表恢复字节顺序

        参数:
            data: 置换后的数据

        返回:
            原始顺序的数据
        """
        if not data or len(data) != self.length:
            return data

        result = bytearray(self.length)
        for i in range(self.length):
            result[self._reverse_table[i]] = data[i]
        return bytes(result)


class DiffusionMixer:
    """
    扩散混合器(Diffusion Mixer)

    跨流字节扩散混合（模256下完全可逆）：
        mix:    stream[j][i] = (stream[j][i] + stream[(j+1)%N][(i-1+n)%n] + round_key[i]) mod 256
        unmix:  stream[j][i] = (stream[j][i] - stream[(j+1)%N][(i-1+n)%n] - round_key[i]) mod 256

    其中 round_key 从种子派生，确保加法在模256下可精确逆运算。
    """

    def __init__(self, seed: bytes, stream_count: int):
        """
        初始化扩散混合器

        参数:
            seed: 种子字节，用于生成轮密钥
            stream_count: 流的数量
        """
        self.seed = seed
        self.stream_count = stream_count
        # 从种子预生成轮密钥序列
        self._round_keys = self._generate_round_keys(seed)

    def _generate_round_keys(self, seed: bytes) -> list[int]:
        """
        从种子生成轮密钥序列

        使用密钥流生成器产生足够长的轮密钥。
        """
        ks = KeyStreamGenerator(seed)
        # 生成256个轮密钥字节（足够覆盖常见数据长度）
        return list(ks.next_bytes(256))

    def _get_round_key(self, index: int) -> int:
        """获取指定位置的轮密钥"""
        return self._round_keys[index % len(self._round_keys)]

    def mix(self, streams: list[bytes]) -> list[bytes]:
        """
        正向扩散混合

        stream[j][i] = (stream[j][i] + stream[(j+1)%N][(i-1+n)%n] + round_key[i]) mod 256

        注意：处理顺序为 j=0,1,...,N-1，每个流引用下一流的当前值（已修改）。

        参数:
            streams: 字节流列表

        返回:
            混合后的字节流列表
        """
        if not streams:
            return []

        n = len(streams)
        result = [bytearray(s) for s in streams]

        # 正向按 j=0,1,...,N-1 顺序处理
        for j in range(n):
            stream_len = len(result[j])
            if stream_len == 0:
                continue
            next_stream = result[(j + 1) % n]
            next_len = len(next_stream)

            for i in range(stream_len):
                # 获取相邻流的对应字节（前一个位置）
                if next_len > 0:
                    neighbor_byte = next_stream[(i - 1 + next_len) % next_len]
                else:
                    neighbor_byte = 0
                # 可逆扩散混合：加法 + 轮密钥
                rk = self._get_round_key(i + j * 1000)  # 不同流不同轮密钥偏移
                result[j][i] = (result[j][i] + neighbor_byte + rk) % 256

        return [bytes(s) for s in result]

    def unmix(self, streams: list[bytes]) -> list[bytes]:
        """
        逆向扩散混合（精确可逆）

        反向处理顺序 j=N-1,...,1,0，确保引用的下一流状态正确。

        stream[j][i] = (stream[j][i] - stream[(j+1)%N][(i-1+n)%n] - round_key[i]) mod 256

        参数:
            streams: 混合后的字节流列表

        返回:
            混合前的原始字节流列表
        """
        if not streams:
            return []

        n = len(streams)
        result = [bytearray(s) for s in streams]

        # 反向处理 j=N-1,...,1,0，与mix的顺序相反
        for j in range(n - 1, -1, -1):
            stream_len = len(result[j])
            if stream_len == 0:
                continue
            next_stream = result[(j + 1) % n]
            next_len = len(next_stream)

            for i in range(stream_len):
                # 获取相邻流的对应字节（前一个位置）
                if next_len > 0:
                    neighbor_byte = next_stream[(i - 1 + next_len) % next_len]
                else:
                    neighbor_byte = 0
                # 精确逆运算
                rk = self._get_round_key(i + j * 1000)
                result[j][i] = (result[j][i] - neighbor_byte - rk) % 256

        return [bytes(s) for s in result]
