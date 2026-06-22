import asyncio

from fastapi import APIRouter
from openai import AsyncOpenAI
from sqlalchemy import text

from app.config import settings
from app.database.database import engine

router = APIRouter()


@router.get("/api/health")
async def health():
    checks = {}

    db_ok = False
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
            db_ok = True
    except Exception:
        db_ok = False
    checks["database"] = {"status": "ok" if db_ok else "unavailable"}

    ai_ok = False
    try:
        client = AsyncOpenAI(
            api_key=settings.openai_api_key,
            base_url=settings.openai_base_url,
        )
        await asyncio.wait_for(
            client.chat.completions.create(
                model=settings.openai_model,
                messages=[{"role": "user", "content": "ping"}],
                max_tokens=1,
            ),
            timeout=5,
        )
        ai_ok = True
    except Exception:
        ai_ok = False
    checks["openai"] = {"status": "ok" if ai_ok else "unavailable"}

    smtp_ok = bool(settings.smtp_host and settings.smtp_user)
    checks["smtp"] = {"status": "ok" if smtp_ok else "not_configured"}

    all_ok = db_ok and ai_ok
    return {
        "status": "ok" if all_ok else "degraded",
        "checks": checks,
    }
