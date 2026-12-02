from fastapi import APIRouter, Depends, Path
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.modules.auth.dependencies import get_current_user
from app.modules.auth.models import User
from app.modules.establishment import service
from app.modules.establishment.schemas import Roadmap, CreateMilestone, EditMilestone, Transition

router=APIRouter(prefix='/establishment',tags=['School establishment'])

@router.get('/{school_id}',response_model=Roadmap)
def view(school_id:int=Path(gt=0,le=2147483647),user:User=Depends(get_current_user),db:Session=Depends(get_db)):
    return service.view(db,user.id,school_id)

@router.post('/{school_id}/milestones',response_model=Roadmap,status_code=201)
def create(data:CreateMilestone,school_id:int=Path(gt=0,le=2147483647),user:User=Depends(get_current_user),db:Session=Depends(get_db)):
    return service.create(db,user.id,school_id,data)

@router.put('/{school_id}/milestones/{item_id}',response_model=Roadmap)
def edit(data:EditMilestone,school_id:int=Path(gt=0,le=2147483647),item_id:int=Path(gt=0,le=2147483647),user:User=Depends(get_current_user),db:Session=Depends(get_db)):
    return service.edit(db,user.id,school_id,item_id,data)

@router.post('/{school_id}/milestones/{item_id}/transition',response_model=Roadmap)
def transition(data:Transition,school_id:int=Path(gt=0,le=2147483647),item_id:int=Path(gt=0,le=2147483647),user:User=Depends(get_current_user),db:Session=Depends(get_db)):
    return service.transition(db,user.id,school_id,item_id,data)
