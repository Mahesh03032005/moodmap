from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import relationship

from app.database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False)
    email = Column(String(150), unique=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    created_at = Column(DateTime, server_default=func.now())


class MoodLog(Base):
    __tablename__ = "mood_logs"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    mood = Column(String(20), nullable=False)
    score = Column(Integer, nullable=False)
    note = Column(Text)
    created_at = Column(DateTime, server_default=func.now())

    suggestion = relationship("Suggestion", uselist=False, cascade="all, delete-orphan")


class Suggestion(Base):
    __tablename__ = "suggestions"

    id = Column(Integer, primary_key=True)
    mood_log_id = Column(
        Integer, ForeignKey("mood_logs.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    message = Column(Text)
    task = Column(Text)
    music = Column(Text)
    food = Column(Text)
    challenge = Column(Text)
    source = Column(String(20), nullable=False, server_default="ai")
    created_at = Column(DateTime, server_default=func.now())
