from datetime import datetime, timezone
from typing import List
from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.core.database import get_database
from app.core.security import get_current_user
from app.models.schemas import KnowledgeCreate, KnowledgeOut, MemoryCreate, MemoryOut
from app.services.llm_service import cosine_similarity, get_embedding

router = APIRouter(tags=["Memory & Knowledge"])


@router.get("/api/memories", response_model=List[MemoryOut])
async def list_memories(current_user: dict = Depends(get_current_user)):
    db = get_database()
    docs = await db.memories.find({"user_id": current_user["id"]}).sort("created_at", -1).to_list(length=100)
    return [
        MemoryOut(
            id=str(d["_id"]),
            user_id=d["user_id"],
            information=d["information"],
            category=d.get("category", "preference"),
            created_at=d["created_at"],
        )
        for d in docs
    ]


@router.post("/api/memories", response_model=MemoryOut, status_code=status.HTTP_201_CREATED)
async def create_memory(payload: MemoryCreate, current_user: dict = Depends(get_current_user)):
    db = get_database()
    doc = {
        "user_id": current_user["id"],
        "information": payload.information,
        "category": payload.category,
        "created_at": datetime.now(timezone.utc),
    }
    res = await db.memories.insert_one(doc)
    return MemoryOut(
        id=str(res.inserted_id),
        user_id=doc["user_id"],
        information=doc["information"],
        category=doc["category"],
        created_at=doc["created_at"],
    )


@router.delete("/api/memories/{memory_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_memory(memory_id: str, current_user: dict = Depends(get_current_user)):
    if not ObjectId.is_valid(memory_id):
        raise HTTPException(status_code=400, detail="Invalid memory ID")
    db = get_database()
    res = await db.memories.delete_one({"_id": ObjectId(memory_id), "user_id": current_user["id"]})
    if res.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Memory not found")


@router.get("/api/knowledge", response_model=List[KnowledgeOut])
async def list_knowledge(current_user: dict = Depends(get_current_user)):
    db = get_database()
    docs = await db.knowledge_items.find({"user_id": current_user["id"]}).sort("created_at", -1).to_list(length=100)
    return [
        KnowledgeOut(
            id=str(d["_id"]),
            user_id=d["user_id"],
            title=d["title"],
            content=d["content"],
            tags=d.get("tags", []),
            source_url=d.get("source_url"),
            created_at=d["created_at"],
        )
        for d in docs
    ]


@router.post("/api/knowledge", response_model=KnowledgeOut, status_code=status.HTTP_201_CREATED)
async def create_knowledge(payload: KnowledgeCreate, current_user: dict = Depends(get_current_user)):
    db = get_database()
    embedding = await get_embedding(f"{payload.title} {payload.content}")
    doc = {
        "user_id": current_user["id"],
        "title": payload.title,
        "content": payload.content,
        "tags": payload.tags,
        "source_url": payload.source_url,
        "embedding": embedding,
        "created_at": datetime.now(timezone.utc),
    }
    res = await db.knowledge_items.insert_one(doc)
    return KnowledgeOut(
        id=str(res.inserted_id),
        user_id=doc["user_id"],
        title=doc["title"],
        content=doc["content"],
        tags=doc["tags"],
        source_url=doc["source_url"],
        created_at=doc["created_at"],
    )


@router.get("/api/knowledge/search", response_model=List[KnowledgeOut])
async def search_knowledge(q: str = Query(..., min_length=1), current_user: dict = Depends(get_current_user)):
    db = get_database()
    query_emb = await get_embedding(q)
    docs = await db.knowledge_items.find({"user_id": current_user["id"]}).to_list(length=200)
    scored = sorted(
        ((cosine_similarity(query_emb, d.get("embedding", [])), d) for d in docs),
        key=lambda x: x[0],
        reverse=True,
    )
    return [
        KnowledgeOut(
            id=str(d["_id"]),
            user_id=d["user_id"],
            title=d["title"],
            content=d["content"],
            tags=d.get("tags", []),
            source_url=d.get("source_url"),
            created_at=d["created_at"],
        )
        for score, d in scored[:5]
        if score > 0.05
    ]


@router.delete("/api/knowledge/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_knowledge(item_id: str, current_user: dict = Depends(get_current_user)):
    if not ObjectId.is_valid(item_id):
        raise HTTPException(status_code=400, detail="Invalid item ID")
    db = get_database()
    res = await db.knowledge_items.delete_one({"_id": ObjectId(item_id), "user_id": current_user["id"]})
    if res.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Knowledge item not found")
