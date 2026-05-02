from fastapi import FastAPI, WebSocket, WebSocketDisconnect, status, Depends
from fastapi.middleware.cors import CORSMiddleware
import json
from typing import Dict, List
from jose import JWTError, jwt
from sqlalchemy.orm import Session

import models, database, auth
from routers import auth as auth_router, workspaces, tasks, hotlists, chat

# Create database tables
models.Base.metadata.create_all(bind=database.engine)

app = FastAPI(
    title="Team Collaboration API",
    description="Backend for a Slack-Trello hybrid collaboration tool.",
    version="1.1.0"
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include Routers
app.include_router(auth_router.router)
app.include_router(auth_router.users_router)
app.include_router(workspaces.router)
app.include_router(tasks.router)
app.include_router(hotlists.router)
app.include_router(chat.router)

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

@app.get("/")
async def root():
    return {"message": "Welcome to Team Collaboration API", "docs": "/docs"}

# WebSocket Endpoint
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
