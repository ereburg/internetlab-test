from fastapi import APIRouter, BackgroundTasks, Depends
from sqlalchemy.orm import Session

from app.database.database import get_session
from app.schemas.contact import ContactForm, ContactResponse
from app.services.contact_service import process_contact

router = APIRouter()


@router.post("/api/contact")
async def contact(
    form: ContactForm,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_session),
):
    result = await process_contact(form, db, background_tasks)
    return {"success": True, "data": result.model_dump()}
