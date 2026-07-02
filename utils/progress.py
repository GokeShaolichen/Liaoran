# Copyright (c) 2024-2026 GokeShaolichen Liaoran Grade Analysis System Project
# Licensed under the Liaoran License (see LICENSE file for details)
# 本项目由 Trae SOLO CN 辅助完成

# -*- coding: utf-8 -*-
"""
"""

import time
import threading
from datetime import datetime


class ProgressManager:
    """
    进度管理器 - 管理各种操作的进度条
    """
    
    def __init__(self):
        self.progress = 0
        self.status = ""
        self.is_running = False
        self.callback = None
    
    def set_callback(self, callback):
        """设置进度回调函数"""
        self.callback = callback
    
    def update(self, progress, status=""):
        """更新进度"""
        self.progress = min(max(progress, 0), 100)
        if status:
            self.status = status
        if self.callback:
            self.callback(self.progress, self.status)
    
    def start(self, status="处理中..."):
        """开始进度"""
        self.is_running = True
        self.progress = 0
        self.status = status
        if self.callback:
            self.callback(self.progress, self.status)
    
    def complete(self):
        """完成"""
        self.is_running = False
        self.progress = 100
        self.status = "完成"
        if self.callback:
            self.callback(self.progress, self.status)
    
    def reset(self):
        """重置"""
        self.is_running = False
        self.progress = 0
        self.status = ""


class TaskRunner:
    """
    任务运行器 - 在后台线程中执行任务并报告进度
    """
    
    def __init__(self, task_func, progress_callback=None, complete_callback=None):
        self.task_func = task_func
        self.progress_callback = progress_callback
        self.complete_callback = complete_callback
        self.thread = None
        self.result = None
        self.error = None
    
    def run(self, *args, **kwargs):
        """在后台线程中运行任务"""
        def target():
            try:
                # 包装任务函数以支持进度报告
                def progress_wrapper(progress, status=""):
                    if self.progress_callback:
                        self.progress_callback(progress, status)
                
                # 如果任务函数接受progress参数
                if 'progress_callback' in self.task_func.__code__.co_varnames:
                    self.result = self.task_func(*args, progress_callback=progress_wrapper, **kwargs)
                else:
                    # 简单包装
                    self.result = self.task_func(*args, **kwargs)
                    
                if self.complete_callback:
                    self.complete_callback(self.result, None)
            except Exception as e:
                self.error = e
                if self.complete_callback:
                    self.complete_callback(None, e)
        
        self.thread = threading.Thread(target=target)
        self.thread.daemon = True
        self.thread.start()
    
    def join(self, timeout=None):
        """等待任务完成"""
        if self.thread:
            self.thread.join(timeout)
    
    def is_alive(self):
        """检查任务是否还在运行"""
        return self.thread and self.thread.is_alive()


class AnimationManager:
    """
    动画管理器 - 提供各种动画效果
    """
    
    @staticmethod
    def fade_in(duration=0.3):
        """淡入动画"""
        # TODO: 未使用，需要重构 - 字典中有重复键
        return {"opacity": 0, "duration": duration, "opacity": 1}

    @staticmethod
    def fade_out(duration=0.3):
        """淡出动画"""
        # TODO: 未使用，需要重构 - 字典中有重复键
        return {"opacity": 1, "duration": duration, "opacity": 0}

    @staticmethod
    def slide_left(duration=0.3):
        """左滑动画"""
        # TODO: 未使用，需要重构 - 字典中有重复键
        return {"x": 1, "duration": duration, "x": 0}

    @staticmethod
    def slide_right(duration=0.3):
        """右滑动画"""
        # TODO: 未使用，需要重构 - 字典中有重复键
        return {"x": -1, "duration": duration, "x": 0}

    @staticmethod
    def bounce(duration=0.5):
        """弹跳动画"""
        # TODO: 未使用，需要重构 - 字典中有重复键
        return {"scale": 0.8, "duration": duration / 3, "scale": 1.1,
                "duration": duration / 3, "scale": 1, "duration": duration / 3}


class LoadingAnimation:
    """
    加载动画 - 简单的加载效果
    """
    
    def __init__(self):
        self.frames = ['⠋', '⠙', '⠹', '⠸', '⠼', '⠴', '⠦', '⠧', '⠇', '⠏']
        self.current_frame = 0
        self.is_running = False
    
    def next_frame(self):
        """获取下一帧"""
        frame = self.frames[self.current_frame]
        self.current_frame = (self.current_frame + 1) % len(self.frames)
        return frame
    
    def reset(self):
        """重置"""
        self.current_frame = 0


class ProgressBar:
    """
    进度条组件 - 用于终端显示
    """
    
    def __init__(self, total=100, width=50, prefix='进度', suffix='完成'):
        self.total = total
        self.width = width
        self.prefix = prefix
        self.suffix = suffix
        self.current = 0
    
    def update(self, current=None):
        """更新进度"""
        if current is not None:
            self.current = current
        else:
            self.current += 1
        
        percent = self.current / self.total
        filled = int(self.width * percent)
        bar = '█' * filled + '░' * (self.width - filled)
        
        print(f'\r{self.prefix} |{bar}| {percent*100:.1f}% {self.suffix}', end='', flush=True)
        
        if self.current >= self.total:
            print()  # 完成换行
    
    def reset(self):
        """重置"""
        self.current = 0


class Spinner:
    """
    旋转动画 - 用于终端显示
    """
    
    def __init__(self, message="加载中"):
        self.message = message
        self.frames = ['|', '/', '-', '\\']
        self.current = 0
        self.is_running = False
    
    def spin(self):
        """旋转一帧"""
        frame = self.frames[self.current]
        self.current = (self.current + 1) % len(self.frames)
        print(f'\r{self.message} {frame}', end='', flush=True)
    
    def stop(self):
        """停止"""
        self.is_running = False
        print(f'\r{self.message} 完成!', end='')
        print()
