import re

from pydantic import BaseModel, Field, field_validator


class ContactForm(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    phone: str = Field(min_length=7, max_length=20, pattern=r"^[\d\s\-\(\)\+]+$")
    email: str = Field(min_length=5, max_length=254)
    comment: str = Field(min_length=10, max_length=2000)

    @field_validator("email")
    @classmethod
    def validate_email(cls, v: str) -> str:
        if not re.match(r"^[^\s@]+@[^\s@]+\.[^\s@]+$", v):
            raise ValueError("invalid email format")
        return v


class AIResult(BaseModel):
    sentiment: str
    category: str
    reply: str


class ContactResponse(BaseModel):
    request_id: int
    sentiment: str
    category: str
    reply: str
