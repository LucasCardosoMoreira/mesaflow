import os
os.environ['DATABASE_URL'] = os.getenv('TEST_DATABASE_URL', 'postgresql+psycopg://mesaflow@127.0.0.1:55432/mesaflow_test')
os.environ['DATABASE_URL_UNPOOLED'] = os.environ['DATABASE_URL']
os.environ['ENVIRONMENT'] = 'development'
os.environ['DEMO_MODE'] = 'true'
os.environ['BOOTSTRAP_PASSWORD'] = 'TestOnlyPassword!2026'
os.environ['DEMO_PASSWORD'] = 'TestOnlyPassword!2026'

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from alembic.config import Config
from alembic import command
from app.main import app
from app.db import engine, Base
from app.seed import initialize


@pytest.fixture(scope='session', autouse=True)
def schema():
    if not engine.url.database.endswith('_test'):
        raise RuntimeError('Tests require a dedicated database ending in _test.')
    command.upgrade(Config('alembic.ini'), 'head')


@pytest.fixture(autouse=True)
def clean_database(schema):
    with engine.begin() as db:
        names=','.join('"'+t.name+'"' for t in Base.metadata.sorted_tables)
        db.execute(text('TRUNCATE '+names+' RESTART IDENTITY CASCADE'))
    initialize()


def client(role=None):
    c=TestClient(app)
    s=c.post('/api/session/guest',json={}).json()
    c.headers['X-CSRF-Token']=s['csrf']
    if role:
        response=c.post('/api/auth/login',json={'username':role,'password':'TestOnlyPassword!2026'})
        assert response.status_code==200,response.text
        c.headers['X-CSRF-Token']=response.json()['csrf']
    return c


@pytest.fixture
def guest():
    return client()


@pytest.fixture
def manager():
    return client('gerente')


@pytest.fixture
def kitchen():
    return client('cozinha')


@pytest.fixture
def service():
    return client('atendimento')
