"""
CareerGuide AI - LangServe后端服务
基于FastAPI和LangChain的高并发对话服务
添加用户认证和聊天历史记录
"""

from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List
import os
from dotenv import load_dotenv
import bcrypt
from sqlalchemy.orm import Session

load_dotenv()

from backend.chains.conversation import chat, clear_chat
from backend.chains.interview import (
    start_interview,
    submit_answer,
    end_interview,
    get_status
)
from backend.database import (
    get_db,
    create_user,
    get_user_by_username,
    get_user_by_email,
    add_chat_history,
    get_user_chats,
    get_all_users_with_chats,
    User
)


app = FastAPI(
    title="CareerGuide AI API",
    description="基于LangChain的毕业生职业规划导师API",
    version="2.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class ChatRequest(BaseModel):
    message: str
    session_id: Optional[str] = "default"
    user_id: Optional[int] = None


class ChatResponse(BaseModel):
    message: str
    session_id: str


class UserRegister(BaseModel):
    username: str
    email: str
    password: str


class UserLogin(BaseModel):
    username: str
    password: str


class TokenResponse(BaseModel):
    user_id: int
    username: str
    email: Optional[str]


class ChatRecord(BaseModel):
    id: int
    user_message: str
    ai_response: str
    created_at: str


class UserWithChats(BaseModel):
    id: int
    username: str
    email: str
    chat_count: int
    created_at: str


def verify_password(plain_password, hashed_password):
    return bcrypt.checkpw(plain_password.encode('utf-8'), hashed_password.encode('utf-8'))


def get_password_hash(password):
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(password.encode('utf-8'), salt)
    return hashed.decode('utf-8')


# 注册
@app.post("/register")
async def register(user: UserRegister, db: Session = Depends(get_db)):
    db_user = get_user_by_username(db, username=user.username)
    if db_user:
        raise HTTPException(status_code=400, detail="用户名已存在")
    
    db_email = get_user_by_email(db, email=user.email)
    if db_email:
        raise HTTPException(status_code=400, detail="邮箱已存在")
    
    hashed = get_password_hash(user.password)
    new_user = create_user(db, username=user.username, email=user.email, hashed_password=hashed)
    
    return {"success": True, "user_id": new_user.id, "username": new_user.username}


# 登录
@app.post("/login", response_model=TokenResponse)
async def login(user: UserLogin, db: Session = Depends(get_db)):
    db_user = get_user_by_username(db, username=user.username)
    if not db_user:
        raise HTTPException(status_code=400, detail="用户名不存在")
    
    if not verify_password(user.password, db_user.hashed_password):
        raise HTTPException(status_code=400, detail="密码错误")
    
    return TokenResponse(
        user_id=db_user.id,
        username=db_user.username,
        email=db_user.email
    )


# 聊天接口 (保存历史记录)
@app.post("/chat", response_model=ChatResponse)
async def chat_endpoint(request: ChatRequest, db: Session = Depends(get_db)):
    message = request.message.strip()
    session_id = request.session_id or "default"
    user_id = request.user_id

    if message == "【开始面试】":
        result = start_interview(session_id)
        return ChatResponse(message=result, session_id=session_id)

    if message.startswith("【开始面试-"):
        position = message.replace("【开始面试-", "").replace("】", "")
        result = start_interview(session_id, position)
        return ChatResponse(message=result, session_id=session_id)

    if message == "【结束面试】":
        result = end_interview(session_id)
        return ChatResponse(message=result, session_id=session_id)

    if message == "【清空对话】":
        clear_chat(session_id)
        return ChatResponse(message="对话已清空，我会忘记之前的内容。", session_id=session_id)

    if message == "【面试状态】":
        status = get_status(session_id)
        return ChatResponse(
            message=f"面试状态：{'进行中' if status['active'] else '未开始'}，已完成{status.get('questions_completed', 0)}个问题",
            session_id=session_id
        )

    status = get_status(session_id)
    if status.get("active"):
        result = submit_answer(session_id, message)
        if user_id:
            add_chat_history(db, user_id=user_id, user_message=message, ai_response=result, session_id=session_id)
        return ChatResponse(message=result, session_id=session_id)

    result = chat(message, session_id)
    if user_id:
        add_chat_history(db, user_id=user_id, user_message=message, ai_response=result, session_id=session_id)
    
    return ChatResponse(message=result, session_id=session_id)


# 获取用户聊天历史
@app.get("/history/{user_id}", response_model=List[ChatRecord])
async def get_history(user_id: int, db: Session = Depends(get_db)):
    chats = get_user_chats(db, user_id=user_id)
    return [
        ChatRecord(
            id=c.id,
            user_message=c.user_message,
            ai_response=c.ai_response,
            created_at=c.created_at.strftime("%Y-%m-%d %H:%M:%S")
        ) for c in chats
    ]


# 获取所有用户和聊天统计 (管理员查看)
@app.get("/admin/users", response_model=List[UserWithChats])
async def get_all_users(db: Session = Depends(get_db)):
    return get_all_users_with_chats(db)


# 获取指定用户的所有聊天记录 (管理员查看)
@app.get("/admin/history/{target_user_id}", response_model=List[ChatRecord])
async def get_user_all_history(target_user_id: int, db: Session = Depends(get_db)):
    user_chats = get_user_chats(db, user_id=target_user_id)
    return [
        ChatRecord(
            id=c.id,
            user_message=c.user_message,
            ai_response=c.ai_response,
            created_at=c.created_at.strftime("%Y-%m-%d %H:%M:%S")
        ) for c in user_chats
    ]


@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "CareerGuide AI v2.0"}


# 初始化默认admin账号
def init_admin_user():
    from backend.database import SessionLocal
    db = SessionLocal()
    try:
        from backend.database import get_user_by_username
        admin = get_user_by_username(db, username="admin")
        if not admin:
            import bcrypt
            salt = bcrypt.gensalt()
            hashed_pw = bcrypt.hashpw(b"admin123", salt).decode("utf-8")
            from backend.database import create_user
            create_user(db, username="admin", email="admin@career.ai", hashed_password=hashed_pw)
            print("默认管理员账号创建成功: admin / admin123")
        else:
            print("管理员账号已存在")
    except Exception as e:
        print(f"初始化管理员出错: {str(e)}")
    finally:
        db.close()


if __name__ == "__main__":
    import uvicorn
    init_admin_user()
    print("Starting CareerGuide AI Backend with Auth...")
    port = int(os.getenv("BACKEND_PORT", "8000"))
    host = os.getenv("BACKEND_HOST", "0.0.0.0")
    uvicorn.run(app, host=host, port=port)
