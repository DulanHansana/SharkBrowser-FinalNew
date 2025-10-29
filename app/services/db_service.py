# app/services/db_service.py
from fastapi import Request
from app.database import get_user_db
from app.models.session_model import create_session_document
from datetime import datetime

async def save_session(request: Request, session_id: str, port: int, ws_url: str):
    db = get_user_db(request)
    session_doc = create_session_document(session_id, port, ws_url)
    db.sessions.insert_one(session_doc)

async def update_session_status(request: Request, session_id: str, status: str):
    db = get_user_db(request)
    db.sessions.update_one(
        {"_id": session_id},
        {"$set": {"status": status, "updated_at": datetime.utcnow()}}
    )

async def delete_session(request: Request, session_id: str):
    db = get_user_db(request)
    db.sessions.delete_one({"_id": session_id})

async def list_sessions(request: Request):
    db = get_user_db(request)
    return list(db.sessions.find({}, {"_id": 1, "port": 1, "ws_url": 1, "status": 1, "created_at": 1}))
