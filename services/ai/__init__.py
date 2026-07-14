"""
AI 服务模块

此模块包含所有基于深度学习的AI功能服务：
- 文章分类 (ClassificationService)
- 情感分析 (SentimentAnalysisService)
- 命名实体识别 (NERService)
- 关键词提取 (KeywordExtractionService)
- 语义向量计算 (SemanticVectorService)
- 智能问答 (QAService)
- AI聊天助手 (ChatbotService)
- 质量评估 (QualityAssessmentService)
- 生成式摘要 (GenerativeSummaryService)
- AI模型管理 (AIModelService)
"""

from .model_service import AIModelService, get_model_service
from .classification import ClassificationService, get_classification_service
from .sentiment import SentimentAnalysisService, get_sentiment_service
from .semantic_vector import SemanticVectorService, get_semantic_vector_service
from .generative_summary import GenerativeSummaryService, get_generative_summary_service
from .quality_assessment import QualityAssessmentService, get_quality_assessment_service

__all__ = [
    'AIModelService',
    'get_model_service',
    'ClassificationService',
    'get_classification_service',
    'SentimentAnalysisService',
    'get_sentiment_service',
    'SemanticVectorService',
    'get_semantic_vector_service',
    'GenerativeSummaryService',
    'get_generative_summary_service',
    'QualityAssessmentService',
    'get_quality_assessment_service',
]
