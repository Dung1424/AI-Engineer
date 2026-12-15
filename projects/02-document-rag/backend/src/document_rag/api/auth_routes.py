"""Đăng ký, đăng nhập và xoay phiên; không trả workspace id cho client."""

import re

from fastapi import APIRouter, Request, Response
from pydantic import Field, field_validator

from document_rag.domain.schemas import StrictSchema
from document_rag.repositories.auth import COOKIE_NAME

router = APIRouter(prefix="/api/v1/auth")


class Credentials(StrictSchema):
    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=8, max_length=128)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value):
        value = value.strip().lower()
        if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", value):
            raise ValueError("Email chưa hợp lệ.")
        return value


class Registration(Credentials):
    name: str = Field(min_length=1, max_length=80)

    @field_validator("name")
    @classmethod
    def trim_name(cls, value):
        if not value.strip():
            raise ValueError("Tên không được để trống.")
        return value.strip()


def set_session(request, response, user_id=None):
    token, value = request.app.state.auth.repository.rotate(
        request.cookies.get(COOKIE_NAME), user_id
    )
    response.set_cookie(
        COOKIE_NAME,
        token,
        max_age=3600 * request.app.state.settings.session_hours,
        httponly=True,
        samesite="strict",
        secure=request.app.state.settings.cookie_secure,
        path="/api",
    )
    return {"user": value["user"], "csrf_token": value["csrf_token"]}


@router.get("/me")
def me(request: Request, response: Response):
    value = request.app.state.auth.identity(request, required=False)
    return (
        {"user": value["user"], "csrf_token": value["csrf_token"]}
        if value
        else set_session(request, response)
    )


@router.post("/register", status_code=201)
def register(payload: Registration, request: Request, response: Response):
    peer = request.client.host if request.client else "local"
    user_id = request.app.state.auth.register(payload.email, payload.name, payload.password, peer)
    return set_session(request, response, user_id)


@router.post("/login")
def login(payload: Credentials, request: Request, response: Response):
    peer = request.client.host if request.client else "local"
    user_id = request.app.state.auth.login(payload.email, payload.password, peer)
    return set_session(request, response, user_id)


@router.post("/logout")
def logout(request: Request, response: Response):
    return set_session(request, response)
