"""
翻译路由
========
接收自然语言查询和选中的表结构 ID，调用 LLM 生成 SQL。
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Optional
from database import get_db
from services.prompt_builder import build_system_prompt, build_user_prompt
from services.llm_service import get_llm_provider

router = APIRouter(prefix="/api/translate", tags=["translate"])


class TranslateRequest(BaseModel):
    """翻译请求"""
    query: str                                 # 用户的自然语言查询
    schema_ids: List[int]                      # 使用的表结构 ID 列表
    provider: Optional[str] = None             # LLM 提供商，不传则使用默认配置


class TranslateResponse(BaseModel):
    """翻译响应"""
    sql: str                                   # 生成的 SQL
    provider: str                              # 实际使用的 LLM 提供商


@router.post("", response_model=TranslateResponse)
async def translate(data: TranslateRequest):
    """
    将自然语言翻译为 SQL。

    流程：
    1. 根据 schema_ids 从数据库取出对应 DDL
    2. 组装 system prompt（表结构 + 规则）
    3. 调用 LLM
    4. 返回纯净 SQL
    """
    if not data.query.strip():
        raise HTTPException(status_code=400, detail="查询内容不能为空")
    if not data.schema_ids:
        raise HTTPException(status_code=400, detail="请至少选择一个表结构")

    # 1. 从数据库中取出选中的 DDL
    db = await get_db()
    try:
        placeholders = ",".join("?" for _ in data.schema_ids)
        rows = await db.execute_fetchall(
            f"SELECT ddl FROM schemas WHERE id IN ({placeholders})",
            data.schema_ids,
        )
    finally:
        await db.close()

    if not rows:
        raise HTTPException(status_code=404, detail="选中的表结构未找到")

    ddl_list = [row["ddl"] for row in rows]

    # 2. 组装 Prompt
    system_prompt = build_system_prompt(ddl_list)
    user_prompt = build_user_prompt(data.query)

    # 3. 调用 LLM
    provider = get_llm_provider(data.provider)
    sql = provider.generate_sql(system_prompt, user_prompt)
    sql = sql.strip()

    # 4. 保存到历史记录
    schema_ids_str = ",".join(str(i) for i in data.schema_ids)
    provider_name = data.provider or "default"
    db2 = await get_db()
    try:
        await db2.execute(
            "INSERT INTO history (query, sql_result, schema_ids, provider) VALUES (?, ?, ?, ?)",
            (data.query, sql, schema_ids_str, provider_name),
        )
        await db2.commit()
    finally:
        await db2.close()

    return TranslateResponse(sql=sql, provider=provider_name)


# ============================================================
# 查询历史接口
# ============================================================

@router.get("/history")
async def list_history(limit: int = 20):
    """获取最近 N 条翻译历史记录"""
    db = await get_db()
    try:
        rows = await db.execute_fetchall(
            "SELECT id, query, sql_result, provider, created_at FROM history ORDER BY created_at DESC LIMIT ?",
            (limit,),
        )
        return [dict(row) for row in rows]
    finally:
        await db.close()


@router.delete("/history/{history_id}")
async def delete_history(history_id: int):
    """删除指定历史记录"""
    db = await get_db()
    try:
        cursor = await db.execute("DELETE FROM history WHERE id = ?", (history_id,))
        await db.commit()
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="历史记录不存在")
        return {"message": "删除成功"}
    finally:
        await db.close()
