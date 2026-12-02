from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.modules.auth.dependencies import get_current_user
from app.modules.auth.models import User
from app.modules.service_requests import service
from app.modules.service_requests.models import RequestStatus
from app.modules.service_requests.schemas import RequestAssign, RequestCreate, RequestResponse, RequestTransition

router = APIRouter(prefix='/service-requests', tags=['Service requests'])


@router.get('', response_model=list[RequestResponse])
def list_requests(school_id: int | None = None, status: RequestStatus | None = None,
                  offset: int = Query(0, ge=0), limit: int = Query(200, ge=1, le=200),
                  user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return service.list_requests(db, user.id, school_id, status, offset, limit)


@router.get('/{request_id}', response_model=RequestResponse)
def get_request(request_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return service.response(service.context(db, user.id, request_id))


@router.post('', response_model=RequestResponse, status_code=201)
def create_request(data: RequestCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return service.create_request(db, user.id, data)


@router.post('/{request_id}/assign', response_model=RequestResponse)
def assign_request(request_id: int, data: RequestAssign, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return service.assign_request(db, user.id, request_id, data)


@router.patch('/{request_id}', response_model=RequestResponse)
def transition_request(request_id: int, data: RequestTransition, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return service.transition_request(db, user.id, request_id, data)
