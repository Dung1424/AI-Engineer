"""Cookie chỉ được phát ở bootstrap/login; không trả session token qua JSON."""

from fastapi import APIRouter, Request, Response

from support_chat.api.dependencies import ActorDependency, AuthDependency
from support_chat.domain.schemas import Credentials
from support_chat.repositories.sessions import COOKIE_NAME

router = APIRouter(prefix="/api/v1/auth")


def set_session(response, raw, auth, preauth=False):
    response.set_cookie(
        COOKIE_NAME,
        raw,
        httponly=True,
        samesite="strict",
        secure=auth.settings.cookie_secure,
        path="/api",
        max_age=auth.settings.preauth_seconds if preauth else auth.settings.session_seconds,
    )


def address(request):
    return request.client.host if request.client else "unknown"


@router.get("/csrf")
def csrf(request: Request, response: Response, auth: AuthDependency):
    token, raw = auth.bootstrap(request.cookies.get(COOKIE_NAME), address(request))
    if raw:
        set_session(response, raw, auth, preauth=True)
    return {"csrf_token": token}


@router.post("/register", status_code=201)
def register(payload: Credentials, request: Request, auth: AuthDependency):
    return auth.register(
        request.cookies.get(COOKIE_NAME), payload.email, payload.password, address(request)
    )


@router.post("/login")
def login(payload: Credentials, request: Request, response: Response, auth: AuthDependency):
    user, raw, token = auth.login(
        request.cookies.get(COOKIE_NAME),
        request.headers.get("X-CSRF-Token"),
        payload.email,
        payload.password,
        address(request),
    )
    set_session(response, raw, auth)
    return {"user": user, "csrf_token": token}


@router.get("/me")
def me(actor: ActorDependency, auth: AuthDependency):
    return auth.me(actor)


@router.post("/logout", status_code=204)
def logout(actor: ActorDependency, auth: AuthDependency):
    auth.logout(actor)
    response = Response(status_code=204)
    response.delete_cookie(
        COOKIE_NAME,
        path="/api",
        secure=auth.settings.cookie_secure,
        httponly=True,
        samesite="strict",
    )
    return response
