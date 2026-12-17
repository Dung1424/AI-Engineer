"""Route xác thực phiên, đăng ký/đăng nhập/đăng xuất và quản lý thành viên kho."""

from typing import Literal

from fastapi import APIRouter, Depends, Request, Response
from pydantic import BaseModel, ConfigDict, Field, field_validator

from image_review.api.dependencies import current_actor
from image_review.services.auth import COOKIE_NAME

router = APIRouter(prefix="/api/v1")


class StrictAuthModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class RegisterBody(StrictAuthModel):
    email: str = Field(min_length=5, max_length=254)
    name: str = Field(min_length=1, max_length=80)
    password: str = Field(min_length=8, max_length=128)

    @field_validator("email")
    @classmethod
    def valid_email(cls, value):
        value = value.strip().lower()
        if "@" not in value or "." not in value.split("@")[-1]:
            raise ValueError("Email không hợp lệ.")
        return value


class LoginBody(StrictAuthModel):
    email: str = Field(min_length=5, max_length=254)
    password: str = Field(min_length=1, max_length=128)


class TeamMemberBody(RegisterBody):
    role: Literal["uploader", "moderator", "admin"] = "moderator"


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


def _client_ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"


@router.get("/auth/me")
def me(request: Request, response: Response):
    session = request.app.state.auth.me(request.cookies.get(COOKIE_NAME, ""))
    if session["new_token"]:
        _set_cookie(response, session["new_token"], request.app.state.settings)
    return {"user": session["user"], "csrf_token": session["csrf_token"]}


@router.post("/auth/register", status_code=201)
def register(body: RegisterBody, request: Request, response: Response):
    user, token, csrf = request.app.state.auth.register(
        request.cookies.get(COOKIE_NAME, ""),
        body.email,
        body.name,
        body.password,
        _client_ip(request),
    )
    _set_cookie(response, token, request.app.state.settings)
    return {"user": user, "csrf_token": csrf}


@router.post("/auth/login")
def login(body: LoginBody, request: Request, response: Response):
    user, token, csrf = request.app.state.auth.login(
        request.cookies.get(COOKIE_NAME, ""),
        body.email,
        body.password,
        _client_ip(request),
    )
    _set_cookie(response, token, request.app.state.settings)
    return {"user": user, "csrf_token": csrf}


@router.post("/auth/logout")
def logout(request: Request, response: Response):
    token, csrf = request.app.state.auth.logout(request.cookies.get(COOKIE_NAME, ""))
    _set_cookie(response, token, request.app.state.settings)
    return {"user": None, "csrf_token": csrf}


@router.get("/admin/users")
def list_users(request: Request, actor=Depends(current_actor)):
    return {"items": request.app.state.auth.list_team_members(actor)}


@router.post("/admin/users", status_code=201)
def create_user(body: TeamMemberBody, request: Request, actor=Depends(current_actor)):
    created = request.app.state.auth.create_team_member(
        actor, body.email, body.name, body.password, body.role
    )
    return {"user": created}
