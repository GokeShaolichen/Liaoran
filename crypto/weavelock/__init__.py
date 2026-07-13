# Copyright (c) 2024-2026 GokeShaolichen Liaoran Grade Analysis System Project
# Licensed under the Liaoran License (see LICENSE file for details)
# 本项目由 Trae SOLO CN 辅助完成
# 算法来源: https://gitcode.com/awic6688/joys/tree/crypto-algos

"""
织锁(WeaveLock) - 多密钥渐进解密包

自创的多密钥加密算法，支持渐进解密特性。
"""

from .weavelock import WeaveLock
from .core import (
    KeyStreamGenerator,
    ByteTransform,
    GlobalPermutation,
    DiffusionMixer,
)

__all__ = [
    'WeaveLock',
    'KeyStreamGenerator',
    'ByteTransform',
    'GlobalPermutation',
    'DiffusionMixer',
]
