from fastapi import FastAPI, Depends, HTTPException, status, WebSocket, WebSocketDisconnect, Query
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from datetime import timedelta
import json
from typing import Dict, List, Optional
from jose import JWTError, jwt

import models, schemas, database, auth

models.Base.metadata.create_all(bind=database.engine)

app = FastAPI(title="Team Collaboration API")

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # For production, change to frontend URL
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# WebSocket Connection Manager
class ConnectionManager:
    def __init__(self):
        self.active_connections: Dict[str, List[WebSocket]] = {}

    async def connect(self, websocket: WebSocket, channel_id: str):
        await websocket.accept()
        if channel_id not in self.active_connections:
            self.active_connections[channel_id] = []
        self.active_connections[channel_id].append(websocket)

    def disconnect(self, websocket: WebSocket, channel_id: str):
        if channel_id in self.active_connections:
            self.active_connections[channel_id].remove(websocket)
            if not self.active_connections[channel_id]:
                del self.active_connections[channel_id]

    async def broadcast(self, message: str, channel_id: str):
        if channel_id in self.active_connections:
            for connection in self.active_connections[channel_id]:
                await connection.send_text(message)

manager = ConnectionManager()

# --- AUTH ROUTES ---
@app.post("/api/v1/auth/signup", response_model=schemas.User, status_code=status.HTTP_201_CREATED)
def create_user(user: schemas.UserCreate, db: Session = Depends(database.get_db)):
    db_user = db.query(models.User).filter(models.User.email == user.email).first()
    if db_user:
        raise HTTPException(status_code=400, detail="Email already registered")
    hashed_password = auth.get_password_hash(user.password)
    db_user = models.User(email=user.email, hashed_password=hashed_password, full_name=user.full_name)
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user

