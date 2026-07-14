import feedparser
import requests
from readability import Document
from bs4 import BeautifulSoup
import re
import logging
from langdetect import detect
from typing import List, Dict, Tuple, Optional

logger = logging.getLogger(__name__)


class ContentFetcherService:
    """内容抓取服务"""
    
    def __init__(self):
        self.headers = {
            'User-Agent': 'InfoSwift/1.0 (News Aggregator; +https://github.com/infoswift)'
        }
        self.timeout = 30
    
    def fetch_rss_feed(self, rss_url: str, max_entries: int = 50) -> List[Dict]:
        """
        拉取 RSS 源并返回条目列表
        
        Args:
            rss_url: RSS 源 URL
            max_entries: 最多返回的条目数
            
        Returns:
            条目列表，每个条目包含 title, link, published, summary 等字段
        """
        try:
            logger.info(f'开始抓取 RSS: {rss_url}')
            feed = feedparser.parse(rss_url)
            
            if feed.bozo:
                logger.warning(f'RSS 解析警告: {feed.bozo_exception}')
            
            entries = []
            for entry in feed.entries[:max_entries]:
                entries.append({
                    'title': entry.get('title', ''),
                    'link': entry.get('link', ''),
                    'published': entry.get('published', ''),
                    'author': entry.get('author', ''),
                    'summary': entry.get('summary', ''),
                })
            
            logger.info(f'成功抓取 {len(entries)} 条 RSS 条目')
            return entries
            
        except Exception as e:
            logger.error(f'抓取 RSS 失败: {rss_url}, 错误: {e}')
            raise
    
    def extract_content(self, url: str) -> Tuple[Optional[str], Optional[str]]:
        """
        使用 Readability 提取网页正文
        
        Args:
            url: 文章 URL
            
        Returns:
            (content_text, content_html) 元组
        """
        try:
            logger.info(f'开始提取正文: {url}')
            response = requests.get(url, headers=self.headers, timeout=self.timeout)
            response.raise_for_status()
            response.encoding = response.apparent_encoding
            
            # 使用 Readability 提取主要内容
            doc = Document(response.text)
            content_html = doc.summary()
            
            # 清洗文本
            content_text = self.clean_text(content_html)
            
            logger.info(f'成功提取正文，长度: {len(content_text)} 字符')
            return content_text, content_html
            
        except Exception as e:
            logger.warning(f'正文提取失败: {url}, 错误: {e}')
            return None, None
    
    def clean_text(self, html: str) -> str:
        """
        清洗 HTML，返回纯文本
        
        Args:
            html: HTML 内容
            
        Returns:
            清洗后的纯文本
        """
        try:
            # 使用 BeautifulSoup 去除 HTML 标签
            soup = BeautifulSoup(html, 'lxml')
            
            # 移除 script 和 style 标签，以及其他无关标签
            for element in soup(['script', 'style', 'iframe', 'nav', 'footer', 'header', 'aside', 'noscript', 'form', 'button', 'input']):
                element.decompose()

            # 移除带有特定class或id的元素 (广告、推荐、评论等)
            ad_patterns = re.compile(r'.*(ad|ads|advert|banner|comment|share|social|promo|related|sidebar).*', re.I)
            for element in soup.find_all(attrs={'class': ad_patterns}):
                element.decompose()
            for element in soup.find_all(attrs={'id': ad_patterns}):
                element.decompose()
            
            # 获取文本
            text = soup.get_text()
            
            # 合并多余的空白字符
            text = re.sub(r'\s+', ' ', text)
            text = text.strip()
            
            return text
            
        except Exception as e:
            logger.error(f'文本清洗失败: {e}')
            return ''
    
    def detect_language(self, text: str) -> str:
        """
        检测文本语言
        
        Args:
            text: 文本内容
            
        Returns:
            语言代码 ('zh', 'en' 等)
        """
        try:
            # 只检测前 1000 字符
            sample = text[:1000]
            lang = detect(sample)
            
            # 简化语言代码
            if lang.startswith('zh'):
                return 'zh'
            elif lang.startswith('en'):
                return 'en'
            else:
                return lang
                
        except Exception as e:
            logger.warning(f'语言检测失败: {e}')
            return 'zh'  # 默认中文
