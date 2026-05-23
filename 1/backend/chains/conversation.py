"""
对话链实现
基于LangChain的对话Chain，集成Memory和Tools
使用LangChain 1.x的新API (Runnable接口)
"""

from langchain_openai import ChatOpenAI
from langchain_core.runnables.history import RunnableWithMessageHistory
from langchain_core.chat_history import BaseChatMessageHistory
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.runnables import RunnablePassthrough

import os
from dotenv import load_dotenv

load_dotenv()

# 初始化LLM
def get_llm(model_name: str = None, temperature: float = 0.7):
    """获取LLM实例，支持DeepSeek和OpenAI"""
    model = model_name or os.getenv("OPENAI_MODEL", "deepseek-chat")
    api_base = os.getenv("OPENAI_API_BASE", "https://api.deepseek.com/v1")

    return ChatOpenAI(
        model=model,
        temperature=temperature,
        streaming=True,
        openai_api_base=api_base
    )


def get_conversation_prompt():
    """获取对话提示词模板"""
    from backend.prompts.career_master import CAREER_MASTER_SYSTEM_PROMPT

    return ChatPromptTemplate.from_messages([
        ("system", CAREER_MASTER_SYSTEM_PROMPT),
        MessagesPlaceholder(variable_name="history"),
        ("human", "{input}")
    ])


def get_session_history(session_id: str) -> BaseChatMessageHistory:
    """获取会话历史回调函数"""
    from backend.memory.buffered import chat_histories
    return chat_histories.get_history(session_id)


# 延迟初始化
_career_assistant = None


class CareerAssistant:
    """CareerMaster对话助手类"""

    def __init__(self):
        self.llm = get_llm(temperature=0.7)
        self.prompt = get_conversation_prompt()
        # 使用Runnable接口构建链
        self.chain = self.prompt | self.llm
        self._setup_with_history()

    def _setup_with_history(self):
        """设置带历史记录的链"""
        self.chain_with_history = RunnableWithMessageHistory(
            self.chain,
            get_session_history,
            input_messages_key="input",
            history_messages_key="history"
        )

    def invoke(self, user_input: str, session_id: str) -> str:
        """处理用户输入"""
        response = self.chain_with_history.invoke(
            {"input": user_input},
            config={"configurable": {"session_id": session_id}}
        )
        return response.content

    def clear_session(self, session_id: str):
        """清空会话历史"""
        from backend.memory.buffered import chat_histories
        chat_histories.clear_history(session_id)


def get_career_assistant():
    """获取CareerAssistant单例，延迟初始化"""
    global _career_assistant
    if _career_assistant is None:
        _career_assistant = CareerAssistant()
    return _career_assistant


def chat(user_input: str, session_id: str = "default") -> str:
    """对话接口"""
    return get_career_assistant().invoke(user_input, session_id)


def clear_chat(session_id: str = "default"):
    """清空对话"""
    get_career_assistant().clear_session(session_id)
