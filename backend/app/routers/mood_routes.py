from datetime import date, datetime, time, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.ai_service import get_suggestions
from app.auth import get_current_user
from app.database import get_db
from app.models import MoodLog, Suggestion, User
from app.schemas import DayStat, MoodCreate, MoodOut

router = APIRouter(prefix="/moods", tags=["moods"])


def find_my_mood(mood_id: int, user: User, db: Session) -> MoodLog:
    mood = db.query(MoodLog).filter(MoodLog.id == mood_id, MoodLog.user_id == user.id).first()
    if mood is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Mood not found")
    return mood


@router.post("", response_model=MoodOut, status_code=status.HTTP_201_CREATED)
def add_mood(
    data: MoodCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    mood = MoodLog(user_id=user.id, mood=data.mood, score=data.score, note=data.note)
    db.add(mood)
    db.commit()

    ideas = get_suggestions(data.mood, data.score, data.note)
    if ideas is not None:
        db.add(Suggestion(mood_log_id=mood.id, **ideas.model_dump()))
        db.commit()

    db.refresh(mood)
    return mood


@router.get("", response_model=list[MoodOut])
def list_moods(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return (
        db.query(MoodLog)
        .filter(MoodLog.user_id == user.id)
        .order_by(MoodLog.created_at.desc(), MoodLog.id.desc())
        .all()
    )


# This must stay above "/{mood_id}", or FastAPI would read "stats" as a mood id.
@router.get("/stats", response_model=list[DayStat])
def mood_stats(
    days: int = Query(default=7, ge=1, le=365),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    first_day = date.today() - timedelta(days=days - 1)
    start = datetime.combine(first_day, time.min)
    day = func.date(MoodLog.created_at)
    return (
        db.query(day.label("day"), func.round(func.avg(MoodLog.score), 1).label("average_score"))
        .filter(MoodLog.user_id == user.id, MoodLog.created_at >= start)
        .group_by(day)
        .order_by(day)
        .all()
    )


@router.get("/{mood_id}", response_model=MoodOut)
def get_mood(mood_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return find_my_mood(mood_id, user, db)


@router.delete("/{mood_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_mood(
    mood_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    mood = find_my_mood(mood_id, user, db)
    db.delete(mood)
    db.commit()
