from datetime import date
from urllib.parse import quote
from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.modules.auth.dependencies import get_current_user
from app.modules.auth.models import User
from app.modules.compliance import service
from app.modules.compliance.models import TaskStatus, EvidenceStatus
from app.modules.compliance.schemas import TaskCreate, TaskUpdate, TaskResponse, EvidenceCreate, EvidenceReview, EvidenceResponse

router = APIRouter(tags=['Compliance & Evidence'])

@router.get('/compliance/tasks', response_model=list[TaskResponse])
def list_tasks(school_id: int | None = None, status: TaskStatus | None = None, due_from: date | None = None, due_to: date | None = None, overdue: bool = False, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return service.list_tasks(db, user.id, school_id, status, due_from, due_to, overdue)

@router.post('/compliance/tasks', response_model=TaskResponse, status_code=201)
def create_task(data: TaskCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return service.create_task(db, user.id, data)

@router.patch('/compliance/tasks/{task_id}', response_model=TaskResponse)
def change_task(task_id: int, data: TaskUpdate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return service.change_task(db, user.id, task_id, data)

@router.get('/evidence', response_model=list[EvidenceResponse])
def list_evidence(task_id: int | None = None, school_id: int | None = None, status: EvidenceStatus | None = None, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return service.list_evidence(db, user.id, task_id, school_id, status)

@router.post('/compliance/tasks/{task_id}/evidence', response_model=EvidenceResponse, status_code=201)
def submit_evidence(task_id: int, data: EvidenceCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return service.submit_evidence(db, user.id, task_id, data)

@router.post('/evidence/{evidence_id}/review', response_model=EvidenceResponse)
def review_evidence(evidence_id: int, data: EvidenceReview, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return service.review_evidence(db, user.id, evidence_id, data)

@router.get('/evidence/{evidence_id}/download')
def download(evidence_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    name, content = service.download(db, user.id, evidence_id)
    return Response(content, media_type='application/octet-stream', headers={'Content-Disposition': "attachment; filename*=UTF-8''" + quote(name, safe=''), 'X-Content-Type-Options': 'nosniff', 'Cache-Control': 'no-store'})
