from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.idempotency import execute, KeyHeader
from app.modules.auth.dependencies import get_current_user, require_admin
from app.modules.auth.models import User
from app.modules.schools import service
from app.modules.schools.schemas import AssigneeResponse, MembershipCreate, MembershipResponse, SchoolCreate, SchoolResponse

router = APIRouter(prefix='/schools', tags=['Schools'])


@router.get('', response_model=list[SchoolResponse])
def list_schools(search: str | None = Query(None, max_length=150), offset: int = Query(0, ge=0), limit: int = Query(100, ge=1, le=200), user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return service.list_schools(db, user.id, search, offset, limit)


@router.post('', response_model=SchoolResponse, status_code=201)
def create_school(data: SchoolCreate, key: KeyHeader = None, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return execute(db, user.id, service.PROVIDER_ROLES, 'POST /schools', key, data.model_dump(mode='json'),
                   lambda: SchoolResponse.model_validate(service.create_school(db, user.id, data, commit=False)), lambda school: school.id)


@router.get('/assignees', response_model=list[AssigneeResponse])
def list_assignees(admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    return service.list_assignees(db, admin.id)


@router.get('/{school_id}', response_model=SchoolResponse)
def get_school(school_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return service.get_school(db, user.id, school_id)


@router.post('/{school_id}/qualify', response_model=SchoolResponse)
def qualify_school(school_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return service.qualify_school(db, user.id, school_id)


@router.get('/{school_id}/memberships', response_model=list[MembershipResponse])
def list_memberships(school_id: int, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    return service.list_memberships(db, admin.id, school_id)


@router.post('/{school_id}/memberships', response_model=MembershipResponse, status_code=201)
def assign_member(school_id: int, data: MembershipCreate, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    return service.assign_member(db, admin.id, school_id, data.user_id)
