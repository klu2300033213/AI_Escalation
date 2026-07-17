"""
AI model for frustration and urgency detection
Uses DistilBERT for sentiment + rule-based features for enhanced accuracy
"""
from transformers import AutoTokenizer, AutoModelForSequenceClassification
import torch
import re
from typing import Dict, Any

# ─── Word lists ───────────────────────────────────────────────────────────────
FRUSTRATION_WORDS = {
    "wtf", "hell", "damn", "idiot", "stupid", "useless", "worst",
    "ridiculous", "unacceptable", "pathetic", "terrible", "awful",
    "horrible", "disgusting", "outrageous", "incompetent", "rubbish",
    "nonsense", "disappointed", "disgusted", "furious", "fed up"
}

URGENCY_WORDS = {
    "now", "immediately", "asap", "urgent", "urgently", "critical",
    "emergency", "quickly", "fast", "hurry", "instant", "today",
    "deadline", "right now", "help", "stuck", "broken", "cannot",
    "can't", "unable", "blocked", "locked"
}

EMOTION_MAP = {
    0: "Calm",
    1: "Mild Frustration",
    2: "High Frustration",
}


class FrustrationUrgencyModel:
    def __init__(self):
        self.model_name = "distilbert-base-uncased-finetuned-sst-2-english"
        print(f"[AI Model] Loading {self.model_name}...")
        self.tokenizer = AutoTokenizer.from_pretrained(self.model_name)
        self.model = AutoModelForSequenceClassification.from_pretrained(self.model_name)
        self.model.eval()
        print("[AI Model] Ready!")

    @torch.inference_mode()
    def predict(self, text: str) -> Dict[str, Any]:
        """Return frustration & urgency analysis for a message"""
        # ─── Sentiment via BERT ───────────────────────────────────────────
        tokens = self.tokenizer(text, return_tensors="pt", truncation=True, max_length=512)
        probs = self.model(**tokens).logits.softmax(dim=-1)[0]
        negative_prob = float(probs[0])  # label 0 = NEGATIVE
        positive_prob = float(probs[1])  # label 1 = POSITIVE

        # ─── Rule-based features ──────────────────────────────────────────
        text_lower = text.lower()
        text_alpha = re.sub(r"[^A-Za-z]", "", text)
        
        caps_ratio = sum(1 for c in text if c.isupper()) / max(1, len(text_alpha))
        exclamations = text.count("!")
        question_marks = text.count("?")
        has_profanity = any(word in text_lower for word in FRUSTRATION_WORDS)
        
        urgent_matches = [u for u in URGENCY_WORDS if u in text_lower]
        urgency_hint = len(urgent_matches) > 0
        
        # Repeated chars (e.g., "noooo", "HELPPP")
        repeated_chars = bool(re.search(r'(.)\1{2,}', text_lower))
        
        # ALL CAPS words
        all_caps_words = len([w for w in text.split() if len(w) > 2 and w.isupper()])
        
        # ─── Compute scores ───────────────────────────────────────────────
        frust_score = min(1.0,
            negative_prob * 0.5
            + 0.25 * has_profanity
            + 0.15 * (exclamations >= 2)
            + 0.10 * (caps_ratio > 0.4)
            + 0.10 * repeated_chars
            + 0.05 * (all_caps_words >= 2)
        )

        urg_score = min(1.0,
            0.4 * negative_prob
            + 0.35 * urgency_hint
            + 0.15 * (exclamations >= 3)
            + 0.10 * (caps_ratio > 0.5)
        )

        # ─── Levels ───────────────────────────────────────────────────────
        frust_level = 0 if frust_score < 0.33 else (1 if frust_score < 0.60 else 2)
        urgency = 1 if urg_score > 0.55 else 0

        # ─── Detect emotion label ─────────────────────────────────────────
        if frust_level == 0 and positive_prob > 0.6:
            emotion = "Satisfaction" if "thank" in text_lower else "Calm"
            sentiment = "Positive" if positive_prob > 0.7 else "Neutral"
        elif frust_level == 2:
            if urgency == 1:
                emotion = "Anger"
            else:
                emotion = "Frustration"
            sentiment = "Negative"
        elif frust_level == 1:
            emotion = "Mild Frustration"
            sentiment = "Negative"
        else:
            emotion = "Curious" if question_marks > 0 else "Neutral"
            sentiment = "Neutral"

        return {
            "frustration_level": frust_level,
            "frustration_score": round(frust_score, 3),
            "urgency": urgency,
            "urgency_score": round(urg_score, 3),
            "sentiment": sentiment,
            "emotion": emotion,
            "negative_prob": round(negative_prob, 3),
            "positive_prob": round(positive_prob, 3),
            "features": {
                "caps_ratio": round(caps_ratio, 2),
                "exclamations": exclamations,
                "has_profanity": has_profanity,
                "urgent_words_found": urgent_matches[:5],
                "repeated_chars": repeated_chars,
                "all_caps_words": all_caps_words,
            }
        }


# Singleton model instance
model = FrustrationUrgencyModel()
