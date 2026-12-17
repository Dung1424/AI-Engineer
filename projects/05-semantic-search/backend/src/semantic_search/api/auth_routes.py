"""Route xác thực Argon2id, phiên cookie HttpOnly/CSRF và quản lý thành viên RBAC."""

from typing import Literal

from fastapi import APIRouter, Depends, Request, Response
from pydantic import BaseModel, ConfigDict, Field

from semantic_search.api.dependencies import require_roles
from semantic_search.api.middleware import COOKIE_NAME

router = APIRouter(prefix="/api")


class _AuthModel(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class RegisterRequest(_AuthModel):
    email: str = Field(min_length=5, max_length=254)
    name: str = Field(min_length=1, max_length=80)
    password: str = Field(min_length=8, max_length=128)


class LoginRequest(_AuthModel):
    email: str = Field(min_length=5, max_length=254)
    password: str = Field(min_length=1, max_length=128)


class CreateMemberRequest(_AuthModel):
    email: str = Field(min_length=5, max_length=254)
    name: str = Field(min_length=1, max_length=80)
    password: str = Field(min_length=8, max_length=128)
    role: Literal["admin", "editor", "viewer"] = "editor"


def _set_cookie(response: Response, token: str, settings):
    response.set_cookie(
        COOKIE_NAME,
        token,
        max_age=settings.session_hours * 3600,
        httponly=True,
        samesite="strict",
        secure=settings.cookie_secure,
        path="/api",
    )


@router.get("/auth/me")
def auth_me(request: Request):
    session_data = getattr(request.state, "session_data", None) or {}
    return {
        "user": session_data.get("user"),
        "csrf_token": session_data.get("csrf_token", ""),
    }


@router.post("/auth/register", status_code=201)
def register(request: Request, response: Response, body: RegisterRequest):
    payload, raw_token = request.app.state.auth.register(
        body.email,
        body.name,
        body.password,
        old_token=request.cookies.get(COOKIE_NAME, ""),
    )
    _set_cookie(response, raw_token, request.app.state.settings)
    return payload


@router.post("/auth/login")
def login(request: Request, response: Response, body: LoginRequest):
    payload, raw_token = request.app.state.auth.login(
        body.email,
        body.password,
        old_token=request.cookies.get(COOKIE_NAME, ""),
    )
    _set_cookie(response, raw_token, request.app.state.settings)
    return payload


@router.post("/auth/logout")
def logout(request: Request, response: Response):
    payload, raw_token = request.app.state.auth.logout(request.cookies.get(COOKIE_NAME, ""))
    _set_cookie(response, raw_token, request.app.state.settings)
    return payload


@router.get("/admin/users")
def list_users(request: Request, actor: dict = Depends(require_roles("admin"))):
    return {"items": request.app.state.auth.list_members(actor)}


@router.post("/admin/users", status_code=201)
def create_user(
    request: Request,
    body: CreateMemberRequest,
    actor: dict = Depends(require_roles("admin")),
):
    user = request.app.state.auth.create_member(
        actor, body.email, body.name, body.password, body.role
    )
    return {"user": user}
