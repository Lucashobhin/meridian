from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.modules.auth.dependencies import get_current_user
from app.modules.auth.models import User
from app.modules.invitations.schemas import InvitationCreate, InvitationAccept, InvitationResponse, InvitationCreated
from app.modules.invitations import service

router = APIRouter(prefix='/school-invitations', tags=['School portal invitations'])

@router.get('/schools/{school_id}', response_model=list[InvitationResponse])
def list_for_school(school_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return service.list_invitations(db, user.id, school_id)

@router.post('/schools/{school_id}', status_code=201, response_model=InvitationCreated)
def create(school_id: int, data: InvitationCreate, response: Response, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    response.headers['Cache-Control'] = 'no-store'
    invitation, token = service.issue(db, user.id, school_id, data)
    return InvitationCreated(invitation=InvitationResponse.model_validate(invitation), token=token)

@router.post('/schools/{school_id}/{invitation_id}/revoke', response_model=InvitationResponse)
def revoke(school_id: int, invitation_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return service.revoke(db, user.id, school_id, invitation_id)

@router.post('/accept')
def accept(data: InvitationAccept, response: Response, db: Session = Depends(get_db)):
    response.headers['Cache-Control'] = 'no-store'
    return service.accept(db, data)
