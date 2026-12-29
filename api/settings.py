"""Settings, read once from environment variables. Every one has a default that works on a laptop."""
import os
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


@dataclass(frozen=True)
class Settings:
    # Any SQLAlchemy address works here, so moving to MySQL or PostgreSQL needs no code change.
    database_url: str = f"sqlite:///{(ROOT / 'api' / 'data' / 'cropxphere.db').as_posix()}"
    knowledge_base: Path = ROOT / "kb" / "knowledge_base.json"
    web_dir: Path = ROOT / "web" / "dist"
    model_dir: Path = ROOT / "models"
    # Only needed when the web app is on a different address from the server.
    allowed_origins: tuple[str, ...] = ()


def from_env() -> Settings:
    d = Settings()
    origins = os.environ.get("CROPX_ALLOWED_ORIGINS", "")
    return Settings(
        database_url=os.environ.get("CROPX_DATABASE_URL", d.database_url),
        knowledge_base=Path(os.environ.get("CROPX_KNOWLEDGE_BASE", d.knowledge_base)),
        web_dir=Path(os.environ.get("CROPX_WEB_DIR", d.web_dir)),
        model_dir=Path(os.environ.get("CROPX_MODEL_DIR", d.model_dir)),
        allowed_origins=tuple(o.strip() for o in origins.split(",") if o.strip()),
    )
