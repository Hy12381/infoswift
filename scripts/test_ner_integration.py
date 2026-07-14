"""
命名实体识别（NER）集成测试脚本

测试内容：
1. NER服务基本功能
2. 实体提取准确性
3. 实体API接口
4. 实体统计功能
"""

import os
import sys
import django
import time
from pathlib import Path

# 添加项目根目录到 Python 路径
project_root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(project_root))

# 配置 Django 环境
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from news.models import Article
from services.ai.ner import get_ner_service
import requests


def test_ner_service():
    """测试NER服务基本功能"""
    print("\n" + "="*60)
    print("测试1: NER服务基本功能")
    print("="*60)
    
    ner_service = get_ner_service()
    
    # 检查服务是否可用
    print(f"✓ NER服务可用: {ner_service.is_available()}")
    
    # 获取模型信息
    model_info = ner_service.get_model_info()
    print(f"✓ 模型名称: {model_info['model_name']}")
    print(f"✓ 设备: {model_info['device']}")
    print(f"✓ 支持的实体类型: {', '.join(model_info['entity_types'])}")
    
    return ner_service


def test_entity_extraction(ner_service):
    """测试实体提取准确性"""
    print("\n" + "="*60)
    print("测试2: 实体提取准确性")
    print("="*60)
    
    # 测试文本
    test_texts = [
        {
            'text': '苹果公司CEO蒂姆·库克在加利福尼亚州库比蒂诺的苹果园区宣布，将于2024年9月发布新款iPhone 16。',
            'expected': {
                '人名': ['蒂姆·库克'],
                '地名': ['加利福尼亚州', '库比蒂诺'],
                '机构名': ['苹果公司', '苹果园区'],
                '时间': ['2024年9月']
            }
        },
        {
            'text': '中国科学院院士张三在北京大学发表演讲，讨论人工智能在医疗领域的应用。',
            'expected': {
                '人名': ['张三'],
                '地名': ['北京'],
                '机构名': ['中国科学院', '北京大学']
            }
        },
        {
            'text': '特斯拉公司在上海工厂生产的Model 3电动汽车销量突破100万辆。',
            'expected': {
                '地名': ['上海'],
                '机构名': ['特斯拉公司'],
                '数字': ['100万']
            }
        }
    ]
    
    total_tests = 0
    passed_tests = 0
    
    for i, test_case in enumerate(test_texts, 1):
        print(f"\n测试用例 {i}:")
        print(f"文本: {test_case['text'][:50]}...")
        
        start_time = time.time()
        entities = ner_service.extract_entities(test_case['text'])
        duration = time.time() - start_time
        
        print(f"✓ 提取耗时: {duration:.2f}秒")
        print(f"✓ 识别到的实体:")
        
        for entity_type, entity_list in entities.items():
            print(f"  - {entity_type}: {', '.join(entity_list)}")
            total_tests += 1
            
            # 检查是否识别到预期的实体类型
            if entity_type in test_case['expected']:
                passed_tests += 1
        
        # 检查是否有遗漏的实体类型
        for expected_type in test_case['expected']:
            if expected_type not in entities:
                print(f"  ⚠ 未识别到预期的实体类型: {expected_type}")
    
    accuracy = (passed_tests / total_tests * 100) if total_tests > 0 else 0
    print(f"\n实体类型识别准确率: {accuracy:.1f}% ({passed_tests}/{total_tests})")
    
    return accuracy


def test_entity_api():
    """测试实体API接口"""
    print("\n" + "="*60)
    print("测试3: 实体API接口")
    print("="*60)
    
    base_url = "http://127.0.0.1:8000"
    
    # 获取一篇有实体的文章
    articles = Article.objects.filter(
        entities__isnull=False
    ).exclude(entities={})[:1]
    
    if not articles:
        print("⚠ 没有找到有实体的文章，跳过API测试")
        return
    
    article = articles[0]
    print(f"✓ 测试文章: {article.title}")
    
    # 测试获取文章实体接口
    print("\n测试 GET /api/articles/{id}/entities")
    response = requests.get(f"{base_url}/api/articles/{article.id}/entities/")
    
    if response.status_code == 200:
        data = response.json()
        print(f"✓ 状态码: {response.status_code}")
        print(f"✓ 文章ID: {data['article_id']}")
        print(f"✓ 实体类型数量: {len(data['entities'])}")
        
        for entity_type, entity_list in data['entities'].items():
            print(f"  - {entity_type}: {len(entity_list)}个")
    else:
        print(f"✗ 请求失败，状态码: {response.status_code}")
        print(f"  响应: {response.text}")
    
    # 测试实体统计接口
    print("\n测试 GET /api/articles/entity-stats")
    response = requests.get(f"{base_url}/api/articles/entity-stats/")
    
    if response.status_code == 200:
        data = response.json()
        print(f"✓ 状态码: {response.status_code}")
        print(f"✓ 总文章数: {data['total_articles']}")
        print(f"✓ 实体类型: {', '.join(data['entity_types'])}")
        
        # 显示Top实体
        for entity_type, stats in data['statistics'].items():
            print(f"\n  {entity_type} Top 5:")
            for item in stats[:5]:
                print(f"    - {item['entity']}: {item['count']}次")
    else:
        print(f"✗ 请求失败，状态码: {response.status_code}")
        print(f"  响应: {response.text}")


