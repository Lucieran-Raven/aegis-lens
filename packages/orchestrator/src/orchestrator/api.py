"""
FastAPI Service for Orchestrator

This module provides the REST API for the Bayesian Orchestrator,
exposing endpoints for verdict generation and recommendations.
"""

from fastapi import FastAPI, HTTPException, BackgroundTasks, Request, status, Depends, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
from pydantic import BaseModel, Field, field_validator
from typing import Dict, List, Optional, Any
from datetime import datetime, timezone
import logging
import traceback
import os
import secrets
import redis.asyncio as redis
import json

# Import shared authentication module
import sys
sys.path.append(os.path.join(os.path.dirname(__file__), '../../../..'))
from packages.common.auth import (
    get_current_user,
    require_hr_or_admin,
    require_admin,
    require_service_or_admin,
    User,
    create_access_token,
)

from .bayesian_engine import (
    BayesianEngine,
    AgentResult,
    AgentStatus,
    PriorParameters,
    AgentWeights,
)
from .verdict import VerdictGenerator, Verdict
from .recommendation import RecommendationEngine, RecommendationReport
from .database import PostgreSQLManager


# Global database manager
db_manager: Optional[PostgreSQLManager] = None

# Global Redis client
redis_client: Optional[redis.Redis] = None

# WebSocket connection manager
class ConnectionManager:
    """Manages WebSocket connections for real-time updates"""
    
    def __init__(self):
        self.active_connections: Dict[str, WebSocket] = {}
    
    async def connect(self, websocket: WebSocket, user_id: str):
        await websocket.accept()
        self.active_connections[user_id] = websocket
        logger.info(f"WebSocket connected for user {user_id}")
    
    def disconnect(self, user_id: str):
        if user_id in self.active_connections:
            del self.active_connections[user_id]
            logger.info(f"WebSocket disconnected for user {user_id}")
    
    async def send_personal_message(self, message: dict, user_id: str):
        if user_id in self.active_connections:
            try:
                await self.active_connections[user_id].send_json(message)
            except Exception as e:
                logger.error(f"Failed to send message to user {user_id}: {e}")
                self.disconnect(user_id)
    
    async def broadcast(self, message: dict):
        """Broadcast message to all connected users"""
        for user_id, connection in self.active_connections.items():
            try:
                await connection.send_json(message)
            except Exception as e:
                logger.error(f"Failed to broadcast to user {user_id}: {e}")
                self.disconnect(user_id)

