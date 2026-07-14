"""
语义向量服务

使用Sentence-BERT生成文本的语义向量，用于语义相似度计算和推荐
"""

import os
import logging
from typing import List, Optional, Union
import numpy as np
import torch
from sentence_transformers import SentenceTransformer, util
from django.conf import settings

from .model_service import get_model_service

logger = logging.getLogger(__name__)


class SemanticVectorService:
    """语义向量服务（基于Sentence-BERT）"""
    
    def __init__(self):
        """初始化语义向量服务"""
        self.model_service = get_model_service()
        self.device = self.model_service.get_device()
        
        # 从环境变量读取模型配置
        # 默认使用 paraphrase-multilingual-MiniLM-L12-v2（支持中文的多语言模型）
        self.model_name = os.getenv(
            'SEMANTIC_MODEL',
            'paraphrase-multilingual-MiniLM-L12-v2'
        )
        
        # 向量维度（该模型输出384维向量）
        self.vector_dim = 384
        
        # 相似度阈值
        self.similarity_threshold = 0.6
        
        # 模型缓存
        self._model = None
        
        logger.info(f"语义向量服务初始化完成，模型: {self.model_name}, 设备: {self.device}")
    
    def is_available(self) -> bool:
        """
        检查语义向量服务是否可用
        
        Returns:
            是否可用
        """
        return bool(self.model_name)
    
    def _get_model(self) -> SentenceTransformer:
        """获取或创建Sentence-BERT模型"""
        if self._model is None:
            try:
                logger.info(f"加载Sentence-BERT模型: {self.model_name}")
                
                # 加载模型
                self._model = SentenceTransformer(self.model_name)
                
                # 移动到设备
                self._model = self._model.to(self.device)
                
                logger.info("Sentence-BERT模型加载成功")
            except Exception as e:
                logger.error(f"模型加载失败: {e}")
                raise
        
        return self._model
    
    def encode(self, text: str) -> Optional[np.ndarray]:
        """
        将文本编码为语义向量
        
        Args:
            text: 文本内容
        
        Returns:
            语义向量（numpy数组），失败返回None
        """
        if not self.is_available():
            logger.warning("语义向量模型未配置")
            return None
        
        try:
            # 文本预处理
            text = self._preprocess_text(text)
            
            # 获取模型
            model = self._get_model()
            
            # 编码文本
            embedding = model.encode(
                text,
                convert_to_numpy=True,
                show_progress_bar=False
            )
            
            logger.info(f"文本编码完成，向量维度: {embedding.shape}")
            return embedding
            
        except Exception as e:
            logger.error(f"文本编码失败: {e}")
            return None
    
    def encode_batch(self, texts: List[str], batch_size: int = 32) -> Optional[np.ndarray]:
        """
        批量编码文本为语义向量
        
        Args:
            texts: 文本列表
            batch_size: 批处理大小
        
        Returns:
            语义向量数组，失败返回None
        """
        if not self.is_available():
            logger.warning("语义向量模型未配置")
            return None
        
        try:
            # 文本预处理
            texts = [self._preprocess_text(text) for text in texts]
            
            # 获取模型
            model = self._get_model()
            
            # 批量编码
            embeddings = model.encode(
                texts,
                batch_size=batch_size,
                convert_to_numpy=True,
                show_progress_bar=False
            )
            
            logger.info(f"批量编码完成，数量: {len(texts)}, 向量维度: {embeddings.shape}")
            return embeddings
            
        except Exception as e:
            logger.error(f"批量编码失败: {e}")
            return None
    
    def compute_similarity(
        self,
        embedding1: Union[np.ndarray, torch.Tensor],
        embedding2: Union[np.ndarray, torch.Tensor]
    ) -> float:
        """
        计算两个向量的余弦相似度
        
        Args:
            embedding1: 第一个向量
            embedding2: 第二个向量
        
        Returns:
            余弦相似度（0-1之间）
        """
        try:
            # 转换为torch tensor
            if isinstance(embedding1, np.ndarray):
                embedding1 = torch.from_numpy(embedding1)
            if isinstance(embedding2, np.ndarray):
                embedding2 = torch.from_numpy(embedding2)
            
            # 计算余弦相似度
            similarity = util.cos_sim(embedding1, embedding2).item()
            
            return float(similarity)
            
        except Exception as e:
            logger.error(f"相似度计算失败: {e}")
            return 0.0
    
    def find_similar(
        self,
        query_embedding: np.ndarray,
        candidate_embeddings: np.ndarray,
        top_k: int = 5
    ) -> List[tuple]:
        """
        找到与查询向量最相似的候选向量
        
        Args:
            query_embedding: 查询向量
            candidate_embeddings: 候选向量数组
            top_k: 返回前k个最相似的
        
        Returns:
            [(索引, 相似度分数), ...] 列表
        """
        try:
            # 转换为torch tensor
            query_tensor = torch.from_numpy(query_embedding)
            candidate_tensor = torch.from_numpy(candidate_embeddings)
            
            # 计算相似度
            similarities = util.cos_sim(query_tensor, candidate_tensor)[0]
            
            # 获取top-k
            top_results = torch.topk(similarities, k=min(top_k, len(similarities)))
            
            # 构建结果列表
            results = []
            for score, idx in zip(top_results.values, top_results.indices):
                score_value = float(score)
                if score_value >= self.similarity_threshold:
                    results.append((int(idx), score_value))
            
            logger.info(f"找到 {len(results)} 个相似结果")
            return results
            
        except Exception as e:
            logger.error(f"相似度搜索失败: {e}")
            return []
    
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
        
        # 截断到合理长度（Sentence-BERT通常限制在512 tokens）
        max_chars = 1000
        if len(text) > max_chars:
            text = text[:max_chars]
        
        return text
    
    def get_model_info(self) -> dict:
        """获取模型信息"""
        return {
            'model_name': self.model_name,
            'device': str(self.device),
            'vector_dim': self.vector_dim,
            'similarity_threshold': self.similarity_threshold,
            'model_loaded': self._model is not None,
            'available': self.is_available()
        }


# 全局单例
_semantic_vector_service: Optional[SemanticVectorService] = None


def get_semantic_vector_service() -> SemanticVectorService:
    """获取语义向量服务单例"""
    global _semantic_vector_service
    if _semantic_vector_service is None:
        _semantic_vector_service = SemanticVectorService()
    return _semantic_vector_service
