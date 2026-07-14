"""
AI聊天助手服务
提供新闻导航、搜索、推荐等对话式交互功能
"""

import os
import logging
import json
from typing import Dict, List, Optional, Tuple
from datetime import datetime

from services.ai.openrouter import get_openrouter_service

logger = logging.getLogger(__name__)


class ChatbotService:
    """聊天助手服务类"""
    
    # 支持的意图类型
    INTENTS = {
        'search_news': '搜索新闻',
        'recommend_news': '推荐新闻',
        'get_summary': '获取摘要',
        'ask_question': '提问',
        'filter_by_tag': '按标签筛选',
        'filter_by_sentiment': '按情感筛选',
        'get_trending': '获取热门新闻',
        'chitchat': '闲聊',
        'help': '帮助'
    }
    
    # 系统提示词
    SYSTEM_PROMPT = """你是InfoSwift新闻聚合平台的AI助手，专门帮助用户浏览和理解新闻内容。

你的主要功能包括：
1. 搜索新闻：帮助用户搜索特定主题的新闻
2. 推荐新闻：根据用户兴趣推荐相关新闻
3. 获取摘要：为用户总结新闻内容
4. 回答问题：回答用户关于新闻的问题
5. 筛选新闻：按标签、情感等条件筛选新闻
6. 热门新闻：展示当前热门新闻

请用友好、专业的语气与用户交流，提供准确、有用的信息。
当用户的意图不明确时，请礼貌地询问更多细节。
"""
    
    def __init__(self):
        """初始化聊天助手服务"""
        self.openrouter = get_openrouter_service()
        logger.info("聊天助手服务初始化完成")
    
    def recognize_intent(self, user_message: str, conversation_history: List[Dict] = None) -> Dict:
        """
        识别用户意图
        
        Args:
            user_message: 用户消息
            conversation_history: 对话历史（可选）
            
        Returns:
            意图识别结果，包含intent、entities、confidence
        """
        # 构建意图识别提示
        intent_prompt = f"""分析以下用户消息，识别用户的意图和关键信息。

用户消息: "{user_message}"

请以JSON格式返回结果，包含以下字段：
- intent: 意图类型（search_news/recommend_news/get_summary/ask_question/filter_by_tag/filter_by_sentiment/get_trending/chitchat/help）
- entities: 提取的实体信息（如关键词、标签、时间等）
- confidence: 置信度（0-1之间）

示例：
{{"intent": "search_news", "entities": {{"keywords": ["人工智能", "科技"]}}, "confidence": 0.9}}

只返回JSON，不要其他内容。"""
        
        try:
            # 调用LLM进行意图识别
            result = self.openrouter.simple_chat(intent_prompt)
            
            if result.get('error'):
                logger.error(f"意图识别失败: {result['error']}")
                return {
                    'intent': 'chitchat',
                    'entities': {},
                    'confidence': 0.5
                }
            
            # 解析JSON响应
            content = result['content'].strip()
            
            # 提取JSON部分（可能包含markdown代码块）
            if '```json' in content:
                content = content.split('```json')[1].split('```')[0].strip()
            elif '```' in content:
                content = content.split('```')[1].split('```')[0].strip()
            
            intent_data = json.loads(content)
            
            logger.info(f"意图识别成功 - 意图: {intent_data.get('intent')}, 置信度: {intent_data.get('confidence')}")
            
            return intent_data
            
        except json.JSONDecodeError as e:
            logger.error(f"解析意图识别结果失败: {e}, 内容: {content}")
            return {
                'intent': 'chitchat',
                'entities': {},
                'confidence': 0.3
            }
        except Exception as e:
            logger.error(f"意图识别异常: {e}")
            return {
                'intent': 'chitchat',
                'entities': {},
                'confidence': 0.3
            }
    
    def fill_slots(self, intent: str, entities: Dict, user_message: str) -> Dict:
        """
        槽位填充
        
        Args:
            intent: 识别的意图
            entities: 提取的实体
            user_message: 用户消息
            
        Returns:
            填充后的槽位信息
        """
        slots = {}
        
        # 根据不同意图填充不同的槽位
        if intent == 'search_news':
            slots['keywords'] = entities.get('keywords', [])
            slots['time_range'] = entities.get('time_range', 'recent')
            
        elif intent == 'recommend_news':
            slots['tags'] = entities.get('tags', [])
            slots['count'] = entities.get('count', 5)
            
        elif intent == 'filter_by_tag':
            slots['tag'] = entities.get('tag', '')
            
        elif intent == 'filter_by_sentiment':
            slots['sentiment'] = entities.get('sentiment', '')
            
        elif intent == 'ask_question':
            slots['question'] = user_message
            slots['article_id'] = entities.get('article_id')
        
        return slots
    
    def execute_intent(self, intent: str, slots: Dict) -> Dict:
        """
        执行意图对应的操作
        
        Args:
            intent: 意图类型
            slots: 槽位信息
            
        Returns:
            执行结果
        """
        # 这里返回操作指令，实际执行由API层完成
        return {
            'action': intent,
            'parameters': slots,
            'requires_api_call': intent not in ['chitchat', 'help']
        }
    
    def generate_response(
        self,
        user_message: str,
        conversation_history: List[Dict] = None,
        context: Dict = None
    ) -> Dict:
        """
        生成回复
        
        Args:
            user_message: 用户消息
            conversation_history: 对话历史
            context: 上下文信息（如搜索结果、文章信息等）
            
        Returns:
            回复结果
        """
        # 识别意图
        intent_result = self.recognize_intent(user_message, conversation_history)
        intent = intent_result.get('intent', 'chitchat')
        entities = intent_result.get('entities', {})
        confidence = intent_result.get('confidence', 0.5)
        
        # 填充槽位
        slots = self.fill_slots(intent, entities, user_message)
        
        # 执行意图
        action_result = self.execute_intent(intent, slots)
        
        # 构建对话消息
        messages = []
        
        # 添加系统提示
        messages.append({
            'role': 'system',
            'content': self.SYSTEM_PROMPT
        })
        
        # 添加对话历史（最多保留最近5轮）
        if conversation_history:
            recent_history = conversation_history[-10:]  # 最多5轮（每轮2条消息）
            messages.extend(recent_history)
        
        # 添加上下文信息
        if context:
            context_str = f"\n\n当前上下文信息：\n{json.dumps(context, ensure_ascii=False, indent=2)}"
            messages.append({
                'role': 'system',
                'content': context_str
            })
        
        # 添加用户消息
        messages.append({
            'role': 'user',
            'content': user_message
        })
        
        # 调用LLM生成回复
        result = self.openrouter.chat_completion(messages, temperature=0.7, max_tokens=500)
        
        if result.get('error'):
            logger.error(f"生成回复失败: {result['error']}")
            return {
                'message': '抱歉，我现在无法回复。请稍后再试。',
                'intent': intent,
                'slots': slots,
                'action': action_result,
                'error': result['error']
            }
        
        return {
            'message': result['content'],
            'intent': intent,
            'entities': entities,
            'confidence': confidence,
            'slots': slots,
            'action': action_result,
            'model': result.get('model'),
            'usage': result.get('usage')
        }
    
    def handle_chitchat(self, user_message: str, conversation_history: List[Dict] = None) -> str:
        """
        处理闲聊
        
        Args:
            user_message: 用户消息
            conversation_history: 对话历史
            
        Returns:
            回复消息
        """
        messages = []
        
        # 添加系统提示
        messages.append({
            'role': 'system',
            'content': self.SYSTEM_PROMPT
        })
        
        # 添加对话历史
        if conversation_history:
            messages.extend(conversation_history[-10:])
        
        # 添加用户消息
        messages.append({
            'role': 'user',
            'content': user_message
        })
        
        # 生成回复
        result = self.openrouter.chat_completion(messages, temperature=0.8, max_tokens=300)
        
        if result.get('error'):
            return "抱歉，我现在无法回复。请稍后再试。"
        
        return result['content']
    
    def get_help_message(self) -> str:
        """获取帮助信息"""
        return """我可以帮你：

1. 🔍 搜索新闻
   - "搜索关于人工智能的新闻"
   - "找一些科技类的文章"

2. 📰 推荐新闻
   - "推荐一些新闻给我"
   - "有什么有趣的新闻吗？"

3. 📝 获取摘要
   - "总结一下这篇文章"
   - "这篇新闻讲了什么？"

4. ❓ 回答问题
   - "这篇文章提到了谁？"
   - "事件发生在什么时候？"

5. 🏷️ 筛选新闻
   - "显示科技类新闻"
   - "找一些正面的新闻"

6. 🔥 热门新闻
   - "最近有什么热门新闻？"
   - "今天的头条是什么？"

有什么我可以帮你的吗？"""


# 全局单例
_chatbot_service = None


def get_chatbot_service() -> ChatbotService:
    """获取聊天助手服务单例"""
    global _chatbot_service
    if _chatbot_service is None:
        _chatbot_service = ChatbotService()
    return _chatbot_service
