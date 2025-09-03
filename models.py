from sqlalchemy import Column, Integer, String, ForeignKey, DateTime, Enum, Float, UniqueConstraint
from sqlalchemy.orm import relationship
from datetime import datetime
from database import Base
import enum
from sqlalchemy.dialects.postgresql import ARRAY

class RoleEnum(str, enum.Enum):
    manager = "manager"
    user = "user"

class Organization(Base):
    __tablename__ = "organizations"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    name = Column(String, nullable=False)
    subscription_plan = Column(String, default="free")
    created_at = Column(DateTime, default=datetime.utcnow)

    users = relationship("User", back_populates="organization")

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    org_id = Column(Integer, ForeignKey("organizations.id"))
    name = Column(String, nullable=False)
    email = Column(String, unique=True, index=True, nullable=False)
    password_hash = Column(String, nullable=False)
    role = Column(Enum(RoleEnum), default=RoleEnum.user)
    created_at = Column(DateTime, default=datetime.utcnow)

    organization = relationship("Organization", back_populates="users")


class FaceEmbedding(Base):
    __tablename__ = "face_embeddings"
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id"), index=True, nullable=False)
    embedding = Column(ARRAY(Float), nullable=False)  # e.g., 128/256/512 dims
    version = Column(Integer, default=1)             # bump when updated
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow)
    user = relationship("User", back_populates="embeddings")

User.embeddings = relationship("FaceEmbedding", back_populates="user", cascade="all,delete")

class ManagerAssignment(Base):
    __tablename__ = "manager_assignments"
    id = Column(Integer, primary_key=True, autoincrement=True)
    manager_id = Column(Integer, ForeignKey("users.id"), index=True, nullable=False)  # teacher/manager
    user_id = Column(Integer, ForeignKey("users.id"), index=True, nullable=False)     # student/employee
    created_at = Column(DateTime, default=datetime.utcnow)
    UniqueConstraint('manager_id', 'user_id', name='uq_manager_user')

    manager = relationship("User", foreign_keys=[manager_id])
    person  = relationship("User", foreign_keys=[user_id])

# Optional: store face image paths (for reference or re-enrollment)
class Media(Base):
    __tablename__ = "media"
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id"), index=True, nullable=False)
    kind = Column(String, default="face")  # "face"
    path = Column(String, nullable=False)  # /uploads/xxxxx.jpg or S3 URL
    created_at = Column(DateTime, default=datetime.utcnow)