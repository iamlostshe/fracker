import httpx

API_URL = "http://ip-api.com/json/{ip}?fields=status,country,city,lat,lon"


async def get_location(ip: str) -> dict:
    if ip in ("127.0.0.1", "::1", "localhost", "unknown"):
        return {"country": None, "city": None, "latitude": None, "longitude": None}

    try:
        async with httpx.AsyncClient(timeout=5) as client:
            resp = await client.get(API_URL.format(ip=ip))
            if resp.status_code != 200:
                return {"country": None, "city": None, "latitude": None, "longitude": None}
            data = resp.json()
            if data.get("status") != "success":
                return {"country": None, "city": None, "latitude": None, "longitude": None}
            return {
                "country": data.get("country"),
                "city": data.get("city"),
                "latitude": data.get("lat"),
                "longitude": data.get("lon"),
            }
    except Exception:
        return {"country": None, "city": None, "latitude": None, "longitude": None}
