"""
Escalation policy engine - decides when and how to escalate
"""
from typing import Dict, Any


def decide_escalation(
    frust_level: int,
    frust_score: float,
    urgency: int,
    urg_score: float,
    sentiment: str = "Neutral",
    emotion: str = "Calm"
) -> Dict[str, Any]:
    """
    Multi-factor escalation decision engine
    Returns escalation decision with reason and priority level
    """
    
    # ─── Critical: Immediate escalation ──────────────────────────────────
    if frust_level == 2 and urgency == 1:
        return {
            "escalate": True,
            "escalation_priority": "CRITICAL",
            "reason": "High frustration combined with urgent request",
            "recommended_action": "Immediately assign senior human agent",
            "confidence": round(min(1.0, (frust_score + urg_score) / 2 + 0.2), 2),
        }

    # ─── High: Escalate ──────────────────────────────────────────────────
    if frust_level == 2:
        return {
            "escalate": True,
            "escalation_priority": "HIGH",
            "reason": "Customer showing high frustration",
            "recommended_action": "Assign experienced human agent promptly",
            "confidence": round(frust_score, 2),
        }

    if urgency == 1 and frust_level >= 1:
        return {
            "escalate": True,
            "escalation_priority": "HIGH",
            "reason": "Urgent issue with elevated frustration",
            "recommended_action": "Prioritize and assign to available agent",
            "confidence": round((frust_score + urg_score) / 2, 2),
        }

    # ─── Medium: Monitor ─────────────────────────────────────────────────
    if frust_level == 1 or (urgency == 1 and frust_level == 0):
        return {
            "escalate": False,
            "escalation_priority": "MEDIUM",
            "reason": "Mild frustration detected - monitoring",
            "recommended_action": "Chatbot should show empathy and offer quick resolution",
            "confidence": round(frust_score, 2),
        }

    # ─── Low: Normal handling ─────────────────────────────────────────────
    return {
        "escalate": False,
        "escalation_priority": "LOW",
        "reason": "Customer appears calm, standard handling",
        "recommended_action": "Continue automated support",
        "confidence": round(1.0 - frust_score, 2),
    }


def get_emotion_badge(emotion: str) -> Dict[str, str]:
    """Return badge color and icon for emotion display"""
    emotion_map = {
        "Anger": {"color": "#ff4444", "icon": "😠", "bg": "rgba(255,68,68,0.2)"},
        "Frustration": {"color": "#ff6b35", "icon": "😤", "bg": "rgba(255,107,53,0.2)"},
        "High Frustration": {"color": "#ff4444", "icon": "😡", "bg": "rgba(255,68,68,0.2)"},
        "Mild Frustration": {"color": "#ffa500", "icon": "😟", "bg": "rgba(255,165,0,0.2)"},
        "Anxiety": {"color": "#ffcc00", "icon": "😰", "bg": "rgba(255,204,0,0.2)"},
        "Urgency": {"color": "#ff6b6b", "icon": "🚨", "bg": "rgba(255,107,107,0.2)"},
        "Calm": {"color": "#00d4aa", "icon": "😊", "bg": "rgba(0,212,170,0.2)"},
        "Satisfaction": {"color": "#00d4aa", "icon": "😄", "bg": "rgba(0,212,170,0.2)"},
        "Gratitude": {"color": "#7ed321", "icon": "🙏", "bg": "rgba(126,211,33,0.2)"},
        "Joy": {"color": "#7ed321", "icon": "😊", "bg": "rgba(126,211,33,0.2)"},
        "Curiosity": {"color": "#4a9eff", "icon": "🤔", "bg": "rgba(74,158,255,0.2)"},
        "Neutral": {"color": "#8892b0", "icon": "😐", "bg": "rgba(136,146,176,0.2)"},
    }
    return emotion_map.get(emotion, emotion_map["Neutral"])
