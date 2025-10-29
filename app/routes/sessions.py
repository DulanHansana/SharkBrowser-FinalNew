from fastapi import APIRouter, HTTPException, status
from typing import List, Optional, Dict
from app.services.browser_manager import browser_manager
from app.models.session_model import (
    SessionCreateRequest,
    SessionCreateResponse,
    SessionListResponse,
    SessionReleaseRequest,
    SessionReleaseResponse,
    SessionInfo,
    ErrorResponse,
    to_mongo_document,
    from_mongo_document
)
from pymongo import MongoClient
from app.config import settings

router = APIRouter(prefix="/v1/sessions", tags=["sessions"])

# -------------------
# MongoDB connection
# -------------------
mongo_client = MongoClient(settings.mongo_url if hasattr(settings, "mongo_url") else "mongodb://mongo:27017")
db = mongo_client["sharkbrowser"]
sessions_collection = db["sessions"]


@router.get("/", response_model=SessionListResponse)
async def list_sessions():
    """List all active browser sessions from memory and DB."""
    # Fetch live memory sessions
    sessions = browser_manager.list_sessions()

    # Fetch sessions from DB as backup
    db_docs = list(sessions_collection.find({}))
    db_sessions = [from_mongo_document(doc) for doc in db_docs]

    # Merge memory and DB sessions, avoid duplicates
    merged = {s.session_id: s for s in sessions}
    for s in db_sessions:
        if s.session_id not in merged:
            merged[s.session_id] = s

    return SessionListResponse(
        sessions=list(merged.values()),
        total_count=len(merged)
    )


@router.post("/", response_model=SessionCreateResponse)
async def create_session(request: SessionCreateRequest):
    """Create a new browser session and store it in MongoDB."""
    try:
        session_info = await browser_manager.create_session(request.session_id)
        if not session_info:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Unable to create session. Maximum sessions reached or no ports available."
            )

        # Save session to MongoDB
        session_doc = to_mongo_document(
            session_id=session_info.session_id,
            port=session_info.port,
            ws_url=session_info.cdp_websocket_url,
            video_preview_url=f"https://example.com/preview/{session_info.session_id}.mp4"
        )
        sessions_collection.replace_one({"_id": session_doc["_id"]}, session_doc, upsert=True)

        return SessionCreateResponse(
            session_id=session_info.session_id,
            port=session_info.port,
            cdp_endpoint=session_info.cdp_endpoint,
            cdp_websocket_url=session_info.cdp_websocket_url,
            cdp_discovery_url=session_info.cdp_discovery_url,
            message=f"Session '{session_info.session_id}' created successfully",
            video_preview_url=session_doc["video_preview_url"]
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create session: {str(e)}"
        )


@router.post("/release", response_model=SessionReleaseResponse)
async def release_session(request: SessionReleaseRequest):
    """Release a browser session and remove it from MongoDB."""
    try:
        success = await browser_manager.release_session(request.session_id)
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Session '{request.session_id}' not found"
            )

        # Remove from MongoDB
        sessions_collection.delete_one({"_id": request.session_id})

        return SessionReleaseResponse(
            session_id=request.session_id,
            message=f"Session '{request.session_id}' released successfully"
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to release session: {str(e)}"
        )


@router.get("/{session_id}", response_model=SessionInfo)
async def get_session(session_id: str):
    """Get information about a specific session from memory or DB."""
    session_info = browser_manager.get_session(session_id)
    if session_info:
        return session_info

    # Fallback to DB
    doc = sessions_collection.find_one({"_id": session_id})
    if not doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Session '{session_id}' not found"
        )

    return from_mongo_document(doc)
