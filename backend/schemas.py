from pydantic import BaseModel
from typing import Optional
from datetime import datetime

class NoteCreate(BaseModel):
    title: str
    subject: Optional[str] = None
    uploader: Optional[str] = None
    filename: str
    text: Optional[str] = None

class NoteOut(BaseModel):
    id: int
    title: str
    subject: Optional[str]
    uploader: Optional[str]
    filename: str
    text: Optional[str]
    refined_text: Optional[str]
    is_handwritten: Optional[bool]
    created_at: datetime

    class Config:
        orm_mode = True
    # Pydantic v2 compatibility: allow constructing from ORM objects
    try:
        model_config = {"from_attributes": True}
    except Exception:
        pass


class NoteOutWithOCR(NoteOut):
    ocr_method: Optional[str] = None
    ocr_details: Optional[dict] = None

    class Config:
        orm_mode = True
    try:
        model_config = {"from_attributes": True}
    except Exception:
        pass
