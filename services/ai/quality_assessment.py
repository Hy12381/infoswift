"""
智能摘要质量评估服务
实现 ROUGE-L、BLEU 和基于 BERT 的质量评分
"""
import logging
from typing import Dict, List, Optional, Tuple
import torch
from transformers import AutoTokenizer, AutoModel
from rouge_score import rouge_scorer
from sacrebleu.metrics import BLEU
import numpy as np
from django.conf import settings

logger = logging.getLogger(__name__)


class QualityAssessmentService:
    """质量评估服务类"""
    
    def __init__(self):
        self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        self.rouge_scorer = rouge_scorer.RougeScorer(['rougeL'], use_stemmer=False)
        self.bleu_metric = BLEU()
        
        # BERT模型用于语义相似度评分
        self.bert_model = None
        self.bert_tokenizer = None
        self._load_bert_model()
    
    def _load_bert_model(self):
        """加载BERT模型用于语义相似度计算"""
        try:
            model_name = getattr(settings, 'AI_MODEL_BERT', 'bert-base-chinese')
            logger.info(f"加载BERT模型: {model_name}")
            
            self.bert_tokenizer = AutoTokenizer.from_pretrained(model_name)
            self.bert_model = AutoModel.from_pretrained(model_name)
            self.bert_model.to(self.device)
            self.bert_model.eval()
            
            logger.info(f"BERT模型加载成功，使用设备: {self.device}")
        except Exception as e:
            logger.error(f"加载BERT模型失败: {e}")
            self.bert_model = None
            self.bert_tokenizer = None
    
    def calculate_rouge_l(self, reference: str, summary: str) -> float:
        """
        计算 ROUGE-L 分数
        
        Args:
            reference: 参考文本（原文）
            summary: 摘要文本
            
        Returns:
            ROUGE-L F1 分数 (0-1)
        """
        try:
            scores = self.rouge_scorer.score(reference, summary)
            rouge_l_score = scores['rougeL'].fmeasure
            logger.debug(f"ROUGE-L 分数: {rouge_l_score:.4f}")
            return rouge_l_score
        except Exception as e:
            logger.error(f"计算 ROUGE-L 失败: {e}")
            return 0.0
    
    def calculate_bleu(self, reference: str, summary: str) -> float:
        """
        计算 BLEU 分数
        
        Args:
            reference: 参考文本（原文）
            summary: 摘要文本
            
        Returns:
            BLEU 分数 (0-100)
        """
        try:
            # BLEU需要列表格式
            bleu_score = self.bleu_metric.sentence_score(
                hypothesis=summary,
                references=[reference]
            )
            score = bleu_score.score
            logger.debug(f"BLEU 分数: {score:.4f}")
            return score
        except Exception as e:
            logger.error(f"计算 BLEU 失败: {e}")
            return 0.0
    
    def calculate_semantic_similarity(self, text1: str, text2: str) -> float:
        """
        使用BERT计算两个文本的语义相似度
        
        Args:
            text1: 第一个文本
            text2: 第二个文本
            
        Returns:
            余弦相似度 (0-1)
        """
        if not self.bert_model or not self.bert_tokenizer:
            logger.warning("BERT模型未加载，返回默认相似度0.5")
            return 0.5
        
        try:
            # 编码文本
            inputs1 = self.bert_tokenizer(
                text1, 
                return_tensors='pt', 
                truncation=True, 
                max_length=512,
                padding=True
            ).to(self.device)
            
            inputs2 = self.bert_tokenizer(
                text2, 
                return_tensors='pt', 
                truncation=True, 
                max_length=512,
                padding=True
            ).to(self.device)
            
            # 获取BERT嵌入
            with torch.no_grad():
                outputs1 = self.bert_model(**inputs1)
                outputs2 = self.bert_model(**inputs2)
                
                # 使用[CLS] token的嵌入
                embedding1 = outputs1.last_hidden_state[:, 0, :].cpu().numpy()
                embedding2 = outputs2.last_hidden_state[:, 0, :].cpu().numpy()
            
            # 计算余弦相似度
            similarity = self._cosine_similarity(embedding1[0], embedding2[0])
            logger.debug(f"语义相似度: {similarity:.4f}")
            return float(similarity)
            
        except Exception as e:
            logger.error(f"计算语义相似度失败: {e}")
            return 0.5
    
    def _cosine_similarity(self, vec1: np.ndarray, vec2: np.ndarray) -> float:
        """计算余弦相似度"""
        dot_product = np.dot(vec1, vec2)
        norm1 = np.linalg.norm(vec1)
        norm2 = np.linalg.norm(vec2)
        
        if norm1 == 0 or norm2 == 0:
            return 0.0
        
        return dot_product / (norm1 * norm2)
    
    def assess_summary_quality(
        self, 
        original_text: str, 
        summary_text: str
    ) -> Dict[str, float]:
        """
        综合评估摘要质量
        
        Args:
            original_text: 原文
            summary_text: 摘要
            
        Returns:
            包含各项评分的字典:
            - rouge_l: ROUGE-L F1分数 (0-1)
            - bleu: BLEU分数 (0-100)
            - semantic_similarity: 语义相似度 (0-1)
            - relevance: 相关性评分 (0-100)
            - completeness: 完整性评分 (0-100)
            - fluency: 流畅性评分 (0-100)
            - overall_quality: 综合质量分数 (0-100)
        """
        try:
            # 计算基础指标
            rouge_l = self.calculate_rouge_l(original_text, summary_text)
            bleu = self.calculate_bleu(original_text, summary_text)
            semantic_sim = self.calculate_semantic_similarity(original_text, summary_text)
            
            # 计算多维度评分
            relevance = self._calculate_relevance(rouge_l, semantic_sim)
            completeness = self._calculate_completeness(rouge_l, bleu)
            fluency = self._calculate_fluency(summary_text)
            
            # 计算综合质量分数（加权平均）
            overall_quality = (
                relevance * 0.35 +      # 相关性权重35%
                completeness * 0.30 +   # 完整性权重30%
                fluency * 0.20 +        # 流畅性权重20%
                semantic_sim * 100 * 0.15  # 语义相似度权重15%
            )
            
            result = {
                'rouge_l': round(rouge_l, 4),
                'bleu': round(bleu, 2),
                'semantic_similarity': round(semantic_sim, 4),
                'relevance': round(relevance, 2),
                'completeness': round(completeness, 2),
                'fluency': round(fluency, 2),
                'overall_quality': round(overall_quality, 2)
            }
            
            logger.info(f"摘要质量评估完成: 综合分数={overall_quality:.2f}")
            return result
            
        except Exception as e:
            logger.error(f"评估摘要质量失败: {e}")
            return {
                'rouge_l': 0.0,
                'bleu': 0.0,
                'semantic_similarity': 0.0,
                'relevance': 0.0,
                'completeness': 0.0,
                'fluency': 0.0,
                'overall_quality': 0.0
            }
    
    def _calculate_relevance(self, rouge_l: float, semantic_sim: float) -> float:
        """
        计算相关性评分
        结合ROUGE-L和语义相似度
        """
        # 相关性 = (ROUGE-L * 0.6 + 语义相似度 * 0.4) * 100
        relevance = (rouge_l * 0.6 + semantic_sim * 0.4) * 100
        return min(100.0, max(0.0, relevance))
    
    def _calculate_completeness(self, rouge_l: float, bleu: float) -> float:
        """
        计算完整性评分
        结合ROUGE-L和BLEU
        """
        # 完整性 = (ROUGE-L * 100 * 0.7 + BLEU * 0.3)
        completeness = rouge_l * 100 * 0.7 + bleu * 0.3
        return min(100.0, max(0.0, completeness))
    
    def _calculate_fluency(self, summary_text: str) -> float:
        """
        计算流畅性评分
        基于文本特征的启发式方法
        """
        try:
            # 基础分数
            score = 70.0
            
            # 检查长度（太短或太长都不好）
            length = len(summary_text)
            if 50 <= length <= 300:
                score += 10
            elif length < 20:
                score -= 20
            elif length > 500:
                score -= 10
            
            # 检查标点符号使用
            punctuation_count = sum(1 for c in summary_text if c in '。！？，、；：')
            if 2 <= punctuation_count <= 8:
                score += 10
            elif punctuation_count == 0:
                score -= 15
            
            # 检查是否有重复句子或短语
            sentences = summary_text.split('。')
            if len(sentences) != len(set(sentences)):
                score -= 10
            
            # 检查是否包含常见的摘要关键词
            summary_keywords = ['报道', '表示', '指出', '认为', '显示', '介绍']
            if any(keyword in summary_text for keyword in summary_keywords):
                score += 10
            
            return min(100.0, max(0.0, score))
            
        except Exception as e:
            logger.error(f"计算流畅性评分失败: {e}")
            return 70.0
    
    def assess_article_quality(self, article_text: str, article_title: str = "") -> Dict[str, float]:
        """
        评估文章内容质量
        
        Args:
            article_text: 文章正文
            article_title: 文章标题（可选）
            
        Returns:
            包含各项评分的字典:
            - readability: 可读性评分 (0-100)
            - information_density: 信息密度评分 (0-100)
            - language_quality: 语言质量评分 (0-100)
            - overall_quality: 综合质量分数 (0-100)
        """
        try:
            # 计算多维度评分
            readability = self._calculate_readability(article_text)
            information_density = self._calculate_information_density(article_text)
            language_quality = self._calculate_language_quality(article_text)
            
            # 计算综合质量分数（加权平均）
            overall_quality = (
                readability * 0.30 +           # 可读性权重30%
                information_density * 0.35 +   # 信息密度权重35%
                language_quality * 0.35        # 语言质量权重35%
            )
            
            result = {
                'readability': round(readability, 2),
                'information_density': round(information_density, 2),
                'language_quality': round(language_quality, 2),
                'overall_quality': round(overall_quality, 2)
            }
            
            logger.info(f"文章质量评估完成: 综合分数={overall_quality:.2f}")
            return result
            
        except Exception as e:
            logger.error(f"评估文章质量失败: {e}")
            return {
                'readability': 0.0,
                'information_density': 0.0,
                'language_quality': 0.0,
                'overall_quality': 0.0
            }
    
    def _calculate_readability(self, text: str) -> float:
        """
        计算可读性评分
        基于文本长度、句子长度、段落结构等
        """
        try:
            score = 70.0
            
            # 文本长度检查
            text_length = len(text)
            if 500 <= text_length <= 5000:
                score += 15
            elif text_length < 200:
                score -= 20
            elif text_length > 10000:
                score -= 10
            
            # 句子分析
            sentences = [s.strip() for s in text.split('。') if s.strip()]
            if sentences:
                avg_sentence_length = sum(len(s) for s in sentences) / len(sentences)
                
                # 理想句子长度：15-50字
                if 15 <= avg_sentence_length <= 50:
                    score += 10
                elif avg_sentence_length < 10:
                    score -= 10
                elif avg_sentence_length > 80:
                    score -= 15
            
            # 段落结构（通过换行符判断）
            paragraphs = [p.strip() for p in text.split('\n') if p.strip()]
            if len(paragraphs) >= 3:
                score += 5
            
            return min(100.0, max(0.0, score))
            
        except Exception as e:
            logger.error(f"计算可读性评分失败: {e}")
            return 70.0
    
    def _calculate_information_density(self, text: str) -> float:
        """
        计算信息密度评分
        基于实体数量、数字、专有名词等
        """
        try:
            score = 60.0
            
            # 数字和日期的出现频率
            import re
            numbers = re.findall(r'\d+', text)
            if len(numbers) >= 5:
                score += 15
            elif len(numbers) >= 2:
                score += 10
            
            # 引号内容（引用）
            quotes = re.findall(r'["""]([^"""]+)["""]', text)
            if len(quotes) >= 2:
                score += 10
            elif len(quotes) >= 1:
                score += 5
            
            # 专业术语和关键词密度
            # 检查是否包含常见的新闻关键词
            news_keywords = [
                '报道', '消息', '记者', '采访', '表示', '指出', '认为',
                '发布', '宣布', '透露', '显示', '数据', '研究', '调查'
            ]
            keyword_count = sum(1 for keyword in news_keywords if keyword in text)
            if keyword_count >= 5:
                score += 15
            elif keyword_count >= 3:
                score += 10
            
            # 文本长度与信息量的比例
            text_length = len(text)
            if text_length > 0:
                info_ratio = (len(numbers) + len(quotes) * 2 + keyword_count) / (text_length / 100)
                if info_ratio >= 2:
                    score += 10
            
            return min(100.0, max(0.0, score))
            
        except Exception as e:
            logger.error(f"计算信息密度评分失败: {e}")
            return 60.0
    
    def _calculate_language_quality(self, text: str) -> float:
        """
        计算语言质量评分
        基于标点符号使用、重复内容、语法结构等
        """
        try:
            score = 70.0
            
            # 标点符号使用
            punctuation_count = sum(1 for c in text if c in '。！？，、；：""''（）')
            text_length = len(text)
            if text_length > 0:
                punctuation_ratio = punctuation_count / text_length
                if 0.05 <= punctuation_ratio <= 0.15:
                    score += 10
                elif punctuation_ratio < 0.02:
                    score -= 15
            
            # 检查重复内容
            sentences = [s.strip() for s in text.split('。') if s.strip()]
            unique_sentences = set(sentences)
            if len(sentences) > 0:
                uniqueness_ratio = len(unique_sentences) / len(sentences)
                if uniqueness_ratio >= 0.9:
                    score += 10
                elif uniqueness_ratio < 0.7:
                    score -= 15
            
            # 检查是否有明显的语法错误标志
            # 连续重复字符
            import re
            repeated_chars = re.findall(r'(.)\1{3,}', text)
            if repeated_chars:
                score -= 10
            
            # 检查是否包含常见的错误模式
            error_patterns = ['。。', '，，', '  ', '？？', '！！']
            error_count = sum(1 for pattern in error_patterns if pattern in text)
            if error_count > 0:
                score -= error_count * 5
            
            # 检查是否有完整的句子结构
            if sentences:
                complete_sentences = sum(1 for s in sentences if len(s) >= 10)
                if complete_sentences / len(sentences) >= 0.8:
                    score += 10
            
            return min(100.0, max(0.0, score))
            
        except Exception as e:
            logger.error(f"计算语言质量评分失败: {e}")
            return 70.0


# 全局单例
_quality_service = None


def get_quality_assessment_service() -> QualityAssessmentService:
    """获取质量评估服务单例"""
    global _quality_service
    if _quality_service is None:
        _quality_service = QualityAssessmentService()
    return _quality_service