manager = ConnectionManager()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan context manager for startup/shutdown events"""
    global db_manager, redis_client
    
    # Startup
    logger.info("Starting Orchestrator service...")
    
    # Initialize database connection
    postgres_url = os.getenv("POSTGRES_URL")
    if postgres_url:
        try:
            # Parse postgres_url: postgresql://user:pass@host:port/db
            from urllib.parse import urlparse
            parsed = urlparse(postgres_url)
            db_manager = PostgreSQLManager(
                host=parsed.hostname or "localhost",
                port=parsed.port or 5432,
                database=parsed.path[1:] if parsed.path else "aegis",
                user=parsed.username or "aegis",
                password=parsed.password or "",
            )
            await db_manager.connect()
            # Note: Tables will be created on first use if they don't exist
            logger.info("Database initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize database: {e}")
            # Continue without database for dev compatibility
    
    # Initialize Redis connection
    redis_url = os.getenv("REDIS_URL")
    if redis_url:
        try:
            from urllib.parse import urlparse
            parsed = urlparse(redis_url)
            redis_client = redis.Redis(
                host=parsed.hostname or "localhost",
                port=parsed.port or 6379,
                password=parsed.password or None,
                db=0,
                decode_responses=True,
            )
            await redis_client.ping()
            logger.info("Redis initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize Redis: {e}")
            # Continue without Redis for dev compatibility
    
    yield
    
    # Shutdown
    logger.info("Shutting down Orchestrator service...")
    if db_manager:
        await db_manager.disconnect()
    if redis_client:
        await redis_client.close()


# In-memory session storage (TODO: Replace with database in production)
_sessions: Dict[str, Dict[str, Any]] = {}


class OrchestratorError(Exception):
    """Base exception for orchestrator errors"""

    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        self.message = message
        self.details = details or {}
        super().__init__(self.message)


class ValidationError(OrchestratorError):
    """Validation error"""

    pass


class ProcessingError(OrchestratorError):
    """Processing error"""

    pass


# Pydantic models for requests/responses
class AgentResultRequest(BaseModel):
    """Request model for agent result"""

    agent_id: str = Field(..., description="Agent identifier")
    status: str = Field(..., description="Agent status")
    score: float = Field(..., ge=0.0, le=1.0, description="Agent confidence score")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Confidence in result")
    data: Dict[str, Any] = Field(default_factory=dict, description="Agent-specific data")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Execution metadata")

    @field_validator("status")
    @classmethod
    def validate_status(cls, v: str) -> str:
        """Validate agent status"""
        valid_statuses = ["pending", "running", "completed", "error"]
        if v.lower() not in valid_statuses:
            raise ValueError(f"Invalid status: {v}. Must be one of {valid_statuses}")
        return v.lower()

    @field_validator("agent_id")
    @classmethod
    def validate_agent_id(cls, v: str) -> str:
        """Validate agent ID"""
        if not v or not isinstance(v, str):
            raise ValueError("Agent ID must be a non-empty string")
        valid_agents = ["chronos", "echo", "iris", "lipsync", "nova"]
        if v.lower() not in valid_agents:
            raise ValueError(f"Unknown agent: {v}. Must be one of {valid_agents}")
        return v.lower()


class VerdictRequest(BaseModel):
    """Request model for verdict generation"""

    agent_results: List[AgentResultRequest] = Field(..., description="List of agent results")
    history: Optional[List[float]] = Field(
        None, description="Historical trust scores for trend analysis"
    )
    priors: Optional[PriorParameters] = Field(
        None, description="Optional prior parameters for Bayesian engine"
    )
    weights: Optional[AgentWeights] = Field(None, description="Optional agent weights for fusion")


class VerdictResponse(BaseModel):
    """Response model for verdict"""

    status: str
    trust_score: float
    confidence: float
    reasoning: str
    evidence_count: int
    has_anomaly: bool
    has_trend: bool
    generated_at: str
    evidence: List[Dict[str, Any]] = Field(default_factory=list)
    anomaly: Optional[Dict[str, Any]] = None
    trend: Optional[Dict[str, Any]] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)


class RecommendationResponse(BaseModel):
    """Response model for recommendations"""

    verdict_status: str
    trust_score: float
    risk_level: str
    summary: str
    recommendations: List[Dict[str, Any]]
    suggested_interview_flow: List[str]
    metadata: Dict[str, Any]


class HealthResponse(BaseModel):
    """Health check response"""

    status: str
    timestamp: str
    version: str


class LoginRequest(BaseModel):
    """Login request model"""
    username: str
    password: str


class TokenResponse(BaseModel):
    """Token response model"""
    access_token: str
    token_type: str = "bearer"
    user: Dict[str, Any]


class SessionValidationRequest(BaseModel):
    """Session validation request model"""
    session_id: str = Field(..., min_length=1, description="Session ID to validate")


class InviteTokenLookupRequest(BaseModel):
    """Request model for looking up session by invite token"""
    invite_token: str = Field(..., min_length=1, description="Invite token to look up")


class InviteTokenLookupResponse(BaseModel):
    """Response model for invite token lookup"""
    session_id: str
    candidate_name: str
    status: str


class SessionValidationResponse(BaseModel):
    """Session validation response model"""
    valid: bool
    session_id: str
    message: Optional[str] = None


class CreateSessionRequest(BaseModel):
    """Request model for creating a new interview session"""
    candidate_name: str = Field(..., min_length=1, description="Candidate's full name")
    hr_user_id: str = Field(..., description="ID of the HR user creating the session")
    scheduled_time: Optional[datetime] = Field(None, description="Scheduled interview time")
    duration_minutes: int = Field(30, ge=15, le=180, description="Interview duration in minutes")
    metadata: Optional[Dict[str, Any]] = Field(default_factory=dict, description="Additional session metadata")


class SessionResponse(BaseModel):
    """Response model for session data"""
    session_id: str
    candidate_name: str
    hr_user_id: str
    status: str
    created_at: str
    scheduled_time: Optional[str] = None
    duration_minutes: int
    metadata: Dict[str, Any]
    invite_token: str


# Initialize FastAPI app
app = FastAPI(
    title="Aegis Orchestrator API",
    description="Bayesian Orchestrator for AI Agent Fusion and Verdict Generation",
    version="0.1.0",
    lifespan=lifespan,
)

# Add CORS middleware
cors_origins = os.getenv("CORS_ORIGINS", "http://localhost:3000,http://localhost:3003,http://localhost:5173,http://localhost:5180").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "PATCH", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)

# Initialize engines with session management
def get_bayesian_engine(session_id: Optional[str] = None) -> BayesianEngine:
    """
    Get a BayesianEngine instance for a specific session.
    
    This prevents the global singleton race condition by creating
    per-session engine instances. If no session_id is provided,
    returns a default instance for backward compatibility.
    """
    # TODO: Implement session-specific engine caching
    # For now, return a new instance per request to avoid race conditions
    return BayesianEngine()

def get_verdict_generator(session_id: Optional[str] = None) -> VerdictGenerator:
    """Get a VerdictGenerator instance for a specific session."""
    return VerdictGenerator(get_bayesian_engine(session_id))

def get_recommendation_engine() -> RecommendationEngine:
    """Get a RecommendationEngine instance (stateless, can be shared)."""
    return RecommendationEngine()

# Legacy global instances for backward compatibility
# These should be removed once all endpoints use session-specific instances
_bayesian_engine = BayesianEngine()
_verdict_generator = VerdictGenerator(_bayesian_engine)
recommendation_engine = RecommendationEngine()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# Exception handlers
@app.exception_handler(OrchestratorError)
async def orchestrator_error_handler(request: Request, exc: OrchestratorError):
    """Handle orchestrator-specific errors"""
    logger.error(f"Orchestrator error: {exc.message}", extra=exc.details)
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={"error": exc.message, "details": exc.details},
    )


@app.exception_handler(ValueError)
async def value_error_handler(request: Request, exc: ValueError):
    """Handle value errors"""
    logger.error(f"Value error: {exc}")
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={"error": str(exc)},
    )


@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """Handle general exceptions"""
    logger.error(f"Unexpected error: {exc}", exc_info=True)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"error": "Internal server error", "details": str(exc)},
    )


@app.get("/health", response_model=HealthResponse, tags=["Health"])
async def health_check():
    """Health check endpoint (no authentication required)"""
    return HealthResponse(
        status="healthy",
        timestamp=datetime.now(timezone.utc).isoformat(),
        version="0.1.0",
    )


@app.post("/auth/login", response_model=TokenResponse, tags=["Authentication"])
async def login(request: LoginRequest):
    """
    Login endpoint for HR users.

    Validates credentials against the users table with bcrypt password verification.
    """
    # Verify credentials against database
    user = await db_manager.verify_user_credentials(request.username, request.password)
    
    if user:
        access_token = create_access_token(
            subject=user['id'],
            role=user['role']
        )
        return TokenResponse(
            access_token=access_token,
            user={
                "id": user['id'], 
                "role": user['role'],
                "full_name": user.get('full_name', '')
            }
        )
    else:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials",
        )


@app.post("/sessions/validate", response_model=SessionValidationResponse, tags=["Sessions"])
async def validate_session(request: SessionValidationRequest):
    """
    Validate a session ID for candidate join.

    This endpoint provides server-side validation to prevent candidates
    from joining non-existent sessions. It checks against the database
    or falls back to in-memory storage.
    """
    # Check database first
    if db_manager:
        try:
            session = await db_manager.get_session_by_id(request.session_id)
            if session:
                return SessionValidationResponse(
                    valid=True,
                    session_id=request.session_id,
                    message="Session valid"
                )
        except Exception as e:
            logger.error(f"CRITICAL: Database lookup failed for session validation: {e}")
            logger.error("FALLING BACK TO IN-MEMORY STORAGE - DATA MAY BE INCONSISTENT")
    
    # Fall back to in-memory storage
    session = _sessions.get(request.session_id)
    if session is None:
        return SessionValidationResponse(
            valid=False,
            session_id=request.session_id,
            message="Session not found"
        )

    # Check if session is in a valid state for joining
    if session["status"] not in ["scheduled", "in_progress"]:
        return SessionValidationResponse(
            valid=False,
            session_id=request.session_id,
            message=f"Session is {session['status']} and cannot be joined"
        )

    logger.info(f"Session validation request for: {request.session_id}")

    return SessionValidationResponse(
        valid=True,
        session_id=request.session_id,
        message="Session is valid"
    )


@app.post("/sessions/lookup-token", response_model=InviteTokenLookupResponse, tags=["Sessions"])
async def lookup_session_by_token(request: InviteTokenLookupRequest):
    """
    Look up a session by invite token.

    This is a public endpoint (no auth) that allows candidates to
    look up their session using an invite token instead of a session ID.
    This provides better security as invite tokens are single-use and
    harder to guess than session IDs.
    """
    # Check database first
    if db_manager:
        try:
            session = await db_manager.get_session_by_invite_token(request.invite_token)
            if session:
                logger.info(f"Session lookup by token from database: {session['session_id']}")
                return InviteTokenLookupResponse(
                    session_id=session["session_id"],
                    candidate_name=session["candidate_name"],
                    status=session["status"]
                )
        except Exception as e:
            logger.error(f"CRITICAL: Database lookup failed for session validation: {e}")
            logger.error("FALLING BACK TO IN-MEMORY STORAGE - DATA MAY BE INCONSISTENT")
    
    # Fall back to in-memory storage
    for session_id, session in _sessions.items():
        if session.get("invite_token") == request.invite_token:
            logger.info(f"Session lookup by token from memory: {session_id}")
            return InviteTokenLookupResponse(
                session_id=session_id,
                candidate_name=session["candidate_name"],
                status=session["status"]
            )

    logger.warning(f"Invalid invite token lookup attempt")
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="Invalid invite token"
    )


@app.post("/sessions/{session_id}/telemetry", tags=["Sessions"])
async def receive_telemetry(
    session_id: str,
    telemetry: Dict[str, Any],
):
    """
    Receive telemetry data from candidate.

    This endpoint accepts physics analysis results from the candidate client
    and generates a verdict using the Bayesian engine.
    """
    session = _sessions.get(session_id)
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Session not found"
        )

    # Update session with telemetry
    session.chronos_score = telemetry.get("chronosScore")
    session.echo_score = telemetry.get("echoScore")
    session.iris_score = telemetry.get("irisScore")
    session.lipsync_score = telemetry.get("lipsyncScore")
    session.last_updated = datetime.now(timezone.utc)

    # Generate verdict
    from .verdict import VerdictGenerator
    from .bayesian_engine import AgentResult, AgentStatus

    # Create agent results from telemetry
    agent_results = []
    if session.chronos_score is not None:
        agent_results.append(AgentResult(
            agent_id="chronos",
            score=session.chronos_score / 100.0,
            confidence=0.8,
            status=AgentStatus.COMPLETED,
            data={"chronos_score": session.chronos_score}
        ))
    if session.echo_score is not None:
        agent_results.append(AgentResult(
            agent_id="echo",
            score=session.echo_score / 100.0,
            confidence=0.8,
            status=AgentStatus.COMPLETED,
            data={"echo_score": session.echo_score}
        ))
    if session.iris_score is not None:
        agent_results.append(AgentResult(
            agent_id="iris",
            score=session.iris_score / 100.0,
            confidence=0.8,
            status=AgentStatus.COMPLETED,
            data={"iris_score": session.iris_score}
        ))
    if session.lipsync_score is not None:
        agent_results.append(AgentResult(
            agent_id="lipsync",
            score=session.lipsync_score / 100.0,
            confidence=0.8,
            status=AgentStatus.COMPLETED,
            data={"lipsync_score": session.lipsync_score}
        ))

    verdict_generator = VerdictGenerator()
    verdict = verdict_generator.generate_verdict(agent_results)

    # Store verdict in session
    session.verdict_status = verdict.status.value
    session.trust_score = verdict.trust_score
    session.verdict_reasoning = verdict.reasoning

    logger.info(f"Generated verdict for session {session_id}: {verdict.status.value}")

    return {
        "status": "success",
        "verdict": {
            "status": verdict.status.value,
            "trust_score": verdict.trust_score,
            "confidence": verdict.confidence,
            "reasoning": verdict.reasoning,
        }
    }


# ============================================
# LIVEKIT TOKEN GENERATION
# ============================================

@app.post("/sessions/{session_id}/livekit-token")
async def generate_livekit_token(session_id: str, request: Request):
    """
    Generate a LiveKit access token for a user joining a session.
    """
    try:
        body = await request.json()
        identity = body.get('identity')
        role = body.get('role', 'candidate')  # 'candidate' or 'hr'
        
        if not identity:
            raise HTTPException(status_code=400, detail="identity is required")
        
        # Import LiveKit AccessToken
        from livekit.api import AccessToken
        from livekit.api import VideoGrants
        
        # Create token
        token = AccessToken(
            api_key=os.getenv('LIVEKIT_API_KEY'),
            api_secret=os.getenv('LIVEKIT_API_SECRET')
        )
        
        # Grant permissions based on role
        if role == 'candidate':
            token.with_grants(
                VideoGrants(
                    room_join=True,
                    room=session_id,
                    can_publish=True,
                    can_subscribe=True,
                    can_publish_data=True
                )
            )
        else:  # HR (viewer)
            token.with_grants(
                VideoGrants(
                    room_join=True,
                    room=session_id,
                    can_publish=False,  # HR only watches
                    can_subscribe=True,
                    can_publish_data=True,
                    room_admin=True
                )
            )
        
        # Set identity
        token.with_identity(identity)
        
        jwt_token = token.to_jwt()
        
        return {
            "token": jwt_token,
            "url": os.getenv('LIVEKIT_URL'),
            "room": session_id,
            "identity": identity,
            "role": role
        }
        
    except Exception as e:
        print(f"LiveKit token generation failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/sessions", response_model=SessionResponse, tags=["Sessions"])
async def create_session(
    request: CreateSessionRequest,
    current_user: User = Depends(require_hr_or_admin)
):
    """
    Create a new interview session.

    This endpoint allows HR users to create new interview sessions for candidates.
    It generates a cryptographically secure session ID and invite token, then stores the session data in the database.
    """
    # Generate a cryptographically secure session ID and invite token
    session_id = secrets.token_urlsafe(16)
    invite_token = secrets.token_urlsafe(24)

    # Store session in database if available, otherwise fall back to in-memory
    if db_manager:
        try:
            # Ensure tables exist
            await db_manager.initialize_tables()
            await db_manager.create_session(
                session_id=session_id,
                invite_token=invite_token,
                candidate_name=request.candidate_name,
                hr_user_id=request.hr_user_id,
                scheduled_time=request.scheduled_time,
                duration_minutes=request.duration_minutes,
                metadata=request.metadata,
            )
            logger.info(f"Created session {session_id} in database for candidate {request.candidate_name} by {current_user.id}")
            
            # Publish session creation event to Redis for signaling server
            if redis_client:
                try:
                    session_data = {
                        "session_id": session_id,
                        "invite_token": invite_token,
                        "candidate_name": request.candidate_name,
                        "hr_user_id": request.hr_user_id,
                        "status": "scheduled",
                        "created_at": datetime.now(timezone.utc).isoformat(),
                    }
                    await redis_client.publish("session_created", json.dumps(session_data))
                    logger.info(f"Published session creation event to Redis for session {session_id}")
                except Exception as e:
                    logger.error(f"Failed to publish session event to Redis: {e}")
        except Exception as e:
            logger.error(f"CRITICAL: Failed to create session in database: {e}")
            logger.error("FALLING BACK TO IN-MEMORY STORAGE - DATA WILL BE LOST ON RESTART")
            # Fall back to in-memory
            _sessions[session_id] = {
                "session_id": session_id,
                "candidate_name": request.candidate_name,
                "hr_user_id": request.hr_user_id,
                "status": "scheduled",
                "created_at": datetime.now(timezone.utc).isoformat(),
                "scheduled_time": request.scheduled_time.isoformat() if request.scheduled_time else None,
                "duration_minutes": request.duration_minutes,
                "metadata": request.metadata,
                "invite_token": invite_token,
            }
    else:
        # In-memory fallback
        _sessions[session_id] = {
            "session_id": session_id,
            "candidate_name": request.candidate_name,
            "hr_user_id": request.hr_user_id,
            "status": "scheduled",
            "created_at": datetime.now(timezone.utc).isoformat(),
            "scheduled_time": request.scheduled_time.isoformat() if request.scheduled_time else None,
            "duration_minutes": request.duration_minutes,
            "metadata": request.metadata,
            "invite_token": invite_token,
        }

    session = {
        "session_id": session_id,
        "candidate_name": request.candidate_name,
        "hr_user_id": request.hr_user_id,
        "status": "scheduled",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "scheduled_time": request.scheduled_time.isoformat() if request.scheduled_time else None,
        "duration_minutes": request.duration_minutes,
        "metadata": request.metadata,
        "invite_token": invite_token,
    }

    return SessionResponse(**session)


@app.get("/sessions/{session_id}", response_model=SessionResponse, tags=["Sessions"])
async def get_session(
    session_id: str,
    current_user: User = Depends(require_hr_or_admin)
):
    """
    Get session details by ID.

    This endpoint allows HR users to retrieve details of a specific session.
    """
    # Check database first
    if db_manager:
        try:
            session = await db_manager.get_session_by_id(session_id)
            if session:
                logger.info(f"Retrieved session {session_id} from database by {current_user.id}")
                return SessionResponse(**session)
        except Exception as e:
            logger.error(f"CRITICAL: Database lookup failed for session validation: {e}")
            logger.error("FALLING BACK TO IN-MEMORY STORAGE - DATA MAY BE INCONSISTENT")
    
    # Fall back to in-memory storage
    session = _sessions.get(session_id)
    if session is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Session not found"
        )

    logger.info(f"Retrieved session {session_id} from memory by {current_user.id}")

    return SessionResponse(**session)


@app.get("/sessions", response_model=List[SessionResponse], tags=["Sessions"])
async def list_sessions(
    hr_user_id: Optional[str] = None,
    status: Optional[str] = None,
    current_user: User = Depends(require_hr_or_admin)
):
    """
    List all sessions, optionally filtered by HR user ID or status.

    This endpoint allows HR users to list all sessions they have access to.
    """
    # Check database first
    if db_manager:
        try:
            sessions = await db_manager.list_sessions(hr_user_id=hr_user_id)
            # Apply status filter
            if status:
                sessions = [s for s in sessions if s["status"] == status]
            logger.info(f"Listed {len(sessions)} sessions from database for {current_user.id}")
            return [SessionResponse(**s) for s in sessions]
        except Exception as e:
            logger.error(f"CRITICAL: Database lookup failed for session validation: {e}")
            logger.error("FALLING BACK TO IN-MEMORY STORAGE - DATA MAY BE INCONSISTENT")
    
    # Fall back to in-memory storage
    sessions = list(_sessions.values())

    # Apply filters
    if hr_user_id:
        sessions = [s for s in sessions if s["hr_user_id"] == hr_user_id]
    if status:
        sessions = [s for s in sessions if s["status"] == status]

    logger.info(f"Listed {len(sessions)} sessions from memory for {current_user.id}")

    return [SessionResponse(**s) for s in sessions]


@app.patch("/sessions/{session_id}/status", tags=["Sessions"])
async def update_session_status(
    session_id: str,
    new_status: str,
    current_user: User = Depends(require_hr_or_admin)
):
    """
    Update session status.

    This endpoint allows HR users to update the status of a session
    (e.g., from 'scheduled' to 'in_progress' to 'completed').
    """
    valid_statuses = ["scheduled", "in_progress", "completed", "cancelled"]
    if new_status not in valid_statuses:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid status. Must be one of: {', '.join(valid_statuses)}"
        )

    # Update in database if available
    if db_manager:
        try:
            await db_manager.update_session_status(session_id, new_status)
            logger.info(f"Updated session {session_id} status to {new_status} in database by {current_user.id}")
            
            # Broadcast status update via WebSocket
            await manager.broadcast({
                "type": "session_update",
                "session_id": session_id,
                "status": new_status,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            })
            
            return {"status": "success", "session_id": session_id, "new_status": new_status}
        except Exception as e:
            logger.error(f"CRITICAL: Database update failed for session status: {e}")
            logger.error("FALLING BACK TO IN-MEMORY STORAGE - DATA MAY BE INCONSISTENT")
    
    # Fall back to in-memory storage
    session = _sessions.get(session_id)
    if session is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Session not found"
        )

    session["status"] = new_status
    _sessions[session_id] = session

    logger.info(f"Updated session {session_id} status to {new_status} in memory by {current_user.id}")

    return {"status": "success", "session_id": session_id, "new_status": new_status}


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """
    WebSocket endpoint for real-time HR dashboard updates.

    Authentication is done via JWT token in first message (not query parameter for security).
    Supports session status updates, agent heartbeats, and candidate join events.
    """
    user_id = None
    try:
        # Accept the WebSocket connection first
        await websocket.accept()

        # Wait for authentication message
        auth_message = await websocket.receive_json()

        if auth_message.get("type") != "auth":
            await websocket.close(code=1002, reason="First message must be auth")
            return

        token = auth_message.get("token")
        if not token:
            await websocket.close(code=1002, reason="Token required")
            return

        # Validate JWT token
        try:
            from packages.common.auth import decode_token
            payload = decode_token(token)
            user_id = payload.sub
            user_role = payload.role

            if not user_id:
                await websocket.close(code=100, reason="Invalid token")
                return

        except Exception as e:
            logger.warning(f"WebSocket authentication failed: {e}")
            await websocket.close(code=1008, reason="Authentication failed")
            return

        # Only HR and admin users can connect
        if user_role not in ["hr", "admin"]:
            await websocket.close(code=1003, reason="Forbidden")
            return

        # Register connection (websocket already accepted)
        manager.active_connections[user_id] = websocket
        logger.info(f"WebSocket connected for user {user_id}")
        
        # Send initial connection confirmation
        await websocket.send_json({
            "type": "connected",
            "user_id": user_id,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        })
        
        # Keep connection alive and handle incoming messages
        try:
            while True:
                data = await websocket.receive_json()
                logger.info(f"Received WebSocket message from {user_id}: {data}")
                
                # Handle different message types
                message_type = data.get("type")
                
                if message_type == "ping":
                    await websocket.send_json({
                        "type": "pong",
                        "timestamp": datetime.now(timezone.utc).isoformat(),
                    })
                elif message_type == "subscribe":
                    # Subscribe to specific session updates
                    session_id = data.get("session_id")
                    if session_id:
                        await websocket.send_json({
                            "type": "subscribed",
                            "session_id": session_id,
                            "timestamp": datetime.now(timezone.utc).isoformat(),
                        })
                else:
                    logger.warning(f"Unknown WebSocket message type: {message_type}")
                    
        except WebSocketDisconnect:
            manager.disconnect(user_id)
            logger.info(f"WebSocket disconnected for user {user_id}")
            
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        if user_id:
            manager.disconnect(user_id)


@app.post("/verdict", response_model=VerdictResponse, tags=["Verdict"])
async def generate_verdict(
    request: VerdictRequest,
    current_user: User = Depends(require_service_or_admin)
):
    """
    Generate authenticity verdict from agent results.

    Uses Bayesian fusion to combine agent results and generate a verdict
    with trust score, evidence, and reasoning.
    """
    try:
        # Use session-specific engine to avoid race conditions
        session_id = request.metadata.get("session_id") if hasattr(request, 'metadata') and request.metadata else None
        engine = get_bayesian_engine(session_id)
        generator = get_verdict_generator(session_id)

        # Update priors if provided (session-specific)
        if request.priors:
            engine.update_priors(
                request.priors.alpha, request.priors.beta, request.priors.base_reliability
            )

        # Update weights if provided (session-specific)
        if request.weights:
            engine.set_agent_weights(request.weights)

        # Convert request to AgentResult objects
        agent_results = [
            AgentResult(
                agent_id=r.agent_id,
                status=AgentStatus(r.status),
                score=r.score,
                confidence=r.confidence,
                data=r.data,
                metadata=r.metadata,
            )
            for r in request.agent_results
        ]

        # Generate verdict
        verdict = generator.generate_verdict(agent_results, request.history)

        # Convert evidence to dict
        evidence_dicts = [
            {
                "agent_id": e.agent_id,
                "score": e.score,
                "confidence": e.confidence,
                "weight": e.weight,
                "contribution": e.contribution,
                "details": e.details,
            }
            for e in verdict.evidence
        ]

        # Build response
        response = VerdictResponse(
            status=verdict.status.value,
            trust_score=verdict.trust_score,
            confidence=verdict.confidence,
            reasoning=verdict.reasoning,
            evidence_count=len(verdict.evidence),
            has_anomaly=verdict.anomaly is not None,
            has_trend=verdict.trend is not None,
            generated_at=verdict.generated_at.isoformat(),
            evidence=evidence_dicts,
            anomaly=verdict.anomaly,
            trend=verdict.trend,
            metadata=verdict.metadata,
        )

        logger.info(f"Generated verdict: {verdict.status.value} (trust={verdict.trust_score:.2f})")

        return response

    except ValueError as e:
        logger.error(f"Validation error: {e}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error generating verdict: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@app.post("/recommendations", response_model=RecommendationResponse, tags=["Recommendations"])
async def generate_recommendations(
    request: VerdictRequest,
    current_user: User = Depends(require_hr_or_admin)
):
    """
    Generate recommendations based on agent results.

    Provides actionable recommendations including suggested questions,
    flags, and interview flow guidance.
    """
    try:
        # Use session-specific engine to avoid race conditions
        session_id = request.metadata.get("session_id") if hasattr(request, 'metadata') and request.metadata else None
        engine = get_bayesian_engine(session_id)
        generator = get_verdict_generator(session_id)
        rec_engine = get_recommendation_engine()

        # Update priors if provided (session-specific)
        if request.priors:
            engine.update_priors(
                request.priors.alpha, request.priors.beta, request.priors.base_reliability
            )

        # Update weights if provided (session-specific)
        if request.weights:
            engine.set_agent_weights(request.weights)

        # Convert request to AgentResult objects
        agent_results = [
            AgentResult(
                agent_id=r.agent_id,
                status=AgentStatus(r.status),
                score=r.score,
                confidence=r.confidence,
                data=r.data,
                metadata=r.metadata,
            )
            for r in request.agent_results
        ]

        # Generate verdict first
        verdict = generator.generate_verdict(agent_results, request.history)

        # Generate recommendations
        report = rec_engine.generate_recommendations(verdict)

        # Convert recommendations to dict
        recommendation_dicts = [
            {
                "type": r.type.value,
                "priority": r.priority.value,
                "title": r.title,
                "description": r.description,
                "context": r.context,
                "suggested_questions": r.suggested_questions,
                "metadata": r.metadata,
            }
            for r in report.recommendations
        ]

        # Build response
        response = RecommendationResponse(
            verdict_status=report.verdict_status.value,
            trust_score=report.trust_score,
            risk_level=report.risk_level,
            summary=report.summary,
            recommendations=recommendation_dicts,
            suggested_interview_flow=report.suggested_interview_flow,
            metadata=report.metadata,
        )

        logger.info(
            f"Generated {len(report.recommendations)} recommendations for {report.verdict_status.value}"
        )

        return response

    except ValueError as e:
        logger.error(f"Validation error: {e}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error generating recommendations: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@app.post("/analyze", tags=["Analysis"])
async def full_analysis(
    request: VerdictRequest,
    current_user: User = Depends(require_service_or_admin)
):
    """
    Perform full analysis: verdict + recommendations.

    Returns both verdict and recommendations in a single response.
    """
    try:
        # Use session-specific engine to avoid race conditions
        session_id = request.metadata.get("session_id") if hasattr(request, 'metadata') and request.metadata else None
        engine = get_bayesian_engine(session_id)
        generator = get_verdict_generator(session_id)
        rec_engine = get_recommendation_engine()

        # Update priors if provided (session-specific)
        if request.priors:
            engine.update_priors(
                request.priors.alpha, request.priors.beta, request.priors.base_reliability
            )

        # Update weights if provided (session-specific)
        if request.weights:
            engine.set_agent_weights(request.weights)

        # Convert request to AgentResult objects
        agent_results = [
            AgentResult(
                agent_id=r.agent_id,
                status=AgentStatus(r.status),
                score=r.score,
                confidence=r.confidence,
                data=r.data,
                metadata=r.metadata,
            )
            for r in request.agent_results
        ]

        # Generate verdict
        verdict = generator.generate_verdict(agent_results, request.history)

        # Generate recommendations
        report = rec_engine.generate_recommendations(verdict)

        # Convert evidence to dict
        evidence_dicts = [
            {
                "agent_id": e.agent_id,
                "score": e.score,
                "confidence": e.confidence,
                "weight": e.weight,
                "contribution": e.contribution,
                "details": e.details,
            }
            for e in verdict.evidence
        ]

        # Convert recommendations to dict
        recommendation_dicts = [
            {
                "type": r.type.value,
                "priority": r.priority.value,
                "title": r.title,
                "description": r.description,
                "context": r.context,
                "suggested_questions": r.suggested_questions,
                "metadata": r.metadata,
            }
            for r in report.recommendations
        ]

        return {
            "verdict": {
                "status": verdict.status.value,
                "trust_score": verdict.trust_score,
                "confidence": verdict.confidence,
                "reasoning": verdict.reasoning,
                "evidence_count": len(verdict.evidence),
                "has_anomaly": verdict.anomaly is not None,
                "has_trend": verdict.trend is not None,
                "generated_at": verdict.generated_at.isoformat(),
                "evidence": evidence_dicts,
                "anomaly": verdict.anomaly,
                "trend": verdict.trend,
                "metadata": verdict.metadata,
            },
            "recommendations": {
                "verdict_status": report.verdict_status.value,
                "trust_score": report.trust_score,
                "risk_level": report.risk_level,
                "summary": report.summary,
                "recommendations": recommendation_dicts,
                "suggested_interview_flow": report.suggested_interview_flow,
                "metadata": report.metadata,
            },
        }

    except ValueError as e:
        logger.error(f"Validation error: {e}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error in full analysis: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@app.get("/config/priors", tags=["Configuration"])
async def get_priors(current_user: User = Depends(require_hr_or_admin)):
    """Get current prior parameters"""
    return {
        "alpha": _bayesian_engine.priors.alpha,
        "beta": _bayesian_engine.priors.beta,
        "base_reliability": _bayesian_engine.priors.base_reliability,
    }


@app.post("/config/priors", tags=["Configuration"])
async def update_priors(
    priors: PriorParameters,
    current_user: User = Depends(require_admin)
):
    """Update prior parameters (admin only)"""
    _bayesian_engine.update_priors(priors.alpha, priors.beta, priors.base_reliability)
    logger.info(f"Updated priors by {current_user.id}: {priors}")
    return {"status": "success", "priors": priors}


@app.get("/config/weights", tags=["Configuration"])
async def get_weights(current_user: User = Depends(require_hr_or_admin)):
    """Get current agent weights"""
    return {
        "chronos": _bayesian_engine.weights.chronos,
        "echo": _bayesian_engine.weights.echo,
        "iris": _bayesian_engine.weights.iris,
        "lipsync": _bayesian_engine.weights.lipsync,
        "nova": _bayesian_engine.weights.nova,
    }


@app.post("/config/weights", tags=["Configuration"])
async def update_weights(
    weights: AgentWeights,
    current_user: User = Depends(require_admin)
):
    """Update agent weights (admin only)"""
    _bayesian_engine.set_agent_weights(weights)
    logger.info(f"Updated weights by {current_user.id}: {weights}")
    return {"status": "success", "weights": weights}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8001)
