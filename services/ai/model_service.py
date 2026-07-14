"""
AI 模型管理服务

负责AI模型的加载、缓存和卸载，实现LRU缓存策略
"""

import os
import time
import logging
from typing import Any, Dict, Optional, List
from datetime import datetime
import torch
from transformers import (
    AutoModel, 
    AutoTokenizer, 
    AutoModelForSequenceClassification,
    AutoModelForQuestionAnswering,
    AutoModelForTokenClassification
)
from django.utils import timezone

logger = logging.getLogger(__name__)


class AIModelService:
    """AI 模型统一管理服务"""
    
    # 模型类型映射
    MODEL_CLASS_MAP = {
        'classification': AutoModelForSequenceClassification,
        'sentiment': AutoModelForSequenceClassification,
        'qa': AutoModelForQuestionAnswering,
        'ner': AutoModelForTokenClassification,
        'semantic': AutoModel,
        'summary': AutoModel,
        'keyword': AutoModel,
        'default': AutoModel
    }
    
    def __init__(self):
        """初始化模型管理服务"""
        self._models: Dict[str, Dict[str, Any]] = {}  # 模型缓存
        self._max_cache_size = int(os.getenv('AI_MODEL_CACHE_SIZE', '3'))  # 最多缓存3个模型
        
        # 检测设备
        use_gpu = os.getenv('USE_GPU', 'False') == 'True'
        if use_gpu and torch.cuda.is_available():
            gpu_device = int(os.getenv('GPU_DEVICE', '0'))
            self._device = torch.device(f'cuda:{gpu_device}')
            logger.info(f"使用GPU设备: cuda:{gpu_device}")
            
            # 记录GPU信息
            gpu_name = torch.cuda.get_device_name(gpu_device)
            gpu_memory = torch.cuda.get_device_properties(gpu_device).total_memory / 1024**3
            logger.info(f"GPU名称: {gpu_name}, 显存: {gpu_memory:.2f}GB")
        else:
            self._device = torch.device('cpu')
            logger.info("使用CPU设备")
        
        # 统计信息
        self._load_count = 0
        self._eviction_count = 0
        self._cache_hit_count = 0
        self._cache_miss_count = 0
        
        logger.info(f"AI模型管理服务初始化完成，最大缓存: {self._max_cache_size}个模型")
    
    def get_device(self) -> torch.device:
        """获取计算设备（CPU/GPU）"""
        return self._device
    
    def load_model(self, model_name: str, model_type: str, force_reload: bool = False) -> tuple:
        """
        加载模型到内存，支持缓存
        
        Args:
            model_name: 模型名称（HuggingFace模型ID或本地路径）
            model_type: 模型类型（classification/ner/qa/sentiment等）
            force_reload: 是否强制重新加载（忽略缓存）
        
        Returns:
            (model, tokenizer) 元组
        """
        cache_key = f"{model_type}:{model_name}"
        
        # 检查缓存
        if not force_reload and cache_key in self._models:
            logger.info(f"从缓存加载模型: {model_name}")
            self._models[cache_key]['last_used'] = time.time()
            self._models[cache_key]['use_count'] += 1
            self._cache_hit_count += 1
            
            # 更新数据库记录
            self._update_model_cache_record(model_name, model_type)
            
            return (
                self._models[cache_key]['model'],
                self._models[cache_key]['tokenizer']
            )
        
        # 缓存未命中
        self._cache_miss_count += 1
        
        # 如果缓存已满，卸载最久未使用的模型
        if len(self._models) >= self._max_cache_size:
            self._evict_lru_model()
        
        # 加载模型
        logger.info(f"加载模型: {model_name} (类型: {model_type})")
        try:
            start_time = time.time()
            model, tokenizer = self._load_from_disk(model_name, model_type)
            
            # 移动到设备
            model = model.to(self._device)
            model.eval()  # 设置为评估模式
            
            load_time = time.time() - start_time
            
            # 缓存模型
            self._models[cache_key] = {
                'model': model,
                'tokenizer': tokenizer,
                'last_used': time.time(),
                'loaded_at': time.time(),
                'model_name': model_name,
                'model_type': model_type,
                'use_count': 1,
                'load_time': load_time
            }
            
            self._load_count += 1
            
            # 更新数据库记录
            self._update_model_cache_record(model_name, model_type, is_loaded=True)
            
            logger.info(f"模型加载成功: {model_name}, 耗时: {load_time:.2f}秒")
            return model, tokenizer
            
        except Exception as e:
            logger.error(f"模型加载失败: {model_name}, 错误: {e}")
            raise
    
    def _load_from_disk(self, model_name: str, model_type: str) -> tuple:
        """
        从磁盘加载模型
        
        Args:
            model_name: 模型名称
            model_type: 模型类型
        
        Returns:
            (model, tokenizer) 元组
        """
        # 检查是否使用本地模型
        use_local = os.getenv('USE_LOCAL_MODELS', 'False') == 'True'
        if use_local:
            model_path = os.path.join(os.getenv('AI_MODEL_PATH', './models'), model_name)
        else:
            model_path = model_name
        
        # 根据模型类型选择合适的模型类
        model_class = self.MODEL_CLASS_MAP.get(model_type, self.MODEL_CLASS_MAP['default'])
        
        logger.info(f"使用模型类: {model_class.__name__}")
        
        # 加载模型和tokenizer
        model = model_class.from_pretrained(model_path)
        tokenizer = AutoTokenizer.from_pretrained(model_path)
        
        return model, tokenizer
    
    def _update_model_cache_record(self, model_name: str, model_type: str, is_loaded: bool = None):
        """
        更新数据库中的模型缓存记录
        
        Args:
            model_name: 模型名称
            model_type: 模型类型
            is_loaded: 是否已加载（None表示不更新此字段）
        """
        try:
            from news.models import AIModelCache
            
            # 获取或创建记录
            cache_record, created = AIModelCache.objects.get_or_create(
                model_name=model_name,
                defaults={
                    'model_type': model_type,
                    'model_path': model_name,
                    'is_loaded': is_loaded if is_loaded is not None else False,
                    'last_used_at': timezone.now(),
                    'load_count': 0
                }
            )
            
            # 更新记录
            if not created:
                cache_record.last_used_at = timezone.now()
                cache_record.load_count += 1
                if is_loaded is not None:
                    cache_record.is_loaded = is_loaded
                cache_record.save()
            
        except Exception as e:
            logger.warning(f"更新模型缓存记录失败: {e}")
    
    def _evict_lru_model(self):
        """驱逐最久未使用的模型"""
        if not self._models:
            return
        
        # 找到最久未使用的模型
        lru_key = min(
            self._models.keys(),
            key=lambda k: self._models[k]['last_used']
        )
        
        model_info = self._models[lru_key]
        model_name = model_info['model_name']
        model_type = model_info['model_type']
        
        logger.info(f"驱逐LRU模型: {model_name} (类型: {model_type})")
        
        # 记录统计信息
        use_count = model_info.get('use_count', 0)
        lifetime = time.time() - model_info.get('loaded_at', time.time())
        logger.info(f"模型使用次数: {use_count}, 生命周期: {lifetime:.2f}秒")
        
        # 删除模型
        del self._models[lru_key]
        self._eviction_count += 1
        
        # 更新数据库记录
        self._update_model_cache_record(model_name, model_type, is_loaded=False)
        
        # 清理GPU缓存
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
            logger.info("已清理GPU缓存")
    
    def unload_model(self, model_name: str, model_type: str):
        """
        卸载指定模型
        
        Args:
            model_name: 模型名称
            model_type: 模型类型
        """
        cache_key = f"{model_type}:{model_name}"
        
        if cache_key in self._models:
            logger.info(f"卸载模型: {model_name}")
            del self._models[cache_key]
            
            # 更新数据库记录
            self._update_model_cache_record(model_name, model_type, is_loaded=False)
            
            # 清理GPU缓存
            if torch.cuda.is_available():
                torch.cuda.empty_cache()
                logger.info("已清理GPU缓存")
    
    def unload_all_models(self):
        """卸载所有模型"""
        logger.info(f"卸载所有模型，当前缓存: {len(self._models)}个")
        
        # 更新所有模型的数据库记录
        for cache_key, model_info in self._models.items():
            self._update_model_cache_record(
                model_info['model_name'],
                model_info['model_type'],
                is_loaded=False
            )
        
        # 清空缓存
        self._models.clear()
        
        # 清理GPU缓存
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
            logger.info("已清理GPU缓存")
    
    def preload_models(self, model_configs: List[Dict[str, str]]):
        """
        预加载模型（模型预热）
        
        Args:
            model_configs: 模型配置列表，每个配置包含 model_name 和 model_type
        """
        logger.info(f"开始预加载 {len(model_configs)} 个模型")
        
        for config in model_configs:
            model_name = config.get('model_name')
            model_type = config.get('model_type')
            
            if not model_name or not model_type:
                logger.warning(f"无效的模型配置: {config}")
                continue
            
            try:
                self.load_model(model_name, model_type)
                logger.info(f"预加载成功: {model_name}")
            except Exception as e:
                logger.error(f"预加载失败: {model_name}, 错误: {e}")
        
        logger.info("模型预加载完成")
    
    def get_cache_info(self) -> Dict[str, Any]:
        """获取缓存信息"""
        # 计算缓存命中率
        total_requests = self._cache_hit_count + self._cache_miss_count
        hit_rate = (
            self._cache_hit_count / total_requests * 100 
            if total_requests > 0 
            else 0
        )
        
        # 获取GPU内存使用情况
        gpu_memory_info = {}
        if torch.cuda.is_available():
            gpu_memory_allocated = torch.cuda.memory_allocated() / 1024**3
            gpu_memory_reserved = torch.cuda.memory_reserved() / 1024**3
            gpu_memory_info = {
                'allocated_gb': round(gpu_memory_allocated, 2),
                'reserved_gb': round(gpu_memory_reserved, 2)
            }
        
        return {
            'cached_models': len(self._models),
            'max_cache_size': self._max_cache_size,
            'device': str(self._device),
            'load_count': self._load_count,
            'eviction_count': self._eviction_count,
            'cache_hit_count': self._cache_hit_count,
            'cache_miss_count': self._cache_miss_count,
            'cache_hit_rate': round(hit_rate, 2),
            'gpu_memory': gpu_memory_info,
            'models': [
                {
                    'name': info['model_name'],
                    'type': info['model_type'],
                    'last_used': info['last_used'],
                    'loaded_at': info.get('loaded_at', 0),
                    'use_count': info.get('use_count', 0),
                    'load_time': info.get('load_time', 0)
                }
                for info in self._models.values()
            ]
        }
    
    def get_statistics(self) -> Dict[str, Any]:
        """获取详细统计信息"""
        cache_info = self.get_cache_info()
        
        # 计算平均使用次数
        total_use_count = sum(
            info.get('use_count', 0) 
            for info in self._models.values()
        )
        avg_use_count = (
            total_use_count / len(self._models) 
            if self._models 
            else 0
        )
        
        # 计算平均加载时间
        total_load_time = sum(
            info.get('load_time', 0) 
            for info in self._models.values()
        )
        avg_load_time = (
            total_load_time / len(self._models) 
            if self._models 
            else 0
        )
        
        return {
            **cache_info,
            'average_use_count': round(avg_use_count, 2),
            'average_load_time': round(avg_load_time, 2),
            'total_load_time': round(total_load_time, 2)
        }


# 全局单例
_model_service_instance: Optional[AIModelService] = None


def get_model_service() -> AIModelService:
    """获取AI模型服务单例"""
    global _model_service_instance
    if _model_service_instance is None:
        _model_service_instance = AIModelService()
    return _model_service_instance
