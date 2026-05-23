"""
面试评估链
实现模拟面试功能，包括问题生成、回答评估、反馈指导
使用LangChain 1.x的新API (Runnable接口)
"""

from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.chat_history import BaseChatMessageHistory

from backend.prompts.career_master import get_interview_prompt
from backend.memory.buffered import chat_histories
from backend.tools.career_tools import (
    get_interview_questions,
    generate_follow_up_questions,
    INTERVIEW_QUESTIONS
)
from typing import Dict, List, Optional
import json
import os
from dotenv import load_dotenv

load_dotenv()


class InterviewSession:
    """面试会话管理"""

    def __init__(self, session_id: str, position: str = "通用类"):
        self.session_id = session_id
        self.position = position
        self.current_question_index = 0
        self.questions_asked: List[str] = []
        self.answers_received: List[str] = []
        self.is_active = True
        self.question_pool = self._load_questions()

    def _load_questions(self) -> List[str]:
        """加载面试题库"""
        all_questions = []
        question_types = ["通用类", self.position]
        if self.position == "技术类":
            question_types = ["通用类", "技术类", "行为面试"]
        elif self.position == "管理类":
            question_types = ["通用类", "管理类", "行为面试"]

        for qtype in question_types:
            all_questions.extend(INTERVIEW_QUESTIONS.get(qtype, []))
        return all_questions

    def get_next_question(self) -> Optional[str]:
        """获取下一个面试问题"""
        if self.current_question_index < len(self.question_pool):
            question = self.question_pool[self.current_question_index]
            self.questions_asked.append(question)
            self.current_question_index += 1
            return question
        return None

    def add_answer(self, answer: str):
        """记录回答"""
        self.answers_received.append(answer)

    def end_interview(self) -> Dict:
        """结束面试并生成评估"""
        self.is_active = False
        return self.generate_feedback()

    def generate_feedback(self) -> Dict:
        """生成面试反馈"""
        total_questions = len(self.questions_asked)
        if total_questions == 0:
            return {"status": "no_questions", "feedback": "面试未能开始"}

        score = min(100, 60 + (total_questions * 5))

        feedback = {
            "total_questions": total_questions,
            "questions_asked": self.questions_asked,
            "answers_received": self.answers_received,
            "score": score,
            "strengths": [
                "能够清晰表达想法" if len(a) > 30 else "回答较为简洁"
                for a in self.answers_received
            ],
            "areas_for_improvement": [
                "建议用具体事例支撑观点",
                "注意STAR法则组织行为面试回答"
            ],
            "overall_comment": "整体表现良好，建议继续练习行为面试问题。"
        }
        return feedback


class InterviewChain:
    """面试评估链"""

    def __init__(self):
        model = os.getenv("OPENAI_MODEL", "deepseek-chat")
        api_base = os.getenv("OPENAI_API_BASE", "https://api.deepseek.com/v1")
        self.llm = ChatOpenAI(
            model=model,
            temperature=0.7,
            streaming=True,
            openai_api_base=api_base
        )
        self.prompt = get_interview_prompt()
        # 使用Runnable接口
        self.chain = self.prompt | self.llm
        self.sessions: Dict[str, InterviewSession] = {}

    def get_or_create_session(self, session_id: str, position: str = "通用类") -> InterviewSession:
        """获取或创建面试会话"""
        if session_id not in self.sessions:
            self.sessions[session_id] = InterviewSession(session_id, position)
        return self.sessions[session_id]

    def start_interview(self, session_id: str, position: str = "通用类") -> str:
        """开始面试"""
        session = self.get_or_create_session(session_id, position)
        session.is_active = True

        intro = f"好的，让我们开始模拟{position}面试。我是CareerMaster，你的面试官。\n\n"
        first_question = session.get_next_question()

        return intro + f"第一个问题：{first_question}"

    def process_answer(self, session_id: str, answer: str) -> str:
        """处理面试回答"""
        if session_id not in self.sessions:
            return "请先发送【开始面试】来启动面试。"

        session = self.sessions[session_id]
        if not session.is_active:
            return "面试已结束，如需重新开始请发送【开始面试】。"

        session.add_answer(answer)

        followups = generate_follow_up_questions(answer)
        if followups:
            followup_text = "\n追问：".join([""] + followups)
            return f"谢谢你的回答。{followup_text}\n\n准备好后请继续回答。"

        next_question = session.get_next_question()
        if next_question:
            return f"很好的回答！\n\n下一个问题：{next_question}"

        feedback = session.end_interview()
        return self._format_feedback(feedback)

    def end_interview(self, session_id: str) -> str:
        """主动结束面试"""
        if session_id not in self.sessions:
            return "没有正在进行的面试。"

        feedback = self.sessions[session_id].end_interview()
        return self._format_feedback(feedback)

    def _format_feedback(self, feedback: Dict) -> str:
        """格式化反馈输出"""
        lines = [
            "\n" + "="*40,
            "【面试评估报告】",
            "="*40,
            f"面试问题数：{feedback['total_questions']}",
            f"综合评分：{feedback['score']}/100",
            "",
            "★ 优点："
        ]
        for s in feedback.get("strengths", []):
            lines.append(f"  • {s}")

        lines.append("")
        lines.append("★ 需改进：")
        for i in feedback.get("areas_for_improvement", []):
            lines.append(f"  • {i}")

        lines.append("")
        lines.append(f"【总体评价】{feedback.get('overall_comment', '')}")
        lines.append("="*40)

        return "\n".join(lines)

    def get_session_status(self, session_id: str) -> Dict:
        """获取会话状态"""
        if session_id not in self.sessions:
            return {"active": False}
        session = self.sessions[session_id]
        return {
            "active": session.is_active,
            "position": session.position,
            "questions_completed": session.current_question_index,
            "total_questions": len(session.question_pool)
        }


# 全局实例
interview_chain = InterviewChain()


def start_interview(session_id: str, position: str = "通用类") -> str:
    """启动面试接口"""
    return interview_chain.start_interview(session_id, position)


def submit_answer(session_id: str, answer: str) -> str:
    """提交回答接口"""
    return interview_chain.process_answer(session_id, answer)


def end_interview(session_id: str) -> str:
    """结束面试接口"""
    return interview_chain.end_interview(session_id)


def get_status(session_id: str) -> Dict:
    """获取状态接口"""
    return interview_chain.get_session_status(session_id)
