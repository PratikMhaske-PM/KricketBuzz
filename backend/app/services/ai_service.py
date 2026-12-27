import json
import logging
import re
from typing import Any

import httpx

from app.core.config import settings

logger = logging.getLogger(__name__)

GEMINI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/models"

FALLBACK_COMMENTARY_TEMPLATES: dict[str, list[str]] = {
    "0": [
        "Dot ball! {bowler} hits a tight length and {batter} can only defend.",
        "Crisp defense from {batter} back to {bowler}, keeping the dot pressure on.",
    ],
    "1": [
        "Smart single! {batter} works {bowler} into space and rotates the strike.",
        "{batter} tucks {bowler} away for one run to keep the scoreboard ticking.",
    ],
    "2": [
        "Good running! {batter} places {bowler} into the deep for a brisk couple.",
        "Two runs collected cleanly as {batter} pushes {bowler} through the gap.",
    ],
    "3": [
        "Superb hustle between the wickets! {batter} takes three off {bowler}.",
    ],
    "4": [
        "FOUR! {batter} punches {bowler} cleanly across the turf to the boundary.",
        "Cracking shot! {batter} finds the rope for four off {bowler}.",
    ],
    "6": [
        "SIX! Massive strike from {batter}, launching {bowler} into the stands!",
        "Clean swing! {batter} deposits {bowler} way over the boundary for six.",
    ],
    "W": [
        "WICKET! {bowler} strikes as {batter} departs ({wicket_type}) — huge moment!",
        "OUT! Breakthrough for {bowler}; {batter} has to walk ({wicket_type}).",
    ],
    "WIDE": [
        "Wide called — {bowler} drifts outside the line to {batter}, extra run added.",
    ],
    "NO_BALL": [
        "No ball! {bowler} oversteps against {batter}, gifting extras to the batting side.",
    ],
    "BYE": [
        "Byes sneaked past the keeper off {bowler}'s delivery to {batter}.",
    ],
    "LEG_BYE": [
        "Deflected off the pads of {batter} against {bowler} — leg byes taken.",
    ],
}

LOCAL_ABUSE_PATTERNS = [
    r"\b(fuck|shit|bitch|asshole|bastard|idiot|stupid|moron|kill yourself|die|hate|racist|slur|scam|spam|loser|trash|garbage)\b",
    r"(.)\1{6,}",  # excessive repeated character spam
]


