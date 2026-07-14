from celery import shared_task
from django.utils import timezone
from datetime import datetime
import logging
import time

from .models import Source, Article, Summary, Tag
from services.content_fetcher import ContentFetcherService
from services.deduplication import DeduplicationService
from services.summary import SummaryService

logger = logging.getLogger('celery')


@shared_task
def fetch_rss_feeds():
    """
    定时任务：抓取所有活跃的 RSS 源
    """
    logger.info('开始执行 RSS 抓取任务')
    sources = Source.objects.filter(is_active=True)
    
    for source in sources:
        # 异步触发单个源的抓取
        fetch_one_source.delay(source.id)
    
    logger.info(f'已触发 {sources.count()} 个 RSS 源的抓取任务')


@shared_task(bind=True, max_retries=3)
def fetch_one_source(self, source_id):
    """
    抓取单个 RSS 源
    
    Args:
        source_id: RSS 源 ID
    """
    start_time = time.time()
    
    try:
        source = Source.objects.get(id=source_id)
        
        # 记录开始日志
        logger.info(
            f'开始抓取RSS源',
            extra={
                'task': 'fetch_one_source',
                'source_id': source_id,
                'source_name': source.name,
                'source_url': source.rss_url,
            }
        )
        
        # 初始化服务
        fetcher = ContentFetcherService()
        dedup = DeduplicationService()
        
        # 1. 拉取 RSS
        entries = fetcher.fetch_rss_feed(source.rss_url, max_entries=50)
        
        new_articles_count = 0
        skipped_count = 0
        error_count = 0
        
        for entry in entries:
            url = entry.get('link', '')
            if not url:
                continue
            
            try:
                # 2. URL 去重检查
                if Article.objects.filter(url=url).exists():
                    skipped_count += 1
                    continue
                
                # 3. 抓取正文
                content_text, content_html = fetcher.extract_content(url)
                
                # 如果正文提取失败，使用 RSS summary
                if not content_text:
                    content_text = fetcher.clean_text(entry.get('summary', ''))
                    content_html = entry.get('summary', '')
                
                # 4. 长度校验
                if len(content_text) < 50:
                    logger.warning(
                        f'文章内容过短，跳过',
                        extra={
                            'task': 'fetch_one_source',
                            'source_id': source_id,
                            'url': url,
                            'content_length': len(content_text),
                        }
                    )
                    skipped_count += 1
                    continue
                
                # 5. 计算 SimHash
                simhash = dedup.calculate_simhash(content_text)
                
                # 6. SimHash 去重检查
                recent_simhashes = dedup.get_recent_simhashes(limit=1000)
                if dedup.is_duplicate(simhash, recent_simhashes):
                    logger.info(
                        f'检测到重复内容，跳过',
                        extra={
                            'task': 'fetch_one_source',
                            'source_id': source_id,
                            'url': url,
                            'simhash': simhash,
                        }
                    )
                    skipped_count += 1
                    continue
                
                # 7. 语言检测
                language = fetcher.detect_language(content_text)
                
                # 8. 解析发布时间
                published_at = None
                if entry.get('published'):
                    try:
                        from dateutil import parser
                        published_at = parser.parse(entry['published'])
                    except:
                        pass
                
                # 9. 入库文章
                article = Article.objects.create(
                    source=source,
                    title=entry.get('title', '')[:500],
                    url=url[:255],  # URL 长度限制
                    author=entry.get('author', '')[:200] if entry.get('author') else None,
                    published_at=published_at,
                    language=language,
                    content_text=content_text,
                    content_html=content_html,
                    simhash=simhash
                )
                
                # 10. 添加默认标签
                if source.default_tag:
                    article.tags.add(source.default_tag)
                
                # 11. 触发摘要生成任务
                # 注意：摘要质量评估任务会在摘要生成完成后自动触发
                generate_summary.delay(article.id)
                
                # 12. 触发文章分类任务
                classify_article.delay(article.id)
                
                # 13. 触发情感分析任务
                analyze_sentiment.delay(article.id)
                
                # 14. 触发语义向量计算任务
                compute_semantic_vector.delay(article.id)
                
                # 15. 触发实体提取任务
                extract_entities.delay(article.id)
                
                # 16. 触发关键词提取任务
                extract_keywords.delay(article.id)
                
                # 17. 触发内容质量评估任务
                assess_article_quality.delay(article.id)
                
                new_articles_count += 1
                logger.info(
                    f'成功入库文章',
                    extra={
                        'task': 'fetch_one_source',
                        'source_id': source_id,
                        'article_id': article.id,
                        'article_title': article.title,
                        'url': url,
                        'language': language,
                    }
                )
                
                # 限制抓取速度
                time.sleep(10)
                
            except Exception as e:
                error_count += 1
                logger.error(
                    f'处理文章失败',
                    extra={
                        'task': 'fetch_one_source',
                        'source_id': source_id,
                        'url': url,
                        'error': str(e),
                        'error_type': type(e).__name__,
                    }
                )
        
        # 14. 更新最后抓取时间
        source.last_fetched_at = timezone.now()
        source.save()
        
        duration = time.time() - start_time
        logger.info(
            f'RSS源抓取完成',
            extra={
                'task': 'fetch_one_source',
                'source_id': source_id,
                'source_name': source.name,
                'new_articles': new_articles_count,
                'skipped': skipped_count,
                'errors': error_count,
                'duration_seconds': round(duration, 2),
            }
        )
        
    except Source.DoesNotExist:
        logger.error(
            f'RSS源不存在',
            extra={
                'task': 'fetch_one_source',
                'source_id': source_id,
                'error_type': 'SourceNotFound',
            }
        )
    except Exception as exc:
        duration = time.time() - start_time
        logger.error(
            f'RSS源抓取失败',
            extra={
                'task': 'fetch_one_source',
                'source_id': source_id,
                'error': str(exc),
                'error_type': type(exc).__name__,
                'duration_seconds': round(duration, 2),
                'retry_count': self.request.retries,
            }
        )
        # 指数退避重试
        retry_countdown = 30 * (2 ** self.request.retries)
        raise self.retry(exc=exc, countdown=retry_countdown)


