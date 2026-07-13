# Copyright (c) 2024-2026 GokeShaolichen Liaoran Grade Analysis System Project
# Licensed under the Liaoran License (see LICENSE file for details)
# 本项目由 Trae SOLO CN 辅助完成
# 算法来源: https://gitcode.com/awic6688/joys/tree/crypto-algos

"""
叠纹(TideMark) - 验证模块

本模块提供独立的验证功能，允许在不持有完整Tidermark实例的情况下
对摘要进行关键词验证。

验证原理：
- 将查询关键词通过相同的涟漪变换生成特征签名
- 在摘要中检测对应字节位置的频率分布是否匹配
- 多个关键词同时匹配则验证通过
"""

from .tidermark import Tidermark


def verify_digest(digest: bytes, query_keywords: list[str],
                  seed: bytes, threshold: float = 0.6) -> tuple[bool, float]:
    """
    独立的摘要验证函数

    使用给定种子创建Tidermark实例，对摘要进行关键词验证。

    参数:
        digest: 待验证的特征摘要
        query_keywords: 查询关键词列表
        seed: 生成摘要时使用的种子
        threshold: 通过阈值 (0.0~1.0)

    返回:
        (是否通过, 置信度)

    用法:
        from tidermark.verify import verify_digest
        ok, conf = verify_digest(digest, ["大海", "小镇"], seed=b"my-seed")
    """
    tm = Tidermark(seed)
    return tm.verify(digest, query_keywords, threshold)


def batch_verify(digest: bytes, keyword_sets: list[list[str]],
                  seed: bytes, threshold: float = 0.6) -> list[tuple[bool, float]]:
    """
    批量验证多组关键词

    对同一摘要使用多组关键词分别验证，适用于多个用户各自回答
    密保问题的场景。

    参数:
        digest: 待验证的特征摘要
        keyword_sets: 多组关键词列表的列表
        seed: 种子
        threshold: 通过阈值

    返回:
        每组关键词的验证结果列表 [(是否通过, 置信度), ...]
    """
    results = []
    for keywords in keyword_sets:
        result = verify_digest(digest, keywords, seed, threshold)
        results.append(result)
    return results


def confidence_detail(digest: bytes, query_keywords: list[str],
                      seed: bytes) -> dict:
    """
    获取验证的详细置信度分析

    返回每个关键词的单独匹配分数，便于调试和调优阈值。

    参数:
        digest: 特征摘要
        query_keywords: 查询关键词列表
        seed: 种子

    返回:
        详细分析字典，包含:
        - 'keywords': 每个关键词及其分数
        - 'average': 平均分数
        - 'passed': 是否通过（默认阈值0.6）
        - 'overall': 综合置信度
    """
    tm = Tidermark(seed)
    real_data = tm._honeycomb.extract_real(digest)

    keyword_scores = {}
    for keyword in query_keywords:
        score = tm._compute_keyword_score(real_data, keyword)
        keyword_scores[keyword] = round(score, 4)

    avg = sum(keyword_scores.values()) / max(len(keyword_scores), 1)
    passed = avg >= 0.6

    # 使用与verify相同的综合置信度计算
    total_score = sum(keyword_scores.values())
    matched_count = sum(1 for s in keyword_scores.values() if s >= 0.6)
    ratio = matched_count / max(len(query_keywords), 1)
    overall = (avg * 0.6 + ratio * 0.4)

    return {
        'keywords': keyword_scores,
        'average': round(avg, 4),
        'passed': passed,
        'overall': round(overall, 4)
    }
