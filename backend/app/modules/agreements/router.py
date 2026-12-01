from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.idempotency import execute, KeyHeader
from app.modules.auth.dependencies import get_current_user
from app.modules.auth.models import User, Role
from app.modules.schools.service import PROVIDER_ROLES
from app.modules.agreements import service
from app.modules.agreements.schemas import AgreementCreate, AgreementResponse

router = APIRouter(prefix='/agreements', tags=['Agreements'])

@router.get('', response_model=list[AgreementResponse])
def list_agreements(school_id: int | None = None, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return service.list_agreements(db, user.id, school_id)

@router.get('/{agreement_id}', response_model=AgreementResponse)
def get_agreement(agreement_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return service.get_agreement(db, user.id, agreement_id)

@router.post('', response_model=AgreementResponse, status_code=201)
def create_agreement(data: AgreementCreate, key: KeyHeader = None, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return execute(db, user.id, PROVIDER_ROLES, 'POST /agreements', key, data.model_dump(mode='json'), lambda: service.create_agreement(db, user.id, data), lambda a: a.school_id)

@router.post('/{agreement_id}/approve', response_model=AgreementResponse)
def approve_agreement(agreement_id: int, key: KeyHeader = None, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return execute(db, user.id, (Role.ADMIN,), f'POST /agreements/{agreement_id}/approve', key, {}, lambda: service.approve_agreement(db, user.id, agreement_id), lambda a: a.school_id)
