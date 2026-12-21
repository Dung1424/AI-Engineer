"""Routes xác thực tài khoản và quản lý thành viên đội QA (Admin)."""

from typing import Literal

from fastapi import APIRouter, Depends, Request, Response
from pydantic import BaseModel, ConfigDict, Field

from call_notes.api.dependencies import require_roles
from call_notes.api.middleware import ANON_CSRF_COOKIE, SESSION_COOKIE

router = APIRouter(prefix="/api")


class StrictBody(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class RegisterInput(StrictBody):
    email: str = Field(min_length=5, max_length=160)
    name: str = Field(min_length=1, max_length=120)
    password: str = Field(min_length=8, max_length=128)


class LoginInput(StrictBody):
    email: str = Field(min_length=5, max_length=160)
    password: str = Field(min_length=1, max_length=128)


class AdminCreateUserInput(StrictBody):
    email: str = Field(min_length=5, max_length=160)
    name: str = Field(min_length=1, max_length=120)
    password: str = Field(min_length=8, max_length=128)
    role: Literal["admin", "reviewer", "agent"] = "agent"


def _set_session_cookie(response: Response, token: str, settings):
    response.set_cookie(
        SESSION_COOKIE,
        token,
        max_age=settings.session_hours * 3600,
        httponly=True,
        samesite="strict",
        secure=settings.cookie_secure,
        path="/api",
    )


@router.get("/auth/me")
def auth_me(request: Request):
    actor = getattr(request.state, "actor", None)
    user = None
    if actor is not None:
        user = {k: v for k, v in actor.items() if k != "csrf_token"}
    return {"user": user, "csrf_token": request.state.csrf_token}


@router.post("/auth/register", status_code=201)
def register(data: RegisterInput, request: Request, response: Response):
    user, raw_token, csrf_token = request.app.state.auth.register(
        data.email, data.name, data.password
    )
    _set_session_cookie(response, raw_token, request.app.state.settings)
    return {"user": user, "csrf_token": csrf_token}


@router.post("/auth/login")
def login(data: LoginInput, request: Request, response: Response):
    user, raw_token, csrf_token = request.app.state.auth.login(data.email, data.password)
    _set_session_cookie(response, raw_token, request.app.state.settings)
    return {"user": user, "csrf_token": csrf_token}


@router.post("/auth/logout")
def logout(request: Request, response: Response):
    raw_token = request.cookies.get(SESSION_COOKIE, "")
    if raw_token:
        request.app.state.auth.logout(raw_token)
    response.delete_cookie(SESSION_COOKIE, path="/api")
    return {"user": None, "csrf_token": request.cookies.get(ANON_CSRF_COOKIE, "")}


@router.get("/admin/users")
def list_users(request: Request, actor: dict = Depends(require_roles("admin"))):
    return {"items": request.app.state.auth.list_users(actor["workspace_id"])}


@router.post("/admin/users", status_code=201)
def create_user(
    data: AdminCreateUserInput,
    request: Request,
    actor: dict = Depends(require_roles("admin")),
):
    user = request.app.state.auth.create_member(
        actor["workspace_id"], data.email, data.name, data.password, data.role
    )
    return {"user": user}
