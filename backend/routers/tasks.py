from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, joinedload
from typing import List, Optional
import models, schemas, auth, database
from routers.workspaces import get_workspace_membership

router = APIRouter(tags=["tasks"])

@router.post("/api/v1/workspaces/{workspace_id}/tasks", response_model=schemas.Task)
def create_task(workspace_id: int, task: schemas.TaskCreate, db: Session = Depends(database.get_db), current_user: models.User = Depends(auth.get_current_user)):
    """Create a task in a specific workspace."""
    get_workspace_membership(workspace_id, db, current_user)
    
    if task.assignee_id:
        assignee = db.query(models.User).filter(models.User.id == task.assignee_id).first()
        if not assignee:
            raise HTTPException(status_code=400, detail="Assignee does not exist")
    
    db_task = models.Task(**task.model_dump(), workspace_id=workspace_id, reporter_id=current_user.id)
    db.add(db_task)
    db.commit()
    db.refresh(db_task)
    return db_task

@router.get("/api/v1/workspaces/{workspace_id}/tasks", response_model=List[schemas.Task])
def get_tasks(workspace_id: int, db: Session = Depends(database.get_db), current_user: models.User = Depends(auth.get_current_user)):
    """Get all tasks in a workspace (with N+1 query optimization)."""
    get_workspace_membership(workspace_id, db, current_user)
    return db.query(models.Task).options(joinedload(models.Task.collaborators)).filter(models.Task.workspace_id == workspace_id).all()

@router.get("/api/v1/users/me/tasks/assigned", response_model=schemas.TaskPaginated)
def get_assigned_tasks(skip: int = 0, limit: int = 20, status: Optional[str] = None, db: Session = Depends(database.get_db), current_user: models.User = Depends(auth.get_current_user)):
    """Get tasks assigned to the current user with pagination."""
    query = db.query(models.Task).options(joinedload(models.Task.collaborators)).filter(models.Task.assignee_id == current_user.id)
    if status:
        query = query.filter(models.Task.status == status)
    total = query.count()
    tasks = query.order_by(models.Task.created_at.desc()).offset(skip).limit(limit).all()
    return {"items": tasks, "total": total}

@router.get("/api/v1/users/me/tasks/created", response_model=schemas.TaskPaginated)
def get_created_tasks(skip: int = 0, limit: int = 20, status: Optional[str] = None, db: Session = Depends(database.get_db), current_user: models.User = Depends(auth.get_current_user)):
    """Get tasks created by the current user with pagination."""
    query = db.query(models.Task).options(joinedload(models.Task.collaborators)).filter(models.Task.reporter_id == current_user.id)
    if status:
        query = query.filter(models.Task.status == status)
    total = query.count()
    tasks = query.order_by(models.Task.created_at.desc()).offset(skip).limit(limit).all()
    return {"items": tasks, "total": total}

@router.put("/api/v1/tasks/{task_id}", response_model=schemas.Task)
def update_task(task_id: int, task: schemas.TaskUpdate, db: Session = Depends(database.get_db), current_user: models.User = Depends(auth.get_current_user)):
    """Update a task (strict status transition validation applied)."""
    db_task = db.query(models.Task).filter(models.Task.id == task_id).first()
    if not db_task:
        raise HTTPException(status_code=404, detail="Task not found")
        
    get_workspace_membership(db_task.workspace_id, db, current_user)
        
    if task.status is not None:
        if db_task.reporter_id != current_user.id and db_task.assignee_id != current_user.id:
            raise HTTPException(status_code=403, detail="Only creator or assignee can update status")
        
        flow = {"YET_TO_START": "IN_PROGRESS", "IN_PROGRESS": "COMPLETED", "COMPLETED": "VERIFIED"}
        if task.status != db_task.status:
            if flow.get(db_task.status) != task.status:
                raise HTTPException(status_code=400, detail=f"Invalid status transition from {db_task.status} to {task.status}")
        db_task.status = task.status
        
    if task.title is not None:
        db_task.title = task.title
    if task.assignee_id is not None:
        assignee = db.query(models.User).filter(models.User.id == task.assignee_id).first()
        if not assignee:
            raise HTTPException(status_code=400, detail="Assignee does not exist")
        db_task.assignee_id = task.assignee_id

    db.commit()
    db.refresh(db_task)
    return db_task

@router.post("/api/v1/tasks/{task_id}/collaborators", response_model=schemas.Task)
def add_collaborator(task_id: int, collab: schemas.CollaboratorAdd, db: Session = Depends(database.get_db), current_user: models.User = Depends(auth.get_current_user)):
    """Add a collaborator to a task."""
    db_task = db.query(models.Task).filter(models.Task.id == task_id).first()
    if not db_task:
        raise HTTPException(status_code=404, detail="Task not found")
        
    get_workspace_membership(db_task.workspace_id, db, current_user)
        
    user_to_add = db.query(models.User).filter(models.User.id == collab.user_id).first()
    if not user_to_add:
        raise HTTPException(status_code=400, detail="User does not exist")
    if user_to_add in db_task.collaborators:
        raise HTTPException(status_code=400, detail="User is already a collaborator")
    db_task.collaborators.append(user_to_add)
    db.commit()
    db.refresh(db_task)
    return db_task
