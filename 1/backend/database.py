"""
数据库模型
用户认证和会话历史
使用SQLAlchemy + SQLite
"""

from sqlalchemy import create_engine, Column, Integer, String, Text, DateTime, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from datetime import datetime
import os

# 数据库路径
DB_PATH = os.path.join(os.path.dirname(__file__), "career_guide.db")
SQLALCHEMY_DATABASE_URL = f"sqlite:///{DB_PATH}"

# 创建引擎
engine = create_engine(
    SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


class User(Base):
    """用户表"""
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    email = Column(String(100), unique=True, index=True)
    hashed_password = Column(String(200), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # 关系：一个用户多个聊天记录
    chat_histories = relationship("ChatHistory", back_populates="owner")


class ChatHistory(Base):
    """聊天历史记录表"""
    __tablename__ = "chat_histories"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    user_message = Column(Text, nullable=False)
    ai_response = Column(Text, nullable=False)
    session_id = Column(String(100), index=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # 关系
    owner = relationship("User", back_populates="chat_histories")


class UserSession(Base):
    """用户会话表"""
    __tablename__ = "user_sessions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, index=True)
    session_id = Column(String(100), unique=True, index=True)
    is_active = Column(Integer, default=1)
    created_at = Column(DateTime, default=datetime.utcnow)


def init_db():
    """初始化数据库"""
    Base.metadata.create_all(bind=engine)
    print("Database initialized!")


def get_db():
    """获取数据库会话"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# 数据库操作工具函数
def create_user(db, username: str, email: str, hashed_password: str):
    """创建新用户"""
    db_user = User(username=username, email=email, hashed_password=hashed_password)
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user


def get_user_by_username(db, username: str):
    """根据用户名获取用户"""
    return db.query(User).filter(User.username == username).first()


def get_user_by_email(db, email: str):
    """根据邮箱获取用户"""
    return db.query(User).filter(User.email == email).first()


def add_chat_history(db, user_id: int, user_message: str, ai_response: str, session_id: str):
    """添加聊天记录"""
    chat = ChatHistory(
        user_id=user_id,
        user_message=user_message,
        ai_response=ai_response,
        session_id=session_id
    )
    db.add(chat)
    db.commit()
    db.refresh(chat)
    return chat


def get_user_chats(db, user_id: int):
    """获取用户的所有聊天记录"""
    return db.query(ChatHistory).filter(ChatHistory.user_id == user_id).order_by(ChatHistory.created_at.desc()).all()


def get_all_users_with_chats(db):
    """获取所有有聊天记录的用户"""
    users = db.query(User).all()
    result = []
    for user in users:
        chat_count = db.query(ChatHistory).filter(ChatHistory.user_id == user.id).count()
        result.append({
            "id": user.id,
            "username": user.username,
            "email": user.email,
            "chat_count": chat_count,
            "created_at": user.created_at.strftime("%Y-%m-%d %H:%M:%S")
        })
    return result


# 初始化数据库
if __name__ == "__main__":
    init_db()
