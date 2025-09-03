# schemas.py
from typing import List, Optional
from typing_extensions import Annotated
from pydantic import BaseModel, EmailStr, Field
from datetime import datetime
from enum import Enum


# ---------- Enums ----------
class RoleEnum(str, Enum):
    manager = "manager"
    user = "user"

class AttendanceStatusEnum(str, Enum):
    present = "present"
    absent = "absent"


# ---------- Organization ----------
class OrgBase(BaseModel):
    name: str

class OrgCreate(OrgBase):
    pass

class OrgResponse(OrgBase):
    id: int
    subscription_plan: str
    created_at: datetime

    class Config:
        from_attributes = True  # Pydantic v2


# ---------- User ----------
class UserBase(BaseModel):
    name: str
    email: EmailStr

class UserCreate(UserBase):
    password: str
    role: RoleEnum = RoleEnum.user

class UserResponse(UserBase):
    id: int
    org_id: int              # <-- added so client instantly knows org context
    role: RoleEnum
    created_at: datetime

    class Config:
        from_attributes = True  # Pydantic v2


# ---------- Auth / Login ----------
class LoginRequest(BaseModel):
    email: EmailStr
    password: str

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"

class LoginResponse(TokenResponse):
    user: UserResponse


# ---- Faces / Embeddings ----
FloatVec = Annotated[List[float], Field(min_length=64, max_length=1024)]

class FaceEnrollRequest(BaseModel):
    user_id: int
    embedding: FloatVec
    version: int = 1

class FaceEmbeddingResponse(BaseModel):
    id: int
    user_id: int
    version: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# ---- Sync payloads ----
class PersonSyncRow(BaseModel):
    id: int
    name: str
    email: str
    org_id: int
    # keep it lean: one latest embedding is enough on device for matching
    embedding: Optional[List[float]] = None
    embedding_version: Optional[int] = None
    face_image_url: Optional[str] = None
    updated_at: datetime

class SyncResponse(BaseModel):
    count: int
    next_offset: Optional[int] = None
    items: List[PersonSyncRow]


# ---- Attendance (client-side matched) ----
class ClientAttendanceItem(BaseModel):
    user_id: int                       # already recognized on device
    similarity: Optional[float] = None # optional for logging/audit
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    device_id: Optional[str] = None

class ClientAttendanceBatchRequest(BaseModel):
    org_id: int
    captured_by: int                   # manager/teacher or self
    items: List[ClientAttendanceItem]

class AttendanceRecordResponse(BaseModel):
    id: int
    org_id: int
    user_id: int
    captured_by: Optional[int]
    status: AttendanceStatusEnum = AttendanceStatusEnum.present
    similarity: Optional[float]
    created_at: datetime

    class Config:
        from_attributes = True


# --- Signup Org wrapper ---
class SignupOrgRequest(BaseModel):
    org: OrgCreate
    user: UserCreate

class SignupOrgResponse(BaseModel):
    org: OrgResponse
    user: UserResponse
# --- Manager Assignments ---
class AssignmentAddRequest(BaseModel):
    manager_id: int
    user_id: int

class AssignmentBulkAddRequest(BaseModel):
    manager_id: int
    user_ids: List[int]

class AssignmentRow(BaseModel):
    id: int
    manager_id: int
    user_id: int
    created_at: datetime
    class Config:
        from_attributes = True

class AssignmentListResponse(BaseModel):
    manager_id: int
    count: int
    items: List[AssignmentRow]
