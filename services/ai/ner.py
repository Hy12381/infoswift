"""
命名实体识别服务

使用BERT模型进行中文命名实体识别(NER)
支持识别: 人名、地名、机构名、时间、数字等实体类型
"""

import os
import logging
from typing import List, Dict, Optional, Tuple
import torch
from transformers import (
    AutoTokenizer,
    AutoModelForTokenClassification,
    pipeline
)
from django.conf import settings

from .model_service import get_model_service

logger = logging.getLogger(__name__)


class NERService:
    """命名实体识别服务"""
    
    # 实体类型映射
    ENTITY_TYPES = {
        'PER': '人名',
        'LOC': '地名',
        'ORG': '机构名',
        'TIME': '时间',
        'NUM': '数字',
        'MISC': '其他'
    }
    
    def __init__(self):
        """初始化NER服务"""
        self.model_service = get_model_service()
        self.device = self.model_service.get_device()
        
        # 从环境变量读取模型配置
        # 默认使用 ckiplab/bert-base-chinese-ner (台湾中研院的中文NER模型)
        self.model_name = os.getenv(
            'NER_MODEL',
            'ckiplab/bert-base-chinese-ner'
        )
        
        # NER pipeline缓存
        self._pipeline = None
        
        logger.info(f"NER服务初始化完成，模型: {self.model_name}, 设备: {self.device}")
    
    def is_available(self) -> bool:
        """
        检查NER服务是否可用
        
        Returns:
            是否可用
        """
        return bool(self.model_name)
    
    def _get_pipeline(self):
        """获取或创建NER pipeline"""
        if self._pipeline is None:
            try:
                logger.info(f"加载NER模型: {self.model_name}")
                
                # 加载tokenizer和模型
                tokenizer = AutoTokenizer.from_pretrained(self.model_name)
                model = AutoModelForTokenClassification.from_pretrained(self.model_name)
                
                # 移动到设备
                model = model.to(self.device)
                
                # 创建pipeline
                self._pipeline = pipeline(
                    "ner",
                    model=model,
                    tokenizer=tokenizer,
                    device=0 if self.device.type == 'cuda' else -1,
                    aggregation_strategy="simple"  # 合并子词
                )
                
                logger.info("NER模型加载成功")
            except Exception as e:
                logger.error(f"NER模型加载失败: {e}")
                raise
        
        return self._pipeline
    
    def extract_entities(self, text: str) -> Dict[str, List[str]]:
        """
        从文本中提取命名实体
        
        Args:
            text: 文本内容
        
        Returns:
            实体字典 {"人名": [...], "地名": [...], ...}
        """
        if not self.is_available():
            logger.warning("NER服务未配置")
            return {}
        
        try:
            # 文本预处理
            text = self._preprocess_text(text)
            
            # 获取pipeline
            ner_pipeline = self._get_pipeline()
            
            # 执行NER
            results = ner_pipeline(text)
            
            # 整理结果
            entities = self._organize_entities(results)
            
            logger.info(f"实体提取完成，共识别 {sum(len(v) for v in entities.values())} 个实体")
            return entities
            
        except Exception as e:
            logger.error(f"实体提取失败: {e}")
            return {}
    
    def _organize_entities(self, results: List[Dict]) -> Dict[str, List[str]]:
        """
        整理NER结果
        
        Args:
            results: NER pipeline输出结果
        
        Returns:
            按类型组织的实体字典
        """
        entities = {
            '人名': [],
            '地名': [],
            '机构名': [],
            '时间': [],
            '数字': [],
            '其他': []
        }
        
        for item in results:
            entity_text = item['word']
            entity_type = item['entity_group']
            score = item['score']
            
            # 置信度过滤
            if score < 0.5:
                continue
            
            # 映射实体类型
            if 'PER' in entity_type:
                category = '人名'
            elif 'LOC' in entity_type:
                category = '地名'
            elif 'ORG' in entity_type:
                category = '机构名'
            elif 'TIME' in entity_type or 'DATE' in entity_type:
                category = '时间'
            elif 'NUM' in entity_type or 'QUANTITY' in entity_type:
                category = '数字'
            else:
                category = '其他'
            
            # 去重添加
            if entity_text not in entities[category]:
                entities[category].append(entity_text)
        
        # 移除空类别
        entities = {k: v for k, v in entities.items() if v}
        
        return entities
    
    def highlight_entities(
        self, 
        text: str, 
        entities: Dict[str, List[str]]
    ) -> str:
        """
        在文本中高亮显示实体
        
        Args:
            text: 原始文本
            entities: 实体字典
        
        Returns:
            带高亮标记的HTML文本
        """
        # 实体类型对应的CSS类
        entity_classes = {
            '人名': 'entity-person',
            '地名': 'entity-location',
            '机构名': 'entity-organization',
            '时间': 'entity-time',
            '数字': 'entity-number',
            '其他': 'entity-misc'
        }
        
        highlighted_text = text
        
        # 按实体长度倒序排序,避免短实体覆盖长实体
        all_entities = []
        for entity_type, entity_list in entities.items():
            for entity in entity_list:
                all_entities.append((entity, entity_type))
        
        all_entities.sort(key=lambda x: len(x[0]), reverse=True)
        
        # 替换实体为带标记的HTML
        for entity, entity_type in all_entities:
            css_class = entity_classes.get(entity_type, 'entity-misc')
            replacement = f'<span class="{css_class}" data-entity-type="{entity_type}">{entity}</span>'
            highlighted_text = highlighted_text.replace(entity, replacement)
        
        return highlighted_text
    
    def get_entity_statistics(
        self, 
        articles_entities: List[Dict[str, List[str]]]
    ) -> Dict[str, Dict[str, int]]:
        """
        统计多篇文章的实体出现频率
        
        Args:
            articles_entities: 多篇文章的实体列表
        
        Returns:
            实体统计 {"人名": {"张三": 5, ...}, ...}
        """
        statistics = {}
        
        for entities in articles_entities:
            for entity_type, entity_list in entities.items():
                if entity_type not in statistics:
                    statistics[entity_type] = {}
                
                for entity in entity_list:
                    statistics[entity_type][entity] = \
                        statistics[entity_type].get(entity, 0) + 1
        
        # 按频率排序
        for entity_type in statistics:
            statistics[entity_type] = dict(
                sorted(
                    statistics[entity_type].items(),
                    key=lambda x: x[1],
                    reverse=True
                )
            )
        
        return statistics
    
    def _preprocess_text(self, text: str) -> str:
        """
        预处理文本
        
        Args:
            text: 原始文本
        
        Returns:
            处理后的文本
        """
        # 移除多余的空白字符
        text = ' '.join(text.split())
        
        # NER模型通常有长度限制,截断到合理长度
        max_chars = 2000
        if len(text) > max_chars:
            text = text[:max_chars]
        
        return text
    
    def get_model_info(self) -> dict:
        """获取模型信息"""
        return {
            'model_name': self.model_name,
            'device': str(self.device),
            'entity_types': list(self.ENTITY_TYPES.values()),
            'pipeline_loaded': self._pipeline is not None,
            'available': self.is_available()
        }


# 全局单例
_ner_service: Optional[NERService] = None


def get_ner_service() -> NERService:
    """获取NER服务单例"""
    global _ner_service
    if _ner_service is None:
        _ner_service = NERService()
    return _ner_service