@shared_task
def generate_summary(article_id):
    """
    生成文章摘要
    
    Args:
        article_id: 文章 ID
    """
    start_time = time.time()
    
    try:
        article = Article.objects.get(id=article_id)
        
        logger.info(
            '开始生成摘要',
            extra={
                'task': 'generate_summary',
                'article_id': article_id,
                'article_title': article.title,
                'content_length': len(article.content_text),
            }
        )
        
        # 初始化服务
        summary_service = SummaryService()
        
        # 生成摘要
        result = summary_service.generate_summary(article)
        
        # 保存或更新 Summary
        summary, created = Summary.objects.update_or_create(
            article=article,
            defaults={
                'method': result['method'],
                'model_name': result['model_name'],
                'summary_text': result['summary_text'],
                'char_len': result['char_len'],
            }
        )
        
        duration = time.time() - start_time
        
        # 记录详细日志
        logger.info(
            '摘要生成完成',
            extra={
                'task': 'generate_summary',
                'article_id': article_id,
                'article_title': article.title,
                'method': result['method'],
                'model_name': result.get('model_name', 'N/A'),
                'summary_length': result['char_len'],
                'duration_seconds': round(duration, 2),
            }
        )
        
        # 触发摘要质量评估任务
        assess_summary_quality.delay(summary.id)
        
    except Article.DoesNotExist:
        logger.error(
            '文章不存在',
            extra={
                'task': 'generate_summary',
                'article_id': article_id,
                'error_type': 'ArticleNotFound',
            }
        )
    except Exception as e:
        duration = time.time() - start_time
        logger.error(
            '摘要生成失败',
            extra={
                'task': 'generate_summary',
                'article_id': article_id,
                'error': str(e),
                'error_type': type(e).__name__,
                'duration_seconds': round(duration, 2),
            }
        )


