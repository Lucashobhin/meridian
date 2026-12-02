from fastapi import APIRouter, Depends, Path
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.modules.auth.dependencies import get_current_user, require_admin
from app.modules.auth.models import User
from app.modules.package_offerings import service
from app.modules.package_offerings.schemas import OfferingView, OfferingWrite

router = APIRouter(prefix='/package-offerings', tags=['Partnership offerings'])


@router.get('/{package_id}', response_model=OfferingView)
def get_offering(package_id: int = Path(gt=0, le=2147483647), user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return service.get_view(db, user.id, package_id)


@router.put('/{package_id}', response_model=OfferingView)
def save_offering(data: OfferingWrite, package_id: int = Path(gt=0, le=2147483647), admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    return service.save(db, admin.id, package_id, data)
