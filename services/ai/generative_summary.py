"""
生成式摘要服务

使用Transformer模型（BART/mT5）生成高质量摘要
"""

import os
import time
import logging
from typing import Optional, Dict, Any
import torch
from transformers import (
    AutoTokenizer, 
    AutoModelForSeq2SeqLM,
    pipeline
)
from django.conf import settings

from .model_service import get_model_service

logger = logging.getLogger(__name__)


class GenerativeSummaryService:
    """生成式摘要服务"""
    
    def __init__(self):
        """初始化生成式摘要服务"""
        self.model_service = get_model_service()
        self.device = self.model_service.get_device()
        
        # 从环境变量读取模型配置
        self.model_zh = os.getenv('GEN_SUMMARY_MODEL_ZH', '')
        self.model_en = os.getenv('GEN_SUMMARY_MODEL_EN', '')
        
        # 摘要参数配置
        self.max_input_length = 512  # 最大输入长度（tokens）
        self.max_output_length = 128  # 最大输出长度（tokens）
        self.min_output_length = 30   # 最小输出长度（tokens）
        self.timeout = 40  # 超时时间（秒）
        
        logger.info(f"生成式摘要服务初始化完成，设备: {self.device}")
    
    def is_available(self, language: str = 'zh') -> bool:
        """
        检查生成式摘要是否可用
        
        Args:
            language: 语言代码（'zh' 或 'en'）
        
        Returns:
            是否可用
        """
        if language == 'zh':
            return bool(self.model_zh)
        elif language == 'en':
            return bool(self.model_en)
        return False
    
    def generate_summary(
        self, 
        text: str, 
        language: str = 'zh',
        max_length: Optional[int] = None,
        min_length: Optional[int] = None
    ) -> Optional[str]:
        """
        生成摘要
        
        Args:
            text: 原文文本
            language: 语言代码（'zh' 或 'en'）
            max_length: 最大输出长度（可选）
            min_length: 最小输出长度（可选）
        
        Returns:
            摘要文本，失败返回None
        """
        # 检查模型是否可用
        if not self.is_available(language):
            logger.warning(f"生成式摘要模型未配置: {language}")
            return None
        
        # 选择模型
        model_name = self.model_zh if language == 'zh' else self.model_en
        
        try:
            start_time = time.time()
            
            # 文本预处理
            text = self._preprocess_text(text)
            
            # 文本分块（如果太长）
            chunks = self._split_text(text, self.max_input_length)
            
            # 生成摘要
            summaries = []
            for chunk in chunks:
                # 检查超时
                if time.time() - start_time > self.timeout:
                    logger.warning(f"生成式摘要超时: {self.timeout}秒")
                    return None
                
                summary = self._generate_chunk_summary(
                    chunk, 
                    model_name,
                    max_length or self.max_output_length,
                    min_length or self.min_output_length
                )
                
                if summary:
                    summaries.append(summary)
            
            # 合并摘要
            if not summaries:
                return None
            
            final_summary = ' '.join(summaries)
            
            # 截断到最大字符数
            max_chars = settings.SUMMARY_MAX_CHARS
            if len(final_summary) > max_chars:
                final_summary = final_summary[:max_chars]
            
            duration = time.time() - start_time
            logger.info(f"生成式摘要完成，耗时: {duration:.2f}秒，长度: {len(final_summary)}字符")
            
            return final_summary
            
        except Exception as e:
            logger.error(f"生成式摘要失败: {e}")
            return None
    
    def _preprocess_text(self, text: str) -> str:
        """
        预处理文本
        
        Args:
            text: 原始文本
        
        Returns:
            处理后的文本
        """
        # 移除多余的空白字符
        text = ' '.join(text.split())
        
        # 移除特殊字符（保留中文、英文、数字、标点）
        # 这里可以根据需要添加更多预处理逻辑
        
        return text
    
    def _split_text(self, text: str, max_tokens: int) -> list:
        """
        将长文本分块
        
        Args:
            text: 文本内容
            max_tokens: 每块最大token数
        
        Returns:
            文本块列表
        """
        # 简单按字符数分块（实际应该按token数，但这里简化处理）
        # 假设平均每个token约2个字符（中文）或5个字符（英文）
        max_chars = max_tokens * 2
        
        if len(text) <= max_chars:
            return [text]
        
        # 按句子分块
        import re
        sentences = re.split(r'[。！？；\n]+', text)
        
        chunks = []
        current_chunk = []
        current_length = 0
        
        for sentence in sentences:
            sentence = sentence.strip()
            if not sentence:
                continue
            
            sentence_length = len(sentence)
            
            if current_length + sentence_length > max_chars:
                if current_chunk:
                    chunks.append(''.join(current_chunk))
                    current_chunk = [sentence]
                    current_length = sentence_length
                else:
                    # 单个句子太长，直接截断
                    chunks.append(sentence[:max_chars])
            else:
                current_chunk.append(sentence)
                current_length += sentence_length
        
        if current_chunk:
            chunks.append(''.join(current_chunk))
        
        return chunks
    
    def _generate_chunk_summary(
        self, 
        text: str, 
        model_name: str,
        max_length: int,
        min_length: int
    ) -> Optional[str]:
        """
        为单个文本块生成摘要
        
        Args:
            text: 文本块
            model_name: 模型名称
            max_length: 最大输出长度
            min_length: 最小输出长度
        
        Returns:
            摘要文本
        """
        try:
            # 加载模型和tokenizer
            model, tokenizer = self._load_model(model_name)
            
            # 编码输入
            inputs = tokenizer(
                text,
                max_length=self.max_input_length,
                truncation=True,
                return_tensors='pt'
            ).to(self.device)
            
            # 生成摘要
            with torch.no_grad():
                summary_ids = model.generate(
                    inputs['input_ids'],
                    max_length=max_length,
                    min_length=min_length,
                    num_beams=4,  # beam search
                    length_penalty=2.0,
                    early_stopping=True,
                    no_repeat_ngram_size=3
                )
            
            # 解码输出
            summary = tokenizer.decode(
                summary_ids[0],
                skip_special_tokens=True,
                clean_up_tokenization_spaces=True
            )
            
            return summary.strip()
            
        except Exception as e:
            logger.error(f"生成摘要块失败: {e}")
            return None
    
    def _load_model(self, model_name: str) -> tuple:
        """
        加载生成式摘要模型
        
        Args:
            model_name: 模型名称
        
        Returns:
            (model, tokenizer) 元组
        """
        # 检查是否使用本地模型
        use_local = os.getenv('USE_LOCAL_MODELS', 'False') == 'True'
        if use_local:
            model_path = os.path.join(os.getenv('AI_MODEL_PATH', './models'), model_name)
        else:
            model_path = model_name
        
        # 加载模型
        model = AutoModelForSeq2SeqLM.from_pretrained(model_path)
        tokenizer = AutoTokenizer.from_pretrained(model_path)
        
        # 移动到设备
        model = model.to(self.device)
        model.eval()
        
        return model, tokenizer
    
    def get_model_info(self) -> Dict[str, Any]:
        """获取模型信息"""
        return {
            'model_zh': self.model_zh,
            'model_en': self.model_en,
            'device': str(self.device),
            'max_input_length': self.max_input_length,
            'max_output_length': self.max_output_length,
            'timeout': self.timeout,
            'zh_available': self.is_available('zh'),
            'en_available': self.is_available('en')
        }


# 全局单例
_generative_summary_service: Optional[GenerativeSummaryService] = None


def get_generative_summary_service() -> GenerativeSummaryService:
    """获取生成式摘要服务单例"""
    global _generative_summary_service
    if _generative_summary_service is None:
        _generative_summary_service = GenerativeSummaryService()
    return _generative_summary_service
