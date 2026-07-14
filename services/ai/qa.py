"""
智能问答服务
使用中文问答模型对文章内容进行问答
"""

import logging
import os
import re
from typing import Dict, Optional, Tuple

import torch
from transformers import AutoModelForQuestionAnswering, AutoTokenizer

logger = logging.getLogger(__name__)


class QAService:
    """智能问答服务类"""

    # 问题类型关键词
    QUESTION_TYPES = {
        "谁": ["谁", "什么人", "哪位", "何人"],
        "什么": ["什么", "何物", "哪个", "哪些"],
        "何时": ["何时", "什么时候", "几时", "何年", "何月", "何日"],
        "何地": ["何地", "哪里", "什么地方", "何处", "在哪"],
        "为什么": ["为什么", "为何", "怎么会", "原因"],
        "如何": ["如何", "怎么", "怎样", "怎么样", "方法"],
    }

    def __init__(self):
        """初始化问答服务"""
        self.model_name = os.getenv(
            "AI_MODEL_QA", "uer/roberta-base-chinese-extractive-qa"
        )
        self.device = (
            "cuda"
            if torch.cuda.is_available() and os.getenv("USE_GPU", "True") == "True"
            else "cpu"
        )
        self.model = None
        self.tokenizer = None
        self.max_length = int(os.getenv("AI_MAX_LENGTH", "512"))
        self.min_confidence = float(os.getenv("AI_QA_MIN_CONFIDENCE", "0.5"))

        logger.info(f"QA服务初始化 - 模型: {self.model_name}, 设备: {self.device}")

    def load_model(self):
        """加载问答模型"""
        if self.model is not None:
            return

        try:
            logger.info(f"正在加载问答模型: {self.model_name}")

            # 加载tokenizer
            self.tokenizer = AutoTokenizer.from_pretrained(
                self.model_name, trust_remote_code=True
            )

            # 加载模型
            self.model = AutoModelForQuestionAnswering.from_pretrained(
                self.model_name, trust_remote_code=True
            )

            # 移动到设备
            self.model.to(self.device)
            self.model.eval()

            logger.info(f"问答模型加载成功，设备: {self.device}")

        except Exception as e:
            logger.error(f"加载问答模型失败: {e}")
            raise

    def validate_question(self, question: str) -> Tuple[bool, Optional[str]]:
        """
        验证问题类型

        Args:
            question: 用户问题

        Returns:
            (是否有效, 问题类型)
        """
        if not question or len(question.strip()) < 2:
            return False, None

        question = question.strip()

        # 检查是否包含问号
        if "?" not in question and "？" not in question:
            # 如果没有问号，检查是否以疑问词开头
            has_question_word = False
            question_type = None

            for q_type, keywords in self.QUESTION_TYPES.items():
                for keyword in keywords:
                    if question.startswith(keyword):
                        has_question_word = True
                        question_type = q_type
                        break
                if has_question_word:
                    break

            if not has_question_word:
                return False, None

            return True, question_type

        # 检查问题类型
        for q_type, keywords in self.QUESTION_TYPES.items():
            for keyword in keywords:
                if keyword in question:
                    return True, q_type

        # 包含问号但没有明确的疑问词，也认为是有效问题
        return True, "其他"

    def answer_question(
        self, question: str, context: str, max_answer_length: int = 100
    ) -> Dict:
        """
        回答问题

        Args:
            question: 用户问题
            context: 文章内容（上下文）
            max_answer_length: 答案最大长度

        Returns:
            包含答案、置信度、位置等信息的字典
        """
        # 验证问题
        is_valid, question_type = self.validate_question(question)
        if not is_valid:
            return {
                "answer": None,
                "confidence": 0.0,
                "start": -1,
                "end": -1,
                "question_type": None,
                "error": "无效的问题格式，请使用疑问句（谁、什么、何时、何地、为什么、如何）",
            }

        # 加载模型
        self.load_model()

        try:
            question = question.strip()
            context = context.strip()

            # ── 滑动窗口：将长文章切成若干重叠段落，逐段推理取最佳答案 ──
            # 每个窗口约 400 个汉字，相邻窗口重叠 100 字，防止答案跨窗口丢失
            WINDOW_SIZE = 400
            STRIDE = 300  # 步长（窗口间距），重叠 = WINDOW_SIZE - STRIDE = 100字

            chunks = []
            if len(context) <= WINDOW_SIZE:
                chunks = [(context, 0)]
            else:
                start = 0
                while start < len(context):
                    end = min(start + WINDOW_SIZE, len(context))
                    chunks.append((context[start:end], start))
                    if end == len(context):
                        break
                    start += STRIDE

            best_answer = None
            best_confidence = 0.0
            best_start = -1
            best_end = -1

            for chunk_text, chunk_offset in chunks:
                inputs = self.tokenizer(
                    question,
                    chunk_text,
                    max_length=self.max_length,
                    truncation=True,
                    padding="max_length",
                    return_tensors="pt",
                )
                inputs = {k: v.to(self.device) for k, v in inputs.items()}

                with torch.no_grad():
                    outputs = self.model(**inputs)

                start_logits = outputs.start_logits
                end_logits = outputs.end_logits

                start_idx = torch.argmax(start_logits)
                end_idx = torch.argmax(end_logits)

                start_probs = torch.softmax(start_logits, dim=-1)
                end_probs = torch.softmax(end_logits, dim=-1)

                s_conf = start_probs[0][start_idx].item()
                e_conf = end_probs[0][end_idx].item()
                confidence = (s_conf + e_conf) / 2

                if end_idx < start_idx:
                    end_idx = start_idx
                if end_idx - start_idx > max_answer_length:
                    end_idx = start_idx + max_answer_length

                answer_tokens = inputs["input_ids"][0][start_idx : end_idx + 1]
                candidate = self.tokenizer.decode(
                    answer_tokens, skip_special_tokens=True
                ).strip()

                if candidate and len(candidate) >= 2 and confidence > best_confidence:
                    best_confidence = confidence
                    best_answer = candidate
                    # 将答案位置映射回原文偏移
                    pos = context.find(candidate, chunk_offset)
                    best_start = pos
                    best_end = pos + len(candidate) if pos != -1 else -1

            # ── 汇总最佳结果 ──
            if best_confidence < self.min_confidence or not best_answer:
                if question_type == "什么" and any(
                    w in question for w in ["讲了", "说了", "内容", "主要"]
                ):
                    error_msg = (
                        "这个问题太宽泛了。建议您：\n"
                        "• 询问文章中的具体信息（如：会议在哪里举行？）\n"
                        "• 询问具体的人物、地点、时间（如：谁参加了会议？）\n"
                        "• 查看文章顶部的AI摘要了解文章主要内容"
                    )
                else:
                    error_msg = (
                        f"无法找到答案（最高置信度: {best_confidence:.2f} < {self.min_confidence}）。"
                        "请尝试提出更具体的问题。"
                    )
                return {
                    "answer": None,
                    "confidence": best_confidence,
                    "start": -1,
                    "end": -1,
                    "question_type": question_type,
                    "error": error_msg,
                }

            logger.info(
                f"问答成功（滑动窗口 {len(chunks)} 段）- "
                f"问题: {question[:50]}, 答案: {best_answer[:50]}, 置信度: {best_confidence:.2f}"
            )

            return {
                "answer": best_answer,
                "confidence": best_confidence,
                "start": best_start,
                "end": best_end,
                "question_type": question_type,
                "error": None,
            }

        except Exception as e:
            logger.error(f"问答失败: {e}")
            return {
                "answer": None,
                "confidence": 0.0,
                "start": -1,
                "end": -1,
                "question_type": question_type,
                "error": f"问答处理失败: {str(e)}",
            }

    def batch_answer_questions(self, questions: list, context: str) -> list:
        """
        批量回答问题

        Args:
            questions: 问题列表
            context: 文章内容

        Returns:
            答案列表
        """
        results = []
        for question in questions:
            result = self.answer_question(question, context)
            results.append(result)

        return results


# 全局单例
_qa_service = None


def get_qa_service() -> QAService:
    """获取问答服务单例"""
    global _qa_service
    if _qa_service is None:
        _qa_service = QAService()
    return _qa_service
