import jieba
from simhash import Simhash
from typing import List
import logging
from django.conf import settings

logger = logging.getLogger(__name__)


class DeduplicationService:
    """去重服务"""
    
    def __init__(self):
        self.hamming_threshold = settings.SIMHASH_HAMMING
    
    def calculate_simhash(self, text: str) -> int:
        """
        计算文本的 SimHash 值
        
        Args:
            text: 文本内容
            
        Returns:
            SimHash 值（有符号整数,适配MySQL BigInteger）
        """
        try:
            # 使用 jieba 分词
            words = jieba.lcut(text)
            
            # 过滤停用词和短词
            words = [w for w in words if len(w) > 1]
            
            # 计算 SimHash
            simhash = Simhash(words)
            
            # 将无符号64位整数转换为有符号整数(MySQL BigInteger范围)
            # Python的int可以是任意大小,但MySQL BigInteger是-2^63到2^63-1
            value = simhash.value
            
            # 如果值超过有符号64位整数的最大值,转换为负数
            if value > 9223372036854775807:  # 2^63 - 1
                value = value - 18446744073709551616  # 2^64
            
            return value
            
        except Exception as e:
            logger.error(f'SimHash 计算失败: {e}')
            return 0
    
    def hamming_distance(self, hash1: int, hash2: int) -> int:
        """
        计算两个 SimHash 的汉明距离
        
        Args:
            hash1: 第一个 SimHash 值
            hash2: 第二个 SimHash 值
            
        Returns:
            汉明距离
        """
        # 将有符号整数转换回无符号整数进行XOR运算
        # 确保在0到2^64-1范围内
        h1 = hash1 if hash1 >= 0 else hash1 + 18446744073709551616
        h2 = hash2 if hash2 >= 0 else hash2 + 18446744073709551616
        
        return bin(h1 ^ h2).count('1')
    
    def is_duplicate(self, new_simhash: int, existing_simhashes: List[int]) -> bool:
        """
        检查新文章是否与已有文章重复
        
        Args:
            new_simhash: 新文章的 SimHash 值
            existing_simhashes: 已有文章的 SimHash 值列表
            
        Returns:
            是否重复
        """
        for existing in existing_simhashes:
            distance = self.hamming_distance(new_simhash, existing)
            if distance <= self.hamming_threshold:
                logger.info(f'检测到重复内容，汉明距离: {distance}')
                return True
        
        return False
    
    def get_recent_simhashes(self, limit: int = 1000) -> List[int]:
        """
        获取最近 N 篇文章的 SimHash 值
        
        Args:
            limit: 获取数量
            
        Returns:
            SimHash 值列表
        """
        from news.models import Article
        
        simhashes = Article.objects.filter(
            simhash__isnull=False
        ).order_by('-created_at')[:limit].values_list('simhash', flat=True)
        
        return list(simhashes)
