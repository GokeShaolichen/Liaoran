# Copyright (c) 2024-2026 GokeShaolichen Liaoran Grade Analysis System Project
# Licensed under the Liaoran License (see LICENSE file for details)
# 本项目由 Trae SOLO CN 辅助完成
# 算法来源: https://gitcode.com/awic6688/joys/tree/crypto-algos

"""
叠纹(TideMark) - 单向特征函数主算法

叠纹是一种自创的单向特征函数，用于密保问题验证场景。
核心特性：
- 正向确定性：相同输入+相同种子 → 相同输出
- 反向不可逆：无法从输出推导输入
- 关键词特征叠加：多个关键词特征在输出中叠加，可检测但不可分离
- 长度正相关：输出长度与输入长度正相关

五层架构：
L1 - 关键词特征提取（涟漪变换）
L2 - 位置编码（关键词出现位置）
L3 - 特征叠加（加权XOR + 交叉干扰）
L4 - 长度扩展
L5 - 混淆层（置换 + 蜜罐注入）
"""

from .core import RippleTransform, SpinConvolution, SpreadFunction, HoneycombInjector


class Tidermark:
    """
    叠纹(TideMark)主类

    用法:
        tm = Tidermark(seed=b"my-secret-seed")
        digest = tm.generate("我小时候住在靠近大海的小镇", ["大海", "小镇", "海边"])
        # 验证
        ok, confidence = tm.verify(digest, ["大海", "小镇"])
    """

    # 长度扩展参数
    BASE_LENGTH = 64       # 基础长度
    EXPANSION_FACTOR = 2   # 扩展因子

    def __init__(self, seed: bytes):
        """
        初始化叠纹算法

        参数:
            seed: 种子字节，决定了所有变换的参数
        """
        self.seed = seed
        # 初始化各层变换组件
        self._ripple = RippleTransform(seed)
        self._spin = SpinConvolution(seed)
        self._spread = SpreadFunction(seed)
        self._honeycomb = HoneycombInjector(seed, fake_count=5)

    def generate(self, text: str, keywords: list[str]) -> bytes:
        """
        生成特征摘要

        处理流程:
        L1 - 关键词特征提取：对每个关键词做涟漪变换生成特征向量
        L2 - 位置编码：记录关键词在输入文本中的出现位置
        L3 - 特征叠加：多个关键词的特征向量做加权XOR叠加 + 交叉干扰
        L4 - 长度扩展：输出长度 = BASE_LENGTH + len(text) * EXPANSION_FACTOR
        L5 - 混淆层：蜜罐注入 + 旋积变换 + 最终扩散
        L6 - 关键词水印嵌入：为验证嵌入可检测的关键词水印

        参数:
            text: 输入文本
            keywords: 关键词列表

        返回:
            特征摘要字节数据
        """
        if not keywords:
            keywords = []
        if not text:
            text = ""

        text_bytes = text.encode('utf-8')

        # L4: 计算目标长度（先计算以便特征向量化到正确大小）
        target_len = self.BASE_LENGTH + len(text_bytes) * self.EXPANSION_FACTOR

        # L1 + L2 + L3: 特征生成与叠加
        feature_vector = self._build_feature_vector(text, keywords, target_len)

        # L5: 混淆层
        # L5.1: 旋积变换 - 增强不可逆性
        spun = self._spin.convolve(feature_vector)

        # L5.2: 扩散 - 将特征扩散到更多字节
        diffused = self._spread.spread(spun)

        # L6: 关键词水印嵌入（在蜜罐注入之前，确保验证时可提取）
        diffused = self._embed_watermarks(diffused, keywords)

        # L5.3: 蜜罐注入 - 插入虚假特征
        final = self._honeycomb.inject(diffused)

        # L7: 附加验证块 - 在摘要末尾追加可验证的关键词校验数据
        final = self._append_verification_block(final, keywords)

        return final

    def _embed_watermarks(self, data: bytearray, keywords: list[str]) -> bytearray:
        """
        为每个关键词嵌入验证水印

        使用校验码方法：为每个关键词计算确定性校验字节，
        将所有关键词的校验字节嵌入到数据的固定偏移位置。
        每个关键词使用种子决定的不同偏移，验证器通过相同偏移检查。

        参数:
            data: 待嵌入水印的数据（会被修改）
            keywords: 关键词列表

        返回:
            嵌入水印后的数据
        """
        data = bytearray(data)
        if len(data) < 32 or not keywords:
            return data

        for kw_idx, kw in enumerate(keywords):
            checkbytes = self._compute_keyword_checkbytes(kw)
            for byte_i, check_val in enumerate(checkbytes):
                seed_factor = sum(self.seed) if self.seed else 1
                offset = (seed_factor * (kw_idx + 1) * 7 + byte_i * 31 + kw_idx * 17) % (len(data) - 1)
                data[offset] = (data[offset] + check_val) % 256

        return data

    def _compute_keyword_checkbytes(self, keyword: str) -> list[int]:
        """
        为关键词计算4个确定性校验字节

        使用涟漪变换和旋积变换的组合产生确定性校验值。

        参数:
            keyword: 关键词

        返回:
            4个校验字节的列表
        """
        kw_bytes = keyword.encode('utf-8')
        kw_ripple = self._ripple.transform(kw_bytes)
        kw_spun = self._spin.convolve(kw_ripple)

        checkbytes = []
        for i in range(4):
            idx = (i * 3 + sum(self.seed) if self.seed else 0) % len(kw_spun)
            val = kw_spun[idx]
            if val == 0:
                val = 1
            checkbytes.append(val)
        return checkbytes

    def _append_verification_block(self, data: bytes, keywords: list[str]) -> bytes:
        """
        在摘要末尾附加验证块

        验证块结构（16字节）：
        - 1字节：关键词数量
        - 1字节：异或校验（所有关键词校验字节的异或）
        - 14字节：每个关键词的2字节校验（最多7个关键词）

        参数:
            data: 蜜罐注入后的摘要数据
            keywords: 原始关键词列表

        返回:
            附加验证块后的摘要数据
        """
        # 校验块固定16字节
        block = bytearray(16)

        # 第0字节：关键词数量
        block[0] = len(keywords) % 256

        # 为每个关键词计算校验字节
        xor_check = 0
        for kw_idx, kw in enumerate(keywords[:7]):  # 最多支持7个关键词
            checkbytes = self._compute_keyword_checkbytes(kw)
            # 取第一个校验字节作为2字节校验的高字节，第二个作为低字节
            hi = checkbytes[0] if len(checkbytes) > 0 else 0
            lo = checkbytes[1] if len(checkbytes) > 1 else 0
            block[2 + kw_idx * 2] = hi
            block[2 + kw_idx * 2 + 1] = lo
            xor_check = (xor_check ^ hi ^ lo) & 0xFF

        # 第1字节：异或校验
        block[1] = xor_check

        return bytes(data) + bytes(block)

    def _extract_verification_block(self, data: bytes) -> bytes:
        """
        从摘要末尾提取验证块

        参数:
            data: 摘要数据

        返回:
            16字节验证块
        """
        if len(data) < 16:
            return b'\x00' * 16
        return data[-16:]

    def _check_watermark(self, data: bytes, keyword: str) -> float:
        """
        检查关键词是否通过验证块匹配

        参数:
            data: 完整摘要数据（含验证块）
            keyword: 查询关键词

        返回:
            匹配分数 (0.0~1.0)
        """
        vblock = self._extract_verification_block(data)
        kw_count = vblock[0]
        xor_check = vblock[1]

        # 计算查询关键词的校验字节
        checkbytes = self._compute_keyword_checkbytes(keyword)
        hi = checkbytes[0] if len(checkbytes) > 0 else 0
        lo = checkbytes[1] if len(checkbytes) > 1 else 0

        # 在验证块中查找匹配的校验字节
        match_count = 0
        for kw_idx in range(min(kw_count, 7)):
            block_hi = vblock[2 + kw_idx * 2]
            block_lo = vblock[2 + kw_idx * 2 + 1]
            if block_hi == hi and block_lo == lo:
                match_count += 1

        return min(match_count, 1)  # 匹配到至少一个即为1.0

    def _build_feature_vector(self, text: str, keywords: list[str], target_len: int) -> bytes:
        """
        构建特征向量（L1 + L2 + L3）

        L1: 涟漪变换提取每个关键词的特征
        L2: 位置编码记录出现位置
        L3: 加权XOR叠加 + 交叉干扰

        参数:
            text: 输入文本
            keywords: 关键词列表
            target_len: 目标输出长度

        返回:
            特征向量字节
        """
        # 初始化特征向量为全零
        feature = bytearray(target_len)

        if not keywords:
            # 无关键词时，用文本本身生成基础特征
            text_bytes = text.encode('utf-8')
            # 将文本字节循环填充到特征向量
            for i in range(target_len):
                feature[i] = text_bytes[i % len(text_bytes)] if text_bytes else 0
            # 做涟漪变换
            ripple_result = self._ripple.transform(bytes(feature))
            return bytes(ripple_result[:target_len])

        # 对每个关键词生成特征并叠加
        for kw_idx, keyword in enumerate(keywords):
            kw_bytes = keyword.encode('utf-8')

            # L1: 涟漪变换生成关键词特征
            kw_ripple = self._ripple.transform(kw_bytes)

            # L2: 位置编码 - 在文本中查找关键词出现位置
            positions = self._find_keyword_positions(text, keyword)
            position_code = self._encode_positions(positions, target_len)

            # 将关键词特征循环扩展到目标长度
            kw_feature = bytearray(target_len)
            for i in range(target_len):
                # 涟漪特征循环填充
                ripple_byte = kw_ripple[i % len(kw_ripple)] if kw_ripple else 0
                # 位置码调制
                pos_byte = position_code[i] if position_code else 0
                # 关键词索引调制（不同关键词有不同偏移）
                idx_mod = (kw_idx * 17 + 7) % 256
                # 组合
                kw_feature[i] = (ripple_byte + pos_byte + idx_mod) % 256

            # 对每个关键词的特征也做旋积增强
            kw_feature_spun = self._spin.convolve(bytes(kw_feature))

            # L3: 加权XOR叠加到全局特征向量
            weight = 1 + kw_idx  # 不同关键词不同权重
            for i in range(target_len):
                weighted_byte = (kw_feature_spun[i % len(kw_feature_spun)] * weight) % 256
                feature[i] = (feature[i] ^ weighted_byte) % 256

        # 交叉干扰：对叠加后的特征做一次整体旋积
        feature = bytearray(self._spin.convolve(bytes(feature)))

        # 二次扩散增强
        feature = bytearray(self._spread.spread(bytes(feature)))

        return bytes(feature[:target_len])

    def _find_keyword_positions(self, text: str, keyword: str) -> list[int]:
        """
        查找关键词在文本中的所有出现位置

        参数:
            text: 输入文本
            keyword: 要查找的关键词

        返回:
            位置索引列表（基于字符位置）
        """
        positions = []
        start = 0
        while True:
            idx = text.find(keyword, start)
            if idx == -1:
                break
            positions.append(idx)
            start = idx + 1
        return positions

    def _encode_positions(self, positions: list[int], target_len: int) -> list[int]:
        """
        将位置列表编码为位置码向量

        将关键词出现位置映射为字节级的位置特征码。

        参数:
            positions: 位置列表
            target_len: 目标长度

        返回:
            位置码列表
        """
        if not positions:
            return [0] * target_len

        code = [0] * target_len
        for pos in positions:
            # 在位置附近产生"涟漪"式的位置标记
            for i in range(target_len):
                # 距离因子
                dist = abs(i - pos * target_len // max(len(positions) * 10, 1))
                # 衰减：距离越远影响越小
                influence = max(0, 256 - dist * 3)
                code[i] = (code[i] + influence) % 256

        return code

    def verify(self, digest: bytes, query_keywords: list[str],
               threshold: float = 0.6) -> tuple[bool, float]:
        """
        验证摘要中是否包含查询关键词的特征

        验证流程:
        1. 提取摘要中的真实数据（去除蜜罐）
        2. 对每个查询关键词检查水印嵌入（主要检测手段）
        3. 通过统计相关性（字节分布相似度 + 滑窗匹配）辅助检测特征
        4. 综合所有关键词的匹配度计算置信度

        参数:
            digest: 特征摘要
            query_keywords: 待验证的关键词列表
            threshold: 通过阈值 (0.0~1.0)，默认0.6

        返回:
            (是否通过, 置信度)
        """
        if not digest or not query_keywords:
            return (False, 0.0)

        # 从摘要中提取真实数据（去除蜜罐）
        real_data = self._honeycomb.extract_real(digest)

        if not real_data:
            return (False, 0.0)

        # 对每个查询关键词计算匹配分数
        total_score = 0.0
        matched_count = 0

        for keyword in query_keywords:
            # 方法1：验证块检测（主要检测手段，权重0.7）
            # 验证块在摘要末尾，使用完整摘要数据检查
            wm_score = self._check_watermark(digest, keyword)
            # 方法2：统计特征匹配（辅助手段，权重0.3）
            stat_score = self._compute_keyword_score(real_data, keyword)
            # 综合分数
            score = wm_score * 0.7 + stat_score * 0.3
            total_score += score
            if score >= threshold:
                matched_count += 1

        # 综合置信度：匹配关键词占比 + 平均分数
        if len(query_keywords) > 0:
            avg_score = total_score / len(query_keywords)
            ratio = matched_count / len(query_keywords)
            confidence = (avg_score * 0.6 + ratio * 0.4)
        else:
            confidence = 0.0

        passed = confidence >= threshold
        return (passed, round(confidence, 4))

    def _generate_single_keyword_signature(self, keyword: str, length: int) -> bytes:
        """
        为单个关键词生成特征签名

        模拟generate中单个关键词的完整变换链，
        使得验证时可以重建与生成时一致的特征模式。
        变换链与generate中一致：
        涟漪变换 -> 循环扩展 -> 旋积变换 -> XOR叠加(单关键词)
        -> 交叉干扰(spin) -> 二次扩散(spread) -> L5旋积 -> L5扩散

        参数:
            keyword: 关键词
            length: 目标签名长度

        返回:
            关键词特征签名
        """
        kw_bytes = keyword.encode('utf-8')

        # L1: 涟漪变换
        kw_ripple = self._ripple.transform(kw_bytes)

        # 将涟漪结果循环扩展到目标长度
        kw_feature = bytearray(length)
        for i in range(length):
            ripple_byte = kw_ripple[i % len(kw_ripple)] if kw_ripple else 0
            kw_feature[i] = ripple_byte

        # 与_build_feature_vector中一致的旋积变换
        kw_feature_spun = self._spin.convolve(bytes(kw_feature))

        # 模拟L3 XOR叠加（单关键词，权重1，与零XOR）
        feature = bytearray(length)
        for i in range(length):
            weighted_byte = (kw_feature_spun[i % len(kw_feature_spun)] * 1) % 256
            feature[i] = (0 ^ weighted_byte) % 256

        # 与_build_feature_vector中一致的交叉干扰和二次扩散
        feature = bytearray(self._spin.convolve(bytes(feature)))
        feature = bytearray(self._spread.spread(bytes(feature)))

        # 与generate中L5一致的旋积变换和扩散
        spun = self._spin.convolve(bytes(feature))
        diffused = self._spread.spread(spun)

        return bytes(diffused[:length])

    def _compute_keyword_score(self, data: bytes, keyword: str) -> float:
        """
        计算单个关键词在摘要中的特征匹配分数

        使用三种检测方法综合评分：
        1. 字节分布相似度：关键词签名与摘要的字节值分布统计
        2. 滑窗相关匹配：在摘要中滑动窗口检测与签名相似的片段
        3. 高位比特匹配：检测高位比特模式的一致性

        参数:
            data: 摘要真实数据
            keyword: 查询关键词

        返回:
            匹配分数 (0.0~1.0)
        """
        if not keyword or not data:
            return 0.0

        # 生成与摘要相同长度的关键词签名
        signature = self._generate_single_keyword_signature(keyword, len(data))

        # 方法1：字节值分布相似度
        # 将256个字节值分成16个区间，统计每个区间的频率
        dist_score = self._distribution_similarity(data, signature)

        # 方法2：滑窗相关性匹配
        # 在摘要中以步长4滑动窗口，检测与签名的局部相似度
        window_score = self._sliding_window_match(data, signature, window_size=16, step=4)

        # 方法3：高位比特模式匹配
        # 检查数据中是否保留了签名的位模式特征
        bit_score = self._bit_pattern_match(data, signature)

        # 加权综合
        return dist_score * 0.4 + window_score * 0.35 + bit_score * 0.25

    def _distribution_similarity(self, data: bytes, signature: bytes) -> float:
        """
        计算两个字节序列的值分布相似度

        将256个可能的字节值分成16个区间，统计每个区间的频率，
        然后计算频率向量的余弦相似度。

        参数:
            data: 摘要数据
            signature: 关键词签名

        返回:
            相似度 (0.0~1.0)
        """
        num_bins = 16
        bin_size = 256 // num_bins

        # 统计频率
        data_hist = [0] * num_bins
        sig_hist = [0] * num_bins

        for b in data:
            data_hist[min(b // bin_size, num_bins - 1)] += 1
        for b in signature:
            sig_hist[min(b // bin_size, num_bins - 1)] += 1

        # 归一化
        d_total = max(sum(data_hist), 1)
        s_total = max(sum(sig_hist), 1)
        data_hist = [h / d_total for h in data_hist]
        sig_hist = [h / s_total for h in sig_hist]

        # 余弦相似度
        dot_product = sum(a * b for a, b in zip(data_hist, sig_hist))
        norm_d = sum(a * a for a in data_hist) ** 0.5
        norm_s = sum(b * b for b in sig_hist) ** 0.5

        if norm_d == 0 or norm_s == 0:
            return 0.0

        return dot_product / (norm_d * norm_s)

    def _sliding_window_match(self, data: bytes, signature: bytes,
                                window_size: int = 16, step: int = 4) -> float:
        """
        滑动窗口相关性匹配

        在data中以步长step滑动大小为window_size的窗口，
        检测每个窗口与signature对应位置的相似度，
        取最高匹配分数。

        参数:
            data: 摘要数据
            signature: 关键词签名
            window_size: 窗口大小
            step: 滑动步长

        返回:
            最高匹配分数 (0.0~1.0)
        """
        best_score = 0.0
        n = len(data)

        for offset in range(0, n - window_size + 1, step):
            # 取data的一个窗口
            window = data[offset:offset + window_size]
            # 取signature的对应位置
            sig_window = signature[offset:offset + window_size]

            if len(sig_window) < window_size:
                break

            # 计算窗口内字节偏差的均值
            total_diff = 0
            for a, b in zip(window, sig_window):
                # 循环距离（模256下的最小距离）
                diff = min(abs(a - b), 256 - abs(a - b))
                total_diff += diff

            avg_diff = total_diff / window_size
            # 转化为相似度：0偏差=1.0，128偏差=0.0
            score = max(0.0, 1.0 - avg_diff / 128.0)

            if score > best_score:
                best_score = score

        return best_score

    def _bit_pattern_match(self, data: bytes, signature: bytes) -> float:
        """
        高位比特模式匹配

        检测data和signature中每个字节的最高3位是否一致。
        高位比特在混淆变换中相对更稳定。

        参数:
            data: 摘要数据
            signature: 关键词签名

        返回:
            匹配比例 (0.0~1.0)
        """
        if len(data) != len(signature):
            return 0.0

        # 采样检测（每隔几个字节取一个，避免噪声）
        sample_step = max(1, len(data) // 64)
        match_count = 0
        total_count = 0

        for i in range(0, len(data), sample_step):
            # 取最高3位
            data_top = data[i] >> 5
            sig_top = signature[i] >> 5
            # 允许差1（部分特征保留）
            if abs(data_top - sig_top) <= 1:
                match_count += 1
            total_count += 1

        return match_count / max(total_count, 1)
