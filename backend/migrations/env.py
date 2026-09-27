from alembic import context
from sqlalchemy import create_engine
from sqlalchemy.pool import NullPool
from app.config import settings
from app.db import Base
from app import models

config = context.config
url = settings.database_url_unpooled or settings.database_url
if context.is_offline_mode():
    context.configure(url=url, target_metadata=Base.metadata, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()
else:
    with create_engine(url, poolclass=NullPool).connect() as connection:
        context.configure(connection=connection, target_metadata=Base.metadata)
        with context.begin_transaction():
            context.run_migrations()
