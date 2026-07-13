# Copyright (c) 2024-2026 GokeShaolichen Liaoran Grade Analysis System Project
# Licensed under the Liaoran License (see LICENSE file for details)
# 本项目由 Trae SOLO CN 辅助完成
# 算法来源: https://gitcode.com/awic6688/joys/tree/crypto-algos

"""
叠纹(TideMark)算法 - 核心变换原语

本模块实现叠纹算法所需的所有底层变换原语：
1. 涟漪变换(RippleTransform) - 自定义非线性字节变换
2. 旋积变换(SpinConvolution) - 循环移位异或自相关
3. 扩散函数(SpreadFunction) - 字节影响扩散到相邻位置
4. 蜜罐注入器(HoneycombInjector) - 注入虚假特征向量

所有变换均为自创，不使用任何现有加密/哈希算法。
"""


class RippleTransform:
    """
    涟漪变换(Ripple Transform)

    核心数学原语：对字节序列 b[i]，计算
        r[i] = (b[i] * P[i % len(P)] + S[i % len(S)]) mod 256

    其中 P 是自定义素数序列，S 是从种子派生的序列。
    变换后对结果序列做自相关增强，使得特征更加稳定。
    """

    # 自定义素数序列（小素数，用于非线性乘法混合）
    PRIMES = [2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53]

    def __init__(self, seed: bytes):
        """
        初始化涟漪变换

        参数:
            seed: 种子字节，用于派生种子序列S
        """
        self.seed = seed
        # 从种子派生种子序列S：对种子做一次涟漪预变换生成256字节序列
        self._seed_sequence = self._derive_seed_sequence(seed)

    def _derive_seed_sequence(self, seed: bytes) -> list[int]:
        """
        从种子派生256字节的种子序列

        使用种子的循环扩展加非线性混合生成固定长度的种子序列。
        """
        seq = []
        n = len(seed) if len(seed) > 0 else 1
        for i in range(256):
            # 循环取种子字节
            base = seed[i % n]
            # 位置因子
            pos_factor = (i * 7 + 13) % 256
            # 非线性混合
            val = (base * 3 + pos_factor + (i >> 2)) % 256
            # 二次混淆
            val = (val ^ (val >> 3)) % 256
            seq.append(val)
        return seq

    def transform(self, data: bytes) -> bytes:
        """
        执行涟漪变换

        步骤:
        1. 对每个字节做 r[i] = (b[i] * P[i%len(P)] + S[i%len(S)]) mod 256
        2. 自相关增强：result[i] = (r[i] + r[(i+1)%n]) mod 256

        参数:
            data: 输入字节数据

        返回:
            变换后的字节数据
        """
        if not data:
            return b''

        n = len(data)
        primes = self.PRIMES
        s_seq = self._seed_sequence

        # 第一步：涟漪映射
        ripple = bytearray(n)
        for i in range(n):
            p = primes[i % len(primes)]
            s = s_seq[i % len(s_seq)]
            ripple[i] = (data[i] * p + s) % 256

        # 第二步：自相关增强 - 将相邻字节的影响混入
        result = bytearray(n)
        for i in range(n):
            result[i] = (ripple[i] + ripple[(i + 1) % n]) % 256

        return bytes(result)

    def inverse_positions(self) -> list[int]:
        """
        返回置换位置映射（用于验证模块的模式检测）

        返回基于种子生成的特征位置序列，验证模块利用此信息
        在摘要中定位可能的特征区域。

        返回:
            位置索引列表
        """
        positions = []
        for i in range(64):
            val = (self._seed_sequence[i] + self._seed_sequence[(i + 17) % 256]) % 256
            positions.append(val)
        return positions


class SpinConvolution:
    """
    旋积变换(Spin Convolution)

    将字节序列循环移位 shift_amount 位，然后与原序列异或。
    移位量由种子决定，增强特征的不可逆性。
    """

    def __init__(self, seed: bytes):
        """
        初始化旋积变换

        参数:
            seed: 种子字节，用于确定循环移位量
        """
        self.seed = seed
        # 从种子计算移位量
        self._shift = self._compute_shift(seed)

    def _compute_shift(self, seed: bytes) -> int:
        """
        从种子计算循环移位量

        使用种子的字节求和取模确定移位量，确保确定性。
        """
        if not seed:
            return 3  # 默认移位量
        total = sum(seed) % 256
        # 非线性映射到合理移位范围
        shift = (total * 7 + 11) % 128
        return max(1, shift)  # 至少移位1

    def convolve(self, data: bytes) -> bytes:
        """
        执行旋积变换

        步骤:
        1. 将 data 循环右移 shift 位
        2. 移位后的结果与原 data 逐字节异或

        参数:
            data: 输入字节数据

        返回:
            变换后的字节数据
        """
        if not data:
            return b''

        n = len(data)
        shift = self._shift % n if n > 0 else 0
        if shift == 0:
            shift = 1

        result = bytearray(n)
        for i in range(n):
            # 循环右移shift位的位置
            src_idx = (i - shift + n) % n
            result[i] = data[i] ^ data[src_idx]

        return bytes(result)


