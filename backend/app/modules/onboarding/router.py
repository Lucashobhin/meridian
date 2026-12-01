from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.modules.auth.dependencies import get_current_user
from app.modules.auth.models import User
from app.modules.onboarding import service
from app.modules.onboarding.schemas import MilestoneComplete, MilestoneResponse

router = APIRouter(prefix='/milestones', tags=['Onboarding'])

@router.get('', response_model=list[MilestoneResponse])
def list_milestones(school_id: int | None = None, agreement_id: int | None = None, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return service.list_milestones(db, user.id, school_id, agreement_id)

@router.post('/{milestone_id}/complete', response_model=MilestoneResponse)
def complete(milestone_id: int, data: MilestoneComplete, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return service.complete(db, user.id, milestone_id, data)
