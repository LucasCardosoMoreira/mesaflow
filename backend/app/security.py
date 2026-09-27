import hashlib
import secrets
from datetime import timedelta
from argon2 import PasswordHasher
from fastapi import Depends, Request, Response, HTTPException
from sqlalchemy import select, text
from .db import database
from .models import AuthSession, LoginLimit, now, Audit
from .config import settings

hasher = PasswordHasher()


def fail(code, message):
    raise HTTPException(code, message)


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def session(request: Request, db=Depends(database)):
    token = request.cookies.get("mesaflow_session", "")
    current = db.get(AuthSession, digest(token))
    if not current or current.expires_at < now():
        fail(401, "Sessão expirada. Entre novamente.")
    if current.employee and not current.employee.active:
        fail(401, "Acesso desativado.")
    if request.method not in ("GET", "HEAD", "OPTIONS"):
        origin = request.headers.get("origin")
        if origin and origin.rstrip("/") != settings.app_origin.rstrip("/"):
            fail(403, "Origem não autorizada.")
        csrf = request.headers.get("x-csrf-token", "")
        if not secrets.compare_digest(csrf, current.csrf):
            fail(403, "Token de segurança inválido. Atualize a página.")
    return current


def roles(*allowed):
    def check(current=Depends(session)):
        if not current.employee or current.employee.role not in allowed:
            fail(403, "Seu perfil não tem permissão para esta ação.")
        return current
    return check


def actor(current):
    return current.employee.name if current.employee else "Cliente visitante"


def issue(db, response: Response, employee_id=None):
    token = secrets.token_urlsafe(48)
    current = AuthSession(id=digest(token), employee_id=employee_id, csrf=secrets.token_urlsafe(32), expires_at=now()+timedelta(hours=12))
    db.add(current)
    db.flush()
    response.set_cookie("mesaflow_session", token, httponly=True, secure=settings.environment != "development", samesite="lax", max_age=43200, path="/")
    return current


def session_data(current):
    return {"csrf": current.csrf, "role": current.employee.role if current.employee else "client", "name": current.employee.name if current.employee else "Visitante", "demo": settings.demo_mode}


def lock(db, value):
    # Transaction-scoped locks work with PgBouncer and coordinate all instances.
    key = int.from_bytes(hashlib.sha256(value.encode()).digest()[:8], "big", signed=True)
    db.execute(text("SELECT pg_advisory_xact_lock(:key)"), {"key": key})


def audit(db, current, action, resource, detail=""):
    db.add(Audit(actor=actor(current), action=action, resource=resource, detail=detail))
