# CareerGuide AI - 职业规划导师

基于 LangChain + DeepSeek API 的毕业生职业规划 AI 助手，支持多用户、历史记录留存。

## ✨ 功能特性

| 功能 | 说明 |
|------|------|
| 👤 用户登录/注册 | 多用户 bcrypt 加密认证 |
| 💬 AI 职业对话 | DeepSeek大模型 职业规划咨询 |
| 📜 云端历史存储 | 所有对话SQLite持久化 |
| ✅ 结束对话 | 统计对话轮数 + 新开Session |
| ⚙️ 管理员面板 | 查看所有注册用户及他们的聊天 |
| 🎤 模拟面试 | 支持技术/管理/通用类面试场景 |

## 📁 项目结构

```
.
├── backend/
│   ├── server.py          # FastAPI + LangChain后端
│   ├── database.py        # SQLAlchemy模型
│   ├── career_guide.db    # SQLite数据库(本地生成)
│   ├── chains/
│   │   ├── conversation.py
│   │   └── interview.py
│   ├── prompts/
│   ├── memory/
│   └── tools/
├── frontend/
│   └── app.py             # Streamlit多页面前端
├── requirements.txt
├── .env.example
└── .gitignore
```

## 🚀 运行方式

### 1. 后端 (http://localhost:8000)
```bash
# Windows PowerShell
$env:PYTHONPATH="c:\Users\yourname\CareerGuideAI"
cd backend
python server.py
```

### 2. 前端 (http://localhost:8501)
```bash
cd frontend
streamlit run app.py
```

## 🔐 默认管理员账号

| 项 | 值 |
|----|-----|
| 用户名 | `admin` |
| 密码 | `admin123` |

(后端首次启动会自动写入；也可以手动进入 http://localhost:8501 注册页自主创建)

---

## ☁️ 部署到 Streamlit Cloud

1. 把项目推送到 GitHub
2. 访问 https://share.streamlit.io
3. `New app` → 选择仓库 → 主文件路径填 `frontend/app.py`
4. **Advanced settings → Secrets** 填入DeepSeek API Key:
```toml
[api]
OPENAI_API_KEY = "sk-你的DeepSeekKey"
```

## 📄 接口说明

| Method | Route | 功能 |
|--------|-------|------|
| POST | `/register` | 用户注册 |
| POST | `/login` | 用户登录 |
| POST | `/chat` | 发送对话 |
| GET | `/history/{uid}` | 用户自己历史 |
| GET | `/admin/users` | 管理员列出所有用户 |
| GET | `/admin/history/{uid}` | 管理员查看指定用户全部聊天 |
| GET | `/health` | 健康检查 |
