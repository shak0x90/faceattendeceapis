from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
import models, schemas
from database import SessionLocal
from sqlalchemy import func
from typing import Optional, List
from datetime import datetime

router = APIRouter(prefix="/sync", tags=["Sync"])

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def latest_embedding_for_user(user: models.User):
    # pick latest by updated_at
    if not user.embeddings:
        return None, None
    fe = max(user.embeddings, key=lambda e: e.updated_at or e.created_at)
    return fe.embedding, fe.version

def face_image_for_user(db: Session, user_id: int) -> Optional[str]:
    media = (
        db.query(models.Media)
        .filter(models.Media.user_id == user_id, models.Media.kind == "face")
        .order_by(models.Media.created_at.desc())
        .first()
    )
    return media.path if media else None

@router.get("/org_people", response_model=schemas.SyncResponse)
def sync_org_people(
    org_id: int,
    updated_after: Optional[datetime] = Query(None),  # ISO datetime (device sends last sync time)
    limit: int = 200,
    offset: int = 0,
    db: Session = Depends(get_db)
):
    q = db.query(models.User).filter(models.User.org_id == org_id)
    if updated_after:
        q = q.filter(models.User.created_at >= updated_after)  # simple heuristic; add updated_at columns if needed

    users = q.order_by(models.User.id).limit(limit).offset(offset).all()

    items: List[schemas.PersonSyncRow] = []
    for u in users:
        emb, ver = latest_embedding_for_user(u)
        img = face_image_for_user(db, u.id)
        items.append(
            schemas.PersonSyncRow(
                id=u.id, name=u.name, email=u.email, org_id=u.org_id,
                embedding=emb, embedding_version=ver, face_image_url=img,
                updated_at=u.created_at  # add 'updated_at' column to User if you want precise deltas
            )
        )

    next_offset = offset + len(users) if len(users) == limit else None
    return schemas.SyncResponse(count=len(items), next_offset=next_offset, items=items)

@router.get("/manager_people", response_model=schemas.SyncResponse)
def sync_manager_people(
    manager_id: int,
    updated_after: Optional[datetime] = Query(None),
    limit: int = 200,
    offset: int = 0,
    db: Session = Depends(get_db)
):
    # all assigned users to this manager
    subq = db.query(models.ManagerAssignment.user_id).filter(models.ManagerAssignment.manager_id == manager_id)
    q = db.query(models.User).filter(models.User.id.in_(subq))
    if updated_after:
        q = q.filter(models.User.created_at >= updated_after)

    users = q.order_by(models.User.id).limit(limit).offset(offset).all()

    items: List[schemas.PersonSyncRow] = []
    for u in users:
        emb, ver = latest_embedding_for_user(u)
        img = face_image_for_user(db, u.id)
        items.append(
            schemas.PersonSyncRow(
                id=u.id, name=u.name, email=u.email, org_id=u.org_id,
                embedding=emb, embedding_version=ver, face_image_url=img,
                updated_at=u.created_at
            )
        )
    next_offset = offset + len(users) if len(users) == limit else None
    return schemas.SyncResponse(count=len(items), next_offset=next_offset, items=items)
