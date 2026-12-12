from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models import UserProfile
from backend.schemas import ProfileUpdate, ProfileResponse


router = APIRouter()


def get_or_create_profile(db: Session):
    profile = db.query(UserProfile).first()
    if not profile:
        profile = UserProfile()
        db.add(profile)
        db.commit()
        db.refresh(profile)
    return profile


@router.get("/api/profile", response_model=ProfileResponse)
def get_profile(db: Session = Depends(get_db)):
    return get_or_create_profile(db)


@router.put("/api/profile", response_model=ProfileResponse)
def update_profile(data: ProfileUpdate, db: Session = Depends(get_db)):
    profile = get_or_create_profile(db)
    for field, value in data.model_dump().items():
        setattr(profile, field, value)
    db.commit()
    db.refresh(profile)
    return profile
