from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker
from sqlalchemy.pool import NullPool
from .config import settings


class Base(DeclarativeBase):
    pass


# PgBouncer at Neon handles pooling. Avoid pools multiplied by serverless instances.
engine = create_engine(settings.database_url, poolclass=NullPool, connect_args={"prepare_threshold": None})
SessionLocal = sessionmaker(engine, expire_on_commit=False)


def database():
    with SessionLocal() as db:
        with db.begin():
            yield db
