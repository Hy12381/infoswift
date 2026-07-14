#!/usr/bin/env python
"""
AI功能集成测试 - 性能测试（任务25.2）
测试AI任务的响应时间、并发处理能力、内存和GPU使用情况
"""
import os
import sys
import django
import time
import psutil
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed

# 设置Django环境
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from news.models import Article
from services.ai.classification import get_classification_service
from services.ai.sentiment import get_sentiment_service
from services.ai.semantic_vector import get_semantic_vector_service
from services.ai.ner import get_ner_service
from services.ai.keyword_extraction import get_keyword_service

print("=" * 80)
print("AI功能集成测试 - 性能测试")
print("=" * 80)
print(f"测试时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
print()

# 测试文章
test_articles = [
    {
        'title': '人工智能技术在医疗领域的应用',
        'content': '''
        人工智能技术正在深刻改变医疗行业的面貌。深度学习、计算机视觉和自然语言处理
        等AI技术在医疗领域取得了显著进展。AI辅助诊断系统能够快速分析医学影像，
        识别早期病变，准确率已经超过95%。在药物研发方面，AI技术大幅缩短了新药开发周期。
        智能医疗机器人也开始在手术室中发挥作用，执行精密的微创手术。
        '''
    },
    {
        'title': '中国股市今日大涨创新高',
        'content': '''
        今日A股市场表现强劲，上证指数上涨2.5%，深证成指上涨3.1%，创业板指上涨3.8%。
        科技股和新能源板块领涨，投资者信心明显增强。分析师认为，政策利好和经济数据
        改善是推动股市上涨的主要因素。预计未来市场将继续保持上涨趋势。
        '''
    },
    {
        'title': '世界杯决赛精彩纷呈',
        'content': '''
        昨晚进行的世界杯决赛中，阿根廷队经过点球大战战胜法国队，时隔36年再次夺得
        世界杯冠军。梅西终于圆梦，全场球迷为之欢呼。这场比赛被誉为世界杯历史上
        最精彩的决赛之一，双方展现了顶级的足球技艺和顽强的拼搏精神。
        '''
    },
    {
        'title': '新能源汽车销量持续增长',
        'content': '''
        最新数据显示，今年前三季度新能源汽车销量同比增长40%，市场渗透率突破30%。
        特斯拉、比亚迪等品牌表现突出，新车型不断推出。随着充电基础设施的完善和
        电池技术的进步，新能源汽车正在成为消费者的首选。
        '''
    },
    {
        'title': '教育部发布新政策促进教育公平',
        'content': '''
        教育部近日发布关于促进教育公平的新政策，要求加大对农村和贫困地区教育的投入，
        改善办学条件，提高教师待遇。政策还强调要减轻学生课业负担，促进学生全面发展。
        专家表示，这些措施将有助于缩小城乡教育差距，让更多孩子享受优质教育资源。
        '''
    }
]


def get_system_info():
    """获取系统信息"""
    print("【系统信息】")
    print("-" * 80)
    
    # CPU信息
    cpu_count = psutil.cpu_count()
    cpu_percent = psutil.cpu_percent(interval=1)
    print(f"CPU核心数: {cpu_count}")
    print(f"CPU使用率: {cpu_percent}%")
    
    # 内存信息
    memory = psutil.virtual_memory()
    print(f"总内存: {memory.total / (1024**3):.2f} GB")
    print(f"可用内存: {memory.available / (1024**3):.2f} GB")
    print(f"内存使用率: {memory.percent}%")
    
    # GPU信息
    try:
        import torch
        if torch.cuda.is_available():
            print(f"\nGPU可用: 是")
            print(f"GPU型号: {torch.cuda.get_device_name(0)}")
            print(f"GPU数量: {torch.cuda.device_count()}")
            
            # GPU内存
            gpu_memory = torch.cuda.get_device_properties(0).total_memory
            gpu_memory_allocated = torch.cuda.memory_allocated(0)
            print(f"GPU总内存: {gpu_memory / (1024**3):.2f} GB")
            print(f"GPU已用内存: {gpu_memory_allocated / (1024**3):.2f} GB")
        else:
            print(f"\nGPU可用: 否")
    except:
        print(f"\nGPU信息: 无法获取")
    
    print()


def test_single_task_performance():
    """测试单个AI任务的性能"""
    print("【1. 单任务性能测试】")
    print("-" * 80)
    
    services = {
        '文章分类': get_classification_service(),
        '情感分析': get_sentiment_service(),
        '语义向量': get_semantic_vector_service(),
        '实体提取': get_ner_service(),
        '关键词提取': get_keyword_service(),
    }
    
    results = {}
    
    for service_name, service in services.items():
        if not service.is_available():
            print(f"\n{service_name}: 服务不可用")
            continue
        
        print(f"\n测试 {service_name}:")
        times = []
        
        for i, article in enumerate(test_articles, 1):
            text = article['title'] + ' ' + article['content']
            
            start_time = time.time()
            
            try:
                if service_name == '文章分类':
                    service.classify(text)
                elif service_name == '情感分析':
                    service.analyze(text)
                elif service_name == '语义向量':
                    service.encode(text)
                elif service_name == '实体提取':
                    service.extract_entities(text)
                elif service_name == '关键词提取':
                    service.extract_keywords(text, top_n=10)
                
                duration = time.time() - start_time
                times.append(duration)
                print(f"  文章{i}: {duration:.2f}秒")
                
            except Exception as e:
                print(f"  文章{i}: 失败 - {str(e)}")
        
        if times:
            avg_time = sum(times) / len(times)
            min_time = min(times)
            max_time = max(times)
            
            print(f"\n  统计:")
            print(f"    平均: {avg_time:.2f}秒")
            print(f"    最快: {min_time:.2f}秒")
            print(f"    最慢: {max_time:.2f}秒")
            
            results[service_name] = {
                'avg': avg_time,
                'min': min_time,
                'max': max_time,
                'times': times
            }
    
    print()
    return results


def test_concurrent_processing():
    """测试并发处理能力"""
    print("【2. 并发处理测试】")
    print("-" * 80)
    
    classification_service = get_classification_service()
    
    if not classification_service.is_available():
        print("文章分类服务不可用，跳过并发测试")
        return None
    
    # 准备测试数据（重复文章以增加数量）
    test_texts = []
    for _ in range(2):  # 重复2次，共10篇文章
        for article in test_articles:
            test_texts.append(article['title'] + ' ' + article['content'])
    
    print(f"测试文章数量: {len(test_texts)}")
    
    # 测试不同并发数
    concurrency_levels = [1, 2, 4]
    results = {}
    
    for concurrency in concurrency_levels:
        print(f"\n并发数: {concurrency}")
        
        start_time = time.time()
        
        with ThreadPoolExecutor(max_workers=concurrency) as executor:
            futures = [
                executor.submit(classification_service.classify, text)
                for text in test_texts
            ]
            
            completed = 0
            for future in as_completed(futures):
                try:
                    future.result()
                    completed += 1
                except Exception as e:
                    print(f"  任务失败: {str(e)}")
        
        total_time = time.time() - start_time
        throughput = len(test_texts) / total_time
        
        print(f"  完成数量: {completed}/{len(test_texts)}")
        print(f"  总耗时: {total_time:.2f}秒")
        print(f"  吞吐量: {throughput:.2f}篇/秒")
        
        results[concurrency] = {
            'total_time': total_time,
            'throughput': throughput,
            'completed': completed
        }
    
    print()
    return results


def test_memory_usage():
    """测试内存使用情况"""
    print("【3. 内存使用测试】")
    print("-" * 80)
    
    # 记录初始内存
    process = psutil.Process()
    initial_memory = process.memory_info().rss / (1024**2)  # MB
    
    print(f"初始内存使用: {initial_memory:.2f} MB")
    
    # 加载所有服务
    services = {
        '文章分类': get_classification_service(),
        '情感分析': get_sentiment_service(),
        '语义向量': get_semantic_vector_service(),
        '实体提取': get_ner_service(),
        '关键词提取': get_keyword_service(),
    }
    
    # 记录加载后内存
    after_load_memory = process.memory_info().rss / (1024**2)
    print(f"加载模型后内存: {after_load_memory:.2f} MB")
    print(f"模型占用内存: {after_load_memory - initial_memory:.2f} MB")
    
    # 执行推理
    print(f"\n执行推理测试...")
    for article in test_articles:
        text = article['title'] + ' ' + article['content']
        
        for service_name, service in services.items():
            if not service.is_available():
                continue
            
            try:
                if service_name == '文章分类':
                    service.classify(text)
                elif service_name == '情感分析':
                    service.analyze(text)
                elif service_name == '语义向量':
                    service.encode(text)
                elif service_name == '实体提取':
                    service.extract_entities(text)
                elif service_name == '关键词提取':
                    service.extract_keywords(text, top_n=10)
            except:
                pass
    
    # 记录推理后内存
    after_inference_memory = process.memory_info().rss / (1024**2)
    print(f"推理后内存: {after_inference_memory:.2f} MB")
    print(f"推理增加内存: {after_inference_memory - after_load_memory:.2f} MB")
    
    # GPU内存
    try:
        import torch
        if torch.cuda.is_available():
            gpu_memory_allocated = torch.cuda.memory_allocated(0) / (1024**2)
            gpu_memory_reserved = torch.cuda.memory_reserved(0) / (1024**2)
            print(f"\nGPU内存使用:")
            print(f"  已分配: {gpu_memory_allocated:.2f} MB")
            print(f"  已保留: {gpu_memory_reserved:.2f} MB")
    except:
        pass
    
    print()
    
    return {
        'initial': initial_memory,
        'after_load': after_load_memory,
        'after_inference': after_inference_memory,
        'model_memory': after_load_memory - initial_memory,
        'inference_memory': after_inference_memory - after_load_memory
    }


def generate_performance_report(single_task_results, concurrent_results, memory_results):
    """生成性能测试报告"""
    print("【4. 性能测试报告】")
    print("=" * 80)
    
    # 单任务性能总结
    print("\n单任务性能总结:")
    print("-" * 80)
    print(f"{'任务':<15} {'平均耗时':<12} {'最快':<12} {'最慢':<12}")
    print("-" * 80)
    
    for task_name, result in single_task_results.items():
        print(f"{task_name:<15} {result['avg']:<12.2f} {result['min']:<12.2f} {result['max']:<12.2f}")
    
    # 并发性能总结
    if concurrent_results:
        print("\n并发处理性能:")
        print("-" * 80)
        print(f"{'并发数':<10} {'总耗时(秒)':<15} {'吞吐量(篇/秒)':<20}")
        print("-" * 80)
        
        for concurrency, result in concurrent_results.items():
            print(f"{concurrency:<10} {result['total_time']:<15.2f} {result['throughput']:<20.2f}")
    
    # 内存使用总结
    if memory_results:
        print("\n内存使用总结:")
        print("-" * 80)
        print(f"初始内存: {memory_results['initial']:.2f} MB")
        print(f"模型占用: {memory_results['model_memory']:.2f} MB")
        print(f"推理增加: {memory_results['inference_memory']:.2f} MB")
        print(f"总内存: {memory_results['after_inference']:.2f} MB")
    
    # 性能评估
    print("\n性能评估:")
    print("-" * 80)
    
    # 检查是否满足性能要求
    performance_targets = {
        '文章分类': 2.0,  # ≤2秒
        '情感分析': 2.0,  # ≤2秒
        '语义向量': 3.0,  # ≤3秒
        '实体提取': 2.0,  # ≤2秒
        '关键词提取': 3.0,  # ≤3秒
    }
    
    all_passed = True
    for task_name, target in performance_targets.items():
        if task_name in single_task_results:
            avg_time = single_task_results[task_name]['avg']
            passed = avg_time <= target
            status = '✓' if passed else '✗'
            print(f"{status} {task_name}: {avg_time:.2f}秒 (目标≤{target}秒)")
            if not passed:
                all_passed = False
    
    print("\n" + "=" * 80)
    if all_passed:
        print("✅ 所有AI任务性能达标！")
    else:
        print("⚠️ 部分AI任务性能未达标")
    print("=" * 80)


def main():
    try:
        # 获取系统信息
        get_system_info()
        
        # 1. 单任务性能测试
        single_task_results = test_single_task_performance()
        
        # 2. 并发处理测试
        concurrent_results = test_concurrent_processing()
        
        # 3. 内存使用测试
        memory_results = test_memory_usage()
        
        # 4. 生成报告
        generate_performance_report(single_task_results, concurrent_results, memory_results)
        
        print(f"\n性能测试数据已收集，可用于论文撰写")
        
        return True
        
    except Exception as e:
        print(f"\n❌ 测试失败: {str(e)}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == '__main__':
    success = main()
    sys.exit(0 if success else 1)
