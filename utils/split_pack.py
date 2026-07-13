# -*- coding: utf-8 -*-
"""
分卷压缩工具

将大文件分割为多个小卷，适配 Git 平台文件大小限制。
"""

import os
import zlib
import hashlib
import json
import struct


DEFAULT_PART_SIZE = 50 * 1024 * 1024  # 50MB 每卷（适配 GitCode 100MB 限制）


def split_file(input_path, part_size=DEFAULT_PART_SIZE, output_dir=None):
    """
    将文件分割为多个卷

    Args:
        input_path: 输入文件路径
        part_size: 每卷大小（字节）
        output_dir: 输出目录（默认与输入文件同目录）

    Returns:
        (parts_info, total_size)
        parts_info: [{path, size, sha256}, ...]
    """
    if output_dir is None:
        output_dir = os.path.dirname(input_path)

    total_size = os.path.getsize(input_path)
    base_name = os.path.basename(input_path)
    total_parts = max(1, (total_size + part_size - 1) // part_size)

    parts_info = []

    with open(input_path, 'rb') as f:
        part_num = 1
        while True:
            chunk = f.read(part_size)
            if not chunk:
                break

            if part_num == 1:
                part_path = os.path.join(output_dir, base_name)
            else:
                part_path = os.path.join(output_dir, f'{base_name}.part{part_num}')

            with open(part_path, 'wb') as pf:
                pf.write(chunk)

            sha256 = hashlib.sha256(chunk).hexdigest()
            parts_info.append({
                'path': part_path,
                'name': os.path.basename(part_path),
                'size': len(chunk),
                'sha256': sha256,
            })
            part_num += 1

    return parts_info, total_size


def merge_parts(parts_dir, base_name):
    """
    合并分卷文件

    Args:
        parts_dir: 分卷所在目录
        base_name: 基础文件名（如 'Liaoran.zip'）

    Returns:
        (success, merged_path, total_size)
    """
    import glob

    # 查找所有分卷
    first_part = os.path.join(parts_dir, base_name)
    if not os.path.exists(first_part):
        return False, '', 0

    # 统计分卷数
    parts = [first_part]
    part_num = 2
    while True:
        part_path = os.path.join(parts_dir, f'{base_name}.part{part_num}')
        if not os.path.exists(part_path):
            break
        parts.append(part_path)
        part_num += 1

    # 合并
    merged_path = os.path.join(parts_dir, base_name)
    # 先写到临时文件，避免覆盖
    temp_merged = merged_path + '.merged'

    total_size = 0
    with open(temp_merged, 'wb') as out:
        for part_path in parts:
            with open(part_path, 'rb') as pf:
                while True:
                    chunk = pf.read(65536)
                    if not chunk:
                        break
                    out.write(chunk)
                    total_size += len(chunk)

    return True, temp_merged, total_size


def generate_version_json(version, parts_info, total_size, download_base_url,
                           release_notes='', force_update=False, status='release'):
    """
    生成 version.json 配置

    Args:
        version: 版本号
        parts_info: split_file 返回的分卷信息
        total_size: 总大小
        download_base_url: 下载基础URL（如 https://gitcode.com/.../packages/Liaoran_v3.1.0.zip）
        release_notes: 更新说明
        force_update: 是否强制更新
        status: 状态（release/beta/deprecated/disabled）

    Returns:
        version.json 内容（字典）
    """
    # 总哈希需要合并后计算，这里取第一个分卷哈希作为标识
    overall_hash = parts_info[0]['sha256'] if parts_info else ''

    return {
        'version': version,
        'status': status,
        'download_url': download_base_url if len(parts_info) == 1 else f'{download_base_url}',
        'download_url_backup': '',
        'package_hash': overall_hash,
        'package_size': total_size,
        'total_parts': len(parts_info),
        'parts': [
            {
                'name': p['name'],
                'size': p['size'],
                'sha256': p['sha256'],
            }
            for p in parts_info
        ],
        'release_notes': release_notes,
        'force_update': force_update,
        'min_version': '',
        'deprecated_versions': [],
    }
