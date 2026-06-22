from fastapi import BackgroundTasks
from sqlalchemy.orm import Session

from app.database.models import ContactRequest
from app.schemas.contact import ContactForm, ContactResponse
from app.services.ai_service import analyze_contact
from app.services.email_service import send_owner_notification, send_user_confirmation
from app.services.metrics_service import metrics_service
from app.utils.logger import logger


async def process_contact(
    form: ContactForm, db: Session, background_tasks: BackgroundTasks
) -> ContactResponse:
    record = ContactRequest(
        name=form.name,
        phone=form.phone,
        email=form.email,
        comment=form.comment,
    )
    db.add(record)
    db.commit()
    db.refresh(record)

    ai_result = await analyze_contact(form.comment)

    record.sentiment = ai_result.sentiment
    record.category = ai_result.category
    record.reply = ai_result.reply
    db.commit()

    metrics_service.record(ai_result.sentiment, ai_result.category)

    background_tasks.add_task(
        send_owner_notification,
        form.name,
        form.email,
        form.phone,
        form.comment,
        ai_result.sentiment,
        ai_result.category,
    )
    background_tasks.add_task(
        send_user_confirmation,
        form.name,
        form.email,
        ai_result.reply,
    )

    logger.info(
        "Contact processed",
        extra={
            "request_id": record.id,
            "sentiment": ai_result.sentiment,
            "category": ai_result.category,
        },
    )

    return ContactResponse(
        request_id=record.id,
        sentiment=ai_result.sentiment,
        category=ai_result.category,
        reply=ai_result.reply,
    )