@shared_task
def build_tfidf_index():
    """
    构建 TF-IDF 推荐索引
    """
    from services.recommendation import RecommendationService
    
    start_time = time.time()
    
    logger.info(
        '开始构建TF-IDF索引',
        extra={
            'task': 'build_tfidf_index',
        }
    )
    
    try:
        service = RecommendationService()
        success = service.build_tfidf_index()
        
        duration = time.time() - start_time
        
        if success:
            # 获取索引统计信息
            index_size = 0
            try:
                import os
                index_path = service.index_path
                if os.path.exists(index_path):
                    index_size = os.path.getsize(index_path)
            except:
                pass
            
            logger.info(
                'TF-IDF索引构建成功',
                extra={
                    'task': 'build_tfidf_index',
                    'duration_seconds': round(duration, 2),
                    'index_size_mb': round(index_size / (1024 * 1024), 2) if index_size > 0 else 0,
                }
            )
        else:
            logger.warning(
                'TF-IDF索引构建失败',
                extra={
                    'task': 'build_tfidf_index',
                    'duration_seconds': round(duration, 2),
                }
            )
            
    except Exception as e:
        duration = time.time() - start_time
        logger.error(
            'TF-IDF索引构建异常',
            extra={
                'task': 'build_tfidf_index',
                'error': str(e),
                'error_type': type(e).__name__,
                'duration_seconds': round(duration, 2),
            }
        )



@shared_task
def classify_article(article_id):
    """
    对文章进行AI分类
    
    Args:
        article_id: 文章 ID
    """
    start_time = time.time()
    
    try:
        article = Article.objects.get(id=article_id)
        
        logger.info(
            '开始文章分类',
            extra={
                'task': 'classify_article',
                'article_id': article_id,
                'article_title': article.title,
            }
        )
        
        # 导入分类服务
        from services.ai.classification import get_classification_service
        
        classification_service = get_classification_service()
        
        # 检查服务是否可用
        if not classification_service.is_available():
            logger.warning(
                '文章分类服务未配置，跳过分类',
                extra={
                    'task': 'classify_article',
                    'article_id': article_id,
                }
            )
            return
        
        # 执行分类
        categories = classification_service.classify(article.content_text)
        
        # 保存分类结果
        if categories:
            # 将分类结果直接存储为列表（JSONField会自动处理）
            article.ai_categories = categories
            article.save(update_fields=['ai_categories'])
            
            duration = time.time() - start_time
            
            logger.info(
                '文章分类完成',
                extra={
                    'task': 'classify_article',
                    'article_id': article_id,
                    'article_title': article.title,
                    'categories': categories,
                    'duration_seconds': round(duration, 2),
                }
            )
            
            # 检查性能要求（≤2秒）
            if duration > 2.0:
                logger.warning(
                    '文章分类耗时超过2秒',
                    extra={
                        'task': 'classify_article',
                        'article_id': article_id,
                        'duration_seconds': round(duration, 2),
                        'threshold_seconds': 2.0,
                    }
                )
        else:
            logger.warning(
                '文章分类未返回结果',
                extra={
                    'task': 'classify_article',
                    'article_id': article_id,
                }
            )
        
    except Article.DoesNotExist:
        logger.error(
            '文章不存在',
            extra={
                'task': 'classify_article',
                'article_id': article_id,
                'error_type': 'ArticleNotFound',
            }
        )
    except Exception as e:
        duration = time.time() - start_time
        logger.error(
            '文章分类失败',
            extra={
                'task': 'classify_article',
                'article_id': article_id,
                'error': str(e),
                'error_type': type(e).__name__,
                'duration_seconds': round(duration, 2),
            }
        )



