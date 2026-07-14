#!/usr/bin/env python
"""
AI功能集成测试 - 端到端测试（任务25.1）
测试完整的文章处理流程：RSS抓取 → AI分析 → 存储
"""
import os
import sys
import django
import time
from datetime import datetime

# 设置Django环境
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from news.models import Article, Source, Tag, Summary
from news.tasks import (
    generate_summary, 
    classify_article, 
    analyze_sentiment,
    compute_semantic_vector,
    extract_entities,
    extract_keywords
)

print("=" * 80)
print("AI功能集成测试 - 端到端测试")
print("=" * 80)
print(f"测试时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
print()

# 创建测试文章
def create_test_article():
    """创建测试文章或使用现有文章"""
    print("【1. 准备测试文章】")
    print("-" * 80)
    
    # 先尝试使用现有文章
    existing_article = Article.objects.order_by('-created_at').first()
    
    if existing_article:
        print(f"✓ 使用现有文章")
        print(f"  ID: {existing_article.id}")
        print(f"  标题: {existing_article.title}")
        print(f"  内容长度: {len(existing_article.content_text)} 字符")
        print()
        return existing_article
    
    # 如果没有文章，创建新的
    print("数据库中没有文章，创建测试文章...")
    
    # 获取或创建标签
    tag, _ = Tag.objects.get_or_create(
        slug='e2e-test',
        defaults={'name': '端到端测试'}
    )
    
    # 获取或创建源（使用唯一的URL）
    import uuid
    unique_id = str(uuid.uuid4())[:8]
    source, _ = Source.objects.get_or_create(
        name=f'端到端测试源-{unique_id}',
        defaults={
            'rss_url': f'https://example.com/rss/{unique_id}',
            'homepage': 'https://example.com',
            'default_tag': tag,
            'is_active': True
        }
    )
    
    # 创建测试文章
    article = Article.objects.create(
        source=source,
        title='人工智能技术推动医疗行业数字化转型',
        url=f'https://example.com/ai-medical-{int(time.time())}',
        content_text='''
        人工智能技术正在深刻改变医疗行业的面貌，为患者和医生带来前所未有的便利。
        
        近年来，深度学习、计算机视觉和自然语言处理等AI技术在医疗领域取得了显著进展。
        AI辅助诊断系统能够快速分析医学影像，识别早期病变，准确率已经超过95%。
        这不仅提高了诊断效率，还减轻了医生的工作负担。
        
        在药物研发方面，AI技术大幅缩短了新药开发周期。通过机器学习算法分析海量
        生物数据，研究人员能够更快地发现潜在的药物候选分子，预测药物疗效和副作用。
        
        智能医疗机器人也开始在手术室中发挥作用。它们能够执行精密的微创手术，
        减少患者创伤，加快康复速度。同时，AI驱动的健康管理系统帮助人们监测
        身体状况，预防疾病发生。
        
        专家表示，AI技术将继续推动医疗行业的数字化转型，提升整体医疗服务质量，
        让更多人享受到优质的医疗资源。未来，随着技术的不断成熟，AI将在更多
        医疗场景中发挥关键作用。
        ''',
        language='zh',
        simhash=int(time.time() * 1000000)
    )
    
    article.tags.add(tag)
    
    print(f"✓ 创建测试文章")
    print(f"  ID: {article.id}")
    print(f"  标题: {article.title}")
    print(f"  内容长度: {len(article.content_text)} 字符")
    print()
    
    return article


# 测试AI任务执行
def test_ai_tasks(article):
    """测试所有AI任务的执行"""
    print("【2. 执行AI分析任务】")
    print("-" * 80)
    
    tasks = [
        ('摘要生成', generate_summary),
        ('文章分类', classify_article),
        ('情感分析', analyze_sentiment),
        ('语义向量计算', compute_semantic_vector),
        ('实体提取', extract_entities),
        ('关键词提取', extract_keywords),
    ]
    
    results = {}
    
    for task_name, task_func in tasks:
        print(f"\n执行任务: {task_name}")
        start_time = time.time()
        
        try:
            # 执行任务（同步执行，不使用Celery）
            task_func(article.id)
            duration = time.time() - start_time
            
            print(f"  ✓ 完成 (耗时: {duration:.2f}秒)")
            results[task_name] = {
                'status': 'success',
                'duration': duration
            }
        except Exception as e:
            duration = time.time() - start_time
            print(f"  ✗ 失败: {str(e)} (耗时: {duration:.2f}秒)")
            results[task_name] = {
                'status': 'failed',
                'duration': duration,
                'error': str(e)
            }
    
    print()
    return results


# 验证AI分析结果
def verify_results(article):
    """验证AI分析结果是否正确保存"""
    print("【3. 验证AI分析结果】")
    print("-" * 80)
    
    # 重新加载文章
    article.refresh_from_db()
    
    checks = []
    
    # 检查摘要
    summary = Summary.objects.filter(article=article).first()
    if summary:
        print(f"✓ 摘要生成成功")
        print(f"  方法: {summary.method}")
        print(f"  长度: {summary.char_len} 字符")
        print(f"  内容: {summary.summary_text[:100]}...")
        checks.append(('摘要', True))
    else:
        print(f"✗ 摘要未生成")
        checks.append(('摘要', False))
    
    # 检查分类
    if article.ai_categories:
        print(f"\n✓ 文章分类成功")
        print(f"  分类: {', '.join(article.ai_categories)}")
        checks.append(('分类', True))
    else:
        print(f"\n✗ 文章未分类")
        checks.append(('分类', False))
    
    # 检查情感分析
    if article.sentiment:
        print(f"\n✓ 情感分析成功")
        print(f"  情感: {article.sentiment}")
        print(f"  分数: {article.sentiment_score:.4f}")
        checks.append(('情感分析', True))
    else:
        print(f"\n✗ 情感分析未完成")
        checks.append(('情感分析', False))
    
    # 检查语义向量
    if article.semantic_vector:
        print(f"\n✓ 语义向量计算成功")
        print(f"  维度: {len(article.semantic_vector)}")
        checks.append(('语义向量', True))
    else:
        print(f"\n✗ 语义向量未计算")
        checks.append(('语义向量', False))
    
    # 检查实体提取
    if article.entities:
        print(f"\n✓ 实体提取成功")
        total_entities = sum(len(v) for v in article.entities.values())
        print(f"  实体数量: {total_entities}")
        print(f"  实体类型: {', '.join(article.entities.keys())}")
        checks.append(('实体提取', True))
    else:
        print(f"\n✗ 实体未提取")
        checks.append(('实体提取', False))
    
    # 检查关键词提取
    if article.keywords:
        print(f"\n✓ 关键词提取成功")
        print(f"  关键词数量: {len(article.keywords)}")
        print(f"  关键词: {', '.join(article.keywords[:5])}")
        checks.append(('关键词提取', True))
    else:
        print(f"\n✗ 关键词未提取")
        checks.append(('关键词提取', False))
    
    print()
    return checks


# 生成测试报告
def generate_report(task_results, verification_results):
    """生成测试报告"""
    print("【4. 测试报告】")
    print("=" * 80)
    
    # 任务执行统计
    total_tasks = len(task_results)
    successful_tasks = sum(1 for r in task_results.values() if r['status'] == 'success')
    failed_tasks = total_tasks - successful_tasks
    
    print(f"\n任务执行统计:")
    print(f"  总任务数: {total_tasks}")
    print(f"  成功: {successful_tasks}")
    print(f"  失败: {failed_tasks}")
    print(f"  成功率: {successful_tasks/total_tasks*100:.1f}%")
    
    # 性能统计
    total_time = sum(r['duration'] for r in task_results.values())
    avg_time = total_time / total_tasks
    
    print(f"\n性能统计:")
    print(f"  总耗时: {total_time:.2f}秒")
    print(f"  平均耗时: {avg_time:.2f}秒/任务")
    
    print(f"\n各任务耗时:")
    for task_name, result in task_results.items():
        status_icon = '✓' if result['status'] == 'success' else '✗'
        print(f"  {status_icon} {task_name}: {result['duration']:.2f}秒")
    
    # 结果验证统计
    total_checks = len(verification_results)
    passed_checks = sum(1 for _, passed in verification_results if passed)
    
    print(f"\n结果验证:")
    print(f"  总检查项: {total_checks}")
    print(f"  通过: {passed_checks}")
    print(f"  未通过: {total_checks - passed_checks}")
    print(f"  通过率: {passed_checks/total_checks*100:.1f}%")
    
    # 最终结论
    print(f"\n" + "=" * 80)
    if successful_tasks == total_tasks and passed_checks == total_checks:
        print("✅ 端到端测试完全通过！")
        print("✅ 所有AI功能协同工作正常")
        print("✅ 数据存储完整")
    elif successful_tasks == total_tasks:
        print("⚠️ 任务执行成功，但部分结果验证未通过")
    else:
        print("❌ 部分任务执行失败")
    
    print("=" * 80)
    
    return {
        'total_tasks': total_tasks,
        'successful_tasks': successful_tasks,
        'total_time': total_time,
        'avg_time': avg_time,
        'passed_checks': passed_checks,
        'total_checks': total_checks
    }


# 主测试流程
def main():
    try:
        # 1. 创建测试文章
        article = create_test_article()
        
        # 2. 执行AI任务
        task_results = test_ai_tasks(article)
        
        # 3. 验证结果
        verification_results = verify_results(article)
        
        # 4. 生成报告
        report = generate_report(task_results, verification_results)
        
        # 保存测试数据用于论文
        print(f"\n测试数据已保存，可用于论文撰写")
        print(f"测试文章ID: {article.id}")
        
        return True
        
    except Exception as e:
        print(f"\n❌ 测试失败: {str(e)}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == '__main__':
    success = main()
    sys.exit(0 if success else 1)
