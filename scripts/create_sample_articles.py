#!/usr/bin/env python
"""创建示例文章数据用于测试"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from news.models import Source, Article, Summary, Tag
from datetime import datetime, timedelta
import random

print("开始创建示例文章...")

# 获取标签和源
tags = list(Tag.objects.all())
source = Source.objects.first()

if not source:
    print("错误: 没有找到RSS源")
    exit(1)

if not tags:
    print("错误: 没有找到标签")
    exit(1)

# 示例文章数据
sample_articles = [
    {
        'title': 'AI技术在新闻聚合中的应用与实践',
        'content': '''人工智能技术正在深刻改变新闻行业的面貌。通过自然语言处理技术，我们可以自动抓取、分析和摘要新闻内容。
        TextRank算法作为一种基于图的排序算法，在文本摘要领域表现出色。它通过构建句子相似度图，利用PageRank思想计算句子重要性。
        同时，TF-IDF算法可以有效地进行内容推荐，通过计算文档间的余弦相似度，为用户推荐相关文章。
        这些技术的结合，使得个性化新闻聚合系统能够为用户提供高质量的阅读体验。''',
        'tags': ['科技']
    },
    {
        'title': '深度学习模型在文本摘要中的突破',
        'content': '''近年来，深度学习技术在文本摘要领域取得了显著进展。Transformer架构的出现，使得生成式摘要质量大幅提升。
        BERT、GPT等预训练模型为文本理解提供了强大的基础。通过微调这些模型，我们可以生成更加流畅、准确的摘要。
        然而，生成式摘要也面临着计算资源消耗大、可能产生幻觉等问题。因此，混合策略成为一个实用的选择。
        在资源受限的情况下使用抽取式方法，在需要高质量摘要时使用生成式方法，这样可以在效果和效率之间取得平衡。''',
        'tags': ['科技']
    },
    {
        'title': '全球科技股市场表现强劲，AI板块领涨',
        'content': '''本周全球科技股市场表现强劲，人工智能相关板块领涨。受益于AI技术的快速发展和广泛应用，多家科技公司股价创新高。
        分析师指出，AI技术正在各个行业落地，从医疗健康到金融服务，从制造业到零售业，都在积极拥抱AI转型。
        投资者对AI技术的长期前景保持乐观态度。然而，也有专家提醒，需要关注AI技术发展带来的伦理和监管问题。
        市场预计，未来几年AI相关投资将继续保持高速增长，但也需要警惕估值过高的风险。''',
        'tags': ['财经', '科技']
    },
    {
        'title': '体育科技：可穿戴设备改变运动训练方式',
        'content': '''可穿戴设备正在revolutionize运动训练领域。通过实时监测心率、步频、配速等数据，运动员可以更科学地制定训练计划。
        智能手表、运动手环等设备已经成为专业运动员和健身爱好者的标配。这些设备不仅能记录运动数据，还能提供个性化的训练建议。
        人工智能算法分析运动数据，可以预测运动损伤风险，帮助运动员避免过度训练。同时，虚拟现实技术也在运动训练中得到应用。
        专家认为，科技与体育的深度融合，将推动竞技体育和全民健身事业的发展。''',
        'tags': ['体育', '科技']
    },
    {
        'title': '娱乐产业拥抱AI：内容创作进入新时代',
        'content': '''人工智能技术正在深刻改变娱乐产业的内容创作方式。AI生成的音乐、绘画、视频等作品越来越多地出现在公众视野中。
        在电影制作领域，AI可以辅助剧本创作、角色设计、特效制作等环节。在音乐创作中，AI可以生成旋律、编曲，甚至创作完整的歌曲。
        然而，AI创作也引发了关于版权、原创性等问题的讨论。业界普遍认为，AI应该作为创作工具，而不是替代人类创作者。
        未来，人机协作将成为内容创作的主流模式，AI辅助人类发挥创造力，共同创作出更优质的作品。''',
        'tags': ['娱乐', '科技']
    },
    {
        'title': '国际科技合作：共同应对全球挑战',
        'content': '''面对气候变化、疾病防控等全球性挑战，国际科技合作显得尤为重要。各国科学家正在携手攻关，共享研究成果。
        在人工智能领域，国际合作有助于制定统一的技术标准和伦理规范。在生物医药领域，跨国研究团队加速了新药研发进程。
        然而，地缘政治因素也给国际科技合作带来了挑战。一些国家出于安全考虑，对技术交流设置了限制。
        专家呼吁，应该在保障安全的前提下，促进科技领域的开放合作，让科技成果惠及全人类。''',
        'tags': ['国际', '科技']
    },
    {
        'title': 'Python在数据科学领域的应用实践',
        'content': '''Python已经成为数据科学领域最受欢迎的编程语言。其丰富的库生态系统，如NumPy、Pandas、Scikit-learn等，为数据分析提供了强大支持。
        在机器学习领域，TensorFlow和PyTorch等深度学习框架让模型开发变得更加便捷。Jupyter Notebook提供了交互式的开发环境。
        Python的简洁语法和强大功能，使得数据科学家可以快速实现想法，进行数据探索和模型实验。
        随着数据科学的发展，Python生态系统也在不断完善，新的工具和库层出不穷，为数据科学工作者提供了更多选择。''',
        'tags': ['科技']
    },
    {
        'title': '区块链技术在金融领域的创新应用',
        'content': '''区块链技术正在金融领域掀起一场革命。去中心化、不可篡改等特性，使其在支付结算、供应链金融等场景中展现出巨大潜力。
        数字货币作为区块链最早的应用，已经引起了全球关注。各国央行也在积极研究和试点数字货币。
        智能合约技术可以自动执行合约条款，提高交易效率，降低信任成本。DeFi（去中心化金融）正在重塑传统金融服务模式。
        然而，区块链技术也面临着性能、安全、监管等挑战。业界正在探索更加成熟、可靠的解决方案。''',
        'tags': ['财经', '科技']
    },
    {
        'title': '5G技术推动物联网产业快速发展',
        'content': '''5G技术的商用，为物联网产业发展注入了强劲动力。高速率、低延迟、大连接等特性，使得万物互联成为可能。
        在智能制造领域，5G+物联网实现了设备的实时监控和远程控制。在智慧城市建设中，5G网络支撑着海量传感器的数据传输。
        自动驾驶、远程医疗等应用场景，都需要5G网络的支持。物联网设备数量呈爆发式增长，预计未来几年将达到数百亿台。
        专家指出，5G与物联网的结合，将催生更多创新应用，推动数字经济发展。''',
        'tags': ['科技']
    },
    {
        'title': '云计算市场竞争加剧，各大厂商加速布局',
        'content': '''云计算市场竞争日趋激烈，各大科技公司纷纷加大投入。从基础设施即服务（IaaS）到软件即服务（SaaS），云服务形态日益丰富。
        混合云、多云策略成为企业上云的主流选择。边缘计算作为云计算的延伸，正在快速发展，满足低延迟场景的需求。
        云原生技术如容器、微服务、DevOps等，帮助企业提高开发效率和系统可靠性。Serverless架构进一步简化了应用部署。
        分析师预测，云计算市场将继续保持高速增长，成为数字化转型的重要基础设施。''',
        'tags': ['科技', '财经']
    }
]

# 创建文章
created_count = 0
for i, article_data in enumerate(sample_articles):
    try:
        # 检查是否已存在
        url = f'https://example.com/article/{i+1}'
        if Article.objects.filter(url=url).exists():
            print(f"跳过已存在的文章: {article_data['title']}")
            continue
        
        # 创建文章
        article = Article.objects.create(
            source=source,
            title=article_data['title'],
            url=url,
            author='示例作者',
            published_at=datetime.now() - timedelta(days=random.randint(0, 7)),
            language='zh',
            content_text=article_data['content'],
            content_html=f'<p>{article_data["content"]}</p>',
            simhash=random.randint(1000000000, 9999999999)
        )
        
        # 添加标签
        for tag_name in article_data['tags']:
            tag = Tag.objects.filter(name=tag_name).first()
            if tag:
                article.tags.add(tag)
        
        # 生成摘要（使用前150字符）
        summary_text = article_data['content'][:150].strip() + '...'
        Summary.objects.create(
            article=article,
            method='textrank',
            model_name='',
            summary_text=summary_text,
            char_len=len(summary_text)
        )
        
        created_count += 1
        print(f"✓ 创建文章: {article_data['title']}")
        
    except Exception as e:
        print(f"✗ 创建文章失败: {article_data['title']}, 错误: {e}")

print(f"\n完成! 共创建 {created_count} 篇文章")
