import json
import os
import re
import urllib.request
from typing import Any, Dict, List, Set

PLATFORM_LIMITS = {
    "instagram": 2200,
    "youtube": 100,
    "tiktok": 2200,
    "linkedin": 3000,
}


def _extract_numbers(text: str) -> Set[str]:
    return set(re.findall(r"\b\d+(?:\.\d+)?%?\b", text))


def _validate_numbers_grounded(text: str, allowed_numbers: Set[str]) -> bool:
    found = _extract_numbers(text)
    for num in found:
        clean = num.rstrip("%")
        if num not in allowed_numbers and clean not in allowed_numbers:
            return False
    return True


def _call_gemini(prompt: str, response_schema: Dict[str, Any]) -> str:
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise ValueError("Missing GEMINI_API_KEY")

    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={api_key}"
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "responseMimeType": "application/json",
            "responseSchema": response_schema,
            "temperature": 0.4,
        },
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        data = json.loads(resp.read().decode("utf-8"))
        return data["candidates"][0]["content"]["parts"][0]["text"]


def generate_captions(transcript_text: str, platforms: List[str], brief: str = "") -> Dict[str, Any]:
    lines = [ln.strip() for ln in re.split(r"(?<=[.!?])\s+|\n+", transcript_text.strip()) if ln.strip()]
    if not lines:
        lines = ["Here is the one change that improved my retention this week."]

    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if api_key:
        schema = {
            "type": "OBJECT",
            "properties": {
                "variants": {
                    "type": "ARRAY",
                    "items": {
                        "type": "OBJECT",
                        "properties": {
                            "platform": {"type": "STRING"},
                            "hook": {"type": "STRING"},
                            "body": {"type": "STRING"},
                            "cta": {"type": "STRING"},
                            "hashtags": {"type": "ARRAY", "items": {"type": "STRING"}},
                            "source_line": {"type": "STRING"},
                        },
                        "required": ["platform", "hook", "body", "cta", "hashtags", "source_line"],
                    },
                }
            },
            "required": ["variants"],
        }
        prompt = (
            f"Generate 3 caption variants for platforms {platforms} from this transcript:\n"
            f"{transcript_text}\n"
            f"Optional brief: {brief}\n"
            f"Each variant must have: hook, 1-3 line body, cta, 3-6 hashtags, and exact source_line from the transcript. "
            f"Respect platform character limits: {PLATFORM_LIMITS}."
        )
        for _ in range(2):  # try + 1 retry on malformed JSON
            try:
                raw = _call_gemini(prompt, schema)
                parsed = json.loads(raw)
                if isinstance(parsed.get("variants"), list) and len(parsed["variants"]) >= 3:
                    return {"source": "gemini", "variants": parsed["variants"][:3]}
            except Exception:
                continue

    # Deterministic template fallback
    variants = []
    angles = [
        ("Stop scrolling if you're making this mistake:", "Save this for your next upload."),
        ("The exact breakdown from my latest test:", "Drop a comment if you want the template."),
        ("Most creators overlook this in the first 3 seconds:", "Follow for more data-backed breakdowns."),
    ]
    for i in range(3):
        plat = platforms[i % len(platforms)] if platforms else "instagram"
        limit = PLATFORM_LIMITS.get(plat, 2200)
        src_line = lines[i % len(lines)]
        hook, cta = angles[i]
        if brief and i == 0:
            hook = f"Follow-up: {src_line[:60]}"
        body = f"{src_line}\n\nTested across my recent uploads."
        if len(hook) + len(body) + len(cta) > limit:
            body = src_line[: max(20, limit - len(hook) - len(cta) - 10)]
        variants.append(
            {
                "platform": plat,
                "hook": hook,
                "body": body,
                "cta": cta,
                "hashtags": ["#creator", "#videotips", "#contentstrategy", f"#{plat}"],
                "source_line": src_line,
            }
        )
    return {"source": "fallback", "variants": variants}


def generate_coach_diagnosis(
    post_title: str,
    views_24h: int,
    baseline_views: int,
    watch_through_pct: int,
    comparable_count: int,
) -> Dict[str, Any]:
    if comparable_count < 8:
        return {
            "source": "guard",
            "diagnosis": f"Sample size is too small ({comparable_count} comparable posts; need at least 8) to give reliable advice.",
            "follow_up_brief": "",
        }

    allowed = {str(views_24h), str(baseline_views), str(watch_through_pct), str(comparable_count)}
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if api_key:
        schema = {
            "type": "OBJECT",
            "properties": {
                "diagnosis": {"type": "STRING"},
                "follow_up_brief": {"type": "STRING"},
            },
            "required": ["diagnosis", "follow_up_brief"],
        }
        prompt = (
            f"Post '{post_title}' got {views_24h} views in 24h (account median: {baseline_views}) "
            f"with {watch_through_pct}% watch-through across {comparable_count} comparable posts. "
            f"Write a one-sentence diagnosis and a one-sentence follow-up brief. "
            f"HARD RULE: Only use numbers from [{views_24h}, {baseline_views}, {watch_through_pct}, {comparable_count}]."
        )
        for _ in range(2):
            try:
                raw = _call_gemini(prompt, schema)
                parsed = json.loads(raw)
                diag = parsed.get("diagnosis", "")
                if diag and _validate_numbers_grounded(diag, allowed):
                    return {"source": "gemini", **parsed}
            except Exception:
                continue

    direction = "above" if views_24h >= baseline_views else "below"
    diagnosis = (
        f"This post reached {views_24h} views ({direction} your {baseline_views} median across {comparable_count} posts) "
        f"with {watch_through_pct}% watch-through."
    )
    follow_up_brief = (
        f"Create a follow-up to '{post_title}' that keeps the {watch_through_pct}% pacing "
        f"and targets beating your {baseline_views} view median."
    )
    return {"source": "fallback", "diagnosis": diagnosis, "follow_up_brief": follow_up_brief}
