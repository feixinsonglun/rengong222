"""
对话记忆管理
实现会话级记忆和用户档案记忆
"""

from langchain_core.chat_history import BaseChatMessageHistory
from langchain_core.messages import BaseMessage, AIMessage, HumanMessage
from typing import List, Optional
import uuid


class InMemoryChatHistory(BaseChatMessageHistory):
    """内存聊天历史记录"""

    def __init__(self, session_id: Optional[str] = None):
        self.session_id = session_id or str(uuid.uuid4())
        self.messages: List[BaseMessage] = []

    @property
    def id(self) -> str:
        return self.session_id

    def add_message(self, message: BaseMessage) -> None:
        """添加消息到历史"""
        self.messages.append(message)

    def add_ai_message(self, message: str) -> None:
        """添加AI消息"""
        self.messages.append(AIMessage(content=message))

    def add_user_message(self, message: str) -> None:
        """添加用户消息"""
        self.messages.append(HumanMessage(content=message))

    def get_messages(self) -> List[BaseMessage]:
        """获取所有消息"""
        return self.messages.copy()

    def clear(self) -> None:
        """清空历史"""
        self.messages.clear()


class UserProfileMemory:
    """用户档案记忆 - 存储用户背景信息"""

    def __init__(self):
        self.profiles: dict[str, dict] = {}

    def get_profile(self, session_id: str) -> dict:
        """获取用户档案"""
        return self.profiles.get(session_id, {
            "name": None,
            "education": None,
            "major": None,
            "graduation_year": None,
            "target_industry": None,
            "target_position": None,
            "experience": [],
            "skills": [],
            "notes": []
        })

    def update_profile(self, session_id: str, info: dict) -> None:
        """更新用户档案"""
        if session_id not in self.profiles:
            self.profiles[session_id] = self.get_profile(session_id)
        self.profiles[session_id].update(info)

    def add_note(self, session_id: str, note: str) -> None:
        """添加备注到用户档案"""
        profile = self.get_profile(session_id)
        profile["notes"].append(note)


class ConversationBuffer:
    """会话缓冲区管理"""

    def __init__(self, max_messages: int = 20):
        self.max_messages = max_messages
        self.histories: dict[str, InMemoryChatHistory] = {}

    def get_history(self, session_id: str) -> InMemoryChatHistory:
        """获取或创建会话历史"""
        if session_id not in self.histories:
            self.histories[session_id] = InMemoryChatHistory(session_id)
        return self.histories[session_id]

    def get_recent_messages(self, session_id: str, num: int = 10) -> List[BaseMessage]:
        """获取最近N条消息"""
        history = self.get_history(session_id)
        return history.messages[-num:] if history.messages else []

    def clear_history(self, session_id: str) -> None:
        """清空指定会话历史"""
        if session_id in self.histories:
            self.histories[session_id].clear()


# 全局实例
chat_histories = ConversationBuffer(max_messages=20)
user_profiles = UserProfileMemory()
