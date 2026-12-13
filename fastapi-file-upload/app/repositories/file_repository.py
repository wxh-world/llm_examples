from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, defer

from app.models.file import FileModel


class FileRepository:
    """SQLite 存储，所有 worker 进程共享同一个数据库文件。"""

    def __init__(self, db: Session) -> None:
        self._db = db

    def list_files(
        self,
        *,
        content_type: str | None,
        q: str | None,
        limit: int,
        offset: int,
    ) -> list[FileModel]:
        # 列表只读取元数据，content 这个大字段延迟加载
        stmt = select(FileModel).options(defer(FileModel.content))
        stmt = self._apply_filters(stmt, content_type, q)
        stmt = (
            stmt.order_by(FileModel.uploaded_at.desc(), FileModel.id.desc())
            .limit(limit)
            .offset(offset)
        )
        return list(self._db.scalars(stmt))

    def count_files(
        self,
        *,
        content_type: str | None,
        q: str | None,
    ) -> tuple[int, int]:
        """返回 (总条数, 总字节数)，筛选条件与列表一致。"""
        stmt = select(
            func.count(),
            func.coalesce(func.sum(FileModel.size_bytes), 0),
        ).select_from(FileModel)
        stmt = self._apply_filters(stmt, content_type, q)
        total, total_size = self._db.execute(stmt).one()
        return int(total), int(total_size)

    def get_file(self, file_id: int) -> FileModel | None:
        return self._db.get(FileModel, file_id, options=[defer(FileModel.content)])

    def get_content(self, file_id: int) -> tuple[bytes, str, str] | None:
        """下载时才单独读取 content，避免元数据查询拖上 BLOB。"""
        stmt = (
            select(FileModel.content, FileModel.content_type, FileModel.filename)
            .where(FileModel.id == file_id)
        )
        row = self._db.execute(stmt).one_or_none()
        if row is None:
            return None
        return bytes(row.content), row.content_type, row.filename

    def create_file(
        self,
        *,
        filename: str,
        content_type: str,
        content: bytes,
        description: str,
    ) -> FileModel:
        record = FileModel(
            filename=filename,
            content_type=content_type or "application/octet-stream",
            size_bytes=len(content),
            description=description,
            content=content,
        )
        self._db.add(record)
        self._db.commit()
        self._db.refresh(record)   # 取回自增 id 和 uploaded_at
        return record

    def update_description(self, file_id: int, description: str) -> FileModel | None:
        record = self._db.get(FileModel, file_id, options=[defer(FileModel.content)])
        if record is None:
            return None
        record.description = description
        self._db.commit()
        return record

    def delete_file(self, file_id: int) -> FileModel | None:
        record = self._db.get(FileModel, file_id, options=[defer(FileModel.content)])
        if record is None:
            return None
        self._db.delete(record)
        self._db.commit()
        return record

    @staticmethod
    def _apply_filters(stmt, content_type: str | None, q: str | None):
        if content_type:
            stmt = stmt.where(
                func.lower(FileModel.content_type).contains(
                    content_type.lower(), autoescape=True
                )
            )
        if q:
            needle = q.lower()
            stmt = stmt.where(
                or_(
                    func.lower(FileModel.filename).contains(needle, autoescape=True),
                    func.lower(FileModel.description).contains(needle, autoescape=True),
                )
            )
        return stmt
