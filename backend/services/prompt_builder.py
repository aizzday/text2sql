"""
Prompt 构建模块
===============
将用户导入的 DDL 表结构和自然语言查询组装成发给 LLM 的 Prompt。
"""

from typing import List


def build_system_prompt(ddl_list: List[str]) -> str:
    """
    根据用户导入的 DDL 构建系统提示词。

    Args:
        ddl_list: 用户导入的 CREATE TABLE 语句列表

    Returns:
        组装好的 system prompt，告知 LLM 表结构及 SQL 生成规则
    """
    # 将所有 DDL 用分隔线拼起来
    schema_section = "\n\n---\n\n".join(ddl_list)

    prompt = f"""你是一个 MySQL SQL 专家。根据以下数据库表结构，将用户的需求翻译为可直接执行的 MySQL SQL 语句。

## 表结构：
{schema_section}

## 规则：
1. 只返回 SQL 代码，不要附带任何解释、说明或 markdown 标记
2. 使用 MySQL 兼容的 SQL 语法
3. SQL 语句必须以分号 ; 结尾
4. 只生成 SELECT 查询语句，不要生成 INSERT、UPDATE、DELETE
5. 如果用户的请求无法用 SELECT 实现，回复：-- 无法生成：<原因>
6. 请使用表结构中实际存在的字段名和表名，不要臆造
7. 当用户给出多个筛选值时（如"1,2,3"、"A、B、C"、"X和Y"），必须使用 WHERE 字段 IN (值1, 值2, 值3) 的形式，不要拆成多个 OR 条件"""
    return prompt


def build_user_prompt(user_query: str) -> str:
    """
    构建用户消息部分的 prompt。

    Args:
        user_query: 用户的自然语言查询

    Returns:
        格式化的用户请求文本
    """
    return f"## 用户需求：\n{user_query}\n\n## SQL："
