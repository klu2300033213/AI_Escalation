"""
Main FastAPI Application - AI Escalation System
Multi-role: customer / agent / admin
"""
from fastapi import FastAPI, HTTPException, Depends, WebSocket, WebSocketDisconnect, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordRequestForm
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel
from typing import Optional, List
import os
import json
from datetime import datetime

# Local imports
from api.model import model
from api.policy import decide_escalation, get_emotion_badge
from api.auth import (
    authenticate_user, create_access_token,
    require_admin, require_agent_or_admin, require_auth, get_current_user,
    create_user, get_user_by_username, get_user_by_email, get_all_users
)
from api import database as db
from api.websocket_manager import manager

# ─── App setup ───────────────────────────────────────────────────────────────
app = FastAPI(
    title="AI Frustration & Urgency Detection System",
    description="AI-Powered escalation detection for intelligent customer support",
    version="2.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
async def startup_event():
    db.init_database()
    print("[System] Database initialized with sample data")


# ─── Pydantic Models ─────────────────────────────────────────────────────────
class Message(BaseModel):
    text: str

class AnalyzeRequest(BaseModel):
    text: str
    conversation_id: Optional[str] = None
    customer_name: Optional[str] = "Guest"
    category: Optional[str] = "General"

class ConversationCreate(BaseModel):
    customer_name: str
    category: Optional[str] = "General"

class StatusUpdate(BaseModel):
    status: str
    agent_name: Optional[str] = None

class RegisterRequest(BaseModel):
    username: str
    password: str
    full_name: str
    email: str
    role: str  # "customer" or "agent"

class LoginRequest(BaseModel):
    username: str
    password: str

class AgentReplyRequest(BaseModel):
    conversation_id: str
    text: str


# ─── Routes ──────────────────────────────────────────────────────────────────

@app.get("/")
async def root():
    index_path = os.path.join(FRONTEND_DIR, "index.html")
    if os.path.exists(index_path):
        return FileResponse(index_path)
    return {"message": "AI Escalation System v2.0 is running", "status": "healthy"}


@app.get("/api/health")
async def health():
    return {
        "status": "healthy",
        "model": "DistilBERT SST-2",
        "version": "2.0.0",
        "timestamp": datetime.utcnow().isoformat()
    }


# ─── Auth ────────────────────────────────────────────────────────────────────

@app.post("/api/login")
async def login(form_data: OAuth2PasswordRequestForm = Depends()):
    user = authenticate_user(form_data.username, form_data.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    token = create_access_token(data={
        "sub": user["username"],
        "role": user["role"],
        "full_name": user["full_name"],
        "email": user["email"],
        "user_id": user.get("id", "")
    })
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": {
            "id": user.get("id", ""),
            "username": user["username"],
            "role": user["role"],
            "full_name": user["full_name"],
            "email": user["email"]
        }
    }


@app.post("/api/login/json")
async def login_json(payload: LoginRequest):
    """JSON-based login endpoint"""
    user = authenticate_user(payload.username, payload.password)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid username or password")
    token = create_access_token(data={
        "sub": user["username"],
        "role": user["role"],
        "full_name": user["full_name"],
        "email": user["email"],
        "user_id": user.get("id", "")
    })
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": {
            "id": user.get("id", ""),
            "username": user["username"],
            "role": user["role"],
            "full_name": user["full_name"],
            "email": user["email"]
        }
    }


@app.post("/api/register")
async def register(payload: RegisterRequest):
    """Register a new customer or agent account"""
    # Validate role
    if payload.role not in ("customer", "agent"):
        raise HTTPException(status_code=400, detail="Role must be 'customer' or 'agent'")

    # Validate username length
    if len(payload.username.strip()) < 3:
        raise HTTPException(status_code=400, detail="Username must be at least 3 characters")

    # Validate password length
    if len(payload.password) < 6:
        raise HTTPException(status_code=400, detail="Password must be at least 6 characters")

    # Check duplicate username
    if get_user_by_username(payload.username):
        raise HTTPException(status_code=409, detail="Username already taken")

    # Check duplicate email
    if get_user_by_email(payload.email):
        raise HTTPException(status_code=409, detail="Email already registered")

    # Create user
    user = create_user(
        username=payload.username,
        password=payload.password,
        full_name=payload.full_name,
        email=payload.email,
        role=payload.role
    )

    # Auto-login: return token
    token = create_access_token(data={
        "sub": user["username"],
        "role": user["role"],
        "full_name": user["full_name"],
        "email": user["email"],
        "user_id": user["id"]
    })
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": {
            "id": user["id"],
            "username": user["username"],
            "role": user["role"],
            "full_name": user["full_name"],
            "email": user["email"]
        },
        "message": f"Account created successfully! Welcome, {user['full_name']}."
    }


@app.get("/api/me")
async def get_me(user=Depends(require_auth)):
    """Get current logged-in user info"""
    return {
        "username": user.get("sub"),
        "role": user.get("role"),
        "full_name": user.get("full_name"),
        "email": user.get("email"),
        "user_id": user.get("user_id", "")
    }


