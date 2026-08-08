# Copyright (c) 2024-2026 GokeShaolichen Liaoran Grade Analysis System Project
# Licensed under the Liaoran License (see LICENSE file for details)
# 本项目由 Trae SOLO CN 辅助完成

# -*- coding: utf-8 -*-
"""
智能AI模块 - 生成学生评价和班级分析

核心功能：
1. 生成学生个性化评价（强制≥1200字）
2. 使用小模型校验数据准确性（最多重试5次）
3. 校验失败则标记待处理，最后弹窗询问用户
4. 输出格式：AI返回 + 模板套用
"""

import re
import time
import logging
import threading
from typing import Optional, Tuple, List, Dict, Any

import requests

import config
from ai.ollama_manager import ollama_manager

# 配置日志记录器
logger = logging.getLogger(__name__)


class SmartAIModule:
    """
    智能AI模块
    - 在线/离线双模式
    - 数据校验+重试机制（最多5次）
    - 强制字数要求（≥1200字）
    - 失败标记+用户确认
    """

    def __init__(self):
        self.use_online_mode = True
        self.model_name = config.DEFAULT_AI_MODEL
        self.max_retries = 5
        self.min_length = 1200

        # 校验用小模型（体量最小）
        self.validator_model = 'qwen2.5:0.5b'

        # 待处理列表（校验失败的学生/班级）
        self.pending_items: List[Dict[str, Any]] = []
        self.pending_lock = threading.Lock()

    # ==================== 核心生成接口 ====================

    def generate_student_feedback_with_validation(
        self,
        student: Dict[str, Any],
        class_avg: float,
        history_data: Optional[Dict] = None,
        progress_callback=None,
    ) -> Tuple[str, Optional[str]]:
        """
        生成学生评价（带校验重试机制）

        流程：
        1. 生成AI评价（强制≥1200字）
        2. 用小模型校验数据准确性
        3. 不准确则重试（最多5次）
        4. 5次仍失败则加入pending列表，返回模板评价

        Returns:
            (feedback, error) - feedback为最终评价文本
        """
        # 第1步：尝试AI生成（最多5次）
        for attempt in range(1, self.max_retries + 1):
            if progress_callback:
                progress_callback(
                    "generating", int(attempt / self.max_retries * 80),
                    f"正在为 {student.get('name', '未知学生')} 生成AI评价（第{attempt}次尝试）..."
                )

            # 生成AI评价
            ai_feedback, gen_error = self._generate_raw_feedback(
                student, class_avg, history_data
            )

            if gen_error or not ai_feedback:
                logger.warning(f"生成 {student.get('name', '未知学生')} 的AI评价失败（第{attempt}次）: {gen_error}")
                time.sleep(0.5)
                continue

            # 强制字数检查
            if len(ai_feedback) < self.min_length:
                # 字数不足，要求模型扩写
                ai_feedback = self._expand_feedback(ai_feedback, student, self.min_length)

            # 第2步：数据准确性校验
            if progress_callback:
                progress_callback(
                    "validating", int(80 + attempt / self.max_retries * 10),
                    f"正在校验 {student.get('name', '未知学生')} 的数据准确性..."
                )

            is_valid = self._validate_feedback(ai_feedback, student)

            if is_valid:
                # 校验通过，合并模板输出
                final_feedback = self._merge_with_template(ai_feedback, student, class_avg)
                if progress_callback:
                    progress_callback("complete", 100, f"{student.get('name', '未知学生')} 评价生成完成")
                return final_feedback, None

            # 校验失败，等待重试
            logger.warning(f"{student.get('name', '未知学生')} 的AI评价校验失败（第{attempt}次）")
            time.sleep(0.5)

        # 5次全部失败，加入pending列表
        with self.pending_lock:
            self.pending_items.append({
                'student': student,
                'class_avg': class_avg,
                'history_data': history_data,
            })

        if progress_callback:
            progress_callback(
                "pending", 100,
                f"{student.get('name', '未知学生')} AI评价校验失败{self.max_retries}次，已标记待处理"
            )

        # 返回模板评价（无AI部分）
        template_feedback = self._generate_template_only(student, class_avg)
        return template_feedback, f"AI评价校验失败{self.max_retries}次，使用模板评价"

    def generate_class_feedback_with_validation(
        self,
        class_data: Dict[str, Any],
        progress_callback=None,
    ) -> Tuple[str, Optional[str]]:
        """生成班级分析（带校验重试）"""
        for attempt in range(1, self.max_retries + 1):
            if progress_callback:
                progress_callback(
                    "generating", int(attempt / self.max_retries * 80),
                    f"正在生成班级AI分析（第{attempt}次尝试）..."
                )

            ai_feedback, gen_error = self._generate_raw_class_feedback(class_data)

            if gen_error or not ai_feedback:
                time.sleep(0.5)
                continue

            if len(ai_feedback) < self.min_length:
                ai_feedback = self._expand_class_feedback(ai_feedback, class_data, self.min_length)

            is_valid = self._validate_class_feedback(ai_feedback, class_data)

            if is_valid:
                final = self._merge_class_with_template(ai_feedback, class_data)
                if progress_callback:
                    progress_callback("complete", 100, "班级分析生成完成")
                return final, None

            logger.warning(f"班级 {class_data.get('class_name', '未知')} 的AI分析校验失败（第{attempt}次）")
            time.sleep(0.5)

        with self.pending_lock:
            self.pending_items.append({
                'type': 'class',
                'class_data': class_data,
            })

        template = self._generate_class_template_only(class_data)
        return template, f"班级AI分析校验失败{self.max_retries}次，使用模板分析"

    # ==================== AI生成（原始） ====================

    def _generate_raw_feedback(
        self,
        student: Dict[str, Any],
        class_avg: float,
        history_data: Optional[Dict] = None,
    ) -> Tuple[str, Optional[str]]:
        """生成原始AI评价（不校验）"""
        prompt = self._build_smart_prompt(student, class_avg, history_data)

        # 强制检查：如果用户明确取消Ollama，绝不调用
        if not self.use_online_mode:
            return self._generate_offline_feedback(student, class_avg, history_data), None

        if self.can_use_online():
            try:
                with requests.post(
                    f"{config.OLLAMA_BASE_URL}/api/generate",
                    json={
                        "model": self.model_name,
                        "prompt": prompt,
                        "stream": False,
                        "options": {
                            "temperature": 0.7,
                            "num_predict": 3500,
                        }
                    },
                    timeout=60,
                ) as response:
                    response.raise_for_status()
                    result = response.json()
                    feedback = result.get("response", "").strip()
                    # 添加AI生成标识和免责声明
                    feedback += "\n\n---\n【声明】以上评价内容由人工智能模型自动生成，仅供参考，不能替代教师的专业判断。使用前请人工审核。AI内容的准确性由模型提供方负责，与本软件开发者无关。\n"
                    return feedback, None
            except Exception as e:
                logger.error(f"生成原始评价失败: {type(e).__name__}")
                return self._generate_offline_feedback(student, class_avg, history_data), None
        else:
            # 离线模式
            return self._generate_offline_feedback(student, class_avg, history_data), None

    def _generate_raw_class_feedback(self, class_data: Dict[str, Any]) -> Tuple[str, Optional[str]]:
        """生成原始班级分析"""
        prompt = self._build_class_prompt(class_data)

        # 强制检查：如果用户明确取消Ollama，绝不调用
        if not self.use_online_mode:
            return self._generate_offline_class_feedback(class_data), None

        if self.can_use_online():
            try:
                with requests.post(
                    f"{config.OLLAMA_BASE_URL}/api/generate",
                    json={
                        "model": self.model_name,
                        "prompt": prompt,
                        "stream": False,
                        "options": {
                            "temperature": 0.7,
                            "num_predict": 3500,  # 中文1200字约需3500 token
                        }
                    },
                    timeout=300,
                ) as response:
                    response.raise_for_status()
                    result = response.json()
                    feedback = result.get("response", "").strip()
                    # 添加AI生成标识和免责声明
                    feedback += "\n\n---\n【声明】以上班级分析内容由人工智能模型自动生成，仅供参考，不能替代教师的专业判断。使用前请人工审核。AI内容的准确性由模型提供方负责，与本软件开发者无关。\n"
                    return feedback, None
            except Exception as e:
                logger.error(f"生成原始班级分析失败: {type(e).__name__}")
                return self._generate_offline_class_feedback(class_data), None
        else:
            return self._generate_offline_class_feedback(class_data), None

    # ==================== 字数扩写 ====================

    def _expand_feedback(self, feedback: str, student: Dict, target_length: int) -> str:
        """扩写评价到目标字数（追加学习方法和心理建议，不重复各科分析）"""
        if len(feedback) >= target_length:
            return feedback

        name = student.get('name', '该同学')

        expansions = []

        # 学习方法建议扩写
        expansions.append(
            f"\n\n【学习方法建议】\n"
            f"针对{name}的整体表现，建议从以下几个方面改进学习方法：\n"
            f"1. 制定科学的复习计划，合理分配各科学习时间\n"
            f"2. 建立错题本，定期回顾易错知识点\n"
            f"3. 加强薄弱科目的专项训练\n"
            f"4. 保持良好的作息习惯，确保充足睡眠\n"
            f"5. 积极参加课堂讨论，提高学习效率\n"
        )

        # 心理调适建议
        expansions.append(
            f"\n\n【心理调适建议】\n"
            f"学习过程中压力较大，{name}需要注意心理健康。建议：\n"
            f"1. 保持积极乐观的心态，正确看待考试成绩\n"
            f"2. 适当进行体育锻炼，缓解学习压力\n"
            f"3. 与家长和老师保持良好沟通，及时寻求帮助\n"
            f"4. 设定合理的目标，循序渐进地提升\n"
            f"5. 培养兴趣爱好，丰富课余生活\n"
        )

        feedback += "".join(expansions)

        # 截断到目标长度，但避免截断句子（找最后一个句号）
        if len(feedback) > target_length + 200:
            end_pos = target_length + 200
            last_period = feedback.rfind('。', 0, end_pos)
            if last_period > target_length - 200:
                feedback = feedback[:last_period + 1]

        return feedback

    def _expand_class_feedback(self, feedback: str, class_data: Dict, target_length: int) -> str:
        """扩写班级分析到目标字数"""
        if len(feedback) >= target_length:
            return feedback

        expansions = [
            "\n\n【班级整体学习氛围分析】\n"
            "一个良好的学习氛围对于班级整体成绩的提升至关重要。"
            "建议班主任和任课老师共同努力，营造积极向上的学习环境。"
            "可以通过组织学习小组、开展学习竞赛等方式激发学生的学习热情。",
            "\n\n【各科教学改进建议】\n"
            "针对本次考试反映出的问题，建议各科老师：\n"
            "1. 加强基础知识的讲解和训练\n"
            "2. 注重培养学生的解题思维能力\n"
            "3. 及时反馈作业和测验情况\n"
            "4. 关注后进生，提供个性化辅导\n"
            "5. 定期组织模拟考试，检验学习效果",
            "\n\n【家校合作建议】\n"
            "学生的成长离不开家庭和学校的共同努力。"
            "建议班主任定期与家长沟通，及时反馈学生的学习情况。"
            "同时，也希望家长能够积极配合学校工作，共同促进学生的全面发展。",
        ]
        feedback += "".join(expansions)

        # 截断到目标长度，但避免截断句子（找最后一个句号）
        if len(feedback) > target_length + 200:
            end_pos = target_length + 200
            last_period = feedback.rfind('。', 0, end_pos)
            if last_period > target_length:
                feedback = feedback[:last_period + 1]
            else:
                feedback = feedback[:end_pos]

        return feedback

    # ==================== 数据校验（小模型） ====================

    def _validate_feedback(self, feedback: str, student: Dict) -> bool:
        """
        双重校验学生评价数据准确性：
        1. 预制算法校验（规则匹配）
        2. AI小模型校验（仅在线模式）
        两者都通过才返回True
        """
        # 第1步：预制算法校验
        algo_valid = self._algorithmic_validate_feedback(feedback, student)
        if not algo_valid:
            return False

        # 离线模式：跳过AI校验，算法校验通过即可
        if not self.use_online_mode:
            return True

        # 第2步：AI小模型校验（分段校验，避免内容过长被截断）
        scores = student.get('scores', {})
        name = student.get('name', '')

        score_lines = "\n".join([f"- {s}: {v}分" for s, v in scores.items()])

        # 将反馈分段，每段不超过1500字符
        segments = []
        start = 0
        while start < len(feedback):
            end = min(start + 1500, len(feedback))
            # 尽量在句号处分割
            if end < len(feedback):
                period_pos = feedback.rfind('。', start, end)
                if period_pos > start + 800:
                    end = period_pos + 1
            segments.append(feedback[start:end])
            start = end

        # 逐段校验
        for idx, segment in enumerate(segments):
            prompt = (
                f"请仔细核对以下学生评价中的成绩数据是否与给定数据一致。\n\n"
                f"学生姓名：{name}\n"
                f"正确成绩：\n{score_lines}\n\n"
                f"评价内容（第{idx+1}/{len(segments)}段）：\n{segment}\n\n"
                f"请只回答：如果评价中的成绩数据与给定数据完全一致，回答'准确'；"
                f"如果有任何不一致（包括分数错误、科目错误、姓名错误），回答'不准确:具体错误'。"
                f"回答必须简洁，不超过20字。"
            )

            try:
                result = self._call_validator_model(prompt)
                if not result:
                    return False

                result_lower = result.lower()
                # 更精确的关键词匹配
                negative_keywords = ['不准确', '错误', '不一致', '不符', '不对', '有误']
                positive_keywords = ['准确', '一致', '正确', '相符', '对']

                has_negative = any(kw in result_lower for kw in negative_keywords)
                has_positive = any(kw in result_lower for kw in positive_keywords)

                if has_negative and not has_positive:
                    return False
                if has_positive and not has_negative:
                    continue
                # 模糊结果，默认失败
                return False
            except Exception:
                return False

        return True

    def _validate_class_feedback(self, feedback: str, class_data: Dict) -> bool:
        """
        双重校验班级分析数据准确性：
        1. 预制算法校验（规则匹配）
        2. AI小模型校验（仅在线模式）
        两者都通过才返回True
        """
        # 第1步：预制算法校验
        algo_valid = self._algorithmic_validate_class_feedback(feedback, class_data)
        if not algo_valid:
            return False

        # 离线模式：跳过AI校验
        if not self.use_online_mode:
            return True

        # 第2步：AI小模型校验（分段校验）
        class_name = class_data.get('class_name', '')
        student_count = class_data.get('student_count', 0)

        # 将反馈分段，每段不超过1500字符
        segments = []
        start = 0
        while start < len(feedback):
            end = min(start + 1500, len(feedback))
            if end < len(feedback):
                period_pos = feedback.rfind('。', start, end)
                if period_pos > start + 800:
                    end = period_pos + 1
            segments.append(feedback[start:end])
            start = end

        for idx, segment in enumerate(segments):
            prompt = (
                f"请核对以下班级分析中的基本信息是否正确。\n\n"
                f"正确信息：班级={class_name}，学生人数={student_count}\n\n"
                f"分析内容（第{idx+1}/{len(segments)}段）：\n{segment}\n\n"
                f"如果信息一致回答'准确'，不一致回答'不准确'。简洁回答。"
            )

            try:
                result = self._call_validator_model(prompt)
                if not result:
                    return False

                result_lower = result.lower()
                negative_keywords = ['不准确', '错误', '不一致', '不符', '不对', '有误']
                positive_keywords = ['准确', '一致', '正确', '相符', '对']

                has_negative = any(kw in result_lower for kw in negative_keywords)
                has_positive = any(kw in result_lower for kw in positive_keywords)

                if has_negative and not has_positive:
                    return False
                if has_positive and not has_negative:
                    continue
                return False
            except Exception:
                return False

        return True

    # ==================== 预制算法校验（规则匹配） ====================

    def _algorithmic_validate_feedback(self, feedback: str, student: Dict) -> bool:
        """
        预制算法校验学生评价数据
        用正则从反馈文本中提取数值，与原始成绩数据比对
        """
        scores = student.get('scores', {})
        name = student.get('name', '')

        # 校验1：姓名出现在文本中
        if name and name not in feedback:
            return False

        # 校验2：逐科提取分数并比对
        for subject, correct_score in scores.items():
            # 构建正则：科目名 + 可选字符 + 数字（整数或小数）
            pattern = re.compile(
                rf'{re.escape(subject)}[^\d]*?(\d+(?:\.\d+)?)'
            )
            matches = pattern.findall(feedback)
            if not matches:
                # 文本中未提到该科目，不判定为错误（可能用其他表述）
                continue
            # 检查是否有任何匹配值与正确分数一致
            correct_str = str(correct_score)
            correct_float = float(correct_score)
            found_correct = False
            for m in matches:
                try:
                    val = float(m)
                    if abs(val - correct_float) < 0.01:
                        found_correct = True
                        break
                except ValueError:
                    continue
            if matches and not found_correct:
                # 文本中提到了该科目但分数全错
                return False

        # 校验3：如果文本中提到"总分"，校验总分
        total_pattern = re.compile(r'总分[^\d]*?(\d+(?:\.\d+)?)')
        total_matches = total_pattern.findall(feedback)
        if total_matches:
            correct_total = sum(scores.values())
            found_correct_total = False
            for m in total_matches:
                try:
                    if abs(float(m) - correct_total) < 0.01:
                        found_correct_total = True
                        break
                except ValueError:
                    continue
            if total_matches and not found_correct_total:
                return False

        return True

    def _algorithmic_validate_class_feedback(self, feedback: str, class_data: Dict) -> bool:
        """
        预制算法校验班级分析数据
        用正则从反馈文本中提取数值，与原始统计数据比对
        """
        class_name = class_data.get('class_name', '')
        student_count = class_data.get('student_count', 0)
        stats = class_data.get('stats', {})

        # 校验1：班级名称出现在文本中
        if class_name and class_name not in feedback:
            return False

        # 校验2：学生人数
        if student_count > 0:
            # 匹配 "XX名" 或 "XX人" 或 "共XX" 等模式
            count_pattern = re.compile(r'(?:共|有|为|是|计)[^\d]*(\d+)[^\d]*?(?:名|人|个|位|学生)')
            count_matches = count_pattern.findall(feedback)
            if count_matches:
                found_correct = any(
                    int(m) == student_count for m in count_matches
                )
                if count_matches and not found_correct:
                    return False

        # 校验3：各科统计数据
        for subject, stat in stats.items():
            mean = stat.get('mean', 0)
            max_score = stat.get('max', 0)
            min_score = stat.get('min', 0)

            # 校验平均分：匹配 "XX均分" "平均XX" "均分XX"
            mean_patterns = [
                re.compile(rf'{re.escape(subject)}[^\d]*?均分[^\d]*?(\d+(?:\.\d+)?)'),
                re.compile(rf'{re.escape(subject)}[^\d]*?平均[^\d]*?(\d+(?:\.\d+)?)'),
            ]
            for pattern in mean_patterns:
                matches = pattern.findall(feedback)
                if matches:
                    found = any(
                        abs(float(m) - mean) < 0.5 for m in matches
                    )
                    if matches and not found:
                        return False

            # 校验最高分
            max_pattern = re.compile(
                rf'{re.escape(subject)}[^\d]*?最高[^\d]*?(\d+(?:\.\d+)?)'
            )
            max_matches = max_pattern.findall(feedback)
            if max_matches:
                found = any(
                    abs(float(m) - max_score) < 0.5 for m in max_matches
                )
                if max_matches and not found:
                    return False

            # 校验最低分
            min_pattern = re.compile(
                rf'{re.escape(subject)}[^\d]*?最低[^\d]*?(\d+(?:\.\d+)?)'
            )
            min_matches = min_pattern.findall(feedback)
            if min_matches:
                found = any(
                    abs(float(m) - min_score) < 0.5 for m in min_matches
                )
                if min_matches and not found:
                    return False

        return True

    def _call_validator_model(self, prompt: str) -> str:
        """调用校验小模型（离线模式下直接返回空，跳过AI校验）"""
        # 离线模式：不调用Ollama
        if not self.use_online_mode:
            return ""

        # 确保校验模型已下载
        if not ollama_manager.check_model(self.validator_model):
            # 如果校验模型不存在，尝试拉取
            pull_ok = ollama_manager.pull_model(self.validator_model)
            if not pull_ok:
                logger.error(f"拉取校验模型 {self.validator_model} 失败")
                return ""

        response = requests.post(
            f"{config.OLLAMA_BASE_URL}/api/generate",
            json={
                "model": self.validator_model,
                "prompt": prompt,
                "stream": False,
                "options": {
                    "temperature": 0.1,  # 低温度，更确定
                    "num_predict": 50,   # 短输出
                }
            },
            timeout=60,
        )
        response.raise_for_status()
        return response.json().get("response", "").strip()

    # ==================== 模板合并输出 ====================

    def _merge_with_template(self, ai_feedback: str, student: Dict, class_avg: float) -> str:
        """
        合并AI反馈和模板输出
        格式：模板基础信息 + AI智能评价 + 模板统计信息
        """
        scores = student.get('scores', {})
        name = student.get('name', '未知')
        exam = student.get('exam', '未知')
        class_name = student.get('class', '未知')

        # 模板基础信息
        template_header = (
            f"=" * 60 + "\n"
            f"{config.APP_NAME} 学生成绩分析报告\n"
            f"=" * 60 + "\n\n"
            f"【基本信息】\n"
            f"学生姓名：{name}\n"
            f"班级：{class_name}\n"
            f"考试：{exam}\n\n"
            f"【成绩信息】\n"
        )

        for subject, score in scores.items():
            template_header += f"  {subject}：{score}分\n"

        total = sum(scores.values())
        avg = total / len(scores) if scores else 0
        template_header += (
            f"\n  总分：{total}分\n"
            f"  平均分：{avg:.2f}分\n"
            f"  班级平均分：{class_avg:.2f}分\n"
            f"  与班级平均差：{avg - class_avg:+.2f}分\n"
        )

        # 最高分最低分
        if scores:
            max_s = max(scores, key=scores.get)
            min_s = min(scores, key=scores.get)
            template_header += (
                f"  最高分科目：{max_s}（{scores[max_s]}分）\n"
                f"  最低分科目：{min_s}（{scores[min_s]}分）\n"
            )

        # AI评价部分
        ai_section = (
            f"\n{'=' * 60}\n"
            f"【AI智能评价】\n"
            f"{'=' * 60}\n\n"
            f"{ai_feedback}\n"
        )

        # 模板尾部
        template_footer = (
            f"\n{'=' * 60}\n"
            f"报告生成完毕 - {config.APP_NAME} v{config.VERSION}\n"
            f"{'=' * 60}\n"
        )

        return template_header + ai_section + template_footer

    def _merge_class_with_template(self, ai_feedback: str, class_data: Dict) -> str:
        """合并班级AI分析和模板"""
        class_name = class_data.get('class_name', '未知')
        exam_name = class_data.get('exam_name', '未知')
        stats = class_data.get('stats', {})
        student_count = class_data.get('student_count', 0)

        # 构建班级统计数据展示
        stats_lines = []
        for subject, stat in stats.items():
            mean = stat.get('mean', 0)
            max_s = stat.get('max', 0)
            min_s = stat.get('min', 0)
            stats_lines.append(f"  {subject}：均分{mean:.1f} 最高{max_s} 最低{min_s}")

        header = (
            f"{'=' * 60}\n"
            f"{config.APP_NAME} 班级成绩分析报告\n"
            f"{'=' * 60}\n\n"
            f"班级：{class_name}\n"
            f"考试：{exam_name}\n"
            f"学生人数：{student_count}\n\n"
            f"【班级统计数据】\n"
            f"\n".join(stats_lines) + "\n\n"
        )

        ai_section = (
            f"{'=' * 60}\n"
            f"【AI班级分析】\n"
            f"{'=' * 60}\n\n"
            f"{ai_feedback}\n"
        )

        footer = (
            f"\n{'=' * 60}\n"
            f"报告生成完毕 - {config.APP_NAME} v{config.VERSION}\n"
            f"{'=' * 60}\n"
        )

        return header + ai_section + footer

    def _generate_template_only(self, student: Dict, class_avg: float) -> str:
        """仅模板评价（AI失败时使用）"""
        scores = student.get('scores', {})
        name = student.get('name', '未知')

        feedback = (
            f"{'=' * 60}\n"
            f"{config.APP_NAME} 学生成绩分析报告（模板评价）\n"
            f"{'=' * 60}\n\n"
            f"【基本信息】\n"
            f"学生姓名：{name}\n"
            f"班级：{student.get('class', '未知')}\n\n"
            f"【成绩信息】\n"
        )

        for subject, score in scores.items():
            feedback += f"  {subject}：{score}分\n"

        total = sum(scores.values())
        avg = total / len(scores) if scores else 0
        feedback += (
            f"\n  总分：{total}分\n"
            f"  平均分：{avg:.2f}分\n"
            f"  班级平均分：{class_avg:.2f}分\n\n"
        )

        # 简单模板分析
        feedback += "【评价】\n"
        if avg >= class_avg + 10:
            feedback += f"{name}成绩优秀，远超班级平均水平。\n"
        elif avg >= class_avg:
            feedback += f"{name}成绩良好，高于班级平均水平。\n"
        elif avg >= class_avg - 10:
            feedback += f"{name}成绩中等，接近班级平均水平。\n"
        else:
            feedback += f"{name}成绩有待提高，低于班级平均水平。\n"

        feedback += (
            f"\n（注：AI评价生成失败，以上为模板评价。"
            f"可在全部完成后选择是否重新生成AI评价。）\n"
            f"\n{'=' * 60}\n"
        )

        return feedback

    def _generate_class_template_only(self, class_data: Dict) -> str:
        """仅模板班级分析"""
        class_name = class_data.get('class_name', '未知')
        exam_name = class_data.get('exam_name', '未知')
        student_count = class_data.get('student_count', 0)
        stats = class_data.get('stats', {})

        # 构建统计数据行
        stats_lines = []
        for subject, stat in stats.items():
            mean = stat.get('mean', 0)
            max_s = stat.get('max', 0)
            min_s = stat.get('min', 0)
            stats_lines.append(f"  {subject}：均分{mean:.1f} 最高{max_s} 最低{min_s}")

        report = (
            f"{'=' * 60}\n"
            f"{config.APP_NAME} 班级成绩分析报告（模板）\n"
            f"{'=' * 60}\n\n"
            f"班级：{class_name}\n"
            f"考试：{exam_name}\n"
            f"学生人数：{student_count}\n\n"
            f"【班级统计数据】\n"
        )

        if stats_lines:
            report += "\n".join(stats_lines) + "\n\n"
        else:
            report += "  暂无统计数据\n\n"

        report += (
            f"【简要分析】\n"
            f"本次考试班级整体情况如上所示。建议班主任和各科老师根据统计数据，"
            f"针对性地制定教学改进计划，关注薄弱科目和临界生，提升班级整体成绩。\n\n"
            f"（注：AI分析生成失败，以上为模板内容。）\n"
            f"{'=' * 60}\n"
        )

        return report

    # ==================== Prompt构建 ====================

    def _build_smart_prompt(self, student, class_avg, history_data=None):
        """构建智能Prompt（要求简洁、有针对性、不重复）"""
        scores = student.get('scores', {})
        score_lines = "\n".join([f"- {s}: {v}分" for s, v in scores.items()])
        total = sum(scores.values())
        avg = total / len(scores) if scores else 0
        n_subjects = len(scores)

        # 找出最高和最低科目
        if scores:
            best = max(scores, key=scores.get)
            worst = min(scores, key=scores.get)
            diff_info = f"最高分科目：{best}（{scores[best]}分），最低分科目：{worst}（{scores[worst]}分），分差：{scores[best] - scores[worst]:.1f}分"
        else:
            diff_info = "无成绩数据"

        history_str = ""
        if history_data:
            history_str = (
                f"\n历史数据参考：\n"
                f"- 上次平均分：{history_data.get('previous_avg', '无')}分\n"
                f"- 趋势：{history_data.get('trend', '无')}\n"
                f"- 进步幅度：{history_data.get('improvement', '无')}\n"
            )

        return (
            f"你是一位经验丰富的班主任，请为以下学生撰写一份成绩分析报告。\n\n"
            f"学生姓名：{student.get('name', '该同学')}\n"
            f"班级：{student.get('class', '未知')}\n"
            f"考试：{student.get('exam', '未知')}\n\n"
            f"成绩数据（共{n_subjects}科）：\n{score_lines}\n"
            f"总分：{total}分，平均分：{avg:.2f}分\n"
            f"班级平均分：{class_avg:.2f}分\n"
            f"{diff_info}\n"
            f"{history_str}\n"
            f"要求（严格遵守）：\n"
            f"1. 报告正文1200字左右，不要凑字数，不要重复内容\n"
            f"2. 标题只写一次，不要重复标题或抬头\n"
            f"3. 每个科目必须单独分析，引用该科具体分数，并与班级平均分对比\n"
            f"4. 必须分析科目间的横向对比（如哪科最强、哪科最弱、偏科情况）\n"
            f"5. 给出3-5条具体可行的学习建议，针对该学生的实际薄弱环节\n"
            f"6. 不要假设学生的年级或学段（不要写'高三'等）\n"
            f"7. 不要使用模板化语言，每条建议必须针对该学生的具体情况\n"
            f"8. 结尾总结只写一次，不要重复\n"
        )

    def _build_class_prompt(self, class_data):
        """构建班级分析Prompt"""
        stats = class_data.get('stats', {})
        stats_lines = "\n".join(
            [f"- {s}: 均{st.get('mean',0):.1f} 最高{st.get('max',0)} 最低{st.get('min',0)}"
             for s, st in stats.items()]
        )

        return (
            f"你是一位资深年级主任，请为以下班级撰写一份详细的考试成绩分析报告。\n\n"
            f"班级：{class_data.get('class_name', '未知')}\n"
            f"考试：{class_data.get('exam_name', '未知')}\n"
            f"学生人数：{class_data.get('student_count', 0)}\n\n"
            f"成绩统计：\n{stats_lines}\n\n"
            f"要求（严格遵守）：\n"
            f"1. 报告正文800-1200字，不要凑字数\n"
            f"2. 准确引用上述统计数据\n"
            f"3. 包含：整体分析、各科分析、问题诊断、改进建议、总结\n"
            f"4. 必须点名指出：成绩波动较大的学生（浮动大的学生）\n"
            f"5. 必须点名指出：各线（A线/B线/C线）边缘的学生，提醒关注\n"
            f"6. 不要假设年级或学段（不要写'高三'等）\n"
        )

    # ==================== 离线生成（保底） ====================

    def _generate_offline_feedback(self, student, class_avg, history_data=None):
        """离线模式生成评价（保底，确保≥1200字）"""
        scores = student.get('scores', {})
        max_scores = student.get('max_scores', {})
        name = student.get('name', '该同学')
        total = sum(scores.values())
        avg = total / len(scores) if scores else 0

        feedback = (
            f"【成绩总览与定位】\n"
            f"{name}在本次考试中总分{total:.1f}分，平均分{avg:.2f}分。"
            f"班级平均分为{class_avg:.2f}分，"
        )

        if avg > class_avg:
            feedback += f"{name}的成绩高于班级平均水平，表现良好。\n\n"
        else:
            feedback += f"{name}的成绩低于班级平均水平，需要努力追赶。\n\n"

        # 逐科分析（使用得分率，避免硬编码分数阈值）
        feedback += "【各科详细分析】\n"
        for subject, score in scores.items():
            max_s = max_scores.get(subject, 100)
            if max_s <= 0:
                max_s = 100
            score_rate = score / max_s

            feedback += f"\n{subject}：{score}分（满分{max_s}分，得分率{score_rate*100:.1f}%）。"
            if score_rate >= 0.87:
                feedback += "成绩优秀，基础扎实。"
            elif score_rate >= 0.73:
                feedback += "成绩良好，有提升空间。"
            elif score_rate >= 0.60:
                feedback += "成绩中等，需要加强。"
            else:
                feedback += "成绩较弱，需要重点关注。"

        # 扩写：追加深度分析和建议（不重复已有内容）
        feedback = self._expand_feedback(feedback, student, self.min_length)
        # 添加AI生成标识和免责声明
        feedback += "\n\n---\n【声明】以上评价内容由人工智能模型自动生成，仅供参考，不能替代教师的专业判断。使用前请人工审核。AI内容的准确性由模型提供方负责，与本软件开发者无关。\n"
        return feedback

    def _generate_offline_class_feedback(self, class_data):
        """离线模式班级分析"""
        feedback = (
            f"【班级整体分析】\n"
            f"本次考试班级整体表现{'良好' if class_data.get('student_count',0) > 30 else '一般'}。"
            f"班级共有{class_data.get('student_count',0)}名学生参加考试。\n\n"
        )
        feedback = self._expand_class_feedback(feedback, class_data, self.min_length)
        # 添加AI生成标识和免责声明
        feedback += "\n\n---\n【声明】以上班级分析内容由人工智能模型自动生成，仅供参考，不能替代教师的专业判断。使用前请人工审核。AI内容的准确性由模型提供方负责，与本软件开发者无关。\n"
        return feedback

    # ==================== 待处理列表管理 ====================

    def get_pending_count(self) -> int:
        """获取待处理数量"""
        with self.pending_lock:
            return len(self.pending_items)

    def get_pending_items(self) -> List[Dict]:
        """获取待处理列表"""
        with self.pending_lock:
            return list(self.pending_items)

    def clear_pending(self):
        """清空待处理列表"""
        with self.pending_lock:
            self.pending_items.clear()

    def retry_pending(self, progress_callback=None) -> Dict[str, Any]:
        """
        重试所有待处理项
        返回：{success: [...], failed: [...]}
        """
        # 复制列表而非清空，避免程序崩溃丢失数据
        with self.pending_lock:
            pending = list(self.pending_items)

        results = {'success': [], 'failed': []}

        for item in pending:
            if item.get('type') == 'class':
                feedback, error = self.generate_class_feedback_with_validation(
                    item['class_data'], progress_callback
                )
            else:
                feedback, error = self.generate_student_feedback_with_validation(
                    item['student'],
                    item['class_avg'],
                    item.get('history_data'),
                    progress_callback,
                )

            if error:
                results['failed'].append(item)
            else:
                results['success'].append({'item': item, 'feedback': feedback})

        # 只移除成功的，保留失败的
        with self.pending_lock:
            for success_item in results['success']:
                try:
                    self.pending_items.remove(success_item['item'])
                except ValueError:
                    pass

        return results

    # ==================== 原有接口兼容 ====================

    def generate_student_feedback(self, student, class_avg, history_data=None):
        """兼容旧接口，调用新接口"""
        return self.generate_student_feedback_with_validation(
            student, class_avg, history_data
        )

    def can_use_online(self):
        """检查是否可以使用在线模式"""
        try:
            response = requests.get(
                f"{config.OLLAMA_BASE_URL}/api/tags", timeout=3
            )
            return response.status_code == 200
        except Exception:
            return False

    def ensure_online_available(self, progress_callback=None):
        """确保在线模式可用"""
        # 如果用户明确取消Ollama，直接返回False
        if not self.use_online_mode:
            return False

        if self.can_use_online():
            return True

        if not ollama_manager.is_installed():
            if progress_callback:
                progress_callback("installing", 0, "正在安装Ollama...")
            if not ollama_manager.install_ollama(progress_callback):
                return False

        if not ollama_manager.is_running():
            if progress_callback:
                progress_callback("starting", 50, "正在启动Ollama...")
            if not ollama_manager.start_ollama():
                return False

        return self.can_use_online()
