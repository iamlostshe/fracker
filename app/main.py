from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import RedirectResponse, JSONResponse
from starlette.status import HTTP_302_FOUND
from tortoise.contrib.fastapi import register_tortoise

from app.config import settings
from app.auth import init_auth, verify_token
from app.routers.auth_router import router as auth_router
from app.routers.track_router import router as track_router
from app.routers.websites_router import router as websites_router
from app.routers.analytics_router import router as analytics_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_auth()
    yield


app = FastAPI(lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


class AdminAuthMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        path = request.url.path

        public_prefixes = [
            "/admin/login",
            "/api/auth/login",
            "/api/auth/logout",
            "/script.js",
            "/api/track",
            "/static",
        ]
        if any(path.startswith(p) for p in public_prefixes) or path in ("/",):
            return await call_next(request)

        if path.startswith("/admin") or path.startswith("/api/admin"):
            token = request.cookies.get("access_token")
            if not token or not verify_token(token):
                if path.startswith("/api/"):
                    return JSONResponse(
                        status_code=401, content={"detail": "Unauthorized"}
                    )
                return RedirectResponse(
                    url="/admin/login", status_code=HTTP_302_FOUND
                )

        return await call_next(request)


app.add_middleware(AdminAuthMiddleware)

register_tortoise(
    app,
    db_url=settings.database_url,
    modules={"models": ["app.models"]},
    generate_schemas=True,
    add_exception_handlers=True,
)

app.mount("/static", StaticFiles(directory="app/static"), name="static")

app.include_router(auth_router)
app.include_router(track_router)
app.include_router(websites_router)
app.include_router(analytics_router)

from app.templating import templates


@app.get("/script.js")
async def get_script():
    return FileResponse("app/static/script.js", media_type="application/javascript")


@app.get("/")
async def root():
    return RedirectResponse(url="/admin/analytics", status_code=HTTP_302_FOUND)


@app.get("/admin")
async def admin_root():
    return RedirectResponse(url="/admin/analytics", status_code=HTTP_302_FOUND)
