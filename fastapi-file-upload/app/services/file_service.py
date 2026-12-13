import math
from datetime import UTC

from app.core.config import Settings
from app.core.exceptions import AppError, NotFoundError, PayloadTooLargeError
from app.repositories.file_repository import FileRepository
from app.schemas.file import FilePage, FileRead, FileUpdate


class FileService:
    def __init__(self, repository: FileRepository, settings: Settings) -> None:
        self._repo = repository
        self._settings = settings

    def list_files(
        self,
        *,
        content_type: str | None,
        q: str | None,
        page: int = 1,
        page_size: int = 10,
    ) -> FilePage:
        page = max(1, page)
        page_size = min(max(1, page_size), 100)

        total, total_size = self._repo.count_files(content_type=content_type, q=q)
        pages = max(1, math.ceil(total / page_size))
        page = min(page, pages)   # 页码越界时回到最后一页

        rows = self._repo.list_files(
            content_type=content_type,
            q=q,
            limit=page_size,
            offset=(page - 1) * page_size,
        )

        return FilePage(
            items=[self._read(row) for row in rows],
            total=total,
            total_size=total_size,
            page=page,
            page_size=page_size,
            pages=pages,
        )

    def get_file(self, file_id: int) -> FileRead:
        return self._read(self._require_file(file_id))

    def get_content(self, file_id: int) -> tuple[bytes, str, str]:
        result = self._repo.get_content(file_id)
        if result is None:
            raise NotFoundError("File", file_id)
        return result

    async def upload_file(
        self,
        *,
        filename: str,
        content_type: str | None,
        content: bytes,
        description: str,
    ) -> FileRead:
        if not filename.strip():
            raise AppError("filename is required")
        if len(content) == 0:
            raise AppError("file must not be empty")
        if len(content) > self._settings.max_upload_bytes:
            raise PayloadTooLargeError(
                f"Maximum upload size is {self._settings.max_upload_bytes} bytes"
            )
        safe_name = filename.split("/")[-1].split("\\")[-1]
        record = self._repo.create_file(
            filename=safe_name,
            content_type=content_type or "application/octet-stream",
            content=content,
            description=description,
        )
        return self._read(record)

    def update_file(self, file_id: int, payload: FileUpdate) -> FileRead:
        fields = payload.model_dump(exclude_unset=True)
        if "description" not in fields:
            return self.get_file(file_id)
        record = self._repo.update_description(file_id, fields["description"] or "")
        if record is None:
            raise NotFoundError("File", file_id)
        return self._read(record)

    def delete_file(self, file_id: int) -> None:
        if self._repo.delete_file(file_id) is None:
            raise NotFoundError("File", file_id)

    def _require_file(self, file_id: int):
        record = self._repo.get_file(file_id)
        if record is None:
            raise NotFoundError("File", file_id)
        return record

    @staticmethod
    def _read(record) -> FileRead:
        uploaded_at = record.uploaded_at
        if uploaded_at.tzinfo is None:
            uploaded_at = uploaded_at.replace(tzinfo=UTC)
        return FileRead(
            id=record.id,
            filename=record.filename,
            content_type=record.content_type,
            size_bytes=record.size_bytes,
            description=record.description,
            download_path=f"/api/v1/files/{record.id}/content",
            uploaded_at=uploaded_at,
        )
