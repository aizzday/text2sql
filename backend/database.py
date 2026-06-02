"""
数据库模块
==========
使用 aiosqlite 异步操作 SQLite，存储表结构 DDL 和查询历史。
"""

import aiosqlite
from pathlib import Path
from config import settings


# 数据库文件路径
DB_PATH = Path(settings.database_path)


async def get_db() -> aiosqlite.Connection:
    """获取数据库连接（每次请求独立连接，由 FastAPI 依赖注入管理）"""
    db = await aiosqlite.connect(str(DB_PATH))
    db.row_factory = aiosqlite.Row  # 让查询结果支持按列名访问
    await db.execute("PRAGMA journal_mode=WAL")  # 提升并发性能
    await db.execute("PRAGMA foreign_keys=ON")
    return db


async def init_db():
    """初始化数据库表结构（首次启动时调用）"""
    db = await get_db()
    try:
        # 存储用户导入的表结构 DDL
        await db.execute("""
            CREATE TABLE IF NOT EXISTS schemas (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                table_name  TEXT NOT NULL,          -- 表名（从 DDL 中解析）
                ddl         TEXT NOT NULL,           -- 完整的 CREATE TABLE 语句
                note        TEXT DEFAULT '',         -- 用户备注
                created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        # 存储翻译历史记录
        await db.execute("""
            CREATE TABLE IF NOT EXISTS history (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                query       TEXT NOT NULL,           -- 用户的自然语言输入
                sql_result  TEXT NOT NULL,           -- 生成的 SQL
                schema_ids  TEXT DEFAULT '',         -- 使用的表结构 ID 列表（逗号分隔）
                provider    TEXT DEFAULT '',         -- 所用的 LLM 提供商
                created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        await db.commit()
    finally:
        await db.close()
