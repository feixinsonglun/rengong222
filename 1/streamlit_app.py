"""
CareerGuide AI - Streamlit Cloud 单文件部署版
把链条/数据库/认证全内嵌进去，直接可上线
"""

import streamlit as st
import uuid
import bcrypt
import requests
import os

from sqlalchemy import create_engine, Column, Integer, String, Text, DateTime, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from datetime import datetime

from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.runnables.history import RunnableWithMessageHistory
from langchain_openai import ChatOpenAI
from langchain_core.chat_history import BaseChatMessageHistory
from langchain_core.messages import BaseMessage

class SimpleHistory(BaseChatMessageHistory):
    def __init__(self):
        self.messages: list[BaseMessage] = []    
    def add_message(self, message):
        self.messages.append(message)    
    def clear(self):
        self.messages = []

st.set_page_config(
    page_title="CareerGuide AI - 职业规划导师",
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
<style>
    .main-header { font-size: 2rem; font-weight: bold; color: #1E88E5; text-align: center; margin-bottom: 0.5rem; }
    .sub-header { font-size: 1rem; color: #666; text-align: center; margin-bottom: 1rem; }
    .chat-message { padding: 1rem; border-radius: 10px; margin-bottom: 1rem; line-height: 1.6; }
    .user-message { background-color: #E3F2FD; border-left: 4px solid #1E88E5; color: #1E88E5; }
    .ai-message { background-color: #E8F5E9; border-left: 4px solid #4CAF50; color: #2E7D32; }
    .ai-message strong { color: #2E7D32; }
</style>
""", unsafe_allow_html=True)

# 从 Streamlit Secrets 或环境变量读配置
OPENAI_API_KEY = ""
OPENAI_API_BASE = "https://api.deepseek.com/v1"
OPENAI_MODEL = "deepseek-chat"

try:
    if "OPENAI_API_KEY" in st.secrets:
        OPENAI_API_KEY = st.secrets["OPENAI_API_KEY"]
        if "OPENAI_API_BASE" in st.secrets:
            OPENAI_API_BASE = st.secrets["OPENAI_API_BASE"]
        if "OPENAI_MODEL" in st.secrets:
            OPENAI_MODEL = st.secrets["OPENAI_MODEL"]
except Exception as e:
    pass

if not OPENAI_API_KEY:
    try:
        from dotenv import load_dotenv
        load_dotenv()
        OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
        OPENAI_API_BASE = os.getenv("OPENAI_API_BASE", OPENAI_API_BASE)
        OPENAI_MODEL = os.getenv("OPENAI_MODEL", OPENAI_MODEL)
    except:
        pass

# ============ 数据库部分 ============
SQLALCHEMY_DATABASE_URL = "sqlite:///./career_cloud.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class DBUser(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True)
    email = Column(String(100))
    hashed_password = Column(String(200))
    created_at = Column(DateTime, default=datetime.utcnow)

class DBChatHistory(Base):
    __tablename__ = "chat_histories"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer)
    user_message = Column(Text)
    ai_response = Column(Text)
    session_id = Column(String(100))
    created_at = Column(DateTime, default=datetime.utcnow)

Base.metadata.create_all(bind=engine)

def get_db_local():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# ============ LangChain 部分 ============
PROMPT = ChatPromptTemplate.from_messages([
    ("system", "你是CareerMaster，一位拥有15年人力资源和职业规划经验的导师。请用中文、亲切、专业地回答问题。"),
    MessagesPlaceholder(variable_name="history"),
    ("human", "{input}")
])

model = ChatOpenAI(
    api_key=OPENAI_API_KEY,
    base_url=OPENAI_API_BASE,
    model=OPENAI_MODEL,
    temperature=0.7
)

chain = PROMPT | model | StrOutputParser()
message_history = {}

def get_session_history(session_id: str):
    if session_id not in message_history:
        message_history[session_id] = SimpleHistory()
    return message_history[session_id]

chain_with_history = RunnableWithMessageHistory(
    chain,
    get_session_history,
    input_messages_key="input",
    history_messages_key="history"
)

def chat_with_ai(user_input, session_id):
    try:
        response = chain_with_history.invoke(
            {"input": user_input},
            config={"configurable": {"session_id": session_id}}
        )
        return response
    except Exception as e:
        return f"AI调用出错: {str(e)}"

# ============ 状态初始化 ============
def init_session_state():
    if "session_id" not in st.session_state:
        st.session_state.session_id = str(uuid.uuid4())
    if "messages" not in st.session_state:
        st.session_state.messages = []
    if "user_id" not in st.session_state:
        st.session_state.user_id = None
    if "username" not in st.session_state:
        st.session_state.username = None
    if "page" not in st.session_state:
        st.session_state.page = "login"

init_session_state()

# ============ 认证部分 ============
def create_user_local(username, email, password):
    db = next(get_db_local())
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(password.encode('utf-8'), salt).decode('utf-8')
    user = DBUser(username=username, email=email, hashed_password=hashed)
    db.add(user)
    db.commit()
    db.refresh(user)
    return True

def login_user_local(username, password):
    db = next(get_db_local())
    user = db.query(DBUser).filter(DBUser.username == username).first()
    if user and bcrypt.checkpw(password.encode('utf-8'), user.hashed_password.encode('utf-8')):
        return True, user.id, user.username
    return False, None, None

def save_chat_local(user_id, user_msg, ai_resp, session_id):
    db = next(get_db_local())
    chat = DBChatHistory(user_id=user_id, user_message=user_msg, ai_response=ai_resp, session_id=session_id)
    db.add(chat)
    db.commit()
    db.refresh(chat)
    return True

def get_history_local(user_id):
    db = next(get_db_local())
    chats = db.query(DBChatHistory).filter(DBChatHistory.user_id == user_id).order_by(DBChatHistory.created_at.desc()).all()
    return [{"user_message":c.user_message, "ai_response":c.ai_response, "created_at":c.created_at.strftime("%Y-%m-%d %H:%M:%S")} for c in chats]

# ============ 页面部分 ============
def display_chat_message(role, content, username="你"):
    if role == "user":
        st.markdown(f"""
        <div class="chat-message user-message">
            <strong>👤 {username}：</strong><br>{content}
        </div>
        """, unsafe_allow_html=True)
    else:
        st.markdown(f"""
        <div class="chat-message ai-message">
            <strong>🎯 CareerMaster：</strong><br>{content}
        </div>
        """, unsafe_allow_html=True)

def login_page_cloud():
    st.markdown('<h1 class="main-header">🎯 CareerGuide AI</h1>', unsafe_allow_html=True)
    st.markdown('<p class="sub-header">你的专属职业规划导师</p>', unsafe_allow_html=True)

    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        tab1, tab2 = st.tabs(["登录", "注册"])
        with tab1:
            with st.form("login_form"):
                st.subheader("用户登录")
                username = st.text_input("用户名")
                password = st.text_input("密码", type="password")
                submit = st.form_submit_button("登录", use_container_width=True)
                if submit and username and password:
                    ok, uid, uname = login_user_local(username, password)
                    if ok:
                        st.session_state.user_id = uid
                        st.session_state.username = uname
                        st.session_state.page = "chat"
                        st.success("登录成功")
                        st.rerun()
                    else:
                        st.error("用户名或密码错误")
        with tab2:
            with st.form("register_form"):
                st.subheader("新用户注册")
                new_username = st.text_input("用户名")
                new_email = st.text_input("邮箱")
                new_password = st.text_input("密码", type="password")
                confirm = st.text_input("确认密码", type="password")
                submit_reg = st.form_submit_button("注册", use_container_width=True)
                if submit_reg:
                    if new_password != confirm:
                        st.error("两次密码不一致")
                    elif len(new_password) < 6:
                        st.error("密码至少6位")
                    else:
                        try:
                            create_user_local(new_username, new_email, new_password)
                            st.success("注册成功，请登录")
                        except:
                            st.error("用户名已存在")

def chat_page_cloud():
    # API Key 提示
    if not OPENAI_API_KEY or OPENAI_API_KEY == "":
        st.error("⚠️ 未配置 API Key！请在 Streamlit Cloud → Manage app → Secrets 中配置：")
        st.code("""OPENAI_API_KEY = "sk-你的DeepSeekKey"
OPENAI_API_BASE = "https://api.deepseek.com/v1"
OPENAI_MODEL = "deepseek-chat" """)
        st.stop()
        
    with st.sidebar:
        st.markdown(f"### 👤 欢迎，{st.session_state.username}")
        st.markdown("---")
        if st.button("退出登录", use_container_width=True):
            for key in st.session_state.keys():
                del st.session_state[key]
            st.rerun()

        st.markdown("---")
        st.markdown("### 快捷命令")

        if st.button("✅ 结束对话", use_container_width=True):
            msg_count = len(st.session_state.messages) // 2
            st.session_state.messages = []
            st.session_state.session_id = str(uuid.uuid4())
            if msg_count > 0:
                st.success(f"对话已结束！本次共进行了 {msg_count} 轮对话")
            else:
                st.info("开始一段新对话吧")
            st.rerun()

        st.markdown("---")
        if st.button("📜 查看我的历史记录", use_container_width=True):
            st.session_state.page = "history"
            st.rerun()

        if st.session_state.username == "admin":
            st.markdown("---")
            st.info("🔐 管理员模式开启")

        st.markdown(f"会话ID: `{st.session_state.session_id[:8]}...`")

    st.markdown('<h1 class="main-header">🎯 CareerGuide AI</h1>', unsafe_allow_html=True)
    st.markdown(f'<p class="sub-header">欢迎 {st.session_state.username}，有什么职业问题尽管问我！</p>', unsafe_allow_html=True)

    col1, col2, col3, col4 = st.columns(4)
    with col1: st.metric("简历诊断", "AI智能分析", "优化建议")
    with col2: st.metric("模拟面试", "实时反馈", "专业指导")
    with col3: st.metric("职业规划", "个性化", "发展路径")
    with col4: st.metric("云端记录", "已保存", "历史查看")

    st.markdown("---")

    if not st.session_state.messages:
        st.info(f"👋 你好 {st.session_state.username}！我是CareerMaster，有什么职业问题想和我聊聊吗？")
    else:
        for msg in st.session_state.messages:
            display_chat_message(msg["role"], msg["content"], st.session_state.username)

    st.markdown("---")
    user_input = st.text_input("输入你的问题：", placeholder="输入消息...", key="user_input")
    if st.button("发送 ✈️", type="primary", use_container_width=True) and user_input.strip():
        st.session_state.messages.append({"role": "user", "content": user_input})
        with st.spinner("CareerMaster 思考中..."):
            response = chat_with_ai(user_input, st.session_state.session_id)
        st.session_state.messages.append({"role": "assistant", "content": response})
        save_chat_local(st.session_state.user_id, user_input, response, st.session_state.session_id)
        st.rerun()

def history_page_cloud():
    with st.sidebar:
        if st.button("← 返回聊天", use_container_width=True):
            st.session_state.page = "chat"
            st.rerun()

    st.title("📜 我的聊天历史记录")
    st.info(f"用户：{st.session_state.username} 的所有历史对话")

    history = get_history_local(st.session_state.user_id)
    if history:
        for idx, item in enumerate(reversed(history)):
            with st.expander(f"#{idx+1} - {item['created_at']}"):
                st.markdown(f"**👤 用户:** {item['user_message']}")
                st.divider()
                st.markdown(f"**🎯 AI回复:** {item['ai_response']}")
    else:
        st.warning("暂无历史记录")

# ============ 路由 ============
if st.session_state.page == "login":
    login_page_cloud()
elif st.session_state.page == "chat":
    chat_page_cloud()
elif st.session_state.page == "history":
    history_page_cloud()
