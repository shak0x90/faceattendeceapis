from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, status
from sqlalchemy.orm import Session
import models, schemas
from database import SessionLocal
from typing import List
import os, uuid, datetime

router = APIRouter(prefix="/faces", tags=["Faces"])

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@router.post("/enroll", response_model=schemas.FaceEmbeddingResponse)
def enroll_face(payload: schemas.FaceEnrollRequest, db: Session = Depends(get_db)):
    user = db.query(models.User).filter(models.User.id == payload.user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    # overwrite strategy: keep multiple or upsert the latest
    face = models.FaceEmbedding(
        user_id=payload.user_id,
        embedding=list(payload.embedding),
        version=payload.version,
        created_at=datetime.datetime.utcnow(),
        updated_at=datetime.datetime.utcnow(),
    )
    db.add(face); db.commit(); db.refresh(face)
    return face

@router.get("/{user_id}", response_model=List[schemas.FaceEmbeddingResponse])
def list_user_faces(user_id: int, db: Session = Depends(get_db)):
    faces = (
        db.query(models.FaceEmbedding)
        .filter(models.FaceEmbedding.user_id == user_id)
        .order_by(models.FaceEmbedding.updated_at.desc())
        .all()
    )
    return faces

# Optional: upload a face image (stored on disk; swap to S3 later)
UPLOAD_DIR = os.path.join(os.getcwd(), "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)

@router.post("/upload_image")
def upload_face_image(user_id: int = Form(...), file: UploadFile = File(...), db: Session = Depends(get_db)):
    user = db.query(models.User).filter(models.User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    ext = os.path.splitext(file.filename)[1].lower() or ".jpg"
    fname = f"{uuid.uuid4().hex}{ext}"
    fpath = os.path.join(UPLOAD_DIR, fname)

    with open(fpath, "wb") as f:
        f.write(file.file.read())

    media = models.Media(user_id=user_id, kind="face", path=f"/uploads/{fname}")
    db.add(media); db.commit()
    return {"url": media.path}
