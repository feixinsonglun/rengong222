"""
职业相关工具函数
提供简历解析、面试题库、行业信息等工具
"""

from langchain_core.tools import tool
from typing import List, Dict, Any
import json


# 面试题库
INTERVIEW_QUESTIONS = {
    "技术类": [
        "请介绍一下你最近做的一个项目，你在其中承担什么角色？",
        "遇到过最复杂的技术问题是什么？你是如何解决的？",
        "你对某个技术趋势有什么看法？",
    ],
    "管理类": [
        "你如何处理团队中的冲突？",
        "请描述你领导团队完成的一个项目。",
        "你如何激励团队成员？",
    ],
    "通用类": [
        "请做一个简单的自我介绍。",
        "你为什么想应聘这个岗位？",
        "你未来5年的职业规划是什么？",
        "你最大的优点和缺点是什么？",
    ],
    "行为面试": [
        "请描述一次你克服困难完成任务经历。",
        "请描述一次你与同事合作的经历。",
        "请描述一次你主动承担责任的经历。",
    ]
}

# 简历评估维度
RESUME_EVALUATION = {
    "结构": ["基本信息", "教育背景", "实习/工作经历", "项目经验", "技能证书"],
    "内容": ["职责清晰", "成果量化", "关键词匹配", "相关性"],
    "格式": ["排版整洁", "字体统一", "篇幅合理", "PDF格式"]
}


def get_interview_questions(position_type: str = "通用类") -> str:
    """获取面试题库"""
    if position_type not in INTERVIEW_QUESTIONS:
        position_type = "通用类"

    questions = INTERVIEW_QUESTIONS.get(position_type, [])
    result = [f"【{position_type}面试题】"]
    for i, q in enumerate(questions, 1):
        result.append(f"{i}. {q}")
    return "\n".join(result)


def evaluate_resume_structure(resume_text: str) -> Dict[str, Any]:
    """评估简历结构"""
    text_lower = resume_text.lower()
    findings = {
        "has_basic_info": any(kw in text_lower for kw in ["姓名", "电话", "邮箱", "email"]),
        "has_education": any(kw in text_lower for kw in ["学校", "大学", "学历", "专业", "毕业"]),
        "has_experience": any(kw in text_lower for kw in ["工作", "实习", "经历", "经验"]),
        "has_projects": any(kw in text_lower for kw in ["项目", "project"]),
        "has_skills": any(kw in text_lower for kw in ["技能", "证书", "certification"]),
    }

    score = sum(findings.values()) * 20
    missing = [k for k, v in findings.items() if not v]

    return {
        "score": score,
        "findings": findings,
        "missing": missing,
        "suggestion": "建议补充: " + ", ".join(missing) if missing else "结构完整"
    }


def generate_follow_up_questions(answer: str, context: str = "") -> List[str]:
    """根据回答生成追问"""
    # 简单的追问生成逻辑
    questions = []

    if len(answer) < 50:
        questions.append("你能详细说说吗？具体做了什么？")

    if "我" in answer and "我们" not in answer:
        questions.append("在这个过程中，其他人也参与了吗？你们是如何协作的？")

    if any(kw in answer for kw in ["困难", "问题", "挑战"]):
        questions.append("后来这个问题解决了吗？怎么解决的？")

    if not questions:
        questions.append("这个经历中，你最大的收获是什么？")

    return questions[:2]


def calculate_resume_score(resume_text: str) -> int:
    """计算简历综合评分(0-100)"""
    score = 50  # 基础分

    # 结构分(最高20分)
    struct_result = evaluate_resume_structure(resume_text)
    score += struct_result["score"] // 5

    # 内容分(最高20分)
    if any(kw in resume_text for kw in ["实现了", "提升了", "减少了", "增长了"]):
        score += 10  # 有量化成果
    if any(kw in resume_text for kw in ["负责", "主导", "参与"]):
        score += 5  # 职责描述清晰
    if resume_text.count("\n") > 10:
        score += 5  # 内容充实

    # 格式分(最高10分)
    if resume_text.count("\n\n") > 3:
        score += 5  # 段落分明

    return min(score, 100)


# 使用langchain_core的@tool装饰器定义工具
@tool
def interview_question_bank(position_type: str = "通用类") -> str:
    """当用户请求面试题或需要练习面试时使用。
    输入职位类型(如'技术类'、'管理类'、'通用类'、'行为面试')，返回相应题库。
    默认为'通用类'。"""
    return get_interview_questions(position_type)


@tool
def resume_evaluator(resume_text: str) -> str:
    """分析简历结构完整性。
    输入简历文本，返回结构评估结果，包括：是否有基本信息、教育背景、实习经历、项目经验、技能证书。
    评估采用JSON格式输出。"""
    return json.dumps(evaluate_resume_structure(resume_text))


@tool
def resume_scorer(resume_text: str) -> str:
    """对简历进行综合评分(0-100分)。
    评分维度包括：结构完整性、内容质量、成果量化程度、关键词匹配度。
    输入简历文本，返回数字分数。"""
    return str(calculate_resume_score(resume_text))


@tool
def interview_followup_generator(answer: str) -> str:
    """根据面试回答生成追问。
    输入用户的面试回答，输出1-2个深度追问问题。"""
    return "\n".join(generate_follow_up_questions(answer))


# 导出工具列表
career_tools = [
    interview_question_bank,
    resume_evaluator,
    resume_scorer,
    interview_followup_generator,
]
