"""
Database module - JSON-based persistence for conversations, metrics, and agents
"""
import json
import os
import uuid
from datetime import datetime
from typing import List, Optional, Dict, Any

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")
os.makedirs(DATA_DIR, exist_ok=True)

CONVERSATIONS_FILE = os.path.join(DATA_DIR, "conversations.json")
AGENTS_FILE = os.path.join(DATA_DIR, "agents.json")
METRICS_FILE = os.path.join(DATA_DIR, "metrics.json")

# ─── Sample dataset from PPT ───────────────────────────────────────────────────
SAMPLE_CONVERSATIONS = [
    {"conversation_id": "C001", "customer_name": "Priya Sharma", "agent_name": "Ravi Kumar", "messages": [
        {"id": "M001", "sender": "Customer", "text": "This is the third time I'm contacting support! My issue is still not resolved!", "sentiment": "Negative", "emotion": "Frustration", "frustration_level": "High", "urgency": "Normal", "escalated": True, "timestamp": "2024-01-15T09:00:00"},
        {"id": "M002", "sender": "Agent", "text": "I'm really sorry for the inconvenience. Let me check this for you immediately.", "sentiment": "Neutral", "emotion": "Calm", "frustration_level": "Low", "urgency": "Normal", "escalated": False, "timestamp": "2024-01-15T09:01:00"},
    ], "status": "Escalated", "created_at": "2024-01-15T09:00:00", "category": "Billing"},
    {"conversation_id": "C002", "customer_name": "Arun Mehta", "agent_name": "Sneha Patel", "messages": [
        {"id": "M001", "sender": "Customer", "text": "I've been waiting for 2 hours, this is unacceptable!", "sentiment": "Negative", "emotion": "Anger", "frustration_level": "High", "urgency": "Urgent", "escalated": True, "timestamp": "2024-01-15T10:00:00"},
        {"id": "M002", "sender": "Agent", "text": "I apologize for the delay, I will escalate this right away.", "sentiment": "Neutral", "emotion": "Calm", "frustration_level": "Low", "urgency": "Urgent", "escalated": False, "timestamp": "2024-01-15T10:02:00"},
    ], "status": "Resolved", "created_at": "2024-01-15T10:00:00", "category": "Technical"},
    {"conversation_id": "C003", "customer_name": "Deepa Nair", "agent_name": None, "messages": [
        {"id": "M001", "sender": "Customer", "text": "Could you please tell me when my order arrives?", "sentiment": "Neutral", "emotion": "Curiosity", "frustration_level": "Low", "urgency": "Normal", "escalated": False, "timestamp": "2024-01-15T11:00:00"},
    ], "status": "Active", "created_at": "2024-01-15T11:00:00", "category": "Order"},
    {"conversation_id": "C004", "customer_name": "Vikram Singh", "agent_name": "Mohan Das", "messages": [
        {"id": "M001", "sender": "Customer", "text": "My internet has been down for 3 days! This is completely unacceptable!", "sentiment": "Negative", "emotion": "Frustration", "frustration_level": "High", "urgency": "Critical", "escalated": True, "timestamp": "2024-01-15T12:00:00"},
    ], "status": "Escalated", "created_at": "2024-01-15T12:00:00", "category": "Technical"},
    {"conversation_id": "C005", "customer_name": "Kavya Reddy", "agent_name": "Ravi Kumar", "messages": [
        {"id": "M001", "sender": "Customer", "text": "Thanks for the quick response, much appreciated!", "sentiment": "Positive", "emotion": "Gratitude", "frustration_level": "Low", "urgency": "Normal", "escalated": False, "timestamp": "2024-01-15T13:00:00"},
    ], "status": "Resolved", "created_at": "2024-01-15T13:00:00", "category": "General"},
    {"conversation_id": "C006", "customer_name": "Rahul Gupta", "agent_name": "Sneha Patel", "messages": [
        {"id": "M001", "sender": "Customer", "text": "Why is nobody responding to my query? I've been waiting for hours!", "sentiment": "Negative", "emotion": "Frustration", "frustration_level": "Medium", "urgency": "Urgent", "escalated": True, "timestamp": "2024-01-15T14:00:00"},
    ], "status": "Escalated", "created_at": "2024-01-15T14:00:00", "category": "Support"},
    {"conversation_id": "C007", "customer_name": "Meena Krishnan", "agent_name": "Arjun Nair", "messages": [
        {"id": "M001", "sender": "Customer", "text": "I need this fixed before my meeting starts in an hour. Please hurry!", "sentiment": "Negative", "emotion": "Anxiety", "frustration_level": "Medium", "urgency": "Urgent", "escalated": True, "timestamp": "2024-01-15T15:00:00"},
    ], "status": "Active", "created_at": "2024-01-15T15:00:00", "category": "Technical"},
    {"conversation_id": "C008", "customer_name": "Suresh Pillai", "agent_name": "Mohan Das", "messages": [
        {"id": "M001", "sender": "Customer", "text": "The replacement product arrived damaged again! This is the second time!", "sentiment": "Negative", "emotion": "Frustration", "frustration_level": "High", "urgency": "Normal", "escalated": True, "timestamp": "2024-01-15T16:00:00"},
    ], "status": "Escalated", "created_at": "2024-01-15T16:00:00", "category": "Product"},
    {"conversation_id": "C009", "customer_name": "Ananya Iyer", "agent_name": None, "messages": [
        {"id": "M001", "sender": "Customer", "text": "Hello, just checking on my refund status. Any update?", "sentiment": "Neutral", "emotion": "Calm", "frustration_level": "Low", "urgency": "Normal", "escalated": False, "timestamp": "2024-01-15T17:00:00"},
    ], "status": "Active", "created_at": "2024-01-15T17:00:00", "category": "Billing"},
    {"conversation_id": "C010", "customer_name": "Rajesh Kumar", "agent_name": "Ravi Kumar", "messages": [
        {"id": "M001", "sender": "Customer", "text": "This is ridiculous! I will cancel my subscription if not resolved today!", "sentiment": "Negative", "emotion": "Anger", "frustration_level": "High", "urgency": "Critical", "escalated": True, "timestamp": "2024-01-15T18:00:00"},
    ], "status": "Escalated", "created_at": "2024-01-15T18:00:00", "category": "Billing"},
    {"conversation_id": "C011", "customer_name": "Lakshmi Venkat", "agent_name": "Sneha Patel", "messages": [
        {"id": "M001", "sender": "Customer", "text": "Great service as always, thank you so much!", "sentiment": "Positive", "emotion": "Joy", "frustration_level": "Low", "urgency": "Normal", "escalated": False, "timestamp": "2024-01-16T09:00:00"},
    ], "status": "Resolved", "created_at": "2024-01-16T09:00:00", "category": "General"},
    {"conversation_id": "C012", "customer_name": "Kiran Reddy", "agent_name": "Arjun Nair", "messages": [
        {"id": "M001", "sender": "Customer", "text": "Why does it take so long to get a simple update? This is frustrating!", "sentiment": "Negative", "emotion": "Frustration", "frustration_level": "Medium", "urgency": "Normal", "escalated": True, "timestamp": "2024-01-16T10:00:00"},
    ], "status": "Active", "created_at": "2024-01-16T10:00:00", "category": "Support"},
    {"conversation_id": "C013", "customer_name": "Pooja Desai", "agent_name": "Mohan Das", "messages": [
        {"id": "M001", "sender": "Customer", "text": "Please respond ASAP, my account is locked and I can't access anything!", "sentiment": "Negative", "emotion": "Urgency", "frustration_level": "High", "urgency": "Urgent", "escalated": True, "timestamp": "2024-01-16T11:00:00"},
    ], "status": "Escalated", "created_at": "2024-01-16T11:00:00", "category": "Account"},
    {"conversation_id": "C014", "customer_name": "Arjun Kapoor", "agent_name": "Ravi Kumar", "messages": [
        {"id": "M001", "sender": "Customer", "text": "Thank you for solving my issue so quickly! Excellent support!", "sentiment": "Positive", "emotion": "Gratitude", "frustration_level": "Low", "urgency": "Normal", "escalated": False, "timestamp": "2024-01-16T12:00:00"},
    ], "status": "Resolved", "created_at": "2024-01-16T12:00:00", "category": "General"},
    {"conversation_id": "C015", "customer_name": "Divya Menon", "agent_name": "Sneha Patel", "messages": [
        {"id": "M001", "sender": "Customer", "text": "I have contacted you 5 times already! This is completely unacceptable behavior!", "sentiment": "Negative", "emotion": "Frustration", "frustration_level": "High", "urgency": "Urgent", "escalated": True, "timestamp": "2024-01-16T13:00:00"},
    ], "status": "Escalated", "created_at": "2024-01-16T13:00:00", "category": "Support"},
    {"conversation_id": "C016", "customer_name": "Sanjay Bhatt", "agent_name": None, "messages": [
        {"id": "M001", "sender": "Customer", "text": "Is there an update on my case? I'm getting really frustrated with this delay.", "sentiment": "Negative", "emotion": "Frustration", "frustration_level": "Medium", "urgency": "Normal", "escalated": True, "timestamp": "2024-01-16T14:00:00"},
    ], "status": "Active", "created_at": "2024-01-16T14:00:00", "category": "Billing"},
    {"conversation_id": "C017", "customer_name": "Nisha Sharma", "agent_name": "Arjun Nair", "messages": [
        {"id": "M001", "sender": "Customer", "text": "My payment failed but money got deducted, please fix this fast! I need this resolved NOW!", "sentiment": "Negative", "emotion": "Anxiety", "frustration_level": "High", "urgency": "Urgent", "escalated": True, "timestamp": "2024-01-16T15:00:00"},
    ], "status": "Escalated", "created_at": "2024-01-16T15:00:00", "category": "Billing"},
    {"conversation_id": "C018", "customer_name": "Manish Tiwari", "agent_name": "Ravi Kumar", "messages": [
        {"id": "M001", "sender": "Customer", "text": "Thanks for the update, I'll wait for the resolution. Appreciate the prompt reply.", "sentiment": "Neutral", "emotion": "Calm", "frustration_level": "Low", "urgency": "Normal", "escalated": False, "timestamp": "2024-01-16T16:00:00"},
    ], "status": "Resolved", "created_at": "2024-01-16T16:00:00", "category": "General"},
    {"conversation_id": "C019", "customer_name": "Geeta Pillai", "agent_name": "Mohan Das", "messages": [
        {"id": "M001", "sender": "Customer", "text": "My device is completely broken and the warranty team isn't responding! HELP!", "sentiment": "Negative", "emotion": "Anger", "frustration_level": "High", "urgency": "Critical", "escalated": True, "timestamp": "2024-01-17T09:00:00"},
    ], "status": "Escalated", "created_at": "2024-01-17T09:00:00", "category": "Product"},
    {"conversation_id": "C020", "customer_name": "Rohit Jain", "agent_name": "Sneha Patel", "messages": [
        {"id": "M001", "sender": "Customer", "text": "I'm satisfied with the service provided. Keep it up!", "sentiment": "Positive", "emotion": "Satisfaction", "frustration_level": "Low", "urgency": "Normal", "escalated": False, "timestamp": "2024-01-17T10:00:00"},
    ], "status": "Resolved", "created_at": "2024-01-17T10:00:00", "category": "General"},
]

