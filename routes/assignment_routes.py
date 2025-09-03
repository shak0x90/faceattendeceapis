from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
import models, schemas
from database import SessionLocal

router = APIRouter(prefix="/assignments", tags=["Assignments"])

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def _must_same_org(manager: models.User, person: models.User):
    if manager.org_id != person.org_id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Manager and user must belong to the same org")

def _must_manager(user: models.User):
    if user.role != models.RoleEnum.manager:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only manager/teacher can hold assignments")

@router.post("/add", response_model=schemas.AssignmentRow)
def add_assignment(payload: schemas.AssignmentAddRequest, db: Session = Depends(get_db)):
    manager = db.query(models.User).filter(models.User.id == payload.manager_id).first()
    person  = db.query(models.User).filter(models.User.id == payload.user_id).first()
    if not manager or not person:
        raise HTTPException(status_code=404, detail="Manager or user not found")
    _must_manager(manager)
    _must_same_org(manager, person)

    # prevent duplicates
    exists = (
        db.query(models.ManagerAssignment)
        .filter(models.ManagerAssignment.manager_id == payload.manager_id,
                models.ManagerAssignment.user_id == payload.user_id)
        .first()
    )
    if exists:
        return exists

    row = models.ManagerAssignment(manager_id=payload.manager_id, user_id=payload.user_id)
    db.add(row); db.commit(); db.refresh(row)
    return row

@router.post("/bulk_add", response_model=schemas.AssignmentListResponse)
def bulk_add(payload: schemas.AssignmentBulkAddRequest, db: Session = Depends(get_db)):
    manager = db.query(models.User).filter(models.User.id == payload.manager_id).first()
    if not manager:
        raise HTTPException(status_code=404, detail="Manager not found")
    _must_manager(manager)

    items: List[models.ManagerAssignment] = []
    for uid in payload.user_ids:
        person = db.query(models.User).filter(models.User.id == uid).first()
        if not person:
            continue
        try:
            _must_same_org(manager, person)
        except HTTPException:
            continue

        exists = (
            db.query(models.ManagerAssignment)
            .filter(models.ManagerAssignment.manager_id == payload.manager_id,
                    models.ManagerAssignment.user_id == uid)
            .first()
        )
        if exists:
            items.append(exists)
            continue

        row = models.ManagerAssignment(manager_id=payload.manager_id, user_id=uid)
        db.add(row); db.commit(); db.refresh(row)
        items.append(row)

    return schemas.AssignmentListResponse(
        manager_id=payload.manager_id,
        count=len(items),
        items=items
    )

@router.get("/{manager_id}", response_model=schemas.AssignmentListResponse)
def list_assignments(manager_id: int, db: Session = Depends(get_db)):
    manager = db.query(models.User).filter(models.User.id == manager_id).first()
    if not manager:
        raise HTTPException(status_code=404, detail="Manager not found")
    _must_manager(manager)

    rows = (
        db.query(models.ManagerAssignment)
        .filter(models.ManagerAssignment.manager_id == manager_id)
        .order_by(models.ManagerAssignment.created_at.desc())
        .all()
    )
    return schemas.AssignmentListResponse(
        manager_id=manager_id,
        count=len(rows),
        items=rows
    )

@router.delete("/{manager_id}/{user_id}", response_model=schemas.AssignmentRow)
def delete_assignment(manager_id: int, user_id: int, db: Session = Depends(get_db)):
    manager = db.query(models.User).filter(models.User.id == manager_id).first()
    if not manager:
        raise HTTPException(status_code=404, detail="Manager not found")
    _must_manager(manager)

    row = (
        db.query(models.ManagerAssignment)
        .filter(models.ManagerAssignment.manager_id == manager_id,
                models.ManagerAssignment.user_id == user_id)
        .first()
    )
    if not row:
        raise HTTPException(status_code=404, detail="Assignment not found")
    db.delete(row); db.commit()
    return row
