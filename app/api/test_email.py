from fastapi import APIRouter

from app.services.email_service import send_owner_notification, send_user_confirmation

router = APIRouter()


@router.post("/api/test-email")
async def test_email():
    name = "Тест"
    email = "test@example.com"
    phone = "+7 999 123-45-67"
    comment = "Тестовое сообщение для проверки почты."
    sentiment = "neutral"
    category = "other"
    reply = "Спасибо за тестовое обращение. Всё работает!"

    owner_ok = send_owner_notification(name, email, phone, comment, sentiment, category)
    user_ok = send_user_confirmation(name, email, reply)

    return {
        "success": True,
        "owner_email_sent": owner_ok,
        "user_confirmation_sent": user_ok,
    }
