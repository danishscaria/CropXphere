"""The log of checks, for the project team only. Photos are never stored."""
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import String, create_engine, event, select
from sqlalchemy.engine import make_url
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker


class Base(DeclarativeBase):
    pass


class PredictionRow(Base):
    __tablename__ = "predictions"

    id: Mapped[int] = mapped_column(primary_key=True)
    ts: Mapped[str] = mapped_column(String(32), index=True)  # UTC
    image_hash: Mapped[str] = mapped_column(String(64))  # a fingerprint: it can't be turned back into the photo
    crop: Mapped[str] = mapped_column(String(40))
    status: Mapped[str] = mapped_column(String(16))
    disease: Mapped[str | None] = mapped_column(String(80))
    confidence: Mapped[float | None]
    severity_level: Mapped[str | None] = mapped_column(String(16))
    severity_pct: Mapped[float | None]
    model_version: Mapped[str] = mapped_column(String(80))
    sample: Mapped[bool]
    duration_ms: Mapped[int]


class Database:
    def __init__(self, address: str):
        url = make_url(address)
        sqlite = url.get_backend_name() == "sqlite"
        if sqlite and url.database and url.database != ":memory:":
            Path(url.database).parent.mkdir(parents=True, exist_ok=True)
        self.engine = create_engine(url, pool_pre_ping=True)
        if sqlite:
            @event.listens_for(self.engine, "connect")
            def _setup(connection, _):
                connection.execute("PRAGMA journal_mode=WAL")   # reading the log doesn't block new checks
                connection.execute("PRAGMA busy_timeout=5000")  # wait for a busy file instead of failing
        Base.metadata.create_all(self.engine)
        self.session = sessionmaker(self.engine)

    def add(self, **values) -> None:
        with self.session.begin() as s:
            s.add(PredictionRow(ts=datetime.now(timezone.utc).isoformat(timespec="seconds"), **values))

    def latest(self, limit: int | None = None) -> list[PredictionRow]:
        with self.session() as s:
            return list(s.scalars(select(PredictionRow).order_by(PredictionRow.id.desc()).limit(limit)))

    def close(self) -> None:
        self.engine.dispose()
