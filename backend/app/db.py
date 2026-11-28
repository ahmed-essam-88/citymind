from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from .config import settings

kw = {}
if settings.database_url.startswith("sqlite"):
    kw["connect_args"] = {"check_same_thread": False}
else:
    kw["pool_pre_ping"] = True
engine = create_engine(settings.database_url, **kw)

if settings.database_url.startswith("sqlite"):
    @event.listens_for(engine, "connect")
    def _fk(dbapi_con, _):
        dbapi_con.execute("PRAGMA foreign_keys=ON")

SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
