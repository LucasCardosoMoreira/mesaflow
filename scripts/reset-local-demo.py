"""Explicitly reset only this prototype's disposable local demonstration database."""
import argparse
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'backend'))
from sqlalchemy import text
from app.config import settings
from app.db import engine, Base
from app.seed import initialize

parser=argparse.ArgumentParser()
parser.add_argument('--confirm-local-demo-reset',action='store_true')
args=parser.parse_args()
url=engine.url
if not (args.confirm_local_demo_reset and settings.environment=='development' and settings.demo_mode and url.host in ('localhost','127.0.0.1') and url.port==55432 and url.database=='mesaflow'):
    raise RuntimeError('Reset permitido somente para mesaflow local descartável, porta 55432, com confirmação explícita.')
with engine.begin() as db:
    db.execute(text('TRUNCATE '+','.join('"'+t.name+'"' for t in Base.metadata.sorted_tables)+' RESTART IDENTITY CASCADE'))
initialize()
print('Demonstração local restaurada; sessões anteriores foram encerradas.')
