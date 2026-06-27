from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Request, Depends, HTTPException, Query
from fastapi.responses import RedirectResponse
from starlette.status import HTTP_302_FOUND

from app.models import Website, Visit, ReferrerAlias
from app.auth import get_admin_or_none, require_admin_api
from app.templating import templates
from app.utils import public_base_url

router = APIRouter()


def parse_period(period: str, date_from: str = "", date_to: str = ""):
    now = datetime.now(timezone.utc)
    if period == "custom" and date_from and date_to:
        dt_from = datetime.fromisoformat(date_from).replace(tzinfo=timezone.utc) if "T" in date_from else datetime.strptime(date_from, "%Y-%m-%d").replace(tzinfo=timezone.utc)
        dt_to = datetime.fromisoformat(date_to).replace(tzinfo=timezone.utc) if "T" in date_to else datetime.strptime(date_to, "%Y-%m-%d").replace(tzinfo=timezone.utc, hour=23, minute=59, second=59)
        return dt_from, dt_to
    elif period == "6h":
        return now - timedelta(hours=6), now
    elif period == "7d":
        return now - timedelta(days=7), now
    else:
        return now - timedelta(days=1), now


def get_bucket_key(dt: datetime, period: str) -> str:
    if period == "7d":
        return dt.strftime("%Y-%m-%d")
    elif period == "6h":
        bucket_minutes = 10
        minutes = (dt.minute // bucket_minutes) * bucket_minutes
        return dt.replace(minute=minutes, second=0, microsecond=0).isoformat()
    else:
        return dt.replace(minute=0, second=0, microsecond=0).isoformat()


async def get_filtered_visits(
    website_id: str,
    dt_from: datetime,
    dt_to: datetime,
    referrers: list[str] | None = None,
):
    q = Visit.filter(
        website_id=website_id,
        created_at__gte=dt_from,
        created_at__lte=dt_to,
    )
    if referrers:
        q = q.filter(referrer__in=referrers)
    return await q.all()


@router.get("/admin/analytics")
async def analytics_page(request: Request):
    admin = get_admin_or_none(request)
    if not admin:
        return RedirectResponse(url="/admin/login", status_code=HTTP_302_FOUND)

    site_id = request.query_params.get("site_id")
    sites = await Website.all().order_by("name")
    host = public_base_url(request)
    return templates.TemplateResponse(
        request, "analytics.html",
        {
            "sites": sites,
            "active_site_id": site_id,
            "host": host,
        },
    )


@router.get("/api/admin/analytics/filters")
async def get_filters(
    request: Request,
    website_id: str = Query(...),
    admin=Depends(require_admin_api),
):
    if not website_id:
        raise HTTPException(status_code=400, detail="website_id required")

    referrers = await Visit.filter(website_id=website_id).distinct().values_list("referrer", flat=True)
    referrers = sorted([r for r in referrers if r])

    aliases = await ReferrerAlias.filter(website_id=website_id).all()
    alias_map = {a.value: a.name for a in aliases}

    return {"referrers": referrers, "aliases": alias_map}


@router.get("/api/admin/analytics/overview")
async def get_overview(
    request: Request,
    website_id: str = Query(...),
    period: str = Query("24h"),
    date_from: str = Query(""),
    date_to: str = Query(""),
    referrers: str = Query(""),
    admin=Depends(require_admin_api),
):
    dt_from, dt_to = parse_period(period, date_from, date_to)
    ref_list = referrers.split(",") if referrers else None
    visits = await get_filtered_visits(website_id, dt_from, dt_to, ref_list)

    unique_ips = len(set(v.ip for v in visits))
    countries = set(v.country for v in visits if v.country)
    referrer_set = set(v.referrer for v in visits if v.referrer)

    return {
        "total_visits": len(visits),
        "unique_ips": unique_ips,
        "countries_count": len(countries),
        "referrers_count": len(referrer_set),
    }


@router.get("/api/admin/analytics/timeline")
async def get_timeline(
    request: Request,
    website_id: str = Query(...),
    period: str = Query("24h"),
    date_from: str = Query(""),
    date_to: str = Query(""),
    referrers: str = Query(""),
    admin=Depends(require_admin_api),
):
    dt_from, dt_to = parse_period(period, date_from, date_to)
    ref_list = referrers.split(",") if referrers else None
    visits = await get_filtered_visits(website_id, dt_from, dt_to, ref_list)

    aliases = await ReferrerAlias.filter(website_id=website_id).all()
    alias_map = {a.value: a.name for a in aliases}

    ref_buckets = defaultdict(lambda: defaultdict(int))
    for v in visits:
        key = get_bucket_key(v.created_at, period)
        ref = alias_map.get(v.referrer) if v.referrer else None
        if not ref:
            ref = v.referrer or "(direct)"
        ref_buckets[ref][key] += 1

    ref_totals = {ref: sum(b.values()) for ref, b in ref_buckets.items()}
    top_refs = sorted(ref_totals, key=ref_totals.get, reverse=True)[:12]

    timeline = {}
    for ref in top_refs:
        timeline[ref] = sorted(
            [{"date": k, "count": v} for k, v in ref_buckets[ref].items()],
            key=lambda x: x["date"],
        )

    if len(ref_buckets) > 12:
        other_buckets = defaultdict(int)
        for ref, buckets in ref_buckets.items():
            if ref not in top_refs:
                for k, v in buckets.items():
                    other_buckets[k] += v
        if other_buckets:
            timeline["(other)"] = sorted(
                [{"date": k, "count": v} for k, v in other_buckets.items()],
                key=lambda x: x["date"],
            )

    return {"timeline": timeline}


@router.get("/api/admin/analytics/browsers")
async def get_browsers(
    request: Request,
    website_id: str = Query(...),
    period: str = Query("24h"),
    date_from: str = Query(""),
    date_to: str = Query(""),
    referrers: str = Query(""),
    admin=Depends(require_admin_api),
):
    dt_from, dt_to = parse_period(period, date_from, date_to)
    ref_list = referrers.split(",") if referrers else None
    visits = await get_filtered_visits(website_id, dt_from, dt_to, ref_list)

    browser_counter = Counter(v.browser or "Unknown" for v in visits)
    os_counter = Counter(v.os or "Unknown" for v in visits if v.os)

    browsers = sorted(
        [{"browser": k, "count": v} for k, v in browser_counter.items()],
        key=lambda x: -x["count"],
    )
    oss = sorted(
        [{"os": k, "count": v} for k, v in os_counter.items()],
        key=lambda x: -x["count"],
    )

    return {"browsers": browsers, "oss": oss}


@router.get("/api/admin/analytics/countries")
async def get_countries(
    request: Request,
    website_id: str = Query(...),
    period: str = Query("24h"),
    date_from: str = Query(""),
    date_to: str = Query(""),
    referrers: str = Query(""),
    admin=Depends(require_admin_api),
):
    dt_from, dt_to = parse_period(period, date_from, date_to)
    ref_list = referrers.split(",") if referrers else None
    visits = await get_filtered_visits(website_id, dt_from, dt_to, ref_list)

    counter = Counter(v.country or "Unknown" for v in visits)
    countries = sorted(
        [{"country": k, "count": v} for k, v in counter.items()],
        key=lambda x: -x["count"],
    )
    return {"countries": countries}


@router.get("/api/admin/analytics/referrers")
async def get_referrers(
    request: Request,
    website_id: str = Query(...),
    period: str = Query("24h"),
    date_from: str = Query(""),
    date_to: str = Query(""),
    referrers: str = Query(""),
    admin=Depends(require_admin_api),
):
    dt_from, dt_to = parse_period(period, date_from, date_to)
    ref_list = referrers.split(",") if referrers else None
    visits = await get_filtered_visits(website_id, dt_from, dt_to, ref_list)

    aliases = await ReferrerAlias.filter(website_id=website_id).all()
    alias_map = {a.value: a.name for a in aliases}

    counter = Counter(v.referrer or "(direct)" for v in visits)
    result = sorted(
        [{"referrer": alias_map.get(k, k), "count": v} for k, v in counter.items()],
        key=lambda x: -x["count"],
    )
    return {"referrers": result}


@router.get("/api/admin/analytics/referrer-aliases")
async def get_referrer_aliases(
    website_id: str = Query(...),
    admin=Depends(require_admin_api),
):
    aliases = await ReferrerAlias.filter(website_id=website_id).all()
    return {"aliases": [{"id": a.id, "value": a.value, "name": a.name} for a in aliases]}


@router.put("/api/admin/analytics/referrer-aliases")
async def set_referrer_alias(
    request: Request,
    admin=Depends(require_admin_api),
):
    data = await request.json()
    website_id = data.get("website_id")
    value = data.get("value", "").strip()
    name = data.get("name", "").strip()

    if not website_id or not value or not name:
        raise HTTPException(status_code=400, detail="website_id, value, and name are required")

    alias, _ = await ReferrerAlias.update_or_create(
        website_id=website_id,
        value=value,
        defaults={"name": name},
    )
    return {"id": alias.id, "value": alias.value, "name": alias.name}


@router.delete("/api/admin/analytics/referrer-aliases/{alias_id}")
async def delete_referrer_alias(
    alias_id: int,
    admin=Depends(require_admin_api),
):
    alias = await ReferrerAlias.get_or_none(id=alias_id)
    if not alias:
        raise HTTPException(status_code=404, detail="Alias not found")
    await alias.delete()
    return {"status": "ok"}