@shared_task
def analyze_sentiment(article_id):
    """
    对文章进行情感分析
    
    Args:
        article_id: 文章 ID
    """
    start_time = time.time()
    
    try:
        article = Article.objects.get(id=article_id)
        
        logger.info(
            '开始情感分析',
            extra={
                'task': 'analyze_sentiment',
                'article_id': article_id,
                'article_title': article.title,
            }
        )
        
        # 导入情感分析服务
        from services.ai.sentiment import get_sentiment_service
        
        sentiment_service = get_sentiment_service()
        
        # 检查服务是否可用
        if not sentiment_service.is_available():
            logger.warning(
                '情感分析服务未配置，跳过分析',
                extra={
                    'task': 'analyze_sentiment',
                    'article_id': article_id,
                }
            )
            return
        
        # 执行情感分析
        sentiment, sentiment_score = sentiment_service.analyze(article.content_text)
        
        # 保存分析结果
        article.sentiment = sentiment
        article.sentiment_score = sentiment_score
        article.save(update_fields=['sentiment', 'sentiment_score'])
        
        duration = time.time() - start_time
        
        logger.info(
            '情感分析完成',
            extra={
                'task': 'analyze_sentiment',
                'article_id': article_id,
                'article_title': article.title,
                'sentiment': sentiment,
                'sentiment_score': round(sentiment_score, 2),
                'duration_seconds': round(duration, 2),
            }
        )
        
    except Article.DoesNotExist:
        logger.error(
            '文章不存在',
            extra={
                'task': 'analyze_sentiment',
                'article_id': article_id,
                'error_type': 'ArticleNotFound',
            }
        )
    except Exception as e:
        duration = time.time() - start_time
        logger.error(
            '情感分析失败',
            extra={
                'task': 'analyze_sentiment',
                'article_id': article_id,
                'error': str(e),
                'error_type': type(e).__name__,
                'duration_seconds': round(duration, 2),
            }
        )


@shared_task
def compute_semantic_vector(article_id):
    """
    计算文章的语义向量
    
    Args:
        article_id: 文章 ID
    """
    start_time = time.time()
    
    try:
        article = Article.objects.get(id=article_id)
        
        logger.info(
            '开始计算语义向量',
            extra={
                'task': 'compute_semantic_vector',
                'article_id': article_id,
                'article_title': article.title,
            }
        )
        
        # 导入语义向量服务
        from services.ai.semantic_vector import get_semantic_vector_service
        
        semantic_service = get_semantic_vector_service()
        
        # 检查服务是否可用
        if not semantic_service.is_available():
            logger.warning(
                '语义向量服务未配置，跳过计算',
                extra={
                    'task': 'compute_semantic_vector',
                    'article_id': article_id,
                }
            )
            return
        
        # 准备文本（标题 + 内容）
        text = f"{article.title} {article.content_text}"
        
        # 计算语义向量
        embedding = semantic_service.encode(text)
        
        if embedding is not None:
            # 将numpy数组转换为列表存储
            article.semantic_vector = embedding.tolist()
            article.save(update_fields=['semantic_vector'])
            
            duration = time.time() - start_time
            
            logger.info(
                '语义向量计算完成',
                extra={
                    'task': 'compute_semantic_vector',
                    'article_id': article_id,
                    'article_title': article.title,
                    'vector_dimension': len(embedding),
                    'duration_seconds': round(duration, 2),
                }
            )
        else:
            logger.warning(
                '语义向量计算失败',
                extra={
                    'task': 'compute_semantic_vector',
                    'article_id': article_id,
                }
            )
        
    except Article.DoesNotExist:
        logger.error(
            '文章不存在',
            extra={
                'task': 'compute_semantic_vector',
                'article_id': article_id,
                'error_type': 'ArticleNotFound',
            }
        )
    except Exception as e:
        duration = time.time() - start_time
        logger.error(
            '语义向量计算失败',
            extra={
                'task': 'compute_semantic_vector',
                'article_id': article_id,
                'error': str(e),
                'error_type': type(e).__name__,
                'duration_seconds': round(duration, 2),
            }
        )