# ─── Analysis ────────────────────────────────────────────────────────────────

@app.post("/api/analyze")
async def analyze(req: AnalyzeRequest):
    result = model.predict(req.text)
    decision = decide_escalation(
        result["frustration_level"],
        result["frustration_score"],
        result["urgency"],
        result["urgency_score"],
        result.get("sentiment", "Neutral"),
        result.get("emotion", "Neutral")
    )
    badge = get_emotion_badge(result.get("emotion", "Neutral"))

    if req.conversation_id:
        message = {
            "sender": "Customer",
            "text": req.text,
            "sentiment": result.get("sentiment", "Neutral"),
            "emotion": result.get("emotion", "Neutral"),
            "frustration_level": ["Low", "Medium", "High"][result["frustration_level"]],
            "urgency": "Urgent" if result["urgency"] == 1 else "Normal",
            "escalated": decision["escalate"],
            "ai_analysis": {**result, **decision},
        }
        conv = db.add_message(req.conversation_id, message)

        if decision["escalate"] and conv:
            db.update_conversation_status(req.conversation_id, "Escalated")

        await manager.broadcast_to_admins({
            "type": "new_message",
            "conversation_id": req.conversation_id,
            "message": message,
            "decision": decision,
        })

    return {
        **result,
        **decision,
        "emotion_badge": badge,
        "frustration_label": ["Low", "Medium", "High"][result["frustration_level"]],
        "urgency_label": "Urgent" if result["urgency"] == 1 else "Normal",
        "timestamp": datetime.utcnow().isoformat(),
    }


@app.post("/api/analyze/quick")
async def quick_analyze(msg: Message):
    result = model.predict(msg.text)
    decision = decide_escalation(
        result["frustration_level"],
        result["frustration_score"],
        result["urgency"],
        result["urgency_score"],
    )
    badge = get_emotion_badge(result.get("emotion", "Neutral"))
    return {
        **result,
        **decision,
        "emotion_badge": badge,
        "frustration_label": ["Low", "Medium", "High"][result["frustration_level"]],
        "urgency_label": "Urgent" if result["urgency"] == 1 else "Normal",
    }


# ─── Conversations ────────────────────────────────────────────────────────────

@app.get("/api/conversations")
async def get_conversations(
    status: Optional[str] = None,
    category: Optional[str] = None,
    limit: int = 50,
    user=Depends(get_current_user)
):
    convs = db.get_all_conversations()
    if status:
        convs = [c for c in convs if c.get("status") == status]
    if category:
        convs = [c for c in convs if c.get("category") == category]
    return convs[-limit:][::-1]


@app.get("/api/conversations/{conv_id}")
async def get_conversation(conv_id: str):
    conv = db.get_conversation(conv_id)
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return conv


@app.post("/api/conversations")
async def create_conversation(payload: ConversationCreate):
    return db.create_conversation(payload.customer_name, payload.category)


@app.patch("/api/conversations/{conv_id}/status")
async def update_status(conv_id: str, payload: StatusUpdate, user=Depends(require_agent_or_admin)):
    conv = db.update_conversation_status(conv_id, payload.status, payload.agent_name)
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")
    await manager.broadcast_to_admins({
        "type": "status_update",
        "conversation_id": conv_id,
        "status": payload.status,
    })
    return conv


# ─── Agent Workspace ─────────────────────────────────────────────────────────

@app.get("/api/agent/queue")
async def agent_queue(user=Depends(require_agent_or_admin)):
    """Get escalated conversations waiting for agent"""
    convs = db.get_all_conversations()
    queue = [c for c in convs if c.get("status") in ("Escalated", "Active")]
    return sorted(queue, key=lambda x: x.get("created_at", ""), reverse=True)


@app.post("/api/agent/claim/{conv_id}")
async def claim_conversation(conv_id: str, user=Depends(require_agent_or_admin)):
    """Agent claims a conversation"""
    agent_name = user.get("full_name", user.get("sub", "Agent"))
    conv = db.update_conversation_status(conv_id, "Active", agent_name)
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")
    await manager.broadcast_to_admins({
        "type": "agent_claimed",
        "conversation_id": conv_id,
        "agent": agent_name,
    })
    return {"success": True, "conversation": conv}


@app.post("/api/agent/reply")
async def agent_reply(payload: AgentReplyRequest, user=Depends(require_agent_or_admin)):
    """Agent sends a reply to a customer conversation"""
    agent_name = user.get("full_name", user.get("sub", "Agent"))
    message = {
        "sender": "Agent",
        "text": payload.text,
        "agent_name": agent_name,
        "sentiment": "Neutral",
        "emotion": "Calm",
        "frustration_level": "Low",
        "urgency": "Normal",
        "escalated": False,
        "timestamp": datetime.utcnow().isoformat(),
    }
    conv = db.add_message(payload.conversation_id, message)
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")

    await manager.broadcast_to_admins({
        "type": "agent_reply",
        "conversation_id": payload.conversation_id,
        "message": message,
    })
    return {"success": True, "message": message}


