import jieba
import joblib
import os
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from datetime import timedelta
from django.utils import timezone
from django.conf import settings
import logging
import numpy as np
from typing import List, Tuple, Optional, Any, Dict

logger = logging.getLogger(__name__)


class RecommendationService:
    """推荐服务（支持TF-IDF和语义向量两种方法）"""
    
    def __init__(self):
        self.max_docs = settings.TFIDF_MAX_DOCS
        self.min_df = settings.TFIDF_MIN_DF
        self.index_file = os.path.join(settings.BASE_DIR, 'var', 'tfidf_index.pkl')
        self.similarity_threshold = 0.2
        self.semantic_threshold = 0.6  # 语义相似度阈值
    
    def chinese_tokenizer(self, text: str) -> List[str]:
        """
        中文分词函数
        
        Args:
            text: 文本内容
            
        Returns:
            分词列表
        """
        return jieba.lcut(text)
    
    def build_tfidf_index(self) -> bool:
        """
        构建 TF-IDF 索引
        
        Returns:
            是否成功
        """
        try:
            from news.models import Article
            
            logger.info('开始构建 TF-IDF 索引')
            
            # 1. 获取近 14 天或近 max_docs 篇文章
            cutoff_date = timezone.now() - timedelta(days=14)
            articles = Article.objects.filter(
                created_at__gte=cutoff_date
            ).order_by('-created_at')[:self.max_docs]
            
            if articles.count() == 0:
                logger.warning('没有文章可用于构建索引')
                return False
            
            logger.info(f'选取 {articles.count()} 篇文章构建索引')
            
            # 2. 准备语料
            corpus = []
            article_ids = []
            
            for article in articles:
                text = f"{article.title} {article.content_text}"
                corpus.append(text)
                article_ids.append(article.id)
            
            # 3. 构建 TF-IDF 向量器
            vectorizer = TfidfVectorizer(
                tokenizer=self.chinese_tokenizer,
                min_df=self.min_df,
                max_features=50000,
                lowercase=False
            )
            
            # 4. 生成 TF-IDF 矩阵
            tfidf_matrix = vectorizer.fit_transform(corpus)
            
            logger.info(f'TF-IDF 矩阵形状: {tfidf_matrix.shape}')
            
            # 5. 保存索引
            self._save_index(vectorizer, tfidf_matrix, article_ids)
            
            logger.info('TF-IDF 索引构建完成')
            return True
            
        except Exception as e:
            logger.error(f'TF-IDF 索引构建失败: {e}')
            return False
    
    def get_recommendations(
        self, 
        article_id: int, 
        top_n: int = 5,
        method: str = 'auto',
        user_history: Optional[List[int]] = None
    ) -> List[int]:
        """
        获取相似文章推荐
        
        Args:
            article_id: 文章 ID (如果为 None，则进行冷启动推荐)
            top_n: 返回数量
            method: 推荐方法 ('tfidf', 'semantic', 'auto')
            user_history: 用户历史浏览/收藏的文章ID列表
            
        Returns:
            推荐文章 ID 列表
        """
        try:
            from news.models import Article
            
            # 处理冷启动推荐 (article_id 为 None)
            if article_id is None:
                return self._get_cold_start_recommendations(top_n, user_history)
            
            # 获取目标文章
            try:
                article = Article.objects.get(id=article_id)
            except Article.DoesNotExist:
                logger.warning(f'文章 {article_id} 不存在，回退到冷启动推荐')
                return self._get_cold_start_recommendations(top_n, user_history)
            
            # 自动选择方法
            if method == 'auto':
                # 如果文章有语义向量,优先使用语义推荐
                if article.semantic_vector:
                    method = 'semantic'
                else:
                    method = 'tfidf'
            
            # 根据方法选择推荐策略
            if method == 'semantic' and article.semantic_vector:
                recommendations = self._get_semantic_recommendations(
                    article, 
                    top_n, 
                    user_history
                )
            else:
                recommendations = self._get_tfidf_recommendations(
                    article_id, 
                    top_n
                )
            
            # 如果推荐结果不足，使用热门推荐补充
            if len(recommendations) < top_n:
                logger.info(f'推荐结果不足 ({len(recommendations)}/{top_n})，使用热门文章补充')
                hot_articles = self._get_hot_articles(top_n - len(recommendations), exclude_ids=recommendations + ([article_id] if article_id else []) + (user_history or []))
                recommendations.extend(hot_articles)
            
            logger.info(
                f'为文章 {article_id} 生成推荐 ({method}方法), '
                f'返回 {len(recommendations)} 篇'
            )
            
            return recommendations
            
        except Exception as e:
            logger.error(f'获取推荐失败: {e}')
            return []

    def _get_cold_start_recommendations(self, top_n: int = 5, user_history: Optional[List[int]] = None) -> List[int]:
        """
        冷启动推荐策略：热门文章 + 随机探索
        
        Args:
            top_n: 返回数量
            user_history: 用户历史，用于去重
            
        Returns:
            推荐文章 ID 列表
        """
        try:
            from news.models import Article
            import random
            
            logger.info('执行冷启动推荐策略')
            
            # 排除已读文章
            exclude_ids = user_history or []
            
            # 1. 获取热门文章 (80% 比例)
            hot_count = int(top_n * 0.8)
            hot_articles = self._get_hot_articles(hot_count, exclude_ids)
            
            # 更新排除列表
            exclude_ids.extend(hot_articles)
            
            # 2. 获取随机探索文章 (20% 比例)
            random_count = top_n - len(hot_articles)
            random_articles = []
            
            if random_count > 0:
                # 获取近期的文章作为随机池
                recent_cutoff = timezone.now() - timedelta(days=7)
                candidate_ids = list(Article.objects.filter(
                    created_at__gte=recent_cutoff
                ).exclude(
                    id__in=exclude_ids
                ).values_list('id', flat=True)[:100])
                
                if candidate_ids:
                    # 随机采样
                    random_articles = random.sample(
                        candidate_ids, 
                        min(len(candidate_ids), random_count)
                    )
            
            recommendations = hot_articles + random_articles
            
            logger.info(f'冷启动推荐完成: {len(hot_articles)} 热门 + {len(random_articles)} 随机')
            return recommendations
            
        except Exception as e:
            logger.error(f'冷启动推荐失败: {e}')
            return []

    def _get_hot_articles(self, count: int, exclude_ids: List[int]) -> List[int]:
        """
        获取热门文章（基于发布时间倒序，未来可加入浏览量/点赞数）
        
        Args:
            count: 数量
            exclude_ids: 排除 ID 列表
            
        Returns:
            文章 ID 列表
        """
        from news.models import Article
        
        # 目前简单使用最新发布的文章作为"热门"
        # 实际项目中应结合 views, upvotes 等指标
        return list(Article.objects.exclude(
            id__in=exclude_ids
        ).order_by('-created_at')[:count].values_list('id', flat=True))

    
    def _get_tfidf_recommendations(self, article_id: int, top_n: int = 5) -> List[int]:
        """
        基于TF-IDF的推荐（原有方法）
        
        Args:
            article_id: 文章 ID
            top_n: 返回数量
            
        Returns:
            推荐文章 ID 列表
        """
        try:
            # 1. 加载索引
            vectorizer, tfidf_matrix, article_ids = self._load_index()
            
            if vectorizer is None:
                logger.warning('索引不存在，触发惰性构建')
                if self.build_tfidf_index():
                    vectorizer, tfidf_matrix, article_ids = self._load_index()
                else:
                    return []
            
            # 2. 找到目标文章的索引
            try:
                idx = article_ids.index(article_id)
            except ValueError:
                logger.warning(f'文章 {article_id} 不在索引中')
                return []
            
            # 3. 计算余弦相似度
            similarities = cosine_similarity(tfidf_matrix[idx:idx+1], tfidf_matrix).flatten()
            
            # 4. 排序并过滤
            similar_indices = similarities.argsort()[::-1]
            
            results = []
            for i in similar_indices:
                # 排除自身
                if i == idx:
                    continue
                
                # 相似度阈值过滤
                if similarities[i] < self.similarity_threshold:
                    break
                
                results.append(article_ids[i])
                
                if len(results) >= top_n:
                    break
            
            return results
            
        except Exception as e:
            logger.error(f'TF-IDF推荐失败: {e}')
            return []
    
    def _get_semantic_recommendations(
        self, 
        article: Any,
        top_n: int = 5,
        user_history: Optional[List[int]] = None
    ) -> List[int]:
        """
        基于语义向量的推荐（新方法）
        
        Args:
            article: 文章对象
            top_n: 返回数量
            user_history: 用户历史文章ID列表
            
        Returns:
            推荐文章 ID 列表
        """
        try:
            from news.models import Article
            
            # 获取目标文章的语义向量
            query_vector = np.array(article.semantic_vector)
            
            # 获取候选文章（有语义向量的文章）
            candidates = Article.objects.filter(
                semantic_vector__isnull=False
            ).exclude(
                id=article.id  # 排除自身
            ).order_by('-created_at')[:500]  # 限制候选集大小
            
            if not candidates:
                logger.warning('没有可用的候选文章')
                return []
            
            # 准备候选向量
            candidate_ids = []
            candidate_vectors = []
            
            for candidate in candidates:
                candidate_ids.append(candidate.id)
                candidate_vectors.append(np.array(candidate.semantic_vector))
            
            candidate_matrix = np.array(candidate_vectors)
            
            # 计算余弦相似度
            from services.ai.semantic_vector import get_semantic_vector_service
            semantic_service = get_semantic_vector_service()
            
            similarities = []
            for candidate_vector in candidate_vectors:
                sim = semantic_service.compute_similarity(query_vector, candidate_vector)
                similarities.append(sim)
            
            # 排序并过滤
            sorted_indices = np.argsort(similarities)[::-1]
            
            results = []
            for idx in sorted_indices:
                sim_score = similarities[idx]
                
                # 相似度阈值过滤
                if sim_score < self.semantic_threshold:
                    break
                
                candidate_id = candidate_ids[idx]
                
                # 如果提供了用户历史,调整权重
                if user_history and candidate_id in user_history:
                    # 降低已浏览文章的权重
                    sim_score *= 0.5
                
                results.append((candidate_id, sim_score))
                
                if len(results) >= top_n * 2:  # 多获取一些备选
                    break
            
            # 按相似度排序并返回top_n
            results.sort(key=lambda x: x[1], reverse=True)
            final_results = [article_id for article_id, _ in results[:top_n]]
            
            logger.info(
                f'语义推荐完成: 候选 {len(candidates)} 篇, '
                f'相似 {len(results)} 篇, 返回 {len(final_results)} 篇'
            )
            
            return final_results
            
        except Exception as e:
            logger.error(f'语义推荐失败: {e}')
            return []
    
    def _save_index(self, vectorizer: Any, tfidf_matrix: Any, article_ids: List[int]) -> None:
        """
        保存索引到文件
        
        Args:
            vectorizer: TF-IDF 向量器
            tfidf_matrix: TF-IDF 矩阵
            article_ids: 文章 ID 列表
        """
        try:
            # 确保目录存在
            os.makedirs(os.path.dirname(self.index_file), exist_ok=True)
            
            # 保存
            data = {
                'vectorizer': vectorizer,
                'tfidf_matrix': tfidf_matrix,
                'article_ids': article_ids
            }
            joblib.dump(data, self.index_file)
            
            logger.info(f'索引已保存到: {self.index_file}')
            
        except Exception as e:
            logger.error(f'保存索引失败: {e}')
    
    def _load_index(self) -> Tuple[Optional[Any], Optional[Any], Optional[List[int]]]:
        """
        从文件加载索引
        
        Returns:
            (vectorizer, tfidf_matrix, article_ids) 元组
        """
        try:
            if not os.path.exists(self.index_file):
                logger.warning(f'索引文件不存在: {self.index_file}')
                return None, None, None
            
            data = joblib.load(self.index_file)
            
            return (
                data['vectorizer'],
                data['tfidf_matrix'],
                data['article_ids']
            )
            
        except Exception as e:
            logger.error(f'加载索引失败: {e}')
            return None, None, None
