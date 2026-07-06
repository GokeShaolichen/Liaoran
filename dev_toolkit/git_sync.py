# -*- coding: utf-8 -*-
"""
Git 同步模块
负责将本地 codes/ 目录与 GitCode 仓库的 activation 分支同步
使用 dulwich 库进行 Git 操作
"""

import os
import sys
import shutil
import urllib3
from datetime import datetime

# dulwich 在主项目的 .venv 中已安装
try:
    from dulwich import porcelain
    from dulwich.client import get_transport_and_path
    from dulwich.repo import Repo
except ImportError:
    print("[错误] dulwich 未安装，请执行: pip install dulwich")
    raise

urllib3.disable_warnings()

# 导入远程仓库配置
_parent = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _parent)
try:
    import remote_config
    REMOTE_URL_WITH_TOKEN = remote_config.REMOTE_URL_WITH_TOKEN
except Exception:
    REMOTE_URL_WITH_TOKEN = ""

# 本地 Git 仓库路径（主项目根目录）
REPO_PATH = _parent
# 激活码分支
BRANCH_NAME = 'activation'
# codes 目录（相对于仓库根目录）
CODES_RELATIVE_DIR = 'dev_toolkit/codes'
# dev_toolkit 下的本地 codes 目录
_LOCAL_DIR = os.path.dirname(os.path.abspath(__file__))
LOCAL_CODES_DIR = os.path.join(_LOCAL_DIR, 'codes')


def _ensure_activation_branch(repo):
    """确保本地有 activation 分支，不存在则基于当前 HEAD 创建"""
    branch_ref = f'refs/heads/{BRANCH_NAME}'
    try:
        repo.refs[branch_ref.encode()]
        return True
    except KeyError:
        # 基于当前 HEAD 创建
        try:
            head = repo.head()
            repo.refs[branch_ref.encode()] = head
            return True
        except Exception:
            return False


def _copy_codes_to_repo():
    """将本地 dev_toolkit/codes/*.json 复制到仓库对应路径"""
    if not os.path.isdir(LOCAL_CODES_DIR):
        return []
    json_files = [f for f in os.listdir(LOCAL_CODES_DIR) if f.endswith('.json')]
    if not json_files:
        return []
    repo_codes_dir = os.path.join(REPO_PATH, CODES_RELATIVE_DIR)
    os.makedirs(repo_codes_dir, exist_ok=True)
    for filename in json_files:
        src = os.path.join(LOCAL_CODES_DIR, filename)
        dst = os.path.join(repo_codes_dir, filename)
        shutil.copy2(src, dst)
    return json_files


def push_codes() -> tuple:
    """
    将本地 codes/ 目录推送到 GitCode 的 activation 分支
    Returns: (success, message)
    """
    if not REMOTE_URL_WITH_TOKEN:
        return False, "未配置远程仓库 URL，请检查 remote_config.py"

    try:
        if not os.path.exists(os.path.join(REPO_PATH, '.git')):
            return False, f"未找到 Git 仓库: {REPO_PATH}"

        repo = Repo(REPO_PATH)

        # 复制文件到仓库
        json_files = _copy_codes_to_repo()
        if not json_files:
            return False, "本地 codes 目录为空，没有可推送的文件"

        # 确保 activation 分支存在
        if not _ensure_activation_branch(repo):
            return False, "无法创建 activation 分支"

        # 切换到 activation 分支（通过 HEAD）
        repo.refs.set_symbolic_ref(b'HEAD', f'refs/heads/{BRANCH_NAME}'.encode())

        # 添加文件
        for filename in json_files:
            filepath = os.path.join(CODES_RELATIVE_DIR, filename)
            porcelain.add(REPO_PATH, filepath)

        # 提交
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        commit_msg = f"[DevToolkit] 更新激活码 ({timestamp})"
        porcelain.commit(REPO_PATH, message=commit_msg)

        # 推送（传路径字符串 + 带 token 的 remote_url + refspec 字符串）
        refspec = f'refs/heads/{BRANCH_NAME}:refs/heads/{BRANCH_NAME}'
        porcelain.push(REPO_PATH, REMOTE_URL_WITH_TOKEN, refspec)

        return True, f"推送成功！已推送 {len(json_files)} 个激活码文件到 activation 分支"

    except Exception as e:
        return False, f"推送失败: {str(e)}"


def pull_codes() -> tuple:
    """
    从 GitCode 的 activation 分支拉取 codes/ 目录的内容
    Returns: (success, message)
    """
    if not REMOTE_URL_WITH_TOKEN:
        return False, "未配置远程仓库 URL，请检查 remote_config.py"

    try:
        if not os.path.exists(os.path.join(REPO_PATH, '.git')):
            return False, f"未找到 Git 仓库: {REPO_PATH}"

        repo = Repo(REPO_PATH)

        # 使用 dulwich client fetch（不带 refspecs）
        client, path = get_transport_and_path(REMOTE_URL_WITH_TOKEN)
        remote_refs = client.fetch(path, repo)

        # 在返回的 refs 中找到 activation 分支
        activation_sha = None
        for ref, sha in remote_refs.items():
            ref_str = ref.decode() if isinstance(ref, bytes) else ref
            if ref_str == f'refs/heads/{BRANCH_NAME}':
                activation_sha = sha
                break

        if activation_sha is None:
            return False, f"远程不存在 {BRANCH_NAME} 分支"

        # 保存到本地远程引用（便于后续读取）
        repo.refs[f'refs/remotes/origin/{BRANCH_NAME}'.encode()] = activation_sha

        # 读取 activation 分支的 tree
        try:
            commit = repo.object_store[activation_sha]
            tree = repo.object_store[commit.tree]
        except Exception:
            return False, "无法读取 activation 分支的内容"

        # 确保本地 codes 目录存在
        os.makedirs(LOCAL_CODES_DIR, exist_ok=True)

        pulled_count = 0

        # 递归查找 dev_toolkit/codes/ 下的 .json 文件
        def _walk_tree(tree_obj, target_path_parts, current_depth=0):
            """递归遍历 tree，找到目标路径下的文件"""
            nonlocal pulled_count
            for entry in tree_obj.items():
                name = entry.path.decode() if isinstance(entry.path, bytes) else entry.path
                mode = entry.mode
                sha = entry.sha

                if current_depth < len(target_path_parts):
                    if name == target_path_parts[current_depth]:
                        sub_tree = repo.object_store[sha]
                        _walk_tree(sub_tree, target_path_parts, current_depth + 1)
                elif current_depth == len(target_path_parts):
                    if name.endswith('.json'):
                        try:
                            blob = repo.object_store[sha]
                            content = blob.data.decode('utf-8')
                            filepath = os.path.join(LOCAL_CODES_DIR, name)
                            with open(filepath, 'w', encoding='utf-8') as f:
                                f.write(content)
                            pulled_count += 1
                        except Exception:
                            continue

        _walk_tree(tree, ['dev_toolkit', 'codes'])

        if pulled_count == 0:
            return True, "拉取成功，但 activation 分支上没有找到 codes 文件"

        return True, f"拉取成功！从 activation 分支获取了 {pulled_count} 个激活码文件"

    except Exception as e:
        return False, f"拉取失败: {str(e)}"
