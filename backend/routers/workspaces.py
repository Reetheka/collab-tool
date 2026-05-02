from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
import models, schemas, auth, database

router = APIRouter(prefix="/api/v1/workspaces", tags=["workspaces"])

def get_workspace_membership(workspace_id: int, db: Session, current_user: models.User):
    membership = db.query(models.WorkspaceMember).filter(
        models.WorkspaceMember.workspace_id == workspace_id,
        models.WorkspaceMember.user_id == current_user.id
    ).first()
    if not membership:
        raise HTTPException(status_code=403, detail="Not a member of this workspace")
    return membership

@router.post("", response_model=schemas.Workspace)
def create_workspace(workspace: schemas.WorkspaceCreate, db: Session = Depends(database.get_db), current_user: models.User = Depends(auth.get_current_user)):
    """Create a new workspace and make the creator an admin member."""
    db_workspace = models.Workspace(name=workspace.name, owner_id=current_user.id)
    db.add(db_workspace)
    db.commit()
    db.refresh(db_workspace)
    db_member = models.WorkspaceMember(workspace_id=db_workspace.id, user_id=current_user.id, role="admin")
    db.add(db_member)
    db.commit()
    return db_workspace

@router.get("", response_model=List[schemas.Workspace])
def get_workspaces(db: Session = Depends(database.get_db), current_user: models.User = Depends(auth.get_current_user)):
    """List workspaces the current user is a member of."""
    memberships = db.query(models.WorkspaceMember).filter(models.WorkspaceMember.user_id == current_user.id).all()
    workspace_ids = [m.workspace_id for m in memberships]
    return db.query(models.Workspace).filter(models.Workspace.id.in_(workspace_ids)).all()
