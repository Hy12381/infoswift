"""
情感分析服务

使用BERT模型进行文本情感分析（正面/中性/负面）
"""

import os
import logging
from typing import Dict, Any, Optional, Tuple, List
import torch
from transformers import AutoTokenizer, AutoModelForSequenceClassification, pipeline
from django.conf import settings

from .model_service import get_model_service
from .cache_service import get_cache_service

logger = logging.getLogger(__name__)


class SentimentAnalysisService:
    """情感分析服务（基于深度学习）"""
    
    # 情感类型定义
    SENTIMENT_POSITIVE = 'positive'
    SENTIMENT_NEUTRAL = 'neutral'
    SENTIMENT_NEGATIVE = 'negative'
    
    # 情感emoji映射（用于显示，避免日志编码问题）
    SENTIMENT_EMOJI = {
        SENTIMENT_POSITIVE: '[正面]',
        SENTIMENT_NEUTRAL: '[中性]',
        SENTIMENT_NEGATIVE: '[负面]'
    }
    
    # 情感关键词（用于回退）
    POSITIVE_KEYWORDS = [
        '好', '优秀', '成功', '突破', '创新', '提高', '增长', '发展', '进步', '改善',
        '喜', '乐', '赞', '棒', '美', '爱', '幸福', '快乐', '满意', '欢迎',
        '胜利', '获得', '实现', '达成', '完成', '解决', '有效', '积极', '正面', '利好'
    ]
    
    NEGATIVE_KEYWORDS = [
        '坏', '差', '失败', '问题', '困难', '下降', '减少', '恶化', '危机', '风险',
        '悲', '怒', '恨', '痛', '苦', '难', '担心', '忧虑', '不满', '抱怨',
        '损失', '破坏', '威胁', '危险', '错误', '缺陷', '消极', '负面', '利空', '警告'
    ]
    
    def __init__(self):
        """初始化情感分析服务"""
        self.model_service = get_model_service()
        self.cache_service = get_cache_service()
        self.device = self.model_service.get_device()
        
        # 从环境变量读取模型配置
        # 默认使用 uer/roberta-base-finetuned-chinanews-chinese（中文情感分析模型）
        self.model_name = os.getenv(
            'SENTIMENT_MODEL',
            'uer/roberta-base-finetuned-chinanews-chinese'
        )
        
        # 分析参数配置
        self.max_length = 512  # 最大输入长度
        self.batch_size = int(os.getenv('AI_BATCH_SIZE', '8'))  # 批处理大小
        
        # 模型缓存
        self._sentiment_pipeline = None
        
        # 性能统计
        self._inference_count = 0
        self._total_inference_time = 0.0
        
        logger.info(f"情感分析服务初始化完成，模型: {self.model_name}, 设备: {self.device}")
    
    def is_available(self) -> bool:
        """
        检查情感分析服务是否可用
        
        Returns:
            是否可用
        """
        return bool(self.model_name)
    
    def _get_sentiment_pipeline(self):
        """获取或创建情感分析pipeline"""
        if self._sentiment_pipeline is None:
            try:
                logger.info(f"加载情感分析模型: {self.model_name}")
                
                # 创建情感分析pipeline
                device_id = 0 if self.device.type == 'cuda' else -1
                self._sentiment_pipeline = pipeline(
                    "sentiment-analysis",
                    model=self.model_name,
                    device=device_id
                )
                
                logger.info("情感分析模型加载成功")
            except Exception as e:
                logger.error(f"模型加载失败: {e}")
                raise
        
        return self._sentiment_pipeline
    
    def analyze(self, text: str) -> Tuple[str, float]:
        """
        分析文本情感（使用BERT模型）
        
        Args:
            text: 文本内容
        
        Returns:
            (情感类型, 情感分数) 元组
            情感类型: positive/neutral/negative
            情感分数: -1到1之间，负数表示负面，正数表示正面
        """
        # 检查缓存
        cached_result = self.cache_service.get('sentiment', text)
        if cached_result:
            return tuple(cached_result)
        
        try:
            import time
            start_time = time.time()
            
            # 文本预处理
            text = self._preprocess_text(text)
            
            # 获取情感分析pipeline
            sentiment_pipeline = self._get_sentiment_pipeline()
            
            # 执行情感分析
            result = sentiment_pipeline(text)[0]
            
            # 解析结果
            label = result['label'].lower()
            score = result['score']
            
            # 映射标签到我们的情感类型
            sentiment, sentiment_score = self._map_sentiment(label, score)
            
            # 缓存结果
            self.cache_service.set('sentiment', text, [sentiment, sentiment_score])
            
            # 记录性能统计
            inference_time = time.time() - start_time
            self._inference_count += 1
            self._total_inference_time += inference_time
            
            logger.info(f"情感分析完成，情感: {sentiment}, 分数: {sentiment_score:.2f}, 耗时: {inference_time:.2f}秒")
            return sentiment, sentiment_score
            
        except Exception as e:
            logger.error(f"情感分析失败: {e}，回退到关键词方法")
            # 回退到关键词方法
            return self._keyword_based_analysis(text)
    
    def _map_sentiment(self, label: str, score: float) -> Tuple[str, float]:
        """
        映射模型输出到我们的情感类型
        
        Args:
            label: 模型输出的标签
            score: 置信度分数
        
        Returns:
            (情感类型, 情感分数) 元组
        """
        # 不同模型可能有不同的标签格式
        # uer/roberta-base-finetuned-dianping-chinese 输出: 
        #   - "negative (stars 1, 2 and 3)" (负面)
        #   - "positive (stars 4 and 5)" (正面)
        # 其他模型可能输出: negative, neutral, positive 或 LABEL_0, LABEL_1, LABEL_2
        
        label_lower = label.lower()
        
        # 检查是否包含 positive 关键词
        if 'positive' in label_lower or 'label_2' in label_lower or 'pos' in label_lower:
            return self.SENTIMENT_POSITIVE, score
        # 检查是否包含 negative 关键词
        elif 'negative' in label_lower or 'label_0' in label_lower or 'neg' in label_lower:
            return self.SENTIMENT_NEGATIVE, -score
        # 对于二分类模型,如果置信度较低(0.5-0.7),可以认为是中性
        elif score < 0.7:
            return self.SENTIMENT_NEUTRAL, 0.0
        else:
            # 默认返回中性
            return self.SENTIMENT_NEUTRAL, 0.0
    
    def _keyword_based_analysis(self, text: str) -> Tuple[str, float]:
        """
        基于关键词的情感分析（回退方法）
        
        Args:
            text: 文本内容
        
        Returns:
            (情感类型, 情感分数) 元组
        """
        # 计算正面和负面关键词数量
        positive_count = sum(1 for keyword in self.POSITIVE_KEYWORDS if keyword in text)
        negative_count = sum(1 for keyword in self.NEGATIVE_KEYWORDS if keyword in text)
        
        # 计算情感分数
        total_count = positive_count + negative_count
        
        if total_count == 0:
            return self.SENTIMENT_NEUTRAL, 0.0
        
        # 计算情感倾向
        sentiment_ratio = (positive_count - negative_count) / total_count
        
        if sentiment_ratio > 0.2:
            return self.SENTIMENT_POSITIVE, min(sentiment_ratio, 1.0)
        elif sentiment_ratio < -0.2:
            return self.SENTIMENT_NEGATIVE, max(sentiment_ratio, -1.0)
        else:
            return self.SENTIMENT_NEUTRAL, sentiment_ratio
    
    def analyze_with_details(self, text: str) -> Dict[str, Any]:
        """
        分析文本情感并返回详细信息
        
        Args:
            text: 文本内容
        
        Returns:
            包含情感类型、分数、emoji的字典
        """
        sentiment, score = self.analyze(text)
        
        return {
            'sentiment': sentiment,
            'sentiment_score': score,
            'emoji': self.SENTIMENT_EMOJI.get(sentiment, ''),
            'label': self._get_label_text(sentiment)
        }
    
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
        
        # 截断到最大长度（粗略估计）
        max_chars = self.max_length * 2
        if len(text) > max_chars:
            text = text[:max_chars]
        
        return text
    
    def _get_label_text(self, sentiment: str) -> str:
        """
        获取情感标签文本
        
        Args:
            sentiment: 情感类型
        
        Returns:
            中文标签
        """
        labels = {
            self.SENTIMENT_POSITIVE: '正面',
            self.SENTIMENT_NEUTRAL: '中性',
            self.SENTIMENT_NEGATIVE: '负面'
        }
        return labels.get(sentiment, '未知')
    
    def analyze_batch(self, texts: List[str]) -> List[Tuple[str, float]]:
        """
        批量分析文本情感（性能优化）
        
        Args:
            texts: 文本列表
        
        Returns:
            (情感类型, 情感分数) 元组的列表
        """
        if not self.is_available():
            logger.warning("情感分析模型未配置")
            return [(self.SENTIMENT_NEUTRAL, 0.0) for _ in texts]
        
        try:
            import time
            start_time = time.time()
            
            # 文本预处理
            processed_texts = [self._preprocess_text(text) for text in texts]
            
            # 获取情感分析pipeline
            sentiment_pipeline = self._get_sentiment_pipeline()
            
            # 批量执行情感分析
            results = sentiment_pipeline(processed_texts)
            
            # 解析结果
            sentiments = []
            for result in results:
                label = result['label'].lower()
                score = result['score']
                sentiment, sentiment_score = self._map_sentiment(label, score)
                sentiments.append((sentiment, sentiment_score))
            
            # 记录性能统计
            total_time = time.time() - start_time
            avg_time = total_time / len(texts) if texts else 0
            
            logger.info(
                f"批量情感分析完成，数量: {len(texts)}, "
                f"总耗时: {total_time:.2f}秒, "
                f"平均耗时: {avg_time:.2f}秒/篇"
            )
            
            return sentiments
            
        except Exception as e:
            logger.error(f"批量情感分析失败: {e}")
            return [(self.SENTIMENT_NEUTRAL, 0.0) for _ in texts]
    
    def get_performance_stats(self) -> Dict[str, Any]:
        """获取性能统计信息"""
        avg_time = (
            self._total_inference_time / self._inference_count 
            if self._inference_count > 0 
            else 0
        )
        
        return {
            'inference_count': self._inference_count,
            'total_inference_time': self._total_inference_time,
            'average_inference_time': avg_time
        }
    
    def get_model_info(self) -> Dict[str, Any]:
        """获取模型信息"""
        return {
            'model_name': self.model_name,
            'device': str(self.device),
            'max_length': self.max_length,
            'batch_size': self.batch_size,
            'method': 'bert_sentiment_analysis',
            'model_loaded': self._sentiment_pipeline is not None,
            'sentiment_types': [
                self.SENTIMENT_POSITIVE,
                self.SENTIMENT_NEUTRAL,
                self.SENTIMENT_NEGATIVE
            ],
            'available': self.is_available(),
            'performance_stats': self.get_performance_stats()
        }


# 全局单例
_sentiment_service: Optional[SentimentAnalysisService] = None


def get_sentiment_service() -> SentimentAnalysisService:
    """获取情感分析服务单例"""
    global _sentiment_service
    if _sentiment_service is None:
        _sentiment_service = SentimentAnalysisService()
    return _sentiment_service
