from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
import models, schemas, auth, database
from routers.workspaces import get_workspace_membership
try:
    from google.cloud import translate_v2 as translate
    from google.auth.exceptions import DefaultCredentialsError
    try:
        translate_client = translate.Client()
    except DefaultCredentialsError:
        translate_client = None
except ImportError:
    translate_client = None

router = APIRouter(tags=["chat"])

@router.get("/api/v1/workspaces/{workspace_id}/channels", response_model=List[schemas.Channel])
def get_channels(workspace_id: int, db: Session = Depends(database.get_db), current_user: models.User = Depends(auth.get_current_user)):
    """List all channels in a workspace."""
    get_workspace_membership(workspace_id, db, current_user)
    return db.query(models.Channel).filter(models.Channel.workspace_id == workspace_id).all()

@router.post("/api/v1/workspaces/{workspace_id}/channels", response_model=schemas.Channel)
def create_channel(workspace_id: int, channel: schemas.ChannelCreate, db: Session = Depends(database.get_db), current_user: models.User = Depends(auth.get_current_user)):
    """Create a new channel in a workspace."""
    get_workspace_membership(workspace_id, db, current_user)
    db_channel = models.Channel(name=channel.name, workspace_id=workspace_id)
    db.add(db_channel)
    db.commit()
    db.refresh(db_channel)
    return db_channel

@router.get("/api/v1/channels/{channel_id}/messages", response_model=List[schemas.Message])
def get_messages(channel_id: int, db: Session = Depends(database.get_db), current_user: models.User = Depends(auth.get_current_user)):
    """Get message history for a channel."""
    channel = db.query(models.Channel).filter(models.Channel.id == channel_id).first()
    if not channel:
        raise HTTPException(status_code=404, detail="Channel not found")
    get_workspace_membership(channel.workspace_id, db, current_user)
    return db.query(models.Message).filter(models.Message.channel_id == channel_id).order_by(models.Message.created_at.asc()).all()

@router.post("/api/v1/messages/{message_id}/translate", response_model=schemas.Message)
def translate_message(message_id: int, target_language: str, db: Session = Depends(database.get_db), current_user: models.User = Depends(auth.get_current_user)):
    """Translate a message using Google Cloud Translation API."""
    message = db.query(models.Message).filter(models.Message.id == message_id).first()
    if not message:
        raise HTTPException(status_code=404, detail="Message not found")
    
    # Verify access to channel
    channel = db.query(models.Channel).filter(models.Channel.id == message.channel_id).first()
    if not channel:
        raise HTTPException(status_code=404, detail="Channel not found")
    get_workspace_membership(channel.workspace_id, db, current_user)

    if not translate_client:
        raise HTTPException(status_code=501, detail="Google Cloud Translation API is not configured")

    try:
        result = translate_client.translate(message.content, target_language=target_language)
        message.content = result['translatedText'] # Note: This usually shouldn't overwrite the original message in a real app, but for a demo...
        # In a real app, we'd return the translation without saving, or save to a translations table.
        return message
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
