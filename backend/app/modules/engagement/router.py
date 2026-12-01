from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.modules.auth.dependencies import get_current_user
from app.modules.auth.models import User
from app.modules.engagement import service
from app.modules.engagement.models import CaseStatus
from app.modules.engagement.schemas import CaseCreate, CaseAssign, CaseTransition, CaseEscalate, CaseResponse, MeetingCreate, MeetingResponse, ActionCreate, ActionResponse

router = APIRouter(tags=['Parent engagement & PTA'])

@router.get('/parent-cases', response_model=list[CaseResponse])
def list_cases(school_id: int | None = None, status: CaseStatus | None = None, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return service.list_cases(db, user.id, school_id, status)

@router.post('/parent-cases', response_model=CaseResponse, status_code=201)
def create_case(data: CaseCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return service.create_case(db, user.id, data)

@router.post('/parent-cases/{case_id}/assign', response_model=CaseResponse)
def assign_case(case_id: int, data: CaseAssign, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return service.assign_case(db, user.id, case_id, data)

@router.patch('/parent-cases/{case_id}', response_model=CaseResponse)
def change_case(case_id: int, data: CaseTransition, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return service.change_case(db, user.id, case_id, data)

@router.post('/parent-cases/{case_id}/escalate', response_model=CaseResponse)
def escalate_case(case_id: int, data: CaseEscalate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return service.escalate_case(db, user.id, case_id, data)

@router.get('/pta/meetings', response_model=list[MeetingResponse])
def list_meetings(school_id: int | None = None, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return service.list_meetings(db, user.id, school_id)

@router.post('/pta/meetings', response_model=MeetingResponse, status_code=201)
def create_meeting(data: MeetingCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return service.create_meeting(db, user.id, data)

@router.get('/pta/meetings/{meeting_id}/actions', response_model=list[ActionResponse])
def list_actions(meeting_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return service.list_actions(db, user.id, meeting_id)

@router.post('/pta/meetings/{meeting_id}/actions', response_model=ActionResponse, status_code=201)
def create_action(meeting_id: int, data: ActionCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return service.create_action(db, user.id, meeting_id, data)

@router.post('/pta/actions/{action_id}/complete', response_model=ActionResponse)
def complete_action(action_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return service.complete_action(db, user.id, action_id)