@app.post("/api/agent/resolve/{conv_id}")
async def resolve_conversation(conv_id: str, user=Depends(require_agent_or_admin)):
    """Mark a conversation as resolved"""
    agent_name = user.get("full_name", user.get("sub", "Agent"))
    conv = db.update_conversation_status(conv_id, "Resolved", agent_name)
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")
    await manager.broadcast_to_admins({
        "type": "resolved",
        "conversation_id": conv_id,
        "agent": agent_name,
    })
    return {"success": True, "conversation": conv}


# ─── Admin / Stats ────────────────────────────────────────────────────────────

@app.get("/api/stats")
async def get_stats(user=Depends(require_admin)):
    return db.get_stats()


@app.get("/api/agents")
async def get_agents(user=Depends(require_admin)):
    return db.get_agent_stats()


@app.get("/api/admin/overview")
async def admin_overview(user=Depends(require_admin)):
    stats = db.get_stats()
    agents = db.get_agent_stats()
    convs = db.get_all_conversations()

    categories = {}
    emotion_counts = {}
    daily_trend = {}

    for conv in convs:
        cat = conv.get("category", "General")
        categories[cat] = categories.get(cat, 0) + 1
        for msg in conv.get("messages", []):
            emotion = msg.get("emotion", "Neutral")
            emotion_counts[emotion] = emotion_counts.get(emotion, 0) + 1
            ts = msg.get("timestamp", "")
            if ts:
                day = ts[:10]
                daily_trend[day] = daily_trend.get(day, 0) + 1

    return {
        "stats": stats,
        "agents": agents,
        "categories": categories,
        "emotion_distribution": emotion_counts,
        "daily_trend": dict(sorted(daily_trend.items())[-7:]),
    }


@app.get("/api/admin/users")
async def admin_list_users(user=Depends(require_admin)):
    """Admin: list all registered users"""
    users = get_all_users()
    # Strip password hashes
    return [
        {k: v for k, v in u.items() if k != "password_hash"}
        for u in users
    ]


# ─── WebSocket ────────────────────────────────────────────────────────────────

@app.websocket("/ws/admin")
async def admin_websocket(websocket: WebSocket):
    await manager.connect(websocket, is_admin=True)
    try:
        await websocket.send_json({
            "type": "connected",
            "message": "Admin WebSocket connected",
            "stats": db.get_stats()
        })
        while True:
            data = await websocket.receive_text()
            msg = json.loads(data)
            if msg.get("type") == "ping":
                await websocket.send_json({"type": "pong"})
    except WebSocketDisconnect:
        manager.disconnect(websocket)


@app.websocket("/ws/chat/{conv_id}")
async def chat_websocket(websocket: WebSocket, conv_id: str):
    await manager.connect(websocket)
    try:
        await websocket.send_json({
            "type": "connected",
            "conversation_id": conv_id,
            "message": "Chat connected"
        })
        while True:
            data = await websocket.receive_text()
            msg = json.loads(data)
            if msg.get("type") == "message":
                text = msg.get("text", "")
                result = model.predict(text)
                decision = decide_escalation(
                    result["frustration_level"],
                    result["frustration_score"],
                    result["urgency"],
                    result["urgency_score"],
                )
                await websocket.send_json({
                    "type": "analysis",
                    "result": result,
                    "decision": decision,
                })
    except WebSocketDisconnect:
        manager.disconnect(websocket)


# ─── Serve static files & frontend pages ─────────────────────────────────────
FRONTEND_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "frontend")
if os.path.exists(FRONTEND_DIR):
    app.mount("/static", StaticFiles(directory=os.path.join(FRONTEND_DIR, "static")), name="static")

    @app.get("/chat", response_class=FileResponse)
    async def chat_page():
        return FileResponse(os.path.join(FRONTEND_DIR, "chat.html"))

    @app.get("/admin", response_class=FileResponse)
    async def admin_page():
        return FileResponse(os.path.join(FRONTEND_DIR, "admin.html"))

    @app.get("/analytics", response_class=FileResponse)
    async def analytics_page():
        return FileResponse(os.path.join(FRONTEND_DIR, "analytics.html"))

    @app.get("/demo", response_class=FileResponse)
    async def demo_page():
        return FileResponse(os.path.join(FRONTEND_DIR, "demo.html"))

    @app.get("/login", response_class=FileResponse)
    async def login_page():
        return FileResponse(os.path.join(FRONTEND_DIR, "login.html"))

    @app.get("/signup", response_class=FileResponse)
    async def signup_page():
        return FileResponse(os.path.join(FRONTEND_DIR, "signup.html"))

    @app.get("/agent", response_class=FileResponse)
    async def agent_page():
        return FileResponse(os.path.join(FRONTEND_DIR, "agent.html"))

    @app.get("/{full_path:path}", response_class=FileResponse)
    async def serve_frontend(full_path: str):
        return FileResponse(os.path.join(FRONTEND_DIR, "index.html"))
