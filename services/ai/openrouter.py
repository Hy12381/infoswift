"""
OpenRouter API 封装服务
用于调用大语言模型API（Trinity等）
"""

import os
import logging
import requests
from typing import Dict, List, Optional
import json

logger = logging.getLogger(__name__)


class OpenRouterService:
    """OpenRouter API服务类"""
    
    def __init__(self):
        """初始化OpenRouter服务"""
        self.api_key = os.getenv('OPENROUTER_API_KEY', '')
        self.api_base = os.getenv('OPENROUTER_API_BASE', 'https://openrouter.ai/api/v1')
        self.model = os.getenv('OPENROUTER_MODEL', 'arcee-ai/trinity-large-preview:free')
        self.timeout = int(os.getenv('OPENROUTER_TIMEOUT', '30'))
        
        if not self.api_key:
            logger.warning("OPENROUTER_API_KEY未配置，聊天助手功能将不可用")
        
        logger.info(f"OpenRouter服务初始化 - 模型: {self.model}")
    
    def chat_completion(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.7,
        max_tokens: int = 500,
        stream: bool = False
    ) -> Dict:
        """
        调用聊天完成API
        
        Args:
            messages: 消息列表，格式: [{"role": "user", "content": "..."}]
            temperature: 温度参数（0-1），控制随机性
            max_tokens: 最大生成token数
            stream: 是否使用流式输出
            
        Returns:
            API响应字典
        """
        if not self.api_key:
            return {
                'error': 'OpenRouter API密钥未配置',
                'content': None
            }
        
        try:
            # 构建请求
            url = f"{self.api_base}/chat/completions"
            headers = {
                'Authorization': f'Bearer {self.api_key}',
                'Content-Type': 'application/json',
                'HTTP-Referer': 'https://infoswift.ai',  # 可选，用于统计
                'X-Title': 'InfoSwift News Aggregator'  # 可选，用于统计
            }
            
            payload = {
                'model': self.model,
                'messages': messages,
                'temperature': temperature,
                'max_tokens': max_tokens,
                'stream': stream
            }
            
            logger.info(f"调用OpenRouter API - 模型: {self.model}, 消息数: {len(messages)}")
            
            # 发送请求
            response = requests.post(
                url,
                headers=headers,
                json=payload,
                timeout=self.timeout
            )
            
            # 检查响应
            if response.status_code != 200:
                error_msg = f"API请求失败: {response.status_code} - {response.text}"
                logger.error(error_msg)
                return {
                    'error': error_msg,
                    'content': None
                }
            
            # 解析响应
            result = response.json()
            
            # 提取内容
            if 'choices' in result and len(result['choices']) > 0:
                content = result['choices'][0]['message']['content']
                logger.info(f"API调用成功 - 生成内容长度: {len(content)}")
                
                return {
                    'content': content,
                    'model': result.get('model', self.model),
                    'usage': result.get('usage', {}),
                    'error': None
                }
            else:
                error_msg = "API响应格式错误"
                logger.error(f"{error_msg}: {result}")
                return {
                    'error': error_msg,
                    'content': None
                }
                
        except requests.exceptions.Timeout:
            error_msg = f"API请求超时（{self.timeout}秒）"
            logger.error(error_msg)
            return {
                'error': error_msg,
                'content': None
            }
        except requests.exceptions.RequestException as e:
            error_msg = f"API请求失败: {str(e)}"
            logger.error(error_msg)
            return {
                'error': error_msg,
                'content': None
            }
        except Exception as e:
            error_msg = f"处理API响应时出错: {str(e)}"
            logger.error(error_msg)
            return {
                'error': error_msg,
                'content': None
            }
    
    def simple_chat(self, user_message: str, system_prompt: Optional[str] = None) -> Dict:
        """
        简单的单轮对话
        
        Args:
            user_message: 用户消息
            system_prompt: 系统提示（可选）
            
        Returns:
            API响应字典
        """
        messages = []
        
        # 添加系统提示
        if system_prompt:
            messages.append({
                'role': 'system',
                'content': system_prompt
            })
        
        # 添加用户消息
        messages.append({
            'role': 'user',
            'content': user_message
        })
        
        return self.chat_completion(messages)
    
    def multi_turn_chat(
        self,
        conversation_history: List[Dict[str, str]],
        new_message: str
    ) -> Dict:
        """
        多轮对话
        
        Args:
            conversation_history: 对话历史，格式: [{"role": "user/assistant", "content": "..."}]
            new_message: 新消息
            
        Returns:
            API响应字典
        """
        messages = conversation_history.copy()
        messages.append({
            'role': 'user',
            'content': new_message
        })
        
        return self.chat_completion(messages)


# 全局单例
_openrouter_service = None


def get_openrouter_service() -> OpenRouterService:
    """获取OpenRouter服务单例"""
    global _openrouter_service
    if _openrouter_service is None:
        _openrouter_service = OpenRouterService()
    return _openrouter_service
