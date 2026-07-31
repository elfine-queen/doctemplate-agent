"""样式库 CRUD — 已生成模板的持久化与检索。"""

import json
import uuid
from typing import List, Optional
from datetime import datetime
from src.schemas import DocumentTemplateSpec
from src.storage.database import get_connection


def save_style(
    spec: DocumentTemplateSpec,
    name: str,
    description: str = "",
    source_type: str = "agent",
) -> str:
    """将样式规格保存到样式库，返回样式 ID。"""
    style_id = str(uuid.uuid4())[:8]
    conn = get_connection()
    conn.execute(
        """INSERT INTO style_library (id, name, description, spec_json, source_type, created_at, updated_at)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        (
            style_id,
            name,
            description,
            json.dumps(spec.model_dump(mode="json"), ensure_ascii=False),
            source_type,
            datetime.now().isoformat(),
            datetime.now().isoformat(),
        ),
    )
    conn.commit()
    conn.close()
    return style_id


def get_style(style_id: str) -> Optional[DocumentTemplateSpec]:
    """按 ID 获取样式规格。"""
    conn = get_connection()
    row = conn.execute(
        "SELECT spec_json FROM style_library WHERE id = ?", (style_id,)
    ).fetchone()
    conn.close()
    if row:
        return DocumentTemplateSpec(**json.loads(row["spec_json"]))
    return None


def list_styles(limit: int = 20) -> List[dict]:
    """列出最近的样式记录。"""
    conn = get_connection()
    rows = conn.execute(
        "SELECT id, name, description, source_type, created_at FROM style_library ORDER BY created_at DESC LIMIT ?",
        (limit,),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def delete_style(style_id: str) -> bool:
    """删除指定样式。"""
    conn = get_connection()
    cursor = conn.execute("DELETE FROM style_library WHERE id = ?", (style_id,))
    conn.commit()
    deleted = cursor.rowcount > 0
    conn.close()
    return deleted