@shared_task
def extract_entities(article_id):
    """
    提取文章中的命名实体
    
    Args:
        article_id: 文章 ID
    """
    start_time = time.time()
    
    try:
        article = Article.objects.get(id=article_id)
        
        logger.info(
            '开始提取实体',
            extra={
                'task': 'extract_entities',
                'article_id': article_id,
                'article_title': article.title,
            }
        )
        
        # 导入NER服务
        from services.ai.ner import get_ner_service
        
        ner_service = get_ner_service()
        
        # 检查服务是否可用
        if not ner_service.is_available():
            logger.warning(
                'NER服务未配置，跳过提取',
                extra={
                    'task': 'extract_entities',
                    'article_id': article_id,
                }
            )
            return
        
        # 提取实体
        entities = ner_service.extract_entities(article.content_text)
        
        if entities:
            # 保存实体结果
            article.entities = entities
            article.save(update_fields=['entities'])
            
            duration = time.time() - start_time
            total_entities = sum(len(v) for v in entities.values())
            
            logger.info(
                '实体提取完成',
                extra={
                    'task': 'extract_entities',
                    'article_id': article_id,
                    'article_title': article.title,
                    'total_entities': total_entities,
                    'entity_types': list(entities.keys()),
                    'duration_seconds': round(duration, 2),
                }
            )
        else:
            logger.warning(
                '未识别到实体',
                extra={
                    'task': 'extract_entities',
                    'article_id': article_id,
                }
            )
        
    except Article.DoesNotExist:
        logger.error(
            '文章不存在',
            extra={
                'task': 'extract_entities',
                'article_id': article_id,
                'error_type': 'ArticleNotFound',
            }
        )
    except Exception as e:
        duration = time.time() - start_time
        logger.error(
            '实体提取失败',
            extra={
                'task': 'extract_entities',
                'article_id': article_id,
                'error': str(e),
                'error_type': type(e).__name__,
                'duration_seconds': round(duration, 2),
            }
        )


@shared_task
def extract_keywords(article_id):
    """
    提取文章关键词
    
    Args:
        article_id: 文章 ID
    """
    start_time = time.time()
    
    try:
        article = Article.objects.get(id=article_id)
        
        logger.info(
            '开始提取关键词',
            extra={
                'task': 'extract_keywords',
                'article_id': article_id,
                'article_title': article.title,
            }
        )
        
        # 导入关键词提取服务
        from services.ai.keyword_extraction import get_keyword_service
        
        keyword_service = get_keyword_service()
        
        # 检查服务是否可用
        if not keyword_service.is_available():
            logger.warning(
                '关键词提取服务未配置，跳过提取',
                extra={
                    'task': 'extract_keywords',
                    'article_id': article_id,
                }
            )
            return
        
        # 准备文本（标题 + 内容）
        text = f"{article.title} {article.content_text}"
        
        # 提取关键词（5-10个）
        keywords_with_scores = keyword_service.extract_keywords(
            text, 
            top_n=10,
            use_mmr=True,
            diversity=0.5
        )
        
        if keywords_with_scores:
            # 保存关键词（只保存关键词文本，不保存分数）
            keywords = [kw for kw, score in keywords_with_scores]
            article.keywords = keywords
            article.save(update_fields=['keywords'])
            
            duration = time.time() - start_time
            
            logger.info(
                '关键词提取完成',
                extra={
                    'task': 'extract_keywords',
                    'article_id': article_id,
                    'article_title': article.title,
                    'keyword_count': len(keywords),
                    'keywords': keywords[:5],  # 只记录前5个
                    'duration_seconds': round(duration, 2),
                }
            )
        else:
            logger.warning(
                '未提取到关键词',
                extra={
                    'task': 'extract_keywords',
                    'article_id': article_id,
                }
            )
        
    except Article.DoesNotExist:
        logger.error(
            '文章不存在',
            extra={
                'task': 'extract_keywords',
                'article_id': article_id,
                'error_type': 'ArticleNotFound',
            }
        )
    except Exception as e:
        duration = time.time() - start_time
        logger.error(
            '关键词提取失败',
            extra={
                'task': 'extract_keywords',
                'article_id': article_id,
                'error': str(e),
                'error_type': type(e).__name__,
                'duration_seconds': round(duration, 2),
            }
        )



