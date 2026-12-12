from datetime import date

from fastapi import APIRouter, HTTPException, Query
from sqlalchemy.orm import Session
from fastapi import Depends

from backend.database import get_db
from backend.schemas import DecisionSupportRequest
from backend.services.decision_support_service import analyze_decision
from backend.services.weekly_review_service import build_weekly_review


router = APIRouter()


@router.get("/api/weekly-review")
def weekly_review(
    week_start: date | None = Query(default=None),
    db: Session = Depends(get_db),
):
    if week_start is None:
        today = date.today()
        week_start = today - __import__("datetime").timedelta(days=today.weekday())
    return build_weekly_review(db, week_start)


@router.post("/api/decision-support")
def decision_support(
    request: DecisionSupportRequest,
):
    try:
        return {
            "analysis": analyze_decision(
                decision=request.decision,
                context=request.context,
            )
        }
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))
    except Exception:
        raise HTTPException(
            status_code=502,
            detail="Decision analysis service failed. Please try again.",
        )
