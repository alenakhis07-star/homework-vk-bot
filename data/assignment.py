from datetime import datetime

from sqlalchemy import CheckConstraint, Column, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from .db_sessions import Base


class Assignment(Base):
    __tablename__ = "assignments"
    __table_args__ = (
        CheckConstraint("subgroup IS NULL OR subgroup IN (1, 2)", name="ck_assignment_subgroup"),
    )

    id = Column(Integer, primary_key=True)
    subject_id = Column(Integer, ForeignKey("subjects.id", ondelete="CASCADE"), nullable=False)
    title = Column(String(200), nullable=False)
    description = Column(Text, nullable=False, default="")
    subgroup = Column(Integer, nullable=True)
    deadline = Column(DateTime, nullable=True)
    created_by_vk_id = Column(Integer, nullable=True)
    created_at = Column(DateTime, nullable=False, default=datetime.now)

    subject = relationship("Subject", back_populates="assignments")
    submissions = relationship(
        "Submission",
        back_populates="assignment",
        cascade="all, delete-orphan",
    )

    def subgroup_label(self):
        if self.subgroup is None:
            return "Вся группа"
        return f"Подгруппа {self.subgroup}"
