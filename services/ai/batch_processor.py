"""
批量推理处理器

优化AI模型的批量推理性能
"""

import logging
from typing import List, Dict, Any, Callable, Optional
import time

logger = logging.getLogger(__name__)


class BatchProcessor:
    """批量推理处理器"""
    
    def __init__(self, batch_size: int = 8):
        """
        初始化批量处理器
        
        Args:
            batch_size: 批处理大小
        """
        self.batch_size = batch_size
        
        # 性能统计
        self._total_items = 0
        self._total_batches = 0
        self._total_time = 0.0
        
        logger.info(f"批量处理器初始化完成，批大小: {batch_size}")
    
    def process_batch(
        self,
        items: List[Any],
        process_func: Callable[[List[Any]], List[Any]],
        preprocess_func: Optional[Callable[[Any], Any]] = None,
        postprocess_func: Optional[Callable[[Any], Any]] = None
    ) -> List[Any]:
        """
        批量处理数据
        
        Args:
            items: 待处理的数据列表
            process_func: 批处理函数,接收一批数据,返回处理结果
            preprocess_func: 预处理函数(可选)
            postprocess_func: 后处理函数(可选)
        
        Returns:
            处理结果列表
        """
        if not items:
            return []
        
        start_time = time.time()
        
        # 预处理
        if preprocess_func:
            items = [preprocess_func(item) for item in items]
        
        # 分批处理
        results = []
        for i in range(0, len(items), self.batch_size):
            batch = items[i:i + self.batch_size]
            
            try:
                batch_results = process_func(batch)
                results.extend(batch_results)
                self._total_batches += 1
            except Exception as e:
                logger.error(f"批处理失败: {e}")
                # 回退到逐个处理
                for item in batch:
                    try:
                        result = process_func([item])[0]
                        results.append(result)
                    except Exception as item_error:
                        logger.error(f"单项处理失败: {item_error}")
                        results.append(None)
        
        # 后处理
        if postprocess_func:
            results = [postprocess_func(result) for result in results]
        
        # 统计
        elapsed_time = time.time() - start_time
        self._total_items += len(items)
        self._total_time += elapsed_time
        
        avg_time = elapsed_time / len(items) if items else 0
        logger.info(
            f"批量处理完成: {len(items)}项, "
            f"耗时: {elapsed_time:.2f}秒, "
            f"平均: {avg_time:.3f}秒/项"
        )
        
        return results
    
    def get_statistics(self) -> Dict[str, Any]:
        """获取性能统计"""
        avg_time_per_item = (
            self._total_time / self._total_items 
            if self._total_items > 0 
            else 0
        )
        
        avg_time_per_batch = (
            self._total_time / self._total_batches 
            if self._total_batches > 0 
            else 0
        )
        
        return {
            'batch_size': self.batch_size,
            'total_items': self._total_items,
            'total_batches': self._total_batches,
            'total_time': round(self._total_time, 2),
            'avg_time_per_item': round(avg_time_per_item, 3),
            'avg_time_per_batch': round(avg_time_per_batch, 2)
        }


class AdaptiveBatchProcessor(BatchProcessor):
    """自适应批量处理器
    
    根据处理时间动态调整批大小
    """
    
    def __init__(
        self, 
        initial_batch_size: int = 8,
        min_batch_size: int = 1,
        max_batch_size: int = 32,
        target_time: float = 2.0
    ):
        """
        初始化自适应批量处理器
        
        Args:
            initial_batch_size: 初始批大小
            min_batch_size: 最小批大小
            max_batch_size: 最大批大小
            target_time: 目标处理时间(秒)
        """
        super().__init__(initial_batch_size)
        
        self.min_batch_size = min_batch_size
        self.max_batch_size = max_batch_size
        self.target_time = target_time
        
        # 最近的批处理时间
        self._recent_batch_times = []
        self._max_history = 10
        
        logger.info(
            f"自适应批量处理器初始化完成, "
            f"批大小范围: {min_batch_size}-{max_batch_size}, "
            f"目标时间: {target_time}秒"
        )
    
    def process_batch(
        self,
        items: List[Any],
        process_func: Callable[[List[Any]], List[Any]],
        preprocess_func: Optional[Callable[[Any], Any]] = None,
        postprocess_func: Optional[Callable[[Any], Any]] = None
    ) -> List[Any]:
        """
        批量处理数据(自适应批大小)
        
        Args:
            items: 待处理的数据列表
            process_func: 批处理函数
            preprocess_func: 预处理函数(可选)
            postprocess_func: 后处理函数(可选)
        
        Returns:
            处理结果列表
        """
        # 调用父类方法
        results = super().process_batch(
            items,
            process_func,
            preprocess_func,
            postprocess_func
        )
        
        # 调整批大小
        self._adjust_batch_size()
        
        return results
    
    def _adjust_batch_size(self):
        """根据最近的处理时间调整批大小"""
        if not self._recent_batch_times:
            return
        
        # 计算平均批处理时间
        avg_batch_time = sum(self._recent_batch_times) / len(self._recent_batch_times)
        
        # 如果处理时间过长,减小批大小
        if avg_batch_time > self.target_time * 1.2:
            new_batch_size = max(
                self.min_batch_size,
                int(self.batch_size * 0.8)
            )
            if new_batch_size != self.batch_size:
                logger.info(f"批大小调整: {self.batch_size} -> {new_batch_size} (处理时间过长)")
                self.batch_size = new_batch_size
        
        # 如果处理时间过短,增大批大小
        elif avg_batch_time < self.target_time * 0.5:
            new_batch_size = min(
                self.max_batch_size,
                int(self.batch_size * 1.2)
            )
            if new_batch_size != self.batch_size:
                logger.info(f"批大小调整: {self.batch_size} -> {new_batch_size} (处理时间过短)")
                self.batch_size = new_batch_size
    
    def _record_batch_time(self, batch_time: float):
        """记录批处理时间"""
        self._recent_batch_times.append(batch_time)
        
        # 保持历史记录在限制范围内
        if len(self._recent_batch_times) > self._max_history:
            self._recent_batch_times.pop(0)


# 全局批处理器实例
_batch_processor: Optional[BatchProcessor] = None
_adaptive_batch_processor: Optional[AdaptiveBatchProcessor] = None


def get_batch_processor(adaptive: bool = False) -> BatchProcessor:
    """
    获取批处理器实例
    
    Args:
        adaptive: 是否使用自适应批处理器
    
    Returns:
        批处理器实例
    """
    global _batch_processor, _adaptive_batch_processor
    
    if adaptive:
        if _adaptive_batch_processor is None:
            _adaptive_batch_processor = AdaptiveBatchProcessor()
        return _adaptive_batch_processor
    else:
        if _batch_processor is None:
            _batch_processor = BatchProcessor()
        return _batch_processor
