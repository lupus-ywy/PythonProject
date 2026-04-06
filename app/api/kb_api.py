from __future__ import annotations

from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query

from app.api.auth_api import UserInDB, get_current_user
from app.db import kb_db
from app.db.mysql import get_conn
from app.ingestion.loader import load_single_file, split_with_visibility
from app.rag.chroma_kb_admin import count_by_doc_id, update_visibility_by_doc_id, delete_by_doc_id
from app.secutiry.rbac.perm import check_permission
from app.model.kb_model import KBDocListItem, KBDocDetail, KBDocVisibilityUpdateReq, KBDocReembedResp, KBDocPageResp

router = APIRouter(prefix="/kb", tags=["kb"])


@router.get("/docs", response_model=list[KBDocListItem])
def list_docs(
    visibility: Optional[str] = Query(default=None),
    q: Optional[str] = Query(default=None),  #  ⚠️
    order_by: str = Query(default="updated_at"),
    desc: bool = Query(default=True),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    include_chroma_count: bool = Query(default=False),
    current_user: UserInDB = Depends(get_current_user),
):
    check_permission(current_user, "kb.manage_docs")
    rows = kb_db.list_kb_documents(
        limit=limit,
        offset=offset,
        visibility=visibility,
        q=q,   #  ⚠️
        order_by=order_by,
        desc=desc,
    )

    out: list[dict] = []
    for r in rows:
        item = dict(r)
        if include_chroma_count:
            item["chunk_count"] = count_by_doc_id(item["doc_id"])
        out.append(item)
    return out


# 假设你的数据库连接代码 (get_conn 函数) 已经在同一个文件或被正确导入
# from your_db_module import get_conn

def is_visibility_allowed_in_db(visibility: str) -> bool:
    """
    从数据库中检查给定的可见性是否被允许。
    使用参数化查询以防止SQL注入。
    """
    with get_conn() as conn:
        with conn.cursor() as cur:
            # 使用 LOWER() 函数进行不区分大小写的比较
            cur.execute(
                "SELECT 1 FROM visibility_options WHERE LOWER(name) = LOWER(%s)",
                (visibility,)
            )
            # 如果 fetchone() 返回非 None，说明找到了匹配项
            return cur.fetchone() is not None


def normalize_visibility(v: Optional[str]) -> str:
    """
    用于校验可见性字符串是否合理，并返回规范化后的字符串。
    校验逻辑已改为从数据库查询。
    """
    # 1. 规范化输入：去除首尾空格并转为小写
    normalized_v = (v or "").strip().lower()

    # 2. 检查是否为空字符串
    if not normalized_v:
        raise HTTPException(status_code=400, detail="visibility cannot be empty")

    # 3. 从数据库校验可见性是否存在
    if not is_visibility_allowed_in_db(normalized_v):
        raise HTTPException(status_code=400, detail=f"invalid visibility: {v}")

    # 4. 返回规范化后的版本
    return normalized_v

@router.get("/docs/page", response_model=KBDocPageResp)
def list_docs_page(
    visibility: Optional[str] = Query(default=None),
    q: Optional[str] = Query(default=None),
    order_by: str = Query(default="updated_at"),
    desc: bool = Query(default=True),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    include_chroma_count: bool = Query(default=False),
    current_user: UserInDB = Depends(get_current_user),
):
    check_permission(current_user, "kb.manage_docs")

    total = kb_db.count_kb_documents(visibility=visibility, q=q)
    rows = kb_db.list_kb_documents(
        limit=limit,
        offset=offset,
        visibility=visibility,
        q=q,
        order_by=order_by,
        desc=desc,
    )

    items: list[dict] = []
    for r in rows:
        item = dict(r)
        if include_chroma_count:
            item["chunk_count"] = count_by_doc_id(item["doc_id"])
        items.append(item)

    return {
        "total": total,
        "limit": limit,
        "offset": offset,
        "items": items,
    }

