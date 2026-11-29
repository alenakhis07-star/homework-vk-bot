from datetime import datetime

from sqlalchemy import BigInteger, Boolean, CheckConstraint, Column, DateTime, Integer, String
from sqlalchemy.orm import relationship

from .db_sessions import Base


class User(Base):
    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint("subgroup IS NULL OR subgroup IN (1, 2)", name="ck_user_subgroup"),
        CheckConstraint("role IN ('student', 'admin')", name="ck_user_role"),
    )

    id = Column(Integer, primary_key=True)
    vk_id = Column(BigInteger, unique=True, nullable=False, index=True)
    full_name = Column(String(120), nullable=False, default="Студент")
    subgroup = Column(Integer, nullable=True)
    role = Column(String(20), nullable=False, default="student")
    notifications_enabled = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime, nullable=False, default=datetime.now)

    submissions = relationship(
        "Submission",
        back_populates="user",
        cascade="all, delete-orphan",
    )

    def is_admin(self):
        return self.role == "admin"
