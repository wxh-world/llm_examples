from typing import Annotated

from fastapi import Depends
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.db import get_db
from app.repositories.file_repository import FileRepository
from app.services.file_service import FileService


def get_file_repository(db: Annotated[Session, Depends(get_db)]) -> FileRepository:
    return FileRepository(db)

def get_file_service(
    repository: Annotated[FileRepository, Depends(get_file_repository)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> FileService:
    return FileService(repository, settings)
