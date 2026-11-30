from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.modules.auth.dependencies import get_current_user, require_admin
from app.modules.auth.models import User
from app.modules.catalog import service
from app.modules.catalog.schemas import PackageCreate, PackageResponse, ServiceCreate, ServiceResponse

router = APIRouter(prefix='/catalog', tags=['Catalog'])


@router.get('/services', response_model=list[ServiceResponse])
def list_services(offset: int = Query(0, ge=0), limit: int = Query(100, ge=1, le=200), user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return service.list_services(db, offset, limit)


@router.post('/services', response_model=ServiceResponse, status_code=201)
def create_service(data: ServiceCreate, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    return service.create_service(db, admin.id, data)


@router.get('/packages', response_model=list[PackageResponse])
def list_packages(offset: int = Query(0, ge=0), limit: int = Query(100, ge=1, le=200), user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return service.list_packages(db, offset, limit)


@router.post('/packages', response_model=PackageResponse, status_code=201)
def create_package(data: PackageCreate, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    return service.create_package(db, admin.id, data)
