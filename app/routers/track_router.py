from fastapi import APIRouter, Request
from user_agents import parse as parse_ua

from app.models import Visit
from app.geoip import get_location

router = APIRouter()


def get_client_ip(request: Request) -> str:
    real_ip = request.headers.get("x-real-ip")
    if real_ip:
        return real_ip
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    client = request.client
    return client.host if client else "unknown"


@router.api_route("/api/track", methods=["GET", "POST"])
async def track(
    request: Request,
    website_id: str = "",
    referrer: str = "",
    referrer_url: str = "",
    page_url: str = "",
    screen: str = "",
    lang: str = "",
    tz: str = "",
):
    if not website_id:
        return {"status": "error", "message": "missing website_id"}

    from app.models import Website

    website = await Website.get_or_none(id=website_id)
    if not website:
        return {"status": "error", "message": "invalid website_id"}

    ip = get_client_ip(request)
    location = await get_location(ip)
    user_agent_str = request.headers.get("user-agent", "")

    browser = None
    os_name = None
    device_type = None
    if user_agent_str:
        ua = parse_ua(user_agent_str)
        browser = f"{ua.browser.family} {ua.browser.version_string}" if ua.browser.family else None
        os_name = f"{ua.os.family} {ua.os.version_string}" if ua.os.family else None
        if ua.is_mobile:
            device_type = "mobile"
        elif ua.is_tablet:
            device_type = "tablet"
        elif ua.is_pc:
            device_type = "desktop"

    await Visit.create(
        website=website,
        referrer=referrer or None,
        referrer_url=referrer_url or None,
        ip=ip,
        country=location["country"],
        city=location["city"],
        latitude=location["latitude"],
        longitude=location["longitude"],
        user_agent=user_agent_str or None,
        browser=browser,
        os=os_name,
        device_type=device_type,
        page_url=page_url or None,
        screen_resolution=screen or None,
        language=lang or None,
        timezone=tz or None,
    )

    return {"status": "ok"}
