"""
Schema（表结构）管理路由
========================
提供 DDL 的增、删、改、查接口。
"""

import re
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from database import get_db

router = APIRouter(prefix="/api/schemas", tags=["schemas"])


# ---- 请求/响应模型 ----

class SchemaCreate(BaseModel):
    """添加 DDL 请求"""
    ddl: str
    note: str = ""


class SchemaUpdate(BaseModel):
    """更新 DDL 请求"""
    ddl: str
    note: str = ""


# ---- 工具函数 ----

def parse_table_name(ddl: str) -> str:
    """
    从 CREATE TABLE 语句中提取表名。

    Args:
        ddl: 完整的 CREATE TABLE 语句

    Returns:
        表名（小写），提取失败时返回 "unknown"
    """
    # 匹配 `CREATE TABLE [IF NOT EXISTS] table_name` 中的表名
    match = re.search(
        r"CREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?(?:`?(\w+)`?\.)?`?(\w+)`?",
        ddl,
        re.IGNORECASE,
    )
    if match:
        # 如果匹配到 db.table 格式，取表名部分（group 2）；否则取 group 1
        return (match.group(2) or match.group(1)).lower()
    return "unknown"


# ---- 路由 ----

@router.get("")
async def list_schemas():
    """获取所有已保存的表结构列表"""
    db = await get_db()
    try:
        rows = await db.execute_fetchall(
            "SELECT id, table_name, ddl, note, created_at, updated_at FROM schemas ORDER BY created_at DESC"
        )
        return [dict(row) for row in rows]
    finally:
        await db.close()


@router.get("/{schema_id}")
async def get_schema(schema_id: int):
    """获取单个表结构的详细信息"""
    db = await get_db()
    try:
        row = await db.execute_fetchall(
            "SELECT id, table_name, ddl, note, created_at, updated_at FROM schemas WHERE id = ?",
            (schema_id,),
        )
        if not row:
            raise HTTPException(status_code=404, detail="表结构不存在")
        return dict(row[0])
    finally:
        await db.close()


@router.post("")
async def create_schema(data: SchemaCreate):
    """添加新的表结构 DDL"""
    table_name = parse_table_name(data.ddl)
    db = await get_db()
    try:
        cursor = await db.execute(
            "INSERT INTO schemas (table_name, ddl, note) VALUES (?, ?, ?)",
            (table_name, data.ddl, data.note),
        )
        await db.commit()
        return {
            "id": cursor.lastrowid,
            "table_name": table_name,
            "message": "添加成功",
        }
    finally:
        await db.close()


@router.put("/{schema_id}")
async def update_schema(schema_id: int, data: SchemaUpdate):
    """更新已有的表结构 DDL"""
    table_name = parse_table_name(data.ddl)
    db = await get_db()
    try:
        cursor = await db.execute(
            "UPDATE schemas SET table_name = ?, ddl = ?, note = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
            (table_name, data.ddl, data.note, schema_id),
        )
        await db.commit()
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="表结构不存在")
        return {"message": "更新成功", "table_name": table_name}
    finally:
        await db.close()


@router.delete("/{schema_id}")
async def delete_schema(schema_id: int):
    """删除指定的表结构"""
    db = await get_db()
    try:
        cursor = await db.execute("DELETE FROM schemas WHERE id = ?", (schema_id,))
        await db.commit()
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="表结构不存在")
        return {"message": "删除成功"}
    finally:
        await db.close()
