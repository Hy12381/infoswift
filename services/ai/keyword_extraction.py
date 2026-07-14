"""
关键词自动提取服务

使用KeyBERT结合语义模型进行关键词提取
支持中文关键词提取，结合TF-IDF和语义相似度
"""

import os
import logging
from typing import List, Tuple, Optional
import torch
from keybert import KeyBERT
from sentence_transformers import SentenceTransformer

from .model_service import get_model_service

logger = logging.getLogger(__name__)


class KeywordExtractionService:
    """关键词提取服务"""
    
    def __init__(self):
        """初始化关键词提取服务"""
        self.model_service = get_model_service()
        self.device = self.model_service.get_device()
        
        # 从环境变量读取模型配置
        # 使用与语义向量相同的多语言模型
        self.model_name = os.getenv(
            'KEYWORD_MODEL',
            'paraphrase-multilingual-MiniLM-L12-v2'
        )
        
        # KeyBERT实例缓存
        self._keybert = None
        self._sentence_model = None
        
        logger.info(f"关键词提取服务初始化完成，模型: {self.model_name}, 设备: {self.device}")
    
    def is_available(self) -> bool:
        """
        检查关键词提取服务是否可用
        
        Returns:
            是否可用
        """
        return bool(self.model_name)
    
    def _get_keybert(self) -> KeyBERT:
        """获取或创建KeyBERT实例"""
        if self._keybert is None:
            try:
                logger.info(f"加载关键词提取模型: {self.model_name}")
                
                # 加载Sentence Transformer模型
                self._sentence_model = SentenceTransformer(self.model_name)
                self._sentence_model = self._sentence_model.to(self.device)
                
                # 创建KeyBERT实例
                self._keybert = KeyBERT(model=self._sentence_model)
                
                logger.info("关键词提取模型加载成功")
            except Exception as e:
                logger.error(f"关键词提取模型加载失败: {e}")
                raise
        
        return self._keybert
    
    def extract_keywords(
        self, 
        text: str, 
        top_n: int = 10,
        use_mmr: bool = True,
        diversity: float = 0.5,
        keyphrase_ngram_range: tuple = (1, 1)  # 默认改为仅提取单词
    ) -> List[Tuple[str, float]]:
        """
        从文本中提取关键词
        
        Args:
            text: 文本内容
            top_n: 提取关键词数量（默认10个）
            use_mmr: 是否使用MMR算法增加多样性（默认True）
            diversity: 多样性参数，0-1之间，越大越多样（默认0.5）
            keyphrase_ngram_range: n-gram范围，默认(1,1)仅提取单词
        
        Returns:
            关键词列表 [(keyword, score), ...]
        """
        if not self.is_available():
            logger.warning("关键词提取服务未配置")
            return []
        
        try:
            # 文本预处理
            text = self._preprocess_text(text)
            
            if not text:
                logger.warning("文本为空，无法提取关键词")
                return []
            
            # 获取KeyBERT实例
            keybert = self._get_keybert()
            
            # 提取关键词
            if use_mmr:
                # 使用MMR算法，增加关键词多样性
                keywords = keybert.extract_keywords(
                    text,
                    keyphrase_ngram_range=keyphrase_ngram_range,
                    stop_words=None,  # KeyBERT会自动处理
                    use_mmr=True,
                    diversity=diversity,
                    top_n=top_n
                )
            else:
                # 使用基础方法
                keywords = keybert.extract_keywords(
                    text,
                    keyphrase_ngram_range=keyphrase_ngram_range,
                    stop_words=None,
                    top_n=top_n
                )
            
            logger.info(f"关键词提取完成，共提取 {len(keywords)} 个关键词")
            return keywords
            
        except Exception as e:
            logger.error(f"关键词提取失败: {e}")
            return []
    
    def extract_keywords_simple(
        self, 
        text: str, 
        top_n: int = 10
    ) -> List[str]:
        """
        提取关键词（仅返回关键词列表，不含分数）
        
        Args:
            text: 文本内容
            top_n: 提取关键词数量
        
        Returns:
            关键词列表
        """
        keywords_with_scores = self.extract_keywords(text, top_n=top_n)
        return [keyword for keyword, score in keywords_with_scores]
    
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
        
        # 关键词提取对长文本效果更好，但也要限制长度避免内存问题
        max_chars = 5000
        if len(text) > max_chars:
            text = text[:max_chars]
        
        return text
    
    def get_model_info(self) -> dict:
        """获取模型信息"""
        return {
            'model_name': self.model_name,
            'device': str(self.device),
            'keybert_loaded': self._keybert is not None,
            'available': self.is_available()
        }


# 全局单例
_keyword_service: Optional[KeywordExtractionService] = None


def get_keyword_service() -> KeywordExtractionService:
    """获取关键词提取服务单例"""
    global _keyword_service
    if _keyword_service is None:
        _keyword_service = KeywordExtractionService()
    return _keyword_service
