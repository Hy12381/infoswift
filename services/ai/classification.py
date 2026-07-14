"""
文章分类服务

使用零样本分类（Zero-Shot Classification）进行多标签文章分类
"""

import os
import logging
from typing import List, Dict, Any, Optional
import torch
from transformers import pipeline
from django.conf import settings

from .model_service import get_model_service

logger = logging.getLogger(__name__)


class ClassificationService:
    """文章分类服务（基于深度学习）"""
    
    # 分类类别定义
    CATEGORIES = [
        '科技',
        '财经',
        '体育',
        '娱乐',
        '政治',
        '社会',
        '教育',
        '健康'
    ]
    
    def __init__(self):
        """初始化文章分类服务"""
        self.model_service = get_model_service()
        self.device = self.model_service.get_device()
        
        # 从环境变量读取模型配置
        # 默认使用 MoritzLaurer/mDeBERTa-v3-base-xnli-multilingual-nli-2mil7
        # （支持中文的零样本分类模型，比 xlm-roberta-large 小很多）
        self.model_name = os.getenv(
            'CLASSIFICATION_MODEL',
            'MoritzLaurer/mDeBERTa-v3-base-xnli-multilingual-nli-2mil7'
        )
        
        # 分类参数配置
        self.max_length = 512  # 最大输入长度
        self.confidence_threshold = float(os.getenv('AI_CLASSIFICATION_THRESHOLD', '0.3'))  # 置信度阈值
        self.max_categories = 3  # 最多返回的分类数量
        self.batch_size = int(os.getenv('AI_BATCH_SIZE', '8'))  # 批处理大小
        
        # 模型缓存
        self._classifier = None
        
        # 性能统计
        self._inference_count = 0
        self._total_inference_time = 0.0
        
        logger.info(f"文章分类服务初始化完成，模型: {self.model_name}, 设备: {self.device}")
    
    def is_available(self) -> bool:
        """
        检查分类服务是否可用
        
        Returns:
            是否可用
        """
        return bool(self.model_name)
    
    def _get_classifier(self):
        """获取或创建分类器"""
        if self._classifier is None:
            try:
                logger.info(f"加载零样本分类模型: {self.model_name}")
                
                # 创建零样本分类pipeline
                device_id = 0 if self.device.type == 'cuda' else -1
                self._classifier = pipeline(
                    "zero-shot-classification",
                    model=self.model_name,
                    device=device_id
                )
                
                logger.info("零样本分类模型加载成功")
            except Exception as e:
                logger.error(f"模型加载失败: {e}")
                raise
        
        return self._classifier
    
    def classify(self, text: str) -> List[str]:
        """
        对文章进行多标签分类（使用零样本分类）
        
        Args:
            text: 文章文本
        
        Returns:
            分类标签列表
        """
        if not self.is_available():
            logger.warning("文章分类模型未配置")
            return []
        
        try:
            import time
            start_time = time.time()
            
            # 文本预处理
            text = self._preprocess_text(text)
            
            # 获取分类器
            classifier = self._get_classifier()
            
            # 执行零样本分类
            result = classifier(
                text,
                candidate_labels=self.CATEGORIES,
                multi_label=True  # 支持多标签
            )
            
            # 过滤低置信度的分类
            categories = []
            for label, score in zip(result['labels'], result['scores']):
                if score >= self.confidence_threshold:
                    categories.append(label)
                    if len(categories) >= self.max_categories:
                        break
            
            # 如果没有满足阈值的分类，返回得分最高的
            if not categories and result['labels']:
                categories = [result['labels'][0]]
            
            # 记录性能统计
            inference_time = time.time() - start_time
            self._inference_count += 1
            self._total_inference_time += inference_time
            
            logger.info(f"文章分类完成，分类: {categories}, 耗时: {inference_time:.2f}秒")
            
            # 性能警告
            if inference_time > 2.0:
                logger.warning(f"分类耗时超过2秒: {inference_time:.2f}秒")
            
            return categories
            
        except Exception as e:
            logger.error(f"文章分类失败: {e}，回退到关键词方法")
            # 回退到关键词方法
            return self._keyword_based_classification(text)
    
    def _keyword_based_classification(self, text: str) -> List[str]:
        """
        基于关键词的分类方法
        
        Args:
            text: 文章文本
        
        Returns:
            分类标签列表
        """
        # 定义每个类别的关键词
        category_keywords = {
            '科技': ['科技', '技术', 'AI', '人工智能', '互联网', '软件', '硬件', '芯片', '5G', '云计算', '大数据', '算法', '编程', '开发', '创新'],
            '财经': ['经济', '金融', '股票', '投资', '银行', '货币', '市场', '企业', '公司', '商业', '贸易', '财政', '税收', 'GDP', '通货膨胀'],
            '体育': ['体育', '足球', '篮球', '比赛', '运动', '奥运', '世界杯', '球员', '教练', '冠军', '联赛', '赛事', '训练'],
            '娱乐': ['娱乐', '电影', '音乐', '明星', '演员', '导演', '综艺', '电视剧', '歌手', '演唱会', '票房', '上映'],
            '政治': ['政治', '政府', '国家', '领导', '政策', '法律', '外交', '会议', '选举', '党', '议会', '总统', '首相'],
            '社会': ['社会', '民生', '教育', '医疗', '环境', '交通', '住房', '就业', '养老', '社区', '公益', '慈善'],
            '教育': ['教育', '学校', '大学', '学生', '老师', '考试', '招生', '课程', '培训', '学习', '教学', '研究'],
            '健康': ['健康', '医疗', '医院', '医生', '疾病', '治疗', '药物', '疫苗', '养生', '保健', '营养', '运动健身']
        }
        
        # 计算每个类别的匹配分数
        scores = {}
        text_lower = text.lower()
        
        for category, keywords in category_keywords.items():
            score = 0
            for keyword in keywords:
                # 计算关键词出现次数
                count = text.count(keyword)
                score += count
            
            if score > 0:
                scores[category] = score
        
        # 按分数排序，取前N个
        sorted_categories = sorted(scores.items(), key=lambda x: x[1], reverse=True)
        
        # 返回分数大于0的类别，最多返回max_categories个
        result = [cat for cat, score in sorted_categories[:self.max_categories] if score > 0]
        
        # 如果没有匹配到任何类别，返回"社会"作为默认类别
        if not result:
            result = ['社会']
        
        return result
    
    def classify_with_scores(self, text: str) -> List[Dict[str, Any]]:
        """
        对文章进行分类并返回置信度分数
        
        Args:
            text: 文章文本
        
        Returns:
            包含标签和分数的字典列表
        """
        if not self.is_available():
            logger.warning("文章分类模型未配置")
            return []
        
        try:
            # 文本预处理
            text = self._preprocess_text(text)
            
            # 获取分类器
            classifier = self._get_classifier()
            
            # 执行零样本分类
            result = classifier(
                text,
                candidate_labels=self.CATEGORIES,
                multi_label=True
            )
            
            # 构建结果列表
            categories_with_scores = []
            for label, score in zip(result['labels'], result['scores']):
                if score >= self.confidence_threshold:
                    categories_with_scores.append({
                        'label': label,
                        'score': float(score)
                    })
                    if len(categories_with_scores) >= self.max_categories:
                        break
            
            # 如果没有满足阈值的分类，返回得分最高的
            if not categories_with_scores and result['labels']:
                categories_with_scores = [{
                    'label': result['labels'][0],
                    'score': float(result['scores'][0])
                }]
            
            return categories_with_scores
            
        except Exception as e:
            logger.error(f"文章分类失败: {e}")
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
        
        # 截断到最大长度（粗略估计，实际会由tokenizer处理）
        max_chars = self.max_length * 2
        if len(text) > max_chars:
            text = text[:max_chars]
        
        return text
    
    def classify_batch(self, texts: List[str]) -> List[List[str]]:
        """
        批量对文章进行分类（性能优化）
        
        Args:
            texts: 文章文本列表
        
        Returns:
            分类标签列表的列表
        """
        if not self.is_available():
            logger.warning("文章分类模型未配置")
            return [[] for _ in texts]
        
        try:
            import time
            start_time = time.time()
            
            # 文本预处理
            processed_texts = [self._preprocess_text(text) for text in texts]
            
            # 获取分类器
            classifier = self._get_classifier()
            
            # 批量执行零样本分类
            results = []
            for text in processed_texts:
                result = classifier(
                    text,
                    candidate_labels=self.CATEGORIES,
                    multi_label=True
                )
                
                # 过滤低置信度的分类
                categories = []
                for label, score in zip(result['labels'], result['scores']):
                    if score >= self.confidence_threshold:
                        categories.append(label)
                        if len(categories) >= self.max_categories:
                            break
                
                # 如果没有满足阈值的分类，返回得分最高的
                if not categories and result['labels']:
                    categories = [result['labels'][0]]
                
                results.append(categories)
            
            # 记录性能统计
            total_time = time.time() - start_time
            avg_time = total_time / len(texts) if texts else 0
            
            logger.info(
                f"批量分类完成，数量: {len(texts)}, "
                f"总耗时: {total_time:.2f}秒, "
                f"平均耗时: {avg_time:.2f}秒/篇"
            )
            
            return results
            
        except Exception as e:
            logger.error(f"批量分类失败: {e}")
            return [[] for _ in texts]
    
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
            'average_inference_time': avg_time,
            'performance_target': 2.0,  # 目标≤2秒
            'meets_target': avg_time <= 2.0
        }
    
    def get_model_info(self) -> Dict[str, Any]:
        """获取模型信息"""
        return {
            'model_name': self.model_name,
            'device': str(self.device),
            'max_length': self.max_length,
            'confidence_threshold': self.confidence_threshold,
            'max_categories': self.max_categories,
            'batch_size': self.batch_size,
            'categories': self.CATEGORIES,
            'method': 'zero_shot_classification',
            'model_loaded': self._classifier is not None,
            'available': self.is_available(),
            'performance_stats': self.get_performance_stats()
        }


# 全局单例
_classification_service: Optional[ClassificationService] = None


def get_classification_service() -> ClassificationService:
    """获取文章分类服务单例"""
    global _classification_service
    if _classification_service is None:
        _classification_service = ClassificationService()
    return _classification_service
