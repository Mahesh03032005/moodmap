from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class UserCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    email: EmailStr
    password: str = Field(min_length=6, max_length=64)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: EmailStr
    created_at: datetime


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class MoodCreate(BaseModel):
    mood: Literal["happy", "sad", "stressed", "angry", "calm", "tired"]
    score: int = Field(ge=1, le=10)
    note: str | None = Field(default=None, max_length=500)


class MoodIdeas(BaseModel):
    """The four ideas the AI must return."""

    task: str
    music: str
    food: str
    challenge: str


class SuggestionOut(MoodIdeas):
    model_config = ConfigDict(from_attributes=True)

    source: str


class MoodOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    mood: str
    score: int
    note: str | None
    created_at: datetime
    suggestion: SuggestionOut | None = None


class DayStat(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    day: date
    average_score: float
