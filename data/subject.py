from sqlalchemy import Column, Integer, String, Text
from sqlalchemy.orm import relationship

from .db_sessions import Base


class Subject(Base):
    __tablename__ = "subjects"

    id = Column(Integer, primary_key=True)
    name = Column(String(150), unique=True, nullable=False)
    short_name = Column(String(50), nullable=False, default="")
    category = Column(String(30), nullable=False, default="ИРНИТУ")
    materials = Column(Text, nullable=False, default="")

    assignments = relationship(
        "Assignment",
        back_populates="subject",
        cascade="all, delete-orphan",
    )

    def button_label(self):
        return self.short_name or self.name
