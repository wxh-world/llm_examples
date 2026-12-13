import time
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path

from sqlalchemy import create_engine, event, func, select
from sqlalchemy.exc import IntegrityError, OperationalError
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import get_settings

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def _resolve_database_url(url: str) -> str:
    """把 SQLite 相对路径固定到项目根目录，保证所有 worker 指向同一个文件。"""
    if not url.startswith("sqlite:///") or url.startswith("sqlite:////"):
        return url
    raw = url.removeprefix("sqlite:///")
    if raw == ":memory:" or Path(raw).is_absolute():
        return url
    return f"sqlite:///{(PROJECT_ROOT / raw).resolve().as_posix()}"


DATABASE_URL = _resolve_database_url(get_settings().database_url)

_connect_args = (
    {"check_same_thread": False, "timeout": 30}
    if DATABASE_URL.startswith("sqlite")
    else {}
)

engine = create_engine(
    DATABASE_URL,
    connect_args=_connect_args,
    pool_pre_ping=True)

if DATABASE_URL.startswith("sqlite"):

    @event.listens_for(engine, "connect")
    def _sqlite_pragmas(dbapi_connection, _record) -> None:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA journal_mode=WAL")
        cursor.execute("PRAGMA synchronous=NORMAL")
        cursor.execute("PRAGMA busy_timeout=30000")
        cursor.close()


SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


def get_db() -> Iterator[Session]:
    with SessionLocal() as session:
        yield session


def seed_files(session: Session) -> None:
    """表为空时写入两条演示数据（多 worker 同时启动也安全）。"""
    from app.models.file import FileModel

    if session.scalar(select(func.count()).select_from(FileModel)):
        return

    session.add_all(
        [
            FileModel(
                id=1,
                filename="welcome.txt",
                content_type="text/plain",
                size_bytes=28,
                description="Sample text file from seed data.",
                content=b"Hello from the file upload API!",
                uploaded_at=datetime.fromisoformat("2026-02-01T10:00:00+00:00"),
            ),
            FileModel(
                id=2,
                filename="notes.md",
                content_type="text/markdown",
                size_bytes=22,
                description="Markdown snippet.",
                content=b"# Demo\nUpload files.",
                uploaded_at=datetime.fromisoformat("2026-02-05T14:30:00+00:00"),
            ),
        ]
    )
    try:
        session.commit()
    except IntegrityError:
        # 另一个 worker 抢先插入了种子数据
        session.rollback()


def init_db() -> None:
    """建表 + 写种子数据。

    多个 worker 会同时执行这里，所以要对两类启动期竞争做重试：
    - ``table ... already exists``：别的进程刚把表建好
    - ``database is locked``：SQLite 正在被另一个进程写
    """
    from app.models.file import FileModel  # noqa: F401  注册表结构

    for _attempt in range(30):
        try:
            Base.metadata.create_all(engine)
            with SessionLocal() as session:
                seed_files(session)
            return
        except OperationalError as exc:
            message = str(exc).lower()
            if "already exists" in message or "database is locked" in message:
                time.sleep(0.2)
                continue
            raise

    raise RuntimeError("数据库初始化超时，请删除 files.db 及 wal/shm 文件后重试")