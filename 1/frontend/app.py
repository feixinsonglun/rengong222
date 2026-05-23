"""
CareerGuide AI - Streamlit前端
带登录注册和数据库历史记录
"""

import streamlit as st
import requests
import uuid
import os
import json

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
    .chat-message { padding: 1rem; border-radius: 10px; margin-bottom: 1rem; animation: fadeIn 0.3s ease; line-height: 1.6; }
    .user-message { background-color: #E3F2FD; border-left: 4px solid #1E88E5; color: #1E88E5; }
    .ai-message { background-color: #E8F5E9; border-left: 4px solid #4CAF50; color: #2E7D32; }
    .ai-message strong { color: #2E7D32; }
    .login-container { max-width: 400px; margin: 2rem auto; }
    .success-box { background-color: #E8F5E9; border: 1px solid #A5D6A7; border-radius: 5px; padding: 1rem; margin: 1rem 0; }
    @keyframes fadeIn { from { opacity: 0; transform: translateY(10px); } to { opacity: 1; transform: translateY(0); } }
</style>
""", unsafe_allow_html=True)

API_BASE_URL = os.getenv("API_BASE_URL", "http://localhost:8000")


def init_session_state():
    if "session_id" not in st.session_state:
        st.session_state.session_id = str(uuid.uuid4())
    if "messages" not in st.session_state:
        st.session_state.messages = []
    if "interview_active" not in st.session_state:
        st.session_state.interview_active = False
    if "user_id" not in st.session_state:
        st.session_state.user_id = None
    if "username" not in st.session_state:
        st.session_state.username = None
    if "page" not in st.session_state:
        st.session_state.page = "login"


def send_message(message: str):
    try:
        payload = {
            "message": message,
            "session_id": st.session_state.session_id
        }
        if st.session_state.user_id:
            payload["user_id"] = st.session_state.user_id

        response = requests.post(f"{API_BASE_URL}/chat", json=payload, timeout=60)
        if response.status_code == 200:
            return response.json().get("message", "抱歉，发生了错误。")
        else:
            return f"请求失败: {response.status_code}"
    except Exception as e:
        return f"⚠️ 无法连接后端: {str(e)}"


def login_user(username, password):
    try:
        response = requests.post(f"{API_BASE_URL}/login", json={
            "username": username,
            "password": password
        })
        if response.status_code == 200:
            data = response.json()
            st.session_state.user_id = data["user_id"]
            st.session_state.username = data["username"]
            st.session_state.page = "chat"
            st.session_state.messages = []
            return True, "登录成功"
        return False, response.json().get("detail", "登录失败")
    except Exception as e:
        return False, f"连接错误: {str(e)}"


def register_user(username, email, password):
    try:
        response = requests.post(f"{API_BASE_URL}/register", json={
            "username": username,
            "email": email,
            "password": password
        })
        if response.status_code == 200:
            return True, "注册成功，请登录"
        return False, response.json().get("detail", "注册失败")
    except Exception as e:
        return False, f"连接错误: {str(e)}"


def get_user_history():
    if not st.session_state.user_id:
        return []
    try:
        response = requests.get(f"{API_BASE_URL}/history/{st.session_state.user_id}")
        if response.status_code == 200:
            return response.json()
    except:
        pass
    return []


def get_all_users_admin():
    try:
        response = requests.get(f"{API_BASE_URL}/admin/users")
        if response.status_code == 200:
            return response.json()
    except:
        pass
    return []


def get_target_user_chats(user_id):
    """管理员获取指定用户的所有聊天"""
    try:
        response = requests.get(f"{API_BASE_URL}/admin/history/{user_id}")
        if response.status_code == 200:
            return response.json()
    except:
        pass
    return []


def display_chat_message(role: str, content: str):
    if role == "user":
        st.markdown(f"""
        <div class="chat-message user-message">
            <strong>👤 {st.session_state.username or '你'}：</strong><br>{content}
        </div>
        """, unsafe_allow_html=True)
    else:
        st.markdown(f"""
        <div class="chat-message ai-message">
            <strong>🎯 CareerMaster：</strong><br>{content}
        </div>
        """, unsafe_allow_html=True)


def login_page():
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
                    success, msg = login_user(username, password)
                    if success:
                        st.success(msg)
                        st.rerun()
                    else:
                        st.error(msg)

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
                        success, msg = register_user(new_username, new_email, new_password)
                        if success:
                            st.success(msg)
                        else:
                            st.error(msg)


def chat_page():
    # 结束对话的成功消息提示
    if "end_msg" in st.session_state and st.session_state.end_msg:
        if "轮对话" in st.session_state.end_msg:
            st.success(st.session_state.end_msg)
        else:
            st.info(st.session_state.end_msg)
        st.session_state.end_msg = ""
        
    with st.sidebar:
        st.markdown(f"### 👤 欢迎，{st.session_state.username}")
        st.markdown("---")

        if st.button("退出登录", type="primary", use_container_width=True):
            for key in st.session_state.keys():
                del st.session_state[key]
            st.rerun()

        st.markdown("---")
        st.markdown("### 快捷命令")

        if st.button("� 开始模拟面试", use_container_width=True):
            st.session_state.messages.append({"role": "user", "content": "【开始面试】"})
            response = send_message("【开始面试】")
            st.session_state.messages.append({"role": "assistant", "content": response})
            st.session_state.interview_active = True
            st.rerun()

        if st.button("� 技术岗面试", use_container_width=True):
            st.session_state.messages.append({"role": "user", "content": "【开始面试-技术类】"})
            response = send_message("【开始面试-技术类】")
            st.session_state.messages.append({"role": "assistant", "content": response})
            st.rerun()

        if st.button("🗑️ 清空对话", use_container_width=True):
            st.session_state.messages = []
            st.session_state.interview_active = False
            send_message("【清空对话】")
            st.rerun()

        if st.button("✅ 结束对话", use_container_width=True):
            msg_count = len(st.session_state.messages) // 2
            st.session_state.messages = []
            st.session_state.interview_active = False
            st.session_state.session_id = str(uuid.uuid4())
            if msg_count > 0:
                st.session_state.end_msg = f"对话已结束！本次共进行了 {msg_count} 轮对话，已保存到历史记录。"
            else:
                st.session_state.end_msg = "对话已重置，开始一段新对话吧！"
            try:
                st.rerun()
            except:
                pass

        st.markdown("---")
        if st.button("📜 查看我的历史记录", use_container_width=True):
            st.session_state.page = "history"
            st.rerun()

        if st.session_state.username == "admin":
            st.markdown("---")
            if st.button("⚙️ 管理员: 查看所有用户", use_container_width=True):
                st.session_state.page = "admin"
                st.rerun()

        st.markdown(f"**会话ID：** `{st.session_state.session_id[:8]}...`")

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
        st.markdown("""
        **我可以帮你：**
        - 📝 诊断和优化简历
        - 🎤 模拟面试练习
        - 🗺️ 职业规划建议
        - 💼 行业选择咨询
        - 📋 职场适应建议
        """)
    else:
        for msg in st.session_state.messages:
            display_chat_message(msg["role"], msg["content"])

    st.markdown("---")

    if st.session_state.interview_active:
        st.warning("🎤 当前处于面试模式，请回答面试问题。输入【结束面试】可提前结束。")

    user_input = st.text_input("输入你的问题：", placeholder="输入消息...", key="user_input")
    if st.button("发送 ✈️", type="primary", use_container_width=True) and user_input.strip():
        st.session_state.messages.append({"role": "user", "content": user_input})
        with st.spinner("CareerMaster 思考中..."):
            response = send_message(user_input)
        st.session_state.messages.append({"role": "assistant", "content": response})
        if "面试评估报告" in response or "面试已结束" in response:
            st.session_state.interview_active = False
        st.rerun()


def history_page():
    with st.sidebar:
        if st.button("← 返回聊天", use_container_width=True):
            st.session_state.page = "chat"
            st.rerun()

    st.title("📜 我的聊天历史记录")
    st.info(f"用户：{st.session_state.username} 的所有历史对话")

    history = get_user_history()
    if history:
        for item in reversed(history):
            with st.expander(f"时间: {item['created_at']}"):
                st.markdown(f"**👤 用户:** {item['user_message']}")
                st.markdown(f"**🎯 AI:** {item['ai_response']}")
    else:
        st.warning("暂无历史记录")


def admin_page():
    with st.sidebar:
        if st.button("← 返回聊天", use_container_width=True):
            st.session_state.page = "chat"
            st.rerun()

    st.title("⚙️ 管理员面板")

    users = get_all_users_admin()

    if not users:
        st.info("暂无注册用户")
        return

    st.subheader("📋 所有用户列表")
    st.caption(f"共 {len(users)} 个注册账号")
    
    col1, col2, col3, col4 = st.columns([2, 2, 1, 1])
    with col1: st.markdown("**用户名**")
    with col2: st.markdown("**邮箱**")
    with col3: st.markdown("**问答数**")
    with col4: st.markdown("**操作**")
    
    st.markdown("---")

    for u in users:
        col1, col2, col3, col4 = st.columns([2, 2, 1, 1])
        with col1: st.text(u["username"])
        with col2: st.text(u["email"])
        with col3: st.text(f"{u['chat_count']} 条")
        with col4: 
            if st.button("查看聊天", key=f"view_{u['id']}", type="primary"):
                st.session_state["admin_view_user"] = u
        
    if "admin_view_user" in st.session_state and st.session_state["admin_view_user"]:
        target = st.session_state["admin_view_user"]
        st.markdown("---")
        st.subheader(f"💬 用户 [{target['username']}] 的全部聊天历史")
        
        chats = get_target_user_chats(target["id"])
        if chats:
            st.caption(f"共 {len(chats)} 条问答记录，时间倒序")
            for idx, item in enumerate(reversed(chats)):
                with st.expander(f"#{idx+1} - {item['created_at']}"):
                    st.markdown(f"**👤 用户:** {item['user_message']}")
                    st.divider()
                    st.markdown(f"**🎯 AI回复:** {item['ai_response']}")
        else:
            st.warning("该用户暂无聊天记录")


def main():
    init_session_state()

    if st.session_state.page == "login":
        login_page()
    elif st.session_state.page == "chat":
        chat_page()
    elif st.session_state.page == "history":
        history_page()
    elif st.session_state.page == "admin":
        admin_page()


if __name__ == "__main__":
    main()
