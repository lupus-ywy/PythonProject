# from __future__ import annotations
#
# from functools import lru_cache
# from typing import Any, Iterable
#
# import chromadb
#
# from app.config import settings
#
#
# @lru_cache(maxsize=1)  # 缓存最近1个
# def client() -> chromadb.HttpClient:
#     return chromadb.HttpClient(host=settings.chroma_host, port=settings.chroma_port)
#
#
# @lru_cache(maxsize=8)  # 缓存最近8个
# def collection(name: str):
#     return client().get_or_create_collection(name)
#
#
# def get_kb_collection():
#     return collection(settings.collection_name)
#
#
# def get_collection():
#     return get_audio_collection()
#
#
# def get_audio_collection():
#     return collection(settings.collection_audio_name)
#
#
# def delete_collection_by_name(name: str) -> None:
#     c = client()
#     c.delete_collection(name=name)
#
#
# def delete_where_and_count(col, where: dict[str, Any]) -> int:
#     try:
#         got = col.get(where=where)
#         ids = got.get("ids") or []
#         if ids:
#             col.delete(ids=ids)
#         return int(len(ids))
#     except Exception:
#         return 0
#
#
# def delete_by_doc_id(doc_id: str) -> int:
#     col = get_kb_collection()
#     try:
#         before = col.count()
#         col.delete(where={"doc_id": doc_id})
#         after = col.count()
#         return max(0, int(before - after))
#     except Exception:
#         got = col.get(where={"doc_id": doc_id})
#         ids = got.get("ids") or []
#         if ids:
#             col.delete(ids=ids)
#         return len(ids)
#
#
# def get_ids_and_metadatas_by_doc_id(doc_id: str) -> tuple[list[str], list[dict[str, Any]]]:
#     col = get_kb_collection()
#     got = col.get(where={"doc_id": doc_id}, include=["metadatas"])
#     ids = got.get("ids") or []
#     metas = got.get("metadatas") or []
#     return list(ids), list(metas)
#
#
# def count_by_doc_id(doc_id: str) -> int:
#     ids, _ = get_ids_and_metadatas_by_doc_id(doc_id)
#     return len(ids)
#
#
# def delete_by_doc_id(doc_id: str) -> int:
#     col = get_kb_collection()
#     return delete_where_and_count(col, {"doc_id": doc_id})
#
#
# def update_visibility_by_doc_id(doc_id: str, visibility: str) -> int:
#     col = get_kb_collection()
#     ids, metas = get_ids_and_metadatas_by_doc_id(doc_id)
#     if not ids:
#         return 0
#
#     new_metas: list[dict[str, Any]] = []
#     for m in metas:
#         mm = dict(m or {})
#         mm["visibility"] = visibility
#         new_metas.append(mm)
#
#     col.update(ids=ids, metadatas=new_metas)
#     return len(ids)
#
#
# def get_audio_collection():
#     return collection(settings.audio_collection_name)
#
#
# def get_ids_and_metadatas_by_audio_id(audio_id: str) -> tuple[list[str], list[dict[str, Any]]]:
#     col = get_audio_collection()
#     got = col.get(where={"audio_id": audio_id}, include=["metadatas"])
#     ids = got.get("ids") or []
#     metas = got.get("metadatas") or []
#     return list(ids), list(metas)
#
#
# def reset_kb_collection() -> None:
#     delete_collection_by_name(settings.collection_name)
#     collection.cache_clear()
#     get_kb_collection()
#
#
# def delete_by_audio_id(audio_id: str) -> int:
#     col = get_audio_collection()
#     return delete_where_and_count(col, {"audio_id": audio_id})
#
#
# def update_visibility_by_audio_id(audio_id: str, visibility: str) -> int:
#     col = get_audio_collection()
#     ids, metas = get_ids_and_metadatas_by_audio_id(audio_id)
#     if not ids:
#         return 0
#
#     new_metas: list[dict[str, Any]] = []
#     for m in metas:
#         mm = dict(m or {})
#         mm["visibility"] = visibility
#         new_metas.append(mm)
#
#     col.update(ids=ids, metadatas=new_metas)
#     return len(ids)
#
#
# def delete_many_audio_ids(audio_ids: Iterable[str]) -> dict[str, int]:
#     out: dict[str, int] = {}
#     for aid in audio_ids:
#         aid = (aid or "").strip()
#         if not aid:
#             continue
#         out[aid] = delete_by_audio_id(aid)
#     return out
#
#
# def reset_audio_collection() -> None:
#     delete_collection_by_name(settings.audio_collection_name)
#     collection.cache_clear()
#     get_audio_collection()