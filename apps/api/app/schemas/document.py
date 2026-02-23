from datetime import datetime

from pydantic import BaseModel


class DocumentOut(BaseModel):
    id: str
    project_id: str
    filename: str
    content_type: str | None
    status: str
    created_at: datetime
