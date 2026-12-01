from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.modules.auth.dependencies import get_current_user
from app.modules.auth.models import User
from app.modules.dashboard.service import summary
from app.modules.dashboard.schemas import DashboardSummary

router = APIRouter(prefix='/dashboard', tags=['Dashboard'])

@router.get('/summary', response_model=DashboardSummary)
def get_summary(days: int = Query(30, ge=1, le=90), user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return summary(db, user.id, days)
