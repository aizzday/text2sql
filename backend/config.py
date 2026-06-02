"""
配置文件
========
通过环境变量或 .env 文件配置 LLM API Key 和默认模型。
"""

import os
from dataclasses import dataclass
from typing import Optional
from dotenv import load_dotenv

# 加载 .env 文件（如果有）
load_dotenv()


@dataclass
class Settings:
    # ---- LLM 提供商设置 ----
    # 可选值: "claude" | "openai" | "deepseek"
    llm_provider: str = os.getenv("LLM_PROVIDER", "deepseek")

    # Claude API 设置
    claude_api_key: Optional[str] = os.getenv("CLAUDE_API_KEY")
    claude_model: str = os.getenv("CLAUDE_MODEL", "claude-sonnet-4-20250514")

    # OpenAI API 设置（也用于兼容 OpenAI 格式的第三方 API）
    openai_api_key: Optional[str] = os.getenv("OPENAI_API_KEY")
    openai_model: str = os.getenv("OPENAI_MODEL", "gpt-4o")

    # DeepSeek API 设置
    deepseek_api_key: Optional[str] = os.getenv("DEEPSEEK_API_KEY")
    deepseek_model: str = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")

    # ---- 服务配置 ----
    host: str = os.getenv("HOST", "0.0.0.0")
    port: int = int(os.getenv("PORT", "8000"))
    # SQLite 数据库文件路径
    database_path: str = os.getenv("DATABASE_PATH", "text2sql.db")


settings = Settings()
