from fastapi import APIRouter, Request, Form
from fastapi.responses import RedirectResponse
from starlette.status import HTTP_302_FOUND, HTTP_303_SEE_OTHER

from app.auth import create_access_token, verify_admin_password, get_admin_or_none
from app.config import settings
from app.templating import templates

router = APIRouter()


@router.post("/api/auth/login")
async def login(
    request: Request,
    username: str = Form(...),
    password: str = Form(...),
):
    if username != settings.admin_login or not verify_admin_password(password):
        return RedirectResponse(
            url="/admin/login?error=1",
            status_code=HTTP_302_FOUND,
        )

    token = create_access_token({"sub": "admin"})
    response = RedirectResponse(url="/admin/analytics", status_code=HTTP_303_SEE_OTHER)
    response.set_cookie(
        key="access_token",
        value=token,
        httponly=True,
        secure=False,
        samesite="lax",
        max_age=7 * 24 * 3600,
        path="/",
    )
    return response


@router.get("/api/auth/logout")
async def logout():
    response = RedirectResponse(url="/admin/login", status_code=HTTP_302_FOUND)
    response.delete_cookie("access_token", path="/")
    return response


@router.get("/admin/login")
async def login_page(request: Request, error: str = ""):
    admin = get_admin_or_none(request)
    if admin:
        return RedirectResponse(url="/admin/analytics", status_code=HTTP_302_FOUND)
    return templates.TemplateResponse(request, "login.html", {"error": error})
