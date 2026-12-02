from fastapi import APIRouter, Depends, Path
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.modules.auth.dependencies import get_current_user
from app.modules.auth.models import User
from app.modules.discovery import service
from app.modules.discovery.schemas import DiscoveryView, DiscoveryWrite, DecisionWrite

router = APIRouter(prefix='/school-discoveries', tags=['School discovery'])

@router.get('/{school_id}', response_model=DiscoveryView)
def get(school_id: int = Path(gt=0, le=2147483647), user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return service.get_view(db, user.id, school_id)

@router.post('/{school_id}', response_model=DiscoveryView)
def save(data: DiscoveryWrite, school_id: int = Path(gt=0, le=2147483647), user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return service.save(db, user.id, school_id, data)

@router.post('/{school_id}/decision', response_model=DiscoveryView)
def decide(data: DecisionWrite, school_id: int = Path(gt=0, le=2147483647), user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return service.decide(db, user.id, school_id, data)