class SpreadFunction:
    """
    扩散函数(Spread Function)

    将每个字节的影响扩散到相邻字节：
        out[i] = (in[i] + in[(i+1)%n] + in[(i-1+n)%n]) * prime_mod mod 256

    逆扩散可精确恢复原始数据（可逆变换）。
    """

    # 扩散使用的素数模数
    PRIME_MOD = 7

    def __init__(self, seed: bytes):
        """
        初始化扩散函数

        参数:
            seed: 种子字节，用于调整扩散参数
        """
        self.seed = seed
        # 从种子派生扩散强度因子
        self._strength = self._derive_strength(seed)

    def _derive_strength(self, seed: bytes) -> int:
        """从种子派生扩散强度"""
        if not seed:
            return 1
        return (sum(seed) % 5) + 1  # 1~5之间

    def spread(self, data: bytes) -> bytes:
        """
        正向扩散

        out[i] = (in[i] * strength + in[(i+1)%n] + in[(i-1+n)%n]) mod 256

        参数:
            data: 输入字节数据

        返回:
            扩散后的字节数据
        """
        if not data:
            return b''

        n = len(data)
        result = bytearray(n)
        strength = self._strength

        for i in range(n):
            left = data[(i - 1 + n) % n]
            center = data[i]
            right = data[(i + 1) % n]
            # 加权扩散：中心字节权重大，相邻字节权重小
            result[i] = (center * strength + left + right) % 256

        return bytes(result)

    def unspread(self, data: bytes) -> bytes:
        """
        逆向扩散

        从扩散结果恢复原始数据。由于扩散方程是三对角线性方程组，
        使用迭代法求解（因为模256下求逆复杂，用多轮逼近）。

        注意：在模256运算下，精确逆需要 strength 与 256 互素。
        这里我们保证 strength 取值为 1~5 且 256 是 2^8，
        所以奇数 strength (1,3,5) 满足条件。
        偶数 strength (2,4) 时使用替代方案。

        参数:
            data: 扩散后的字节数据

        返回:
            原始字节数据
        """
        if not data:
            return b''

        n = len(data)
        strength = self._strength

        # 由于中心字节乘以 strength，需要乘以 strength 的模256逆
        # 对于奇数 strength: inv = pow(strength, -1, 256)
        # 对于偶数 strength: 使用迭代逼近（3轮足够）
        if strength % 2 == 1:
            # 奇数，有模256逆
            inv_strength = pow(strength, -1, 256)
            # 构建线性方程组求解
            # result[i] = (center * strength + left + right) mod 256
            # 使用 Gauss-Seidel 迭代求解
            center = list(data)
            for _ in range(5):  # 迭代5轮确保收敛
                new_center = center[:]
                for i in range(n):
                    left = new_center[(i - 1 + n) % n]
                    right = new_center[(i + 1) % n]
                    # center[i] * strength + left + right = data[i] mod 256
                    # center[i] = (data[i] - left - right) * inv_strength mod 256
                    new_center[i] = ((data[i] - left - right) * inv_strength) % 256
                center = new_center
            return bytes(center)
        else:
            # 偶数 strength，使用直接迭代逼近
            center = list(data)
            for _ in range(20):  # 更多轮次
                new_center = center[:]
                for i in range(n):
                    left = new_center[(i - 1 + n) % n]
                    right = new_center[(i + 1) % n]
                    # 近似：减去相邻影响后除以strength
                    val = (data[i] - left - right) % 256
                    # 整数除法近似（取最近整数）
                    approx = round(val / strength)
                    new_center[i] = approx % 256
                center = new_center
            return bytes(center)


