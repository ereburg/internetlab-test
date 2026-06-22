import asyncio
import json

from openai import AsyncOpenAI

from app.config import settings
from app.schemas.contact import AIResult
from app.utils.logger import logger

SYSTEM_PROMPT = (
    "You are a customer support assistant. "
    "Analyze the user's message below (between the --- markers). "
    "Return ONLY valid JSON with exactly three keys:\n"
    '  "sentiment": "positive", "neutral", or "negative"\n'
    '  "category": "bug", "feature", "question", "complaint", or "other"\n'
    '  "reply": a friendly, professional response (at least 30 characters) to the user in their language\n'
    "No other text, no markdown."
)


def _fallback_result(comment: str) -> AIResult:
    lang = "ru" if any("\u0400" <= c <= "\u04FF" for c in comment) else "en"
    msg = (
        "Thank you for reaching out. We have received your message "
        "and will get back to you shortly."
        if lang == "en"
        else "Спасибо за обращение. Мы получили ваше сообщение и скоро ответим."
    )
    return AIResult(sentiment="neutral", category="other", reply=msg)


def _parse_json(raw: str) -> dict | None:
    import re
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        pass
    m = re.search(r"\{.*\}", raw, re.DOTALL)
    if m:
        try:
            return json.loads(m.group())
        except json.JSONDecodeError:
            pass
    return None


async def analyze_contact(comment: str) -> AIResult:
    safe_comment = comment.replace("{", "{{").replace("}", "}}")
    prompt = f"User message:\n---\n{safe_comment}\n---"

    client = AsyncOpenAI(
        api_key=settings.openai_api_key,
        base_url=settings.openai_base_url,
    )

    kwargs = dict(
        model=settings.openai_model,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
        temperature=0.3,
        max_tokens=500,
    )

    try:
        response = await asyncio.wait_for(
            client.chat.completions.create(**kwargs),
            timeout=30,
        )
        raw = response.choices[0].message.content or ""
        data = _parse_json(raw)
        if data is None:
            kwargs.pop("temperature", None)
            kwargs["response_format"] = {"type": "json_object"}
            response = await asyncio.wait_for(
                client.chat.completions.create(**kwargs),
                timeout=30,
            )
            raw = response.choices[0].message.content or ""
            data = _parse_json(raw)

        if data is None:
            logger.warning("AI returned invalid JSON, using fallback")
            return _fallback_result(comment)

        reply = data.get("reply", "")
        if len(reply) < 10:
            reply = _fallback_result(comment).reply
        result = AIResult(
            sentiment=data.get("sentiment", "neutral"),
            category=data.get("category", "other"),
            reply=reply,
        )
        logger.info(
            "AI analysis complete",
            extra={"sentiment": result.sentiment, "category": result.category},
        )
        return result

    except asyncio.TimeoutError:
        logger.warning("AI request timed out, using fallback")
    except Exception as e:
        logger.warning("AI service error", extra={"error": str(e)})

    return _fallback_result(comment)
