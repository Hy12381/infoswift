#!/usr/bin/env python
"""
创建用于问答测试的文章
包含丰富的信息，便于测试不同类型的问题
"""

import os
import sys
import django
from datetime import timedelta
import hashlib

# 设置Django环境
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from news.models import Article, Source, Tag
from django.contrib.auth.models import User
from django.utils import timezone


def create_qa_test_articles():
    """创建问答测试文章"""
    print("创建问答测试文章...")
    
    # 获取或创建测试源和标签
    try:
        source = Source.objects.filter(is_active=True).first()
        if not source:
            # 如果没有活跃的源，创建一个新的
            source = Source.objects.create(
                name='问答测试源',
                rss_url=f'https://example.com/qa-test-{timezone.now().timestamp()}',
                is_active=True
            )
    except Exception as e:
        print(f"获取源失败: {e}")
        return
    
    tech_tag, _ = Tag.objects.get_or_create(
        name='科技',
        defaults={'slug': 'tech'}
    )
    
    # 测试文章数据
    test_articles = [
        {
            'title': '马斯克宣布SpaceX将在2025年实现火星载人登陆',
            'url': 'https://example.com/spacex-mars-mission-2025',
            'content': '''
特斯拉和SpaceX首席执行官埃隆·马斯克在2024年12月15日的新闻发布会上宣布，SpaceX计划在2025年实现首次火星载人登陆任务。这次历史性的任务将由四名宇航员组成，他们将在火星表面停留30天，进行科学研究和资源勘探。

马斯克表示，SpaceX已经完成了星际飞船（Starship）的第五次成功试飞，所有关键系统都运行正常。飞船配备了先进的生命支持系统、辐射防护装置和火星着陆技术。整个任务预计耗资100亿美元，由SpaceX和NASA共同资助。

这次任务的主要目标包括：建立火星基地的初步设施、采集火星土壤样本、测试原位资源利用技术（ISRU）以及验证长期太空旅行对人体的影响。宇航员将使用SpaceX开发的新型太空服，这种太空服可以在火星的低压环境下提供长达8小时的保护。

NASA局长比尔·纳尔逊对这一计划表示支持，称这是"人类太空探索史上的重要里程碑"。然而，一些专家对时间表表示怀疑，认为2025年的目标过于激进。麻省理工学院航空航天教授约翰·史密斯指出，火星任务面临诸多技术挑战，包括辐射防护、生命支持系统的可靠性以及返回地球的燃料问题。

尽管存在质疑，马斯克对任务充满信心。他在发布会上说："我们已经为这一刻准备了十多年。火星是人类成为多行星物种的第一步，我们必须迈出这一步。"SpaceX计划在2024年底进行最后一次无人试飞，如果一切顺利，载人任务将在2025年6月启动。
            ''',
            'published_at': timezone.now() - timedelta(days=1)
        },
        {
            'title': '中国科学家在量子计算领域取得重大突破',
            'url': 'https://example.com/quantum-computing-breakthrough-china',
            'content': '''
2024年12月10日，中国科学技术大学潘建伟院士团队在《自然》杂志上发表论文，宣布成功构建了包含1000个量子比特的量子计算机"祖冲之三号"。这一成果标志着中国在量子计算领域达到了世界领先水平。

潘建伟院士在合肥的新闻发布会上介绍，"祖冲之三号"采用超导量子比特技术，量子比特的相干时间达到了500微秒，是目前世界上相干时间最长的超导量子计算机。该系统能够在1分钟内完成传统超级计算机需要1万年才能完成的特定计算任务。

这项突破的关键在于团队开发的新型量子纠错技术。传统量子计算机容易受到环境噪声的干扰，导致计算错误。潘建伟团队设计了一种创新的纠错码，可以实时检测和纠正量子比特的错误，使得量子计算的准确率从85%提升到99.9%。

"祖冲之三号"的应用前景广阔。在药物研发领域，它可以模拟复杂的分子结构，加速新药开发进程。在密码学领域，它能够破解现有的RSA加密算法，同时也能生成更安全的量子加密密钥。在人工智能领域，量子计算可以大幅提升机器学习算法的训练速度。

国际量子计算专家、MIT教授彼得·肖尔评价说："这是量子计算发展史上的重要里程碑。中国团队的工作证明了大规模量子计算机的可行性。"美国谷歌公司的量子计算负责人约翰·马丁尼斯也表示祝贺，并称这将推动全球量子计算研究的进步。

潘建伟表示，团队的下一个目标是在2026年前构建包含10000个量子比特的量子计算机，并实现量子优势在实际问题中的应用。中国政府已经投入50亿元人民币支持量子计算的研发和产业化。
            ''',
            'published_at': timezone.now() - timedelta(days=2)
        },
        {
            'title': '全球气候大会在迪拜达成历史性协议',
            'url': 'https://example.com/cop28-dubai-climate-agreement',
            'content': '''
2024年12月12日，第28届联合国气候变化大会（COP28）在阿联酋迪拜闭幕。经过两周的激烈谈判，近200个国家的代表最终达成了一项历史性协议，承诺在2030年前将全球温室气体排放量减少43%，并在2050年前实现碳中和。

大会主席苏丹·贾比尔在闭幕式上宣布协议达成时，全场响起了热烈的掌声。他说："这是人类应对气候变化的关键时刻。我们不仅达成了共识，更重要的是制定了切实可行的行动计划。"

协议的核心内容包括：发达国家每年向发展中国家提供1000亿美元的气候资金，用于支持清洁能源转型和气候适应项目；到2030年，全球可再生能源装机容量增加两倍，达到11000吉瓦；逐步淘汰化石燃料补贴，并在2040年前停止新建燃煤电厂。

中国代表团团长解振华在发言中表示，中国将继续履行大国责任，加快能源结构转型。中国承诺在2030年前实现碳达峰，并在2060年前实现碳中和。为此，中国计划投资5万亿元人民币发展风能、太阳能等清洁能源，并建设全球最大的碳捕集和储存设施。

美国气候特使约翰·克里称赞这次大会取得的成果，但也指出实施过程中可能面临的挑战。他说："协议的达成只是第一步，关键在于各国能否真正落实承诺。我们需要建立有效的监督机制，确保每个国家都履行自己的义务。"

环保组织绿色和平的代表玛丽亚·桑切斯对协议表示欢迎，但认为力度还不够。她指出："根据最新的科学研究，要将全球升温控制在1.5摄氏度以内，我们需要更激进的减排目标。当前的协议可能只能将升温控制在2摄氏度左右。"

尽管存在争议，这次大会仍被视为全球气候治理的重要进展。联合国秘书长安东尼奥·古特雷斯在闭幕致辞中说："迪拜协议为我们指明了方向。现在，我们必须将承诺转化为行动，为子孙后代留下一个宜居的地球。"
            ''',
            'published_at': timezone.now() - timedelta(days=3)
        }
    ]
    
    created_count = 0
    for article_data in test_articles:
        # 检查是否已存在（通过标题）
        if not Article.objects.filter(title=article_data['title']).exists():
            # 计算URL哈希
            url_hash = hashlib.md5(article_data['url'].encode()).hexdigest()
            
            article = Article.objects.create(
                source=source,
                title=article_data['title'],
                url=article_data['url'],
                url_hash=url_hash,
                content_text=article_data['content'].strip(),
                published_at=article_data['published_at'],
                language='zh'
            )
            article.tags.add(tech_tag)
            created_count += 1
            print(f"✓ 创建文章: {article.title}")
        else:
            print(f"- 文章已存在: {article_data['title']}")
    
    print(f"\n完成！共创建 {created_count} 篇测试文章")


if __name__ == '__main__':
    create_qa_test_articles()