SAMPLE_AGENTS = [
    {"id": "A001", "name": "Ravi Kumar", "email": "ravi@support.ai", "status": "online", "active_chats": 2, "resolved_today": 8, "avg_rating": 4.7},
    {"id": "A002", "name": "Sneha Patel", "email": "sneha@support.ai", "status": "online", "active_chats": 3, "resolved_today": 12, "avg_rating": 4.5},
    {"id": "A003", "name": "Arjun Nair", "email": "arjun@support.ai", "status": "busy", "active_chats": 5, "resolved_today": 6, "avg_rating": 4.8},
    {"id": "A004", "name": "Mohan Das", "email": "mohan@support.ai", "status": "online", "active_chats": 1, "resolved_today": 15, "avg_rating": 4.3},
    {"id": "A005", "name": "Priya Nair", "email": "priya@support.ai", "status": "offline", "active_chats": 0, "resolved_today": 9, "avg_rating": 4.6},
]


def _load(filepath: str, default) -> Any:
    if os.path.exists(filepath):
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return default


def _save(filepath: str, data: Any):
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2, default=str)


def init_database():
    """Initialize database with sample data if empty"""
    conversations = _load(CONVERSATIONS_FILE, [])
    if not conversations:
        _save(CONVERSATIONS_FILE, SAMPLE_CONVERSATIONS)

    agents = _load(AGENTS_FILE, [])
    if not agents:
        _save(AGENTS_FILE, SAMPLE_AGENTS)

    metrics = _load(METRICS_FILE, {})
    if not metrics:
        _save(METRICS_FILE, {
            "total_analyzed": 247,
            "escalated_today": 18,
            "resolved_today": 52,
            "avg_frustration_score": 0.64,
            "avg_urgency_score": 0.41,
            "satisfaction_rate": 87.3,
        })


