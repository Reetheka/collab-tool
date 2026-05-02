from pydantic import BaseModel, EmailStr
from typing import Optional, List
from datetime import datetime

# Users
class UserBase(BaseModel):
    email: EmailStr
    full_name: str

class UserCreate(UserBase):
    password: str

class User(UserBase):
    id: int
    created_at: datetime
    class Config:
        from_attributes = True

# Token
class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    email: Optional[str] = None

# Workspaces
class WorkspaceBase(BaseModel):
    name: str

class WorkspaceCreate(WorkspaceBase):
    pass

class Workspace(WorkspaceBase):
    id: int
    owner_id: int
    created_at: datetime
    class Config:
        from_attributes = True

# Channels
class ChannelBase(BaseModel):
    name: str

class ChannelCreate(ChannelBase):
    pass

class Channel(ChannelBase):
    id: int
    workspace_id: int
    created_at: datetime
    class Config:
        from_attributes = True

# Tasks
class TaskBase(BaseModel):
    title: str
    description: Optional[str] = None
    status: str = "YET_TO_START"
    assignee_id: Optional[int] = None

class TaskCreate(TaskBase):
    pass

class TaskUpdate(TaskBase):
    title: Optional[str] = None
    status: Optional[str] = None
    assignee_id: Optional[int] = None

class Task(TaskBase):
    id: int
    workspace_id: int
    reporter_id: int
    created_at: datetime
    updated_at: datetime
    collaborators: List[User] = []
    class Config:
        from_attributes = True

# Messages
class MessageBase(BaseModel):
    content: str
    channel_id: Optional[int] = None
    task_id: Optional[int] = None

class MessageCreate(MessageBase):
    pass

class Message(MessageBase):
    id: int
    sender_id: int
    created_at: datetime
    class Config:
        from_attributes = True

# Hotlists
class HotlistBase(BaseModel):
    name: str

class HotlistCreate(HotlistBase):
    pass

class Hotlist(HotlistBase):
    id: int
    user_id: int
    created_at: datetime
    tasks: List[Task] = []
    class Config:
        from_attributes = True

class CollaboratorAdd(BaseModel):
    user_id: int

class TaskPaginated(BaseModel):
    items: List[Task]
    total: int
