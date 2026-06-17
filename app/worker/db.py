from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.config import settings

connect_args = (
    {"check_same_thread": False}
    if settings.sync_database_url.startswith("sqlite")
    else {}
)

engine = create_engine(
    settings.sync_database_url, future=True, connect_args=connect_args
)

SyncSessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
