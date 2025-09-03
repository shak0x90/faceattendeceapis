# routes/auth_routes.py
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
import schemas, models
from database import SessionLocal
from utils.security import hash_password, verify_password, create_access_token

router = APIRouter(prefix="/auth", tags=["Auth"])

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@router.post("/signup_org", response_model=schemas.SignupOrgResponse)
def signup_org(payload: schemas.SignupOrgRequest, db: Session = Depends(get_db)):
    # 1) Create org
    org_db = models.Organization(name=payload.org.name)
    db.add(org_db)
    db.commit()
    db.refresh(org_db)

    # 2) Create first user (typically manager) in that org
    user_db = models.User(
        org_id=org_db.id,
        name=payload.user.name,
        email=payload.user.email,
        password_hash=hash_password(payload.user.password),
        role=payload.user.role,
    )
    db.add(user_db)
    db.commit()
    db.refresh(user_db)

    # 3) Return both (user contains org_id)
    return {"org": org_db, "user": user_db}


@router.post("/login", response_model=schemas.LoginResponse)
def login(payload: schemas.LoginRequest, db: Session = Depends(get_db)):
    user_db = db.query(models.User).filter(models.User.email == payload.email).first()
    if not user_db or not verify_password(payload.password, user_db.password_hash):
        raise HTTPException(status_code=401, detail="Invalid credentials")

    token = create_access_token({"sub": str(user_db.id), "role": user_db.role})
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": user_db,  # includes org_id thanks to UserResponse
    }
