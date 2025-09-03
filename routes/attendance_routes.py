from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
import models, schemas
from database import SessionLocal
from typing import List

router = APIRouter(prefix="/attendance", tags=["Attendance"])

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@router.post("/submit", response_model=List[schemas.AttendanceRecordResponse])
def submit_attendance(payload: schemas.ClientAttendanceBatchRequest, db: Session = Depends(get_db)):
    # minimal checks
    capturer = db.query(models.User).filter(models.User.id == payload.captured_by).first()
    if not capturer or capturer.org_id != payload.org_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Invalid capturer or org")

    logs = []
    for item in payload.items:
        u = db.query(models.User).filter(models.User.id == item.user_id, models.User.org_id == payload.org_id).first()
        if not u:
            # silently skip if user not in org; or you can 400
            continue
        log = models.AttendanceLog(
            org_id=payload.org_id,
            user_id=u.id,
            captured_by=capturer.id,
            status=models.AttendanceStatus.present,
            similarity=item.similarity,
        )
        # if you want to capture location/device: add columns in AttendanceLog first
        db.add(log); db.commit(); db.refresh(log)
        logs.append(log)
    return logs
