"""
AI结果缓存服务

使用Redis缓存AI分析结果,提升性能
"""

import os
import json
import hashlib
import logging
from typing import Any, Optional, Dict
from datetime import timedelta

logger = logging.getLogger(__name__)


class AICacheService:
    """AI结果缓存服务"""
    
    def __init__(self):
        """初始化缓存服务"""
        self._redis_client = None
        self._cache_enabled = os.getenv('AI_CACHE_ENABLED', 'True') == 'True'
        self._cache_ttl = int(os.getenv('AI_CACHE_TTL', '86400'))  # 默认24小时
        
        # 缓存统计
        self._cache_hit_count = 0
        self._cache_miss_count = 0
        
        if self._cache_enabled:
            self._init_redis()
        
        logger.info(f"AI缓存服务初始化完成，缓存{'启用' if self._cache_enabled else '禁用'}")
    
    def _init_redis(self):
        """初始化Redis连接"""
        try:
            import redis
            from django.conf import settings
            
            # 从Django配置获取Redis连接信息
            redis_url = getattr(settings, 'CELERY_BROKER_URL', 'redis://localhost:6379/0')
            
            self._redis_client = redis.from_url(
                redis_url,
                decode_responses=True,
                socket_connect_timeout=5,
                socket_timeout=5
            )
            
            # 测试连接
            self._redis_client.ping()
            logger.info("Redis连接成功")
            
        except Exception as e:
            logger.warning(f"Redis连接失败: {e}, 缓存功能将被禁用")
            self._cache_enabled = False
            self._redis_client = None
    
    def is_enabled(self) -> bool:
        """检查缓存是否启用"""
        return self._cache_enabled and self._redis_client is not None
    
    def _generate_cache_key(
        self, 
        service_name: str, 
        text: str, 
        **kwargs
    ) -> str:
        """
        生成缓存键
        
        Args:
            service_name: 服务名称(classification/sentiment/ner等)
            text: 输入文本
            **kwargs: 其他参数
        
        Returns:
            缓存键
        """
        # 将文本和参数组合成字符串
        cache_data = {
            'text': text,
            **kwargs
        }
        cache_str = json.dumps(cache_data, sort_keys=True, ensure_ascii=False)
        
        # 生成MD5哈希
        hash_obj = hashlib.md5(cache_str.encode('utf-8'))
        hash_key = hash_obj.hexdigest()
        
        # 组合缓存键
        return f"ai:{service_name}:{hash_key}"
    
    def get(
        self, 
        service_name: str, 
        text: str, 
        **kwargs
    ) -> Optional[Any]:
        """
        从缓存获取结果
        
        Args:
            service_name: 服务名称
            text: 输入文本
            **kwargs: 其他参数
        
        Returns:
            缓存的结果,如果不存在返回None
        """
        if not self.is_enabled():
            return None
        
        try:
            cache_key = self._generate_cache_key(service_name, text, **kwargs)
            cached_value = self._redis_client.get(cache_key)
            
            if cached_value:
                self._cache_hit_count += 1
                logger.debug(f"缓存命中: {service_name}")
                return json.loads(cached_value)
            else:
                self._cache_miss_count += 1
                logger.debug(f"缓存未命中: {service_name}")
                return None
                
        except Exception as e:
            logger.warning(f"缓存读取失败: {e}")
            return None
    
    def set(
        self, 
        service_name: str, 
        text: str, 
        result: Any,
        ttl: Optional[int] = None,
        **kwargs
    ):
        """
        将结果存入缓存
        
        Args:
            service_name: 服务名称
            text: 输入文本
            result: 分析结果
            ttl: 过期时间(秒),None使用默认值
            **kwargs: 其他参数
        """
        if not self.is_enabled():
            return
        
        try:
            cache_key = self._generate_cache_key(service_name, text, **kwargs)
            cache_value = json.dumps(result, ensure_ascii=False)
            
            # 设置过期时间
            expire_time = ttl if ttl is not None else self._cache_ttl
            
            self._redis_client.setex(
                cache_key,
                expire_time,
                cache_value
            )
            
            logger.debug(f"结果已缓存: {service_name}, TTL: {expire_time}秒")
            
        except Exception as e:
            logger.warning(f"缓存写入失败: {e}")
    
    def delete(
        self, 
        service_name: str, 
        text: str, 
        **kwargs
    ):
        """
        删除缓存
        
        Args:
            service_name: 服务名称
            text: 输入文本
            **kwargs: 其他参数
        """
        if not self.is_enabled():
            return
        
        try:
            cache_key = self._generate_cache_key(service_name, text, **kwargs)
            self._redis_client.delete(cache_key)
            logger.debug(f"缓存已删除: {service_name}")
            
        except Exception as e:
            logger.warning(f"缓存删除失败: {e}")
    
    def clear_service_cache(self, service_name: str):
        """
        清除指定服务的所有缓存
        
        Args:
            service_name: 服务名称
        """
        if not self.is_enabled():
            return
        
        try:
            pattern = f"ai:{service_name}:*"
            cursor = 0
            deleted_count = 0
            
            while True:
                cursor, keys = self._redis_client.scan(
                    cursor=cursor,
                    match=pattern,
                    count=100
                )
                
                if keys:
                    self._redis_client.delete(*keys)
                    deleted_count += len(keys)
                
                if cursor == 0:
                    break
            
            logger.info(f"已清除 {service_name} 的 {deleted_count} 条缓存")
            
        except Exception as e:
            logger.warning(f"清除缓存失败: {e}")
    
    def clear_all_cache(self):
        """清除所有AI缓存"""
        if not self.is_enabled():
            return
        
        try:
            pattern = "ai:*"
            cursor = 0
            deleted_count = 0
            
            while True:
                cursor, keys = self._redis_client.scan(
                    cursor=cursor,
                    match=pattern,
                    count=100
                )
                
                if keys:
                    self._redis_client.delete(*keys)
                    deleted_count += len(keys)
                
                if cursor == 0:
                    break
            
            logger.info(f"已清除所有AI缓存，共 {deleted_count} 条")
            
        except Exception as e:
            logger.warning(f"清除缓存失败: {e}")
    
    def get_cache_statistics(self) -> Dict[str, Any]:
        """获取缓存统计信息"""
        total_requests = self._cache_hit_count + self._cache_miss_count
        hit_rate = (
            self._cache_hit_count / total_requests * 100 
            if total_requests > 0 
            else 0
        )
        
        stats = {
            'enabled': self.is_enabled(),
            'cache_hit_count': self._cache_hit_count,
            'cache_miss_count': self._cache_miss_count,
            'total_requests': total_requests,
            'hit_rate': round(hit_rate, 2),
            'ttl': self._cache_ttl
        }
        
        # 获取Redis信息
        if self.is_enabled():
            try:
                info = self._redis_client.info('memory')
                stats['redis_memory_used'] = info.get('used_memory_human', 'N/A')
                stats['redis_memory_peak'] = info.get('used_memory_peak_human', 'N/A')
            except Exception as e:
                logger.warning(f"获取Redis信息失败: {e}")
        
        return stats


# 全局单例
_cache_service: Optional[AICacheService] = None


def get_cache_service() -> AICacheService:
    """获取AI缓存服务单例"""
    global _cache_service
    if _cache_service is None:
        _cache_service = AICacheService()
    return _cache_service