# ─── Conversations ──────────────────────────────────────────────────────────────
def get_all_conversations() -> List[dict]:
    return _load(CONVERSATIONS_FILE, [])

def get_conversation(conv_id: str) -> Optional[dict]:
    convs = get_all_conversations()
    return next((c for c in convs if c["conversation_id"] == conv_id), None)

def create_conversation(customer_name: str, category: str = "General") -> dict:
    convs = get_all_conversations()
    new_id = f"C{str(len(convs)+1).zfill(3)}"
    conv = {
        "conversation_id": new_id,
        "customer_name": customer_name,
        "agent_name": None,
        "messages": [],
        "status": "Active",
        "created_at": datetime.utcnow().isoformat(),
        "category": category,
    }
    convs.append(conv)
    _save(CONVERSATIONS_FILE, convs)
    return conv

def add_message(conv_id: str, message: dict) -> Optional[dict]:
    convs = get_all_conversations()
    for conv in convs:
        if conv["conversation_id"] == conv_id:
            if "messages" not in conv:
                conv["messages"] = []
            msg_id = f"M{str(len(conv['messages'])+1).zfill(3)}"
            message["id"] = msg_id
            message["timestamp"] = datetime.utcnow().isoformat()
            conv["messages"].append(message)
            _save(CONVERSATIONS_FILE, convs)
            return conv
    return None

