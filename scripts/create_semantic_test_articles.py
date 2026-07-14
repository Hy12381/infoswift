"""
创建用于测试语义推荐的文章
"""
import os
import sys
import django

# 设置Django环境
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from news.models import Article, Source, Tag
from news.tasks import compute_semantic_vector

def create_test_articles():
    """创建测试文章"""
    
    # 获取或创建测试源和标签
    source, _ = Source.objects.get_or_create(
        name='测试源',
        defaults={
            'rss_url': 'https://example.com/rss',
            'is_active': True
        }
    )
    
    tech_tag, _ = Tag.objects.get_or_create(
        name='科技',
        defaults={'slug': 'tech'}
    )
    
    health_tag, _ = Tag.objects.get_or_create(
        name='健康',
        defaults={'slug': 'health'}
    )
    
    # 测试文章数据（与第一篇文章相关的内容）
    test_articles = [
        {
            'title': '深度学习在医学影像诊断中的应用研究',
            'content': '随着深度学习技术的发展，人工智能在医学影像诊断领域取得了显著进展。研究人员开发的卷积神经网络模型能够自动识别X光片、CT扫描和MRI图像中的异常区域。这项技术不仅提高了诊断的准确性，还大大缩短了诊断时间。多家医院已经开始试点应用这些AI辅助诊断系统，医生和患者都对其效果表示满意。未来，AI医疗诊断技术有望在更多医疗场景中得到应用。',
            'tags': [tech_tag, health_tag]
        },
        {
            'title': '机器学习算法优化医疗资源分配',
            'content': '医疗资源的合理分配一直是医院管理的难题。最新研究表明，利用机器学习算法可以有效预测患者就诊需求，优化医生排班和病床分配。某三甲医院引入AI调度系统后，患者平均等待时间减少了30%，医疗资源利用率提升了25%。这项技术的成功应用为智慧医疗建设提供了新思路。',
            'tags': [tech_tag, health_tag]
        },
        {
            'title': '5G技术推动远程医疗发展',
            'content': '5G网络的高速率和低延迟特性为远程医疗提供了技术保障。通过5G网络，医生可以实时查看高清医学影像，进行远程会诊和手术指导。偏远地区的患者也能享受到优质的医疗服务。多家医疗机构已经建立了5G远程医疗平台，实现了跨地域的医疗资源共享。',
            'tags': [tech_tag, health_tag]
        },
        {
            'title': '区块链技术保障医疗数据安全',
            'content': '医疗数据的安全性和隐私保护至关重要。区块链技术的去中心化和不可篡改特性为医疗数据管理提供了新方案。通过区块链，患者可以安全地共享医疗记录，医院之间也能实现数据互通。这项技术有助于建立可信的医疗数据生态系统。',
            'tags': [tech_tag, health_tag]
        },
        {
            'title': '量子计算加速新药研发进程',
            'content': '量子计算机强大的计算能力为新药研发带来了革命性变化。传统方法需要数年才能完成的分子模拟，量子计算机可以在几天内完成。多家制药公司正在与量子计算研究机构合作，利用这项技术加速新药开发。这将大大缩短新药上市时间，为患者带来更多治疗选择。',
            'tags': [tech_tag, health_tag]
        }
    ]
    
    created_ids = []
    
    for article_data in test_articles:
        # 检查是否已存在
        if Article.objects.filter(title=article_data['title']).exists():
            print(f'文章已存在: {article_data["title"]}')
            article = Article.objects.get(title=article_data['title'])
            created_ids.append(article.id)
            continue
        
        # 创建文章
        article = Article.objects.create(
            source=source,
            title=article_data['title'],
            url=f'https://example.com/article/{len(created_ids) + 10}',
            content_text=article_data['content'],
            language='zh'
        )
        
        # 添加标签
        article.tags.set(article_data['tags'])
        
        print(f'创建文章: {article.title} (ID: {article.id})')
        created_ids.append(article.id)
        
        # 计算语义向量
        print(f'  计算语义向量...')
        compute_semantic_vector(article.id)
    
    print(f'\n总共创建/更新 {len(created_ids)} 篇文章')
    print(f'文章ID列表: {created_ids}')
    
    return created_ids


if __name__ == '__main__':
    create_test_articles()
