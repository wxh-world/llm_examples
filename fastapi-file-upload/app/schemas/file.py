from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class FileRead(BaseModel):
    id: int
    filename: str
    content_type: str
    size_bytes: int
    description: str
    download_path: str
    uploaded_at: datetime


class FilePage(BaseModel):
    items: list[FileRead]
    total: int
    total_size: int
    page: int
    page_size: int
    pages: int


class FileUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    description: str | None = Field(default=None, max_length=500)
