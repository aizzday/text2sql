# Text2SQL 翻译器

通过导入 MySQL 表结构 DDL，将自然语言翻译为可直接执行的 SQL 语句。

## 功能

- **导入 DDL** — 粘贴 CREATE TABLE 语句，自动识别表名和字段
- **自然语言 → SQL** — 输入中文描述，调用大模型生成 MySQL SQL
- **一键复制** — 生成的 SQL 纯净无解释，直接复制到数据库执行
- **多 LLM 支持** — 内置 DeepSeek、Claude、OpenAI 三种提供商，下拉切换
- **团队协作** — 同一局域网内多人共用一套表结构
- **查询历史** — 自动保存翻译记录，支持删除

## 快速开始

### 1. 安装依赖

```bash
cd backend
pip install -r requirements.txt
```

### 2. 配置 API Key

复制环境变量模板并填入你的 Key：

```bash
cp .env.example .env
```

编辑 `.env` 文件：

```ini
LLM_PROVIDER=deepseek
DEEPSEEK_API_KEY=sk-your-key-here
```

> 如果使用 Claude 或 OpenAI，修改 `LLM_PROVIDER` 并填入对应的 Key 即可。

### 3. 启动服务

```bash
python app.py
```

看到以下输出表示启动成功：

```
Uvicorn running on http://0.0.0.0:8000
```

### 4. 访问页面

- **本机**：浏览器打开 `http://127.0.0.1:8000`
- **同局域网同事**：浏览器打开 `http://你的IP:8000`

## 使用流程

```
① 导出 MySQL 的 CREATE TABLE 语句
② 在页面左侧粘贴添加 DDL
③ 勾选需要用到的表
④ 输入查询需求（如"统计本月每个用户的订单总额"）
⑤ 点击"翻译为 SQL" → 复制结果到数据库执行
```

## 项目结构

```
text2sql/
├── backend/
│   ├── app.py                 # FastAPI 主入口
│   ├── config.py              # 配置文件
│   ├── database.py            # SQLite 数据库
│   ├── requirements.txt       # Python 依赖
│   ├── .env                   # 本地环境变量（不提交）
│   ├── .env.example           # 环境变量模板
│   ├── routers/
│   │   ├── schemas.py         # 表结构 CRUD API
│   │   └── translate.py       # 翻译 + 历史 API
│   └── services/
│       ├── llm_service.py     # LLM 抽象层
│       └── prompt_builder.py  # Prompt 组装
├── frontend/
│   ├── index.html             # 主页面
│   ├── css/style.css          # 样式
│   └── js/app.js              # 前端逻辑
└── README.md
```

## 技术栈

- **后端**：Python + FastAPI + aiosqlite
- **前端**：纯 HTML / CSS / JavaScript（零依赖，无需构建）
- **LLM**：DeepSeek / Claude / OpenAI API
- **数据库**：SQLite（本地存储表结构和历史记录）
