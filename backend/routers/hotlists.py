from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload
from typing import List
import models, schemas, auth, database

router = APIRouter(prefix="/api/v1/hotlists", tags=["hotlists"])

@router.post("", response_model=schemas.Hotlist)
def create_hotlist(hotlist: schemas.HotlistCreate, db: Session = Depends(database.get_db), current_user: models.User = Depends(auth.get_current_user)):
    """Create a new personal hotlist."""
    db_hotlist = models.Hotlist(**hotlist.model_dump(), user_id=current_user.id)
    db.add(db_hotlist)
    db.commit()
    db.refresh(db_hotlist)
    return db_hotlist

@router.get("", response_model=List[schemas.Hotlist])
def get_hotlists(db: Session = Depends(database.get_db), current_user: models.User = Depends(auth.get_current_user)):
    """List all personal hotlists with their tasks."""
    return db.query(models.Hotlist).options(joinedload(models.Hotlist.tasks)).filter(models.Hotlist.user_id == current_user.id).all()

@router.post("/{hotlist_id}/tasks/{task_id}", response_model=schemas.Hotlist)
def add_task_to_hotlist(hotlist_id: int, task_id: int, db: Session = Depends(database.get_db), current_user: models.User = Depends(auth.get_current_user)):
    """Add a task to a hotlist, verifying user has access to both."""
    db_hotlist = db.query(models.Hotlist).filter(models.Hotlist.id == hotlist_id, models.Hotlist.user_id == current_user.id).first()
    if not db_hotlist:
        raise HTTPException(status_code=404, detail="Hotlist not found")
    
    db_task = db.query(models.Task).filter(models.Task.id == task_id).first()
    if not db_task:
        raise HTTPException(status_code=404, detail="Task not found")
    
    # Security: Verify user is a member of the workspace the task belongs to
    membership = db.query(models.WorkspaceMember).filter(
        models.WorkspaceMember.workspace_id == db_task.workspace_id,
        models.WorkspaceMember.user_id == current_user.id
    ).first()
    if not membership:
        raise HTTPException(status_code=403, detail="Unauthorized: You don't have access to this task's workspace")

    if db_task in db_hotlist.tasks:
        raise HTTPException(status_code=400, detail="Task already in hotlist")
    
    db_hotlist.tasks.append(db_task)
    db.commit()
    db.refresh(db_hotlist)
    return db_hotlist

@router.delete("/{hotlist_id}/tasks/{task_id}", response_model=schemas.Hotlist)
def remove_task_from_hotlist(hotlist_id: int, task_id: int, db: Session = Depends(database.get_db), current_user: models.User = Depends(auth.get_current_user)):
    """Remove a task from a hotlist."""
    db_hotlist = db.query(models.Hotlist).filter(models.Hotlist.id == hotlist_id, models.Hotlist.user_id == current_user.id).first()
    if not db_hotlist:
        raise HTTPException(status_code=404, detail="Hotlist not found")
    
    db_task = db.query(models.Task).filter(models.Task.id == task_id).first()
    if not db_task:
        raise HTTPException(status_code=404, detail="Task not found")
    
    if db_task not in db_hotlist.tasks:
        raise HTTPException(status_code=400, detail="Task not in hotlist")
    
    db_hotlist.tasks.remove(db_task)
    db.commit()
    db.refresh(db_hotlist)
    return db_hotlist