def update_conversation_status(conv_id: str, status: str, agent_name: str = None) -> Optional[dict]:
    convs = get_all_conversations()
    for conv in convs:
        if conv["conversation_id"] == conv_id:
            conv["status"] = status
            if agent_name:
                conv["agent_name"] = agent_name
            _save(CONVERSATIONS_FILE, convs)
            return conv
    return None

def get_stats() -> dict:
    convs = get_all_conversations()
    total = len(convs)
    escalated = sum(1 for c in convs if c.get("status") == "Escalated")
    resolved = sum(1 for c in convs if c.get("status") == "Resolved")
    active = sum(1 for c in convs if c.get("status") == "Active")
    
    metrics = _load(METRICS_FILE, {})
    return {
        "total_conversations": total,
        "escalated": escalated,
        "resolved": resolved,
        "active": active,
        "escalation_rate": round(escalated / total * 100, 1) if total > 0 else 0,
        "resolution_rate": round(resolved / total * 100, 1) if total > 0 else 0,
        **metrics
    }

# ─── Agents ─────────────────────────────────────────────────────────────────────
def get_all_agents() -> List[dict]:
    return _load(AGENTS_FILE, [])

def get_agent_stats() -> dict:
    agents = get_all_agents()
    online = sum(1 for a in agents if a.get("status") == "online")
    busy = sum(1 for a in agents if a.get("status") == "busy")
    return {"total": len(agents), "online": online, "busy": busy, "agents": agents}
