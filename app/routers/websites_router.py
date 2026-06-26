from fastapi import APIRouter, Request, Depends, HTTPException
from fastapi.responses import RedirectResponse
from starlette.status import HTTP_302_FOUND

from app.models import Website
from app.auth import get_admin_or_none
from app.templating import templates
from app.utils import public_base_url

router = APIRouter()


def require_admin_api(request: Request):
    admin = get_admin_or_none(request)
    if not admin:
        raise HTTPException(status_code=401, detail="Unauthorized")
    return admin


@router.get("/admin/websites")
async def websites_page(request: Request):
    admin = get_admin_or_none(request)
    if not admin:
        return RedirectResponse(url="/admin/login", status_code=HTTP_302_FOUND)

    sites = await Website.all().order_by("-created_at")
    host = public_base_url(request)
    return templates.TemplateResponse(
        request, "websites.html",
        {
            "sites": sites,
            "active": "websites",
            "host": host,
        },
    )


@router.post("/api/admin/websites")
async def create_website(request: Request, admin=Depends(require_admin_api)):
    data = await request.json()
    name = data.get("name", "").strip()
    domain = data.get("domain", "").strip()

    if not name or not domain:
        raise HTTPException(status_code=400, detail="name and domain are required")

    site = await Website.create(name=name, domain=domain)
    return {
        "id": str(site.id),
        "name": site.name,
        "domain": site.domain,
    }


@router.delete("/api/admin/websites/{site_id}")
async def delete_website(site_id: str, admin=Depends(require_admin_api)):
    site = await Website.get_or_none(id=site_id)
    if not site:
        raise HTTPException(status_code=404, detail="Site not found")

    await site.delete()
    return {"status": "ok"}