@shared_task
def assess_summary_quality(summary_id):
    """
    评估摘要质量
    
    Args:
        summary_id: 摘要 ID
    """
    start_time = time.time()
    
    try:
        summary = Summary.objects.select_related('article').get(id=summary_id)
        article = summary.article
        
        logger.info(
            '开始评估摘要质量',
            extra={
                'task': 'assess_summary_quality',
                'summary_id': summary_id,
                'article_id': article.id,
                'article_title': article.title,
            }
        )
        
        # 导入质量评估服务
        from services.ai.quality_assessment import get_quality_assessment_service
        
        quality_service = get_quality_assessment_service()
        
        # 评估摘要质量
        quality_scores = quality_service.assess_summary_quality(
            original_text=article.content_text,
            summary_text=summary.summary_text
        )
        
        # 保存评估结果
        summary.rouge_score = quality_scores['rouge_l']
        summary.quality_score = quality_scores['overall_quality']
        summary.save(update_fields=['rouge_score', 'quality_score'])
        
        duration = time.time() - start_time
        
        logger.info(
            '摘要质量评估完成',
            extra={
                'task': 'assess_summary_quality',
                'summary_id': summary_id,
                'article_id': article.id,
                'article_title': article.title,
                'rouge_l': quality_scores['rouge_l'],
                'bleu': quality_scores['bleu'],
                'semantic_similarity': quality_scores['semantic_similarity'],
                'relevance': quality_scores['relevance'],
                'completeness': quality_scores['completeness'],
                'fluency': quality_scores['fluency'],
                'overall_quality': quality_scores['overall_quality'],
                'duration_seconds': round(duration, 2),
            }
        )
        
        # 如果质量分数低于60，记录警告
        if quality_scores['overall_quality'] < 60:
            logger.warning(
                '检测到低质量摘要',
                extra={
                    'task': 'assess_summary_quality',
                    'summary_id': summary_id,
                    'article_id': article.id,
                    'article_title': article.title,
                    'quality_score': quality_scores['overall_quality'],
                    'threshold': 60,
                }
            )
        
    except Summary.DoesNotExist:
        logger.error(
            '摘要不存在',
            extra={
                'task': 'assess_summary_quality',
                'summary_id': summary_id,
                'error_type': 'SummaryNotFound',
            }
        )
    except Exception as e:
        duration = time.time() - start_time
        logger.error(
            '摘要质量评估失败',
            extra={
                'task': 'assess_summary_quality',
                'summary_id': summary_id,
                'error': str(e),
                'error_type': type(e).__name__,
                'duration_seconds': round(duration, 2),
            }
        )



@shared_task
def assess_article_quality(article_id):
    """
    评估文章内容质量
    
    Args:
        article_id: 文章 ID
    """
    start_time = time.time()
    
    try:
        article = Article.objects.get(id=article_id)
        
        logger.info(
            '开始评估文章质量',
            extra={
                'task': 'assess_article_quality',
                'article_id': article_id,
                'article_title': article.title,
            }
        )
        
        # 导入质量评估服务
        from services.ai.quality_assessment import get_quality_assessment_service
        
        quality_service = get_quality_assessment_service()
        
        # 评估文章质量
        quality_scores = quality_service.assess_article_quality(
            article_text=article.content_text,
            article_title=article.title
        )
        
        # 保存评估结果
        article.quality_score = quality_scores['overall_quality']
        article.save(update_fields=['quality_score'])
        
        duration = time.time() - start_time
        
        logger.info(
            '文章质量评估完成',
            extra={
                'task': 'assess_article_quality',
                'article_id': article_id,
                'article_title': article.title,
                'readability': quality_scores['readability'],
                'information_density': quality_scores['information_density'],
                'language_quality': quality_scores['language_quality'],
                'overall_quality': quality_scores['overall_quality'],
                'duration_seconds': round(duration, 2),
            }
        )
        
        # 如果质量分数低于60，记录警告
        if quality_scores['overall_quality'] < 60:
            logger.warning(
                '检测到低质量文章',
                extra={
                    'task': 'assess_article_quality',
                    'article_id': article_id,
                    'article_title': article.title,
                    'quality_score': quality_scores['overall_quality'],
                    'threshold': 60,
                }
            )
        
    except Article.DoesNotExist:
        logger.error(
            '文章不存在',
            extra={
                'task': 'assess_article_quality',
                'article_id': article_id,
                'error_type': 'ArticleNotFound',
            }
        )
    except Exception as e:
        duration = time.time() - start_time
        logger.error(
            '文章质量评估失败',
            extra={
                'task': 'assess_article_quality',
                'article_id': article_id,
                'error': str(e),
                'error_type': type(e).__name__,
                'duration_seconds': round(duration, 2),
            }
        )