class AIService:
    """Isolated async Google Gemini API client with deterministic fallbacks."""

    def __init__(self) -> None:
        self._compiled_abuse = [re.compile(p, re.IGNORECASE) for p in LOCAL_ABUSE_PATTERNS]

    @property
    def is_configured(self) -> bool:
        return bool(settings.GEMINI_API_KEY and settings.GEMINI_API_KEY.strip())

    async def _generate_text(self, prompt: str, temperature: float = 0.4, max_tokens: int = 120) -> str | None:
        if not self.is_configured:
            return None

        url = f"{GEMINI_BASE_URL}/{settings.GEMINI_MODEL}:generateContent"
        headers = {"Content-Type": "application/json"}
        params = {"key": settings.GEMINI_API_KEY}
        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {
                "temperature": temperature,
                "maxOutputTokens": max_tokens,
            },
        }
        try:
            async with httpx.AsyncClient(timeout=settings.GEMINI_TIMEOUT_SECONDS) as client:
                response = await client.post(url, headers=headers, params=params, json=payload)
                response.raise_for_status()
                data = response.json()
                candidates = data.get("candidates") or []
                if not candidates:
                    return None
                parts = candidates[0].get("content", {}).get("parts") or []
                text = " ".join(p.get("text", "") for p in parts).strip()
                return text or None
        except Exception as exc:
            logger.warning("Gemini API call failed, using fallback: %s", exc)
            return None

    def build_fallback_commentary(self, ball_data: dict[str, Any]) -> str:
        if ball_data.get("is_wicket"):
            key = "W"
        elif ball_data.get("extra_type") in ("WIDE", "NO_BALL", "BYE", "LEG_BYE"):
            key = str(ball_data["extra_type"])
        else:
            key = str(ball_data.get("runs_batter", 0))

        templates = FALLBACK_COMMENTARY_TEMPLATES.get(key) or FALLBACK_COMMENTARY_TEMPLATES["0"]
        idx = int(ball_data.get("seq", 0)) % len(templates)
        return templates[idx].format(
            bowler=ball_data.get("bowler_name", "The bowler"),
            batter=ball_data.get("batter_name", "the batter"),
            wicket_type=ball_data.get("wicket_type") or "out",
        )

    async def generate_ball_commentary(self, ball_data: dict[str, Any]) -> tuple[str, str]:
        """
        Generate exactly one punchy line of commentary using ONLY delivery data.
        Returns (commentary_text, source) where source is 'gemini' or 'fallback'.
        """
        fallback = self.build_fallback_commentary(ball_data)
        if not self.is_configured:
            return fallback, "fallback"

        strict_facts = {
            "over": ball_data.get("over_label"),
            "bowler": ball_data.get("bowler_name"),
            "batter": ball_data.get("batter_name"),
            "runs_batter": ball_data.get("runs_batter"),
            "runs_extras": ball_data.get("runs_extras"),
            "runs_total": ball_data.get("runs_total"),
            "extra_type": ball_data.get("extra_type"),
            "is_four": ball_data.get("is_four"),
            "is_six": ball_data.get("is_six"),
            "is_wicket": ball_data.get("is_wicket"),
            "wicket_type": ball_data.get("wicket_type"),
            "score_after": f"{ball_data.get('team_runs_after')}/{ball_data.get('team_wickets_after')}",
        }
        prompt = (
            "You are a crisp cricket TV commentator. Write EXACTLY ONE energetic sentence "
            "(max 22 words) describing ONLY the delivery JSON below. Do not invent fielders, "
            "stadium details, or prior balls not present in the JSON.\n"
            f"Delivery: {json.dumps(strict_facts)}"
        )
        text = await self._generate_text(prompt, temperature=0.5, max_tokens=60)
        if not text:
            return fallback, "fallback"
        single_line = " ".join(text.splitlines()).strip()
        return single_line[:240], "gemini"

    def local_moderate(self, message: str) -> tuple[bool, str | None]:
        cleaned = message.strip()
        if not cleaned:
            return False, "Message cannot be empty."
        for pattern in self._compiled_abuse:
            if pattern.search(cleaned):
                return False, "Message blocked by moderation policy for abusive or spam content."
        return True, None

    async def moderate_chat_message(self, message: str) -> tuple[bool, str, str | None]:
        """
        Moderate a fan chat message.
        Returns (allowed, source, reason).
        """
        local_ok, local_reason = self.local_moderate(message)
        if not local_ok:
            return False, "local", local_reason

        if not self.is_configured:
            return True, "local", None

        prompt = (
            "Classify whether the following live cricket fan chat message is safe to display. "
            "Block harassment, hate speech, slurs, threats, severe profanity, or spam. "
            "Allow normal sports banter and excitement. Reply ONLY with compact JSON: "
            '{"allowed": true, "reason": ""} or {"allowed": false, "reason": "short reason"}.\n'
            f"Message: {json.dumps(message)}"
        )
        raw = await self._generate_text(prompt, temperature=0.0, max_tokens=60)
        if not raw:
            return True, "local", None

        try:
            start = raw.find("{")
            end = raw.rfind("}") + 1
            parsed = json.loads(raw[start:end]) if start >= 0 and end > start else {}
            allowed = bool(parsed.get("allowed", True))
            reason = str(parsed.get("reason") or "Message blocked by AI moderation.") if not allowed else None
            return allowed, "gemini", reason
        except Exception:
            return True, "local", None

    async def polish_match_answer(self, question: str, factual_answer: str) -> str:
        """Optionally polish a SQL-computed answer without altering any number."""
        if not self.is_configured:
            return factual_answer

        prompt = (
            "Rewrite the verified cricket stat answer below into a concise, helpful response "
            "(1-2 sentences). Preserve EVERY number, name, and fact verbatim. Do not add extra facts.\n"
            f"Question: {question}\n"
            f"Verified answer: {factual_answer}"
        )
        polished = await self._generate_text(prompt, temperature=0.2, max_tokens=100)
        return polished or factual_answer


ai_service = AIService()