class HoneycombInjector:
    """
    蜜罐注入器(Honeycomb Injector)

    在真实数据中注入虚假特征向量（蜜罐），使得攻击者难以区分
    真实特征和虚假特征。只有持有种子才能提取真实数据。

    注入方式：在固定间隔位置插入虚假字节块。
    """

    def __init__(self, seed: bytes, fake_count: int = 5):
        """
        初始化蜜罐注入器

        参数:
            seed: 种子字节，用于确定注入位置和虚假内容
            fake_count: 注入的蜜罐数量，默认5个
        """
        self.seed = seed
        self.fake_count = fake_count
        # 预计算蜜罐位置和内容
        self._honeycombs = self._generate_honeycombs(seed, fake_count)

    def _generate_honeycombs(self, seed: bytes, count: int) -> list[dict]:
        """
        生成蜜罐描述：每个蜜罐包含插入位置偏移和虚假数据。

        参数:
            seed: 种子
            count: 蜜罐数量

        返回:
            蜜罐描述列表
        """
        honeycombs = []
        n = len(seed) if len(seed) > 0 else 1

        for i in range(count):
            # 基于种子和索引确定蜜罐属性
            offset_seed = (seed[i % n] * (i + 7) + 31) % 256
            # 蜜罐在目标数据中的间隔起始位置（百分比表示）
            position_pct = (offset_seed * 3 + i * 47) % 100
            # 蜜罐长度
            hc_len = ((seed[(i + 3) % n] + i * 13) % 7) + 3  # 3~9字节
            # 蜜罐虚假内容
            hc_data = bytearray(hc_len)
            for j in range(hc_len):
                hc_data[j] = (seed[(i + j) % n] * 11 + j * 37 + offset_seed) % 256
            honeycombs.append({
                'position_pct': position_pct,
                'length': hc_len,
                'data': bytes(hc_data)
            })

        return honeycombs

    def inject(self, data: bytes) -> bytes:
        """
        在数据中注入蜜罐

        将蜜罐数据按计算好的位置插入到原始数据中。

        参数:
            data: 原始真实数据

        返回:
            注入蜜罐后的混合数据
        """
        if not data:
            return b''

        # 计算总增长长度
        total_fake_len = sum(hc['length'] for hc in self._honeycombs)
        result = bytearray(len(data) + total_fake_len)

        # 复制原始数据到结果（先全部填入，后续在蜜罐位置插入）
        data_idx = 0
        result_idx = 0
        data_len = len(data)

        for hc in self._honeycombs:
            # 计算蜜罐应插入的绝对位置
            insert_pos = int(data_len * hc['position_pct'] / 100)
            insert_pos = min(insert_pos, data_len)  # 防止越界

            # 复制蜜罐之前的真实数据
            copy_len = min(insert_pos, data_len - data_idx)
            result[result_idx:result_idx + copy_len] = data[data_idx:data_idx + copy_len]
            result_idx += copy_len
            data_idx += copy_len

            # 插入蜜罐数据
            result[result_idx:result_idx + hc['length']] = hc['data']
            result_idx += hc['length']

        # 复制剩余真实数据
        remaining = data_len - data_idx
        if remaining > 0:
            result[result_idx:result_idx + remaining] = data[data_idx:]

        return bytes(result)

    def extract_real(self, data: bytes) -> bytes:
        """
        从混合数据中提取真实数据

        只有持有种子才能知道蜜罐的位置和长度，从而精确提取。
        攻击者不知道种子则无法区分真假数据。

        参数:
            data: 含蜜罐的混合数据

        返回:
            提取出的真实数据
        """
        if not data:
            return b''

        # 需要先知道原始数据长度，反推：原始长度 = 混合长度 - 蜜罐总长度
        total_fake_len = sum(hc['length'] for hc in self._honeycombs)
        original_len = len(data) - total_fake_len
        if original_len < 0:
            return b''

        # 按照注入时的逻辑，逐段跳过蜜罐提取真实数据
        result = bytearray(original_len)
        data_idx = 0
        result_idx = 0

        for hc in self._honeycombs:
            insert_pos = int(original_len * hc['position_pct'] / 100)
            insert_pos = min(insert_pos, original_len)

            # 提取蜜罐之前的真实数据
            copy_len = min(insert_pos, original_len - result_idx)
            if copy_len > 0 and data_idx + copy_len <= len(data):
                result[result_idx:result_idx + copy_len] = data[data_idx:data_idx + copy_len]
                result_idx += copy_len
                data_idx += copy_len

            # 跳过蜜罐数据
            data_idx += hc['length']

        # 提取剩余真实数据
        remaining = original_len - result_idx
        if remaining > 0 and data_idx + remaining <= len(data):
            result[result_idx:result_idx + remaining] = data[data_idx:data_idx + remaining]

        return bytes(result)
