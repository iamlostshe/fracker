from fastapi import APIRouter, Request, Depends, HTTPException

from app.models import Website
from app.auth import require_admin_api

router = APIRouter()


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
