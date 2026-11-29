from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, UniqueConstraint
from sqlalchemy.orm import relationship

from .db_sessions import Base


class Submission(Base):
    __tablename__ = "submissions"
    __table_args__ = (
        UniqueConstraint("user_id", "assignment_id", name="uq_user_assignment"),
    )

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    assignment_id = Column(Integer, ForeignKey("assignments.id", ondelete="CASCADE"), nullable=False)
    is_done = Column(Boolean, nullable=False, default=False)
    completed_at = Column(DateTime, nullable=True)
    reminded_24h = Column(Boolean, nullable=False, default=False)
    reminded_3h = Column(Boolean, nullable=False, default=False)

    user = relationship("User", back_populates="submissions")
    assignment = relationship("Assignment", back_populates="submissions")