from fastapi.security import OAuth2PasswordRequestForm
@app.post("/api/v1/auth/login", response_model=schemas.Token)
def login_for_access_token(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(database.get_db)):
    user = db.query(models.User).filter(models.User.email == form_data.username).first()
    if not user or not auth.verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    access_token_expires = timedelta(minutes=auth.ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = auth.create_access_token(
        data={"sub": user.email}, expires_delta=access_token_expires
    )
    return {"access_token": access_token, "token_type": "bearer"}

@app.get("/api/v1/users/me", response_model=schemas.User)
def read_users_me(current_user: models.User = Depends(auth.get_current_user)):
    return current_user

# --- WORKSPACES ROUTES ---
@app.post("/api/v1/workspaces", response_model=schemas.Workspace)
def create_workspace(workspace: schemas.WorkspaceCreate, db: Session = Depends(database.get_db), current_user: models.User = Depends(auth.get_current_user)):
    db_workspace = models.Workspace(name=workspace.name, owner_id=current_user.id)
    db.add(db_workspace)
    db.commit()
    db.refresh(db_workspace)
    db_member = models.WorkspaceMember(workspace_id=db_workspace.id, user_id=current_user.id, role="admin")
    db.add(db_member)
    db.commit()
    return db_workspace

@app.get("/api/v1/workspaces", response_model=List[schemas.Workspace])
def get_workspaces(db: Session = Depends(database.get_db), current_user: models.User = Depends(auth.get_current_user)):
    memberships = db.query(models.WorkspaceMember).filter(models.WorkspaceMember.user_id == current_user.id).all()
    workspace_ids = [m.workspace_id for m in memberships]
    return db.query(models.Workspace).filter(models.Workspace.id.in_(workspace_ids)).all()

# --- CHANNELS ROUTES ---
@app.post("/api/v1/workspaces/{workspace_id}/channels", response_model=schemas.Channel)
def create_channel(workspace_id: int, channel: schemas.ChannelCreate, db: Session = Depends(database.get_db), current_user: models.User = Depends(auth.get_current_user)):
    db_channel = models.Channel(name=channel.name, workspace_id=workspace_id)
    db.add(db_channel)
    db.commit()
    db.refresh(db_channel)
    return db_channel

@app.get("/api/v1/workspaces/{workspace_id}/channels", response_model=List[schemas.Channel])
def get_channels(workspace_id: int, db: Session = Depends(database.get_db), current_user: models.User = Depends(auth.get_current_user)):
    return db.query(models.Channel).filter(models.Channel.workspace_id == workspace_id).all()

# --- TASKS ROUTES ---
@app.post("/api/v1/workspaces/{workspace_id}/tasks", response_model=schemas.Task)
def create_task(workspace_id: int, task: schemas.TaskCreate, db: Session = Depends(database.get_db), current_user: models.User = Depends(auth.get_current_user)):
    if task.assignee_id:
        assignee = db.query(models.User).filter(models.User.id == task.assignee_id).first()
        if not assignee:
            raise HTTPException(status_code=400, detail="Assignee does not exist")
    
    db_task = models.Task(**task.model_dump(), workspace_id=workspace_id, reporter_id=current_user.id)
    db.add(db_task)
    db.commit()
    db.refresh(db_task)
    return db_task

@app.get("/api/v1/workspaces/{workspace_id}/tasks", response_model=List[schemas.Task])
def get_tasks(workspace_id: int, db: Session = Depends(database.get_db), current_user: models.User = Depends(auth.get_current_user)):
    return db.query(models.Task).filter(models.Task.workspace_id == workspace_id).all()

@app.get("/api/v1/users/me/tasks/assigned", response_model=schemas.TaskPaginated)
def get_assigned_tasks(skip: int = 0, limit: int = 20, status: Optional[str] = None, db: Session = Depends(database.get_db), current_user: models.User = Depends(auth.get_current_user)):
    query = db.query(models.Task).filter(models.Task.assignee_id == current_user.id)
    if status:
        query = query.filter(models.Task.status == status)
    total = query.count()
    tasks = query.order_by(models.Task.created_at.desc()).offset(skip).limit(limit).all()
    return {"items": tasks, "total": total}

@app.get("/api/v1/users/me/tasks/created", response_model=schemas.TaskPaginated)
def get_created_tasks(skip: int = 0, limit: int = 20, status: Optional[str] = None, db: Session = Depends(database.get_db), current_user: models.User = Depends(auth.get_current_user)):
    query = db.query(models.Task).filter(models.Task.reporter_id == current_user.id)
    if status:
        query = query.filter(models.Task.status == status)
    total = query.count()
    tasks = query.order_by(models.Task.created_at.desc()).offset(skip).limit(limit).all()
    return {"items": tasks, "total": total}

@app.put("/api/v1/tasks/{task_id}", response_model=schemas.Task)
def update_task(task_id: int, task: schemas.TaskUpdate, db: Session = Depends(database.get_db), current_user: models.User = Depends(auth.get_current_user)):
    db_task = db.query(models.Task).filter(models.Task.id == task_id).first()
    if not db_task:
        raise HTTPException(status_code=404, detail="Task not found")
        
    if task.status is not None:
        if db_task.reporter_id != current_user.id and db_task.assignee_id != current_user.id:
            raise HTTPException(status_code=403, detail="Only creator or assignee can update status")
        
        # Strict Status Flow Validation
        flow = {"YET_TO_START": "IN_PROGRESS", "IN_PROGRESS": "COMPLETED", "COMPLETED": "VERIFIED"}
        if task.status != db_task.status: # if status is changing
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

@app.post("/api/v1/tasks/{task_id}/collaborators", response_model=schemas.Task)
def add_collaborator(task_id: int, collab: schemas.CollaboratorAdd, db: Session = Depends(database.get_db), current_user: models.User = Depends(auth.get_current_user)):
    db_task = db.query(models.Task).filter(models.Task.id == task_id).first()
    if not db_task:
        raise HTTPException(status_code=404, detail="Task not found")
    user_to_add = db.query(models.User).filter(models.User.id == collab.user_id).first()
    if not user_to_add:
        raise HTTPException(status_code=400, detail="User does not exist")
    if user_to_add in db_task.collaborators:
        raise HTTPException(status_code=400, detail="User is already a collaborator")
    db_task.collaborators.append(user_to_add)
    db.commit()
    db.refresh(db_task)
    return db_task

# --- HOTLISTS ROUTES ---
@app.post("/api/v1/hotlists", response_model=schemas.Hotlist)
def create_hotlist(hotlist: schemas.HotlistCreate, db: Session = Depends(database.get_db), current_user: models.User = Depends(auth.get_current_user)):
    db_hotlist = models.Hotlist(**hotlist.model_dump(), user_id=current_user.id)
    db.add(db_hotlist)
    db.commit()
    db.refresh(db_hotlist)
    return db_hotlist

@app.get("/api/v1/hotlists", response_model=List[schemas.Hotlist])
def get_hotlists(db: Session = Depends(database.get_db), current_user: models.User = Depends(auth.get_current_user)):
    return db.query(models.Hotlist).filter(models.Hotlist.user_id == current_user.id).all()

@app.post("/api/v1/hotlists/{hotlist_id}/tasks/{task_id}", response_model=schemas.Hotlist)
def add_task_to_hotlist(hotlist_id: int, task_id: int, db: Session = Depends(database.get_db), current_user: models.User = Depends(auth.get_current_user)):
    db_hotlist = db.query(models.Hotlist).filter(models.Hotlist.id == hotlist_id, models.Hotlist.user_id == current_user.id).first()
    if not db_hotlist:
        raise HTTPException(status_code=404, detail="Hotlist not found")
    db_task = db.query(models.Task).filter(models.Task.id == task_id).first()
    if not db_task:
        raise HTTPException(status_code=404, detail="Task not found")
    if db_task in db_hotlist.tasks:
        raise HTTPException(status_code=400, detail="Task already in hotlist")
    db_hotlist.tasks.append(db_task)
    db.commit()
    db.refresh(db_hotlist)
    return db_hotlist

# --- MESSAGES & WEBSOCKETS ---
@app.get("/api/v1/channels/{channel_id}/messages", response_model=List[schemas.Message])
def get_messages(channel_id: int, db: Session = Depends(database.get_db), current_user: models.User = Depends(auth.get_current_user)):
    return db.query(models.Message).filter(models.Message.channel_id == channel_id).order_by(models.Message.created_at.asc()).all()

@app.websocket("/ws/channels/{channel_id}")
async def websocket_endpoint(websocket: WebSocket, channel_id: str, token: str):
    try:
        payload = jwt.decode(token, auth.SECRET_KEY, algorithms=[auth.ALGORITHM])
        email: str = payload.get("sub")
        if not email:
            await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
            return
    except JWTError:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    await manager.connect(websocket, channel_id)
    try:
        while True:
            data = await websocket.receive_text()
            message_data = json.loads(data)
            content = message_data.get("content")
            
            db = database.SessionLocal()
            user = db.query(models.User).filter(models.User.email == email).first()
            if user and content:
                db_message = models.Message(content=content, channel_id=int(channel_id), sender_id=user.id)
                db.add(db_message)
                db.commit()
                db.refresh(db_message)
                
                broadcast_data = {
                    "id": db_message.id,
                    "content": db_message.content,
                    "sender_id": db_message.sender_id,
                    "channel_id": db_message.channel_id,
                    "created_at": db_message.created_at.isoformat()
                }
                await manager.broadcast(json.dumps(broadcast_data), channel_id)
            db.close()
    except WebSocketDisconnect:
        manager.disconnect(websocket, channel_id)