def test_entity_extraction_task():
    """测试实体提取任务"""
    print("\n" + "="*60)
    print("测试4: 实体提取任务")
    print("="*60)
    
    # 获取一篇没有实体的文章
    articles = Article.objects.filter(
        entities__isnull=True
    ) | Article.objects.filter(entities={})
    
    articles = articles[:1]
    
    if not articles:
        print("⚠ 没有找到未提取实体的文章")
        return
    
    article = articles[0]
    print(f"✓ 测试文章: {article.title}")
    print(f"  内容长度: {len(article.content_text)}字符")
    
    # 手动触发实体提取
    from news.tasks import extract_entities
    
    print("\n开始提取实体...")
    start_time = time.time()
    
    try:
        extract_entities(article.id)
        duration = time.time() - start_time
        
        # 重新加载文章
        article.refresh_from_db()
        
        if article.entities:
            print(f"✓ 实体提取成功，耗时: {duration:.2f}秒")
            print(f"✓ 识别到的实体:")
            
            total_entities = 0
            for entity_type, entity_list in article.entities.items():
                count = len(entity_list)
                total_entities += count
                print(f"  - {entity_type}: {count}个")
                # 显示前3个实体
                if entity_list:
                    print(f"    示例: {', '.join(entity_list[:3])}")
            
            print(f"\n✓ 总共识别 {total_entities} 个实体")
        else:
            print(f"⚠ 实体提取完成但未识别到实体，耗时: {duration:.2f}秒")
    
    except Exception as e:
        print(f"✗ 实体提取失败: {e}")


def generate_test_report():
    """生成测试报告"""
    print("\n" + "="*60)
    print("测试总结")
    print("="*60)
    
    # 统计有实体的文章
    articles_with_entities = Article.objects.filter(
        entities__isnull=False
    ).exclude(entities={})
    
    total_articles = Article.objects.count()
    articles_with_entities_count = articles_with_entities.count()
    
    print(f"\n文章统计:")
    print(f"  - 总文章数: {total_articles}")
    print(f"  - 已提取实体的文章: {articles_with_entities_count}")
    print(f"  - 提取覆盖率: {articles_with_entities_count/total_articles*100:.1f}%")
    
    # 统计实体类型分布
    from collections import Counter
    entity_type_counter = Counter()
    
    for article in articles_with_entities:
        if article.entities:
            for entity_type in article.entities.keys():
                entity_type_counter[entity_type] += 1
    
    if entity_type_counter:
        print(f"\n实体类型分布:")
        for entity_type, count in entity_type_counter.most_common():
            print(f"  - {entity_type}: {count}篇文章")
    
    print("\n" + "="*60)
    print("测试完成！")
    print("="*60)


def main():
    """主函数"""
    print("\n" + "="*60)
    print("命名实体识别（NER）集成测试")
    print("="*60)
    
    try:
        # 测试1: NER服务基本功能
        ner_service = test_ner_service()
        
        # 测试2: 实体提取准确性
        accuracy = test_entity_extraction(ner_service)
        
        # 测试3: 实体API接口
        test_entity_api()
        
        # 测试4: 实体提取任务
        test_entity_extraction_task()
        
        # 生成测试报告
        generate_test_report()
        
        # 评估结果
        print("\n" + "="*60)
        print("评估结果")
        print("="*60)
        
        if accuracy >= 80:
            print(f"✓ 实体识别准确率达标: {accuracy:.1f}% (目标≥80%)")
        else:
            print(f"⚠ 实体识别准确率未达标: {accuracy:.1f}% (目标≥80%)")
        
    except Exception as e:
        print(f"\n✗ 测试过程中出现错误: {e}")
        import traceback
        traceback.print_exc()


if __name__ == '__main__':
    main()