@router.get("/docs/{doc_id}", response_model=KBDocDetail)
def get_doc(
    doc_id: str,
    include_chroma_count: bool = Query(default=True),
    current_user: UserInDB = Depends(get_current_user),
):
    check_permission(current_user, "kb.manage_docs")

    row = kb_db.get_kb_document(doc_id)
    if not row:
        raise HTTPException(status_code=404, detail="doc not found")

    data = dict(row)
    data["chroma_chunk_count"] = count_by_doc_id(doc_id) if include_chroma_count else 0
    return data


@router.patch("/docs/{doc_id}/visibility", response_model=KBDocDetail)
def update_doc_visibility(
    doc_id: str,
    req: KBDocVisibilityUpdateReq,
    current_user: UserInDB = Depends(get_current_user),
):
    check_permission(current_user, "kb.manage_docs")

    row = kb_db.get_kb_document(doc_id)
    if not row:
        raise HTTPException(status_code=404, detail="doc not found")

    visibility = normalize_visibility(req.visibility)
    if not visibility:
        raise HTTPException(status_code=400, detail="visibility is required")

    updated = update_visibility_by_doc_id(doc_id, visibility)
    kb_db.update_kb_document_visibility(doc_id, visibility)
    kb_db.update_kb_document_chunk_count(doc_id, count_by_doc_id(doc_id))

    new_row = kb_db.get_kb_document(doc_id) or {}
    data = dict(new_row)
    data["chroma_chunk_count"] = updated
    return data


@router.delete("/docs/{doc_id}")
def delete_doc(
    doc_id: str,
    delete_file: bool = Query(default=False),
    current_user: UserInDB = Depends(get_current_user),
):
    check_permission(current_user, "kb.manage_docs")

    row = kb_db.get_kb_document(doc_id)
    if not row:
        raise HTTPException(status_code=404, detail="doc not found")

    deleted_chunks = delete_by_doc_id(doc_id)
    kb_db.soft_delete_kb_document(doc_id)

    deleted_file = False
    if delete_file:
        try:
            p = Path(row["stored_path"])
            if p.exists() and p.is_file():
                p.unlink()
                deleted_file = True
        except Exception:
            deleted_file = False

    return {"ok": True, "doc_id": doc_id, "deleted_chunks": deleted_chunks, "deleted_file": deleted_file}


@router.post("/docs/{doc_id}/reembed", response_model=KBDocReembedResp)
def reembed_doc(
    doc_id: str,
    current_user: UserInDB = Depends(get_current_user),
):
    check_permission(current_user, "kb.manage_docs")

    row = kb_db.get_kb_document(doc_id)
    if not row:
        raise HTTPException(status_code=404, detail="doc not found")

    stored_path = Path(row["stored_path"])
    if not stored_path.exists():
        raise HTTPException(status_code=404, detail=f"stored file not found: {stored_path}")

    deleted = delete_by_doc_id(doc_id)

    docs = load_single_file(stored_path)
    if not docs:
        raise HTTPException(status_code=400, detail="unsupported or empty file")

    visibility = (row.get("visibility") or "public").strip().lower()
    extra_meta = {
        "original_filename": row.get("original_filename"),
        "stored_path": str(stored_path),
        "uploader_user_id": row.get("uploader_user_id"),
        "uploader_username": row.get("uploader_username"),
    }

    chunks = split_with_visibility(docs, visibility=visibility, doc_id=doc_id, extra_meta=extra_meta)

    from app.depts import get_vs
    vs = get_vs()
    vs.add_documents(chunks)
    try:
        vs.persist()
    except Exception:
        pass

    new_cnt = count_by_doc_id(doc_id)
    kb_db.update_kb_document_chunk_count(doc_id, new_cnt)
    kb_db.update_kb_document_visibility(doc_id, visibility)

    return KBDocReembedResp(doc_id=doc_id, deleted_chunks=deleted, new_chunks=new_cnt, visibility=visibility)

