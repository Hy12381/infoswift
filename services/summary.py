import re
import jieba
import numpy as np
from typing import List, Set, Optional
import logging
from django.conf import settings

logger = logging.getLogger(__name__)


class SummaryService:
    """摘要生成服务"""
    
    def __init__(self):
        self.max_chars = settings.SUMMARY_MAX_CHARS
        self.gen_model_zh = settings.GEN_SUMMARY_MODEL_ZH
        self.gen_model_en = settings.GEN_SUMMARY_MODEL_EN
    
    def generate_summary(self, article) -> dict:
        """
        根据混合策略生成摘要
        
        Args:
            article: Article 模型实例
            
        Returns:
            包含 summary_text, method, model_name 的字典
        """
        text = article.content_text
        language = article.language
        char_count = len(text)
        
        logger.info(f'开始生成摘要，文章ID: {article.id}, 字数: {char_count}')
        
        # 策略：字数 < 500 使用 TextRank，>= 500 尝试生成式
        if char_count < 500:
            summary_text = self.textrank_summary(text)
            method = 'textrank'
            model_name = None
        else:
            # 尝试生成式摘要
            if language == 'zh' and self.gen_model_zh:
                summary_text = self.generative_summary(text, language)
                if summary_text:
                    method = 'generative'
                    model_name = self.gen_model_zh
                else:
                    # 回退到 TextRank
                    summary_text = self.textrank_summary(text)
                    method = 'hybrid'
                    model_name = None
            elif language == 'en' and self.gen_model_en:
                summary_text = self.generative_summary(text, language)
                if summary_text:
                    method = 'generative'
                    model_name = self.gen_model_en
                else:
                    summary_text = self.textrank_summary(text)
                    method = 'hybrid'
                    model_name = None
            else:
                # 没有配置生成式模型，使用 TextRank
                summary_text = self.textrank_summary(text)
                method = 'textrank'
                model_name = None
        
        char_len = len(summary_text)
        logger.info(f'摘要生成完成，方法: {method}, 长度: {char_len}')
        
        return {
            'summary_text': summary_text,
            'method': method,
            'model_name': model_name,
            'char_len': char_len
        }
    
    def textrank_summary(self, text: str, max_sentences: int = 3) -> str:
        """
        使用 TextRank 算法生成抽取式摘要
        
        Args:
            text: 文本内容
            max_sentences: 最多选取的句子数
            
        Returns:
            摘要文本
        """
        try:
            # 1. 句子切分
            sentences = self._split_sentences(text)
            
            if len(sentences) == 0:
                return text[:self.max_chars]
            
            if len(sentences) <= max_sentences:
                summary = ''.join(sentences)
                return summary[:self.max_chars]
            
            # 2. 分词
            tokenized = [set(jieba.lcut(sent)) for sent in sentences]
            
            # 3. 构建相似度矩阵
            n = len(sentences)
            similarity_matrix = np.zeros((n, n))
            
            for i in range(n):
                for j in range(i + 1, n):
                    sim = self._calculate_similarity(tokenized[i], tokenized[j])
                    similarity_matrix[i][j] = sim
                    similarity_matrix[j][i] = sim
            
            # 4. PageRank 计算
            scores = self._pagerank(similarity_matrix)
            
            # 5. 选取 top 句子
            ranked_indices = np.argsort(scores)[::-1][:max_sentences]
            
            # 6. 按原文顺序排列
            ranked_indices = sorted(ranked_indices)
            
            # 7. 拼接并截断
            summary = ''.join([sentences[i] for i in ranked_indices])
            return summary[:self.max_chars]
            
        except Exception as e:
            logger.error(f'TextRank 摘要生成失败: {e}')
            return text[:self.max_chars]
    
    def _split_sentences(self, text: str) -> List[str]:
        """
        句子切分
        
        Args:
            text: 文本内容
            
        Returns:
            句子列表
        """
        # 按句子分隔符切分
        sentences = re.split(r'[。！？；…\n]+', text)
        
        # 过滤短句
        sentences = [s.strip() for s in sentences if len(s.strip()) >= 4]
        
        return sentences
    
    def _calculate_similarity(self, sent1: Set, sent2: Set) -> float:
        """
        计算两个句子的相似度（基于词集合的 Jaccard 相似度）
        
        Args:
            sent1: 第一个句子的词集合
            sent2: 第二个句子的词集合
            
        Returns:
            相似度分数
        """
        if len(sent1) == 0 or len(sent2) == 0:
            return 0.0
        
        intersection = sent1 & sent2
        union = sent1 | sent2
        
        if len(union) == 0:
            return 0.0
        
        return len(intersection) / len(union)
    
    def _pagerank(self, similarity_matrix: np.ndarray, d: float = 0.85, max_iter: int = 100) -> np.ndarray:
        """
        PageRank 算法
        
        Args:
            similarity_matrix: 相似度矩阵
            d: 阻尼系数
            max_iter: 最大迭代次数
            
        Returns:
            每个句子的得分
        """
        n = similarity_matrix.shape[0]
        
        # 初始化得分
        scores = np.ones(n) / n
        
        # 归一化相似度矩阵
        row_sums = similarity_matrix.sum(axis=1)
        row_sums[row_sums == 0] = 1  # 避免除零
        transition_matrix = similarity_matrix / row_sums[:, np.newaxis]
        
        # 迭代计算
        for _ in range(max_iter):
            new_scores = (1 - d) / n + d * transition_matrix.T.dot(scores)
            
            # 检查收敛
            if np.allclose(scores, new_scores, atol=1e-6):
                break
            
            scores = new_scores
        
        return scores
    
    def generative_summary(self, text: str, language: str) -> Optional[str]:
        """
        使用生成式模型生成摘要（可选）
        
        Args:
            text: 文本内容
            language: 语言代码
            
        Returns:
            摘要文本，失败返回 None
        """
        try:
            # 导入生成式摘要服务
            from services.ai.generative_summary import get_generative_summary_service
            
            gen_service = get_generative_summary_service()
            
            # 检查是否可用
            if not gen_service.is_available(language):
                logger.info(f'生成式摘要模型未配置: {language}')
                return None
            
            # 生成摘要
            summary = gen_service.generate_summary(text, language)
            
            if summary:
                logger.info(f'生成式摘要成功，长度: {len(summary)}')
                return summary
            else:
                logger.warning('生成式摘要失败，将回退到TextRank')
                return None
                
        except Exception as e:
            logger.error(f'生成式摘要异常: {e}')
            return None
