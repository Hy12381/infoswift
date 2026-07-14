"""
AI模型管理命令

用于管理AI模型的加载、卸载、预热和查看统计信息
"""

import os
import logging
from django.core.management.base import BaseCommand
from services.ai.model_service import get_model_service

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = 'AI模型管理工具'
    
    def add_arguments(self, parser):
        """添加命令参数"""
        parser.add_argument(
            'action',
            type=str,
            choices=['info', 'preload', 'unload', 'unload-all', 'stats'],
            help='操作类型: info(查看信息), preload(预加载), unload(卸载), unload-all(卸载所有), stats(统计信息)'
        )
        
        parser.add_argument(
            '--model-name',
            type=str,
            help='模型名称'
        )
        
        parser.add_argument(
            '--model-type',
            type=str,
            choices=['classification', 'sentiment', 'ner', 'qa', 'semantic', 'summary', 'keyword'],
            help='模型类型'
        )
    
    def handle(self, *args, **options):
        """执行命令"""
        action = options['action']
        model_service = get_model_service()
        
        if action == 'info':
            self._show_info(model_service)
        
        elif action == 'preload':
            self._preload_models(model_service)
        
        elif action == 'unload':
            model_name = options.get('model_name')
            model_type = options.get('model_type')
            
            if not model_name or not model_type:
                self.stdout.write(self.style.ERROR('需要指定 --model-name 和 --model-type'))
                return
            
            self._unload_model(model_service, model_name, model_type)
        
        elif action == 'unload-all':
            self._unload_all_models(model_service)
        
        elif action == 'stats':
            self._show_statistics(model_service)
    
    def _show_info(self, model_service):
        """显示模型服务信息"""
        cache_info = model_service.get_cache_info()
        
        self.stdout.write(self.style.SUCCESS('\n=== AI模型服务信息 ==='))
        self.stdout.write(f"设备: {cache_info['device']}")
        self.stdout.write(f"最大缓存: {cache_info['max_cache_size']}个模型")
        self.stdout.write(f"当前缓存: {cache_info['cached_models']}个模型")
        self.stdout.write(f"加载次数: {cache_info['load_count']}")
        self.stdout.write(f"驱逐次数: {cache_info['eviction_count']}")
        self.stdout.write(f"缓存命中率: {cache_info['cache_hit_rate']}%")
        
        # GPU内存信息
        if cache_info.get('gpu_memory'):
            gpu_mem = cache_info['gpu_memory']
            self.stdout.write(f"\nGPU内存:")
            self.stdout.write(f"  已分配: {gpu_mem['allocated_gb']}GB")
            self.stdout.write(f"  已保留: {gpu_mem['reserved_gb']}GB")
        
        # 已缓存的模型
        if cache_info['models']:
            self.stdout.write(f"\n已缓存的模型:")
            for model in cache_info['models']:
                self.stdout.write(f"  - {model['name']} ({model['type']})")
                self.stdout.write(f"    使用次数: {model['use_count']}")
                self.stdout.write(f"    加载耗时: {model['load_time']:.2f}秒")
        else:
            self.stdout.write(f"\n当前没有缓存的模型")
    
    def _preload_models(self, model_service):
        """预加载常用模型"""
        self.stdout.write(self.style.SUCCESS('\n=== 预加载常用模型 ==='))
        
        # 定义需要预加载的模型
        model_configs = []
        
        # 分类模型
        classification_model = os.getenv('CLASSIFICATION_MODEL')
        if classification_model:
            model_configs.append({
                'model_name': classification_model,
                'model_type': 'classification'
            })
        
        # 情感分析模型
        sentiment_model = os.getenv('SENTIMENT_MODEL')
        if sentiment_model:
            model_configs.append({
                'model_name': sentiment_model,
                'model_type': 'sentiment'
            })
        
        # NER模型
        ner_model = os.getenv('NER_MODEL')
        if ner_model:
            model_configs.append({
                'model_name': ner_model,
                'model_type': 'ner'
            })
        
        if not model_configs:
            self.stdout.write(self.style.WARNING('没有配置需要预加载的模型'))
            return
        
        self.stdout.write(f"准备预加载 {len(model_configs)} 个模型...")
        
        # 执行预加载
        model_service.preload_models(model_configs)
        
        self.stdout.write(self.style.SUCCESS('模型预加载完成'))
    
    def _unload_model(self, model_service, model_name, model_type):
        """卸载指定模型"""
        self.stdout.write(f"卸载模型: {model_name} ({model_type})")
        
        try:
            model_service.unload_model(model_name, model_type)
            self.stdout.write(self.style.SUCCESS('模型卸载成功'))
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'模型卸载失败: {e}'))
    
    def _unload_all_models(self, model_service):
        """卸载所有模型"""
        self.stdout.write(self.style.WARNING('确认卸载所有模型...'))
        
        try:
            model_service.unload_all_models()
            self.stdout.write(self.style.SUCCESS('所有模型已卸载'))
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'卸载失败: {e}'))
    
    def _show_statistics(self, model_service):
        """显示详细统计信息"""
        stats = model_service.get_statistics()
        
        self.stdout.write(self.style.SUCCESS('\n=== AI模型统计信息 ==='))
        self.stdout.write(f"设备: {stats['device']}")
        self.stdout.write(f"最大缓存: {stats['max_cache_size']}个模型")
        self.stdout.write(f"当前缓存: {stats['cached_models']}个模型")
        
        self.stdout.write(f"\n性能统计:")
        self.stdout.write(f"  总加载次数: {stats['load_count']}")
        self.stdout.write(f"  总驱逐次数: {stats['eviction_count']}")
        self.stdout.write(f"  缓存命中: {stats['cache_hit_count']}")
        self.stdout.write(f"  缓存未命中: {stats['cache_miss_count']}")
        self.stdout.write(f"  缓存命中率: {stats['cache_hit_rate']}%")
        
        self.stdout.write(f"\n平均指标:")
        self.stdout.write(f"  平均使用次数: {stats['average_use_count']}")
        self.stdout.write(f"  平均加载时间: {stats['average_load_time']:.2f}秒")
        self.stdout.write(f"  总加载时间: {stats['total_load_time']:.2f}秒")
        
        # GPU内存信息
        if stats.get('gpu_memory'):
            gpu_mem = stats['gpu_memory']
            self.stdout.write(f"\nGPU内存:")
            self.stdout.write(f"  已分配: {gpu_mem['allocated_gb']}GB")
            self.stdout.write(f"  已保留: {gpu_mem['reserved_gb']}GB")
        
        # 模型详情
        if stats['models']:
            self.stdout.write(f"\n模型详情:")
            for model in stats['models']:
                self.stdout.write(f"\n  {model['name']} ({model['type']})")
                self.stdout.write(f"    使用次数: {model['use_count']}")
                self.stdout.write(f"    加载耗时: {model['load_time']:.2f}秒")
                
                # 计算生命周期
                import time
                lifetime = time.time() - model['loaded_at']
                self.stdout.write(f"    生命周期: {lifetime:.2f}秒")
