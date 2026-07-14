#!/usr/bin/env python
"""
AI功能集成测试 - 准确率评估（任务25.3）
评估各AI功能的准确率
"""
import os
import sys
import django

# 设置Django环境
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from datetime import datetime
from services.ai.classification import get_classification_service
from services.ai.sentiment import get_sentiment_service
from services.ai.ner import get_ner_service
from services.ai.keyword_extraction import get_keyword_service

print("=" * 80)
print("AI功能集成测试 - 准确率评估")
print("=" * 80)
print(f"测试时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
print()

# 测试数据集（带标注的真实标签）
test_dataset = [
    {
        'title': '苹果公司发布新款iPhone 15',
        'content': '苹果公司今天在秋季发布会上正式发布了iPhone 15系列手机，采用全新的A17芯片，性能提升显著。',
        'expected_categories': ['科技'],
        'expected_sentiment': 'neutral',
        'expected_entities': {'ORG': ['苹果公司'], 'PRODUCT': ['iPhone 15', 'A17芯片']},
        'expected_keywords': ['苹果', 'iPhone', '发布', '芯片']
    },
    {
        'title': '中国股市今日大涨创新高',
        'content': '今日A股市场表现强劲，上证指数上涨2.5%，深证成指上涨3.1%。科技股和新能源板块领涨，投资者信心明显增强。',
        'expected_categories': ['财经'],
        'expected_sentiment': 'positive',
        'expected_entities': {'LOC': ['中国'], 'ORG': ['A股']},
        'expected_keywords': ['股市', '上涨', '指数', '科技股']
    },
    {
        'title': '世界杯决赛精彩纷呈',
        'content': '昨晚进行的世界杯决赛中，阿根廷队经过点球大战战胜法国队，时隔36年再次夺得世界杯冠军。梅西终于圆梦。',
        'expected_categories': ['体育'],
        'expected_sentiment': 'positive',
        'expected_entities': {'LOC': ['阿根廷', '法国'], 'PER': ['梅西']},
        'expected_keywords': ['世界杯', '决赛', '阿根廷', '梅西']
    },
    {
        'title': '新冠疫情防控措施调整',
        'content': '国家卫健委今日宣布调整新冠疫情防控措施，优化核酸检测策略，减少对居民日常生活的影响。',
        'expected_categories': ['社会', '健康'],
        'expected_sentiment': 'neutral',
        'expected_entities': {'ORG': ['国家卫健委']},
        'expected_keywords': ['疫情', '防控', '核酸', '检测']
    },
    {
        'title': '教育部发布新政策促进教育公平',
        'content': '教育部近日发布关于促进教育公平的新政策，要求加大对农村和贫困地区教育的投入，改善办学条件。',
        'expected_categories': ['教育'],
        'expected_sentiment': 'positive',
        'expected_entities': {'ORG': ['教育部']},
        'expected_keywords': ['教育', '政策', '公平', '农村']
    },
    {
        'title': '交通事故导致高速公路拥堵',
        'content': '今晨京沪高速发生严重交通事故，造成3人死亡，5人受伤。事故导致高速公路严重拥堵，交警正在现场处理。',
        'expected_categories': ['社会'],
        'expected_sentiment': 'negative',
        'expected_entities': {'LOC': ['京沪高速']},
        'expected_keywords': ['交通', '事故', '高速', '拥堵']
    },
    {
        'title': '人工智能技术推动医疗行业发展',
        'content': '人工智能技术在医疗领域取得重大突破，AI辅助诊断系统准确率超过95%，大幅提高了诊断效率。',
        'expected_categories': ['科技', '健康'],
        'expected_sentiment': 'positive',
        'expected_entities': {},
        'expected_keywords': ['人工智能', '医疗', '诊断', 'AI']
    },
    {
        'title': '房地产市场持续低迷',
        'content': '最新数据显示，全国房地产销售额同比下降15%，多个城市房价出现下跌。专家预计市场调整还将持续。',
        'expected_categories': ['财经'],
        'expected_sentiment': 'negative',
        'expected_entities': {},
        'expected_keywords': ['房地产', '市场', '下降', '房价']
    },
    {
        'title': '中国女排夺得世界冠军',
        'content': '在昨晚结束的女排世界杯决赛中，中国女排以3:1战胜巴西队，成功卫冕世界冠军。全队表现出色，展现了顽强拼搏精神。',
        'expected_categories': ['体育'],
        'expected_sentiment': 'positive',
        'expected_entities': {'LOC': ['中国', '巴西']},
        'expected_keywords': ['女排', '冠军', '世界杯', '中国']
    },
    {
        'title': '环境污染问题引发关注',
        'content': '近期多地出现严重雾霾天气，空气质量指数爆表。环保部门表示将加强监管，严厉打击污染企业。',
        'expected_categories': ['社会'],
        'expected_sentiment': 'negative',
        'expected_entities': {'ORG': ['环保部门']},
        'expected_keywords': ['环境', '污染', '雾霾', '空气']
    }
]


def evaluate_classification():
    """评估文章分类准确率"""
    print("【1. 文章分类准确率评估】")
    print("-" * 80)
    
    classification_service = get_classification_service()
    
    if not classification_service.is_available():
        print("文章分类服务不可用")
        return None
    
    print(f"目标准确率: ≥85%\n")
    
    correct = 0
    total = len(test_dataset)
    
    for i, item in enumerate(test_dataset, 1):
        text = item['title'] + ' ' + item['content']
        predicted = classification_service.classify(text)
        expected = item['expected_categories']
        
        # 检查是否有交集（至少预测对一个类别）
        is_correct = bool(set(predicted) & set(expected))
        
        if is_correct:
            correct += 1
            status = '✓'
        else:
            status = '✗'
        
        print(f"{status} 文章{i}: {item['title'][:30]}...")
        print(f"  预期: {', '.join(expected)}")
        print(f"  预测: {', '.join(predicted)}")
        print()
    
    accuracy = correct / total * 100
    
    print(f"准确率: {correct}/{total} = {accuracy:.1f}%")
    
    if accuracy >= 85:
        print(f"✅ 达标 (≥85%)")
    else:
        print(f"⚠️ 未达标 (<85%)")
    
    print()
    
    return {
        'correct': correct,
        'total': total,
        'accuracy': accuracy,
        'target': 85
    }


def evaluate_sentiment():
    """评估情感分析准确率"""
    print("【2. 情感分析准确率评估】")
    print("-" * 80)
    
    sentiment_service = get_sentiment_service()
    
    if not sentiment_service.is_available():
        print("情感分析服务不可用")
        return None
    
    print(f"目标准确率: ≥80%\n")
    
    correct = 0
    total = len(test_dataset)
    
    for i, item in enumerate(test_dataset, 1):
        text = item['title'] + ' ' + item['content']
        predicted, score = sentiment_service.analyze(text)
        expected = item['expected_sentiment']
        
        is_correct = predicted == expected
        
        if is_correct:
            correct += 1
            status = '✓'
        else:
            status = '✗'
        
        print(f"{status} 文章{i}: {item['title'][:30]}...")
        print(f"  预期: {expected}")
        print(f"  预测: {predicted} (分数: {score:.3f})")
        print()
    
    accuracy = correct / total * 100
    
    print(f"准确率: {correct}/{total} = {accuracy:.1f}%")
    
    if accuracy >= 80:
        print(f"✅ 达标 (≥80%)")
    else:
        print(f"⚠️ 未达标 (<80%)")
    
    print()
    
    return {
        'correct': correct,
        'total': total,
        'accuracy': accuracy,
        'target': 80
    }


def evaluate_ner():
    """评估命名实体识别准确率"""
    print("【3. 命名实体识别准确率评估】")
    print("-" * 80)
    
    ner_service = get_ner_service()
    
    if not ner_service.is_available():
        print("NER服务不可用")
        return None
    
    print(f"目标准确率: ≥80%\n")
    
    correct_entities = 0
    total_entities = 0
    
    for i, item in enumerate(test_dataset, 1):
        text = item['title'] + ' ' + item['content']
        predicted = ner_service.extract_entities(text)
        expected = item['expected_entities']
        
        print(f"文章{i}: {item['title'][:30]}...")
        
        # 统计每种实体类型
        for entity_type in set(list(predicted.keys()) + list(expected.keys())):
            expected_entities = set(expected.get(entity_type, []))
            predicted_entities = set(predicted.get(entity_type, []))
            
            if expected_entities:
                # 计算交集
                matched = expected_entities & predicted_entities
                total_entities += len(expected_entities)
                correct_entities += len(matched)
                
                print(f"  {entity_type}:")
                print(f"    预期: {', '.join(expected_entities) if expected_entities else '无'}")
                print(f"    预测: {', '.join(predicted_entities) if predicted_entities else '无'}")
                print(f"    匹配: {len(matched)}/{len(expected_entities)}")
        
        print()
    
    if total_entities > 0:
        accuracy = correct_entities / total_entities * 100
        print(f"准确率: {correct_entities}/{total_entities} = {accuracy:.1f}%")
        
        if accuracy >= 80:
            print(f"✅ 达标 (≥80%)")
        else:
            print(f"⚠️ 未达标 (<80%)")
    else:
        print("没有标注的实体数据")
        accuracy = 0
    
    print()
    
    return {
        'correct': correct_entities,
        'total': total_entities,
        'accuracy': accuracy if total_entities > 0 else 0,
        'target': 80
    }


def evaluate_keywords():
    """评估关键词提取准确率"""
    print("【4. 关键词提取准确率评估】")
    print("-" * 80)
    
    keyword_service = get_keyword_service()
    
    if not keyword_service.is_available():
        print("关键词提取服务不可用")
        return None
    
    print(f"目标相关性: ≥0.7\n")
    
    total_relevance = 0
    total = len(test_dataset)
    
    for i, item in enumerate(test_dataset, 1):
        text = item['title'] + ' ' + item['content']
        predicted_with_scores = keyword_service.extract_keywords(text, top_n=10)
        predicted = [kw for kw, score in predicted_with_scores]
        expected = item['expected_keywords']
        
        # 计算相关性（交集比例）
        matched = set(predicted) & set(expected)
        relevance = len(matched) / len(expected) if expected else 0
        total_relevance += relevance
        
        print(f"文章{i}: {item['title'][:30]}...")
        print(f"  预期关键词: {', '.join(expected)}")
        print(f"  提取关键词: {', '.join(predicted[:5])}")
        print(f"  匹配数量: {len(matched)}/{len(expected)}")
        print(f"  相关性: {relevance:.2f}")
        print()
    
    avg_relevance = total_relevance / total
    
    print(f"平均相关性: {avg_relevance:.2f}")
    
    if avg_relevance >= 0.7:
        print(f"✅ 达标 (≥0.7)")
    else:
        print(f"⚠️ 未达标 (<0.7)")
    
    print()
    
    return {
        'avg_relevance': avg_relevance,
        'target': 0.7
    }


def generate_accuracy_report(classification_result, sentiment_result, ner_result, keyword_result):
    """生成准确率评估报告"""
    print("【5. 准确率评估报告】")
    print("=" * 80)
    
    print("\n准确率总结:")
    print("-" * 80)
    print(f"{'功能':<20} {'准确率/相关性':<15} {'目标':<10} {'状态':<10}")
    print("-" * 80)
    
    results = []
    
    if classification_result:
        accuracy = classification_result['accuracy']
        target = classification_result['target']
        status = '✓ 达标' if accuracy >= target else '✗ 未达标'
        print(f"{'文章分类':<20} {accuracy:<15.1f}% {target:<10}% {status:<10}")
        results.append(('文章分类', accuracy >= target))
    
    if sentiment_result:
        accuracy = sentiment_result['accuracy']
        target = sentiment_result['target']
        status = '✓ 达标' if accuracy >= target else '✗ 未达标'
        print(f"{'情感分析':<20} {accuracy:<15.1f}% {target:<10}% {status:<10}")
        results.append(('情感分析', accuracy >= target))
    
    if ner_result:
        accuracy = ner_result['accuracy']
        target = ner_result['target']
        status = '✓ 达标' if accuracy >= target else '✗ 未达标'
        print(f"{'命名实体识别':<20} {accuracy:<15.1f}% {target:<10}% {status:<10}")
        results.append(('命名实体识别', accuracy >= target))
    
    if keyword_result:
        relevance = keyword_result['avg_relevance']
        target = keyword_result['target']
        status = '✓ 达标' if relevance >= target else '✗ 未达标'
        print(f"{'关键词提取':<20} {relevance:<15.2f} {target:<10.1f} {status:<10}")
        results.append(('关键词提取', relevance >= target))
    
    # 总体评估
    passed = sum(1 for _, status in results if status)
    total = len(results)
    
    print("\n总体评估:")
    print("-" * 80)
    print(f"达标功能: {passed}/{total}")
    print(f"达标率: {passed/total*100:.1f}%")
    
    print("\n" + "=" * 80)
    if passed == total:
        print("✅ 所有AI功能准确率达标！")
    else:
        print(f"⚠️ {total - passed}个功能准确率未达标")
    print("=" * 80)
    
    return {
        'passed': passed,
        'total': total,
        'classification': classification_result,
        'sentiment': sentiment_result,
        'ner': ner_result,
        'keyword': keyword_result
    }


def main():
    try:
        # 1. 评估文章分类
        classification_result = evaluate_classification()
        
        # 2. 评估情感分析
        sentiment_result = evaluate_sentiment()
        
        # 3. 评估命名实体识别
        ner_result = evaluate_ner()
        
        # 4. 评估关键词提取
        keyword_result = evaluate_keywords()
        
        # 5. 生成报告
        report = generate_accuracy_report(
            classification_result,
            sentiment_result,
            ner_result,
            keyword_result
        )
        
        print(f"\n准确率评估数据已收集，可用于论文撰写")
        
        return True
        
    except Exception as e:
        print(f"\n❌ 测试失败: {str(e)}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == '__main__':
    success = main()
    sys.exit(0 if success else 1)
