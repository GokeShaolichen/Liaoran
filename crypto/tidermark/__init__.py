# Copyright (c) 2024-2026 GokeShaolichen Liaoran Grade Analysis System Project
# Licensed under the Liaoran License (see LICENSE file for details)
# 本项目由 Trae SOLO CN 辅助完成
# 算法来源: https://gitcode.com/awic6688/joys/tree/crypto-algos

"""
叠纹(TideMark) - 单向特征函数包

自创的单向特征函数算法，用于密保问题验证场景。
"""

from .tidermark import Tidermark
from .verify import verify_digest, batch_verify, confidence_detail
from .core import RippleTransform, SpinConvolution, SpreadFunction, HoneycombInjector

__all__ = [
    'Tidermark',
    'verify_digest',
    'batch_verify',
    'confidence_detail',
    'RippleTransform',
    'SpinConvolution',
    'SpreadFunction',
    'HoneycombInjector',
]
