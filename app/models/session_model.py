from datetime import datetime
from typing import Optional, List, Dict
from pydantic import BaseModel

class SessionCreateRequest(BaseModel):
    """Request model for creating a new browser session."""
    session_id: Optional[str] = None


class SessionInfo(BaseModel):
    """Information about a browser session."""
    session_id: str
    port: int
    cdp_endpoint: str
    cdp_websocket_url: Optional[str] = None
    cdp_discovery_url: Optional[str] = None
    created_at: datetime
    uptime_seconds: int
    status: str = "active"
    video_preview_url: Optional[str] = None  # New field


class SessionListResponse(BaseModel):
    """Response model for listing sessions."""
    sessions: List[SessionInfo]
    total_count: int


class SessionCreateResponse(BaseModel):
    """Response model for creating a session."""
    session_id: str
    port: int
    cdp_endpoint: str
    cdp_websocket_url: Optional[str] = None
    cdp_discovery_url: Optional[str] = None
    message: str
    video_preview_url: Optional[str] = None  # New field


class SessionReleaseRequest(BaseModel):
    """Request model for releasing a session."""
    session_id: str


class SessionReleaseResponse(BaseModel):
    """Response model for releasing a session."""
    session_id: str
    message: str


class HealthResponse(BaseModel):
    """Response model for health check."""
    status: str
    timestamp: datetime
    uptime_seconds: int
    active_sessions: int
    max_sessions: int
    available_ports: int


class ErrorResponse(BaseModel):
    """Error response model."""
    error: str
    detail: Optional[str] = None


# -----------------------
# MongoDB helper functions
# -----------------------
def to_mongo_document(session_id: str, port: int, ws_url: str, video_preview_url: Optional[str] = None, status: str = "active") -> Dict:
    """Return a MongoDB document structure for storing a session."""
    return {
        "_id": session_id,
        "port": port,
        "ws_url": ws_url,
        "video_preview_url": video_preview_url or "https://example.com/preview.mp4",
        "status": status,
        "created_at": datetime.utcnow(),
        "updated_at": datetime.utcnow()
    }


def from_mongo_document(doc: Dict) -> SessionInfo:
    """Convert MongoDB document to SessionInfo Pydantic model."""
    return SessionInfo(
        session_id=doc["_id"],
        port=doc["port"],
        cdp_endpoint=doc.get("ws_url", ""),
        cdp_websocket_url=doc.get("ws_url", ""),
        cdp_discovery_url=f"http://localhost:{doc['port']}/json",
        created_at=doc.get("created_at", datetime.utcnow()),
        uptime_seconds=int((datetime.utcnow() - doc.get("created_at", datetime.utcnow())).total_seconds()),
        status=doc.get("status", "active"),
        video_preview_url=doc.get("video_preview_url", "https://example.com/preview.mp4")
    )
