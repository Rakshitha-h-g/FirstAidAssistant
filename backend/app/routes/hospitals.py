import math

import httpx
from fastapi import APIRouter, Query

from app.models.schemas import Hospital

router = APIRouter(prefix="/api", tags=["hospitals"])

USER_AGENT = "FirstAidAssistant/1.0 (first-aid-app; contact: local-dev)"


def _haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    radius = 6371.0
    d_lat = math.radians(lat2 - lat1)
    d_lon = math.radians(lon2 - lon1)
    a = (
        math.sin(d_lat / 2) ** 2
        + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(d_lon / 2) ** 2
    )
    return radius * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def _build_hospital_list(raw_results: list[dict], lat: float, lon: float) -> list[Hospital]:
    hospitals: list[Hospital] = []
    for item in raw_results:
        item_lat = float(item.get("lat", lat))
        item_lon = float(item.get("lon", lon))
        distance_km = _haversine_km(lat, lon, item_lat, item_lon)
        if distance_km > 15:
            continue
        name = item.get("name") or item.get("display_name", "Hospital").split(",")[0]
        hospitals.append(
            Hospital(
                name=name,
                address=item.get("display_name") or name,
                distance=f"{distance_km:.1f} km",
                lat=item_lat,
                lon=item_lon,
            )
        )

    hospitals.sort(key=lambda h: float(h.distance.split()[0]) if h.distance else 999)
    return hospitals[:5]


async def _overpass_search(lat: float, lon: float, radius_m: int = 15000) -> list[dict]:
    query = f"""
    [out:json][timeout:25];
    (
      node["amenity"="hospital"](around:{radius_m},{lat},{lon});
      way["amenity"="hospital"](around:{radius_m},{lat},{lon});
      node["amenity"="clinic"]["healthcare"~"hospital|clinic"](around:{radius_m},{lat},{lon});
      way["amenity"="clinic"]["healthcare"~"hospital|clinic"](around:{radius_m},{lat},{lon});
    );
    out center 20;
    """
    async with httpx.AsyncClient(timeout=35.0) as client:
        response = await client.post(
            "https://overpass-api.de/api/interpreter",
            data={"data": query},
            headers={"User-Agent": USER_AGENT},
        )
        response.raise_for_status()
        payload = response.json()

    results: list[dict] = []
    for element in payload.get("elements", []):
        tags = element.get("tags", {})
        name = tags.get("name") or tags.get("operator")
        if not name:
            continue

        if element.get("type") == "node":
            item_lat = element.get("lat")
            item_lon = element.get("lon")
        else:
            center = element.get("center") or {}
            item_lat = center.get("lat")
            item_lon = center.get("lon")

        if item_lat is None or item_lon is None:
            continue

        address_parts = [
            tags.get("addr:street"),
            tags.get("addr:city"),
            tags.get("addr:state"),
        ]
        address = ", ".join(part for part in address_parts if part) or name

        results.append(
            {
                "name": name,
                "lat": str(item_lat),
                "lon": str(item_lon),
                "display_name": address,
            }
        )

    return results


async def _nominatim_search(params: dict) -> list[dict]:
    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.get(
            "https://nominatim.openstreetmap.org/search",
            params=params,
            headers={"User-Agent": USER_AGENT},
        )
        response.raise_for_status()
        return response.json()


async def _nominatim_hospitals(lat: float, lon: float) -> list[dict]:
    delta = 0.08
    viewbox = f"{lon - delta},{lat + delta},{lon + delta},{lat - delta}"

    search_attempts = [
        {
            "format": "json",
            "limit": "10",
            "q": "hospital",
            "lat": str(lat),
            "lon": str(lon),
            "viewbox": viewbox,
            "bounded": "1",
        },
        {
            "format": "json",
            "limit": "10",
            "q": "hospital emergency",
            "lat": str(lat),
            "lon": str(lon),
            "viewbox": viewbox,
            "bounded": "1",
        },
        {
            "format": "json",
            "limit": "10",
            "q": "clinic",
            "lat": str(lat),
            "lon": str(lon),
            "viewbox": viewbox,
            "bounded": "1",
        },
    ]

    raw_results: list[dict] = []
    seen: set[str] = set()

    for params in search_attempts:
        if len(raw_results) >= 8:
            break
        try:
            data = await _nominatim_search(params)
        except httpx.HTTPError:
            continue

        for item in data:
            item_lat = item.get("lat")
            item_lon = item.get("lon")
            if not item_lat or not item_lon:
                continue
            key = f"{item_lat},{item_lon},{item.get('display_name', '')[:40]}"
            if key in seen:
                continue
            seen.add(key)
            raw_results.append(
                {
                    "name": item.get("name") or item.get("display_name", "Hospital").split(",")[0],
                    "lat": item_lat,
                    "lon": item_lon,
                    "display_name": item.get("display_name") or "Hospital",
                }
            )

    return raw_results


@router.get("/hospitals/nearby", response_model=list[Hospital])
async def nearby_hospitals(
    lat: float = Query(..., ge=-90, le=90),
    lon: float = Query(..., ge=-180, le=180),
) -> list[Hospital]:
    raw_results: list[dict] = []
    seen: set[str] = set()

    for source in (_overpass_search, _nominatim_hospitals):
        try:
            found = await source(lat, lon)
        except httpx.HTTPError:
            continue

        for item in found:
            key = f"{item.get('lat')},{item.get('lon')},{item.get('name', '')[:40]}"
            if key in seen:
                continue
            seen.add(key)
            raw_results.append(item)

        if len(raw_results) >= 5:
            break

    return _build_hospital_list(raw_results, lat, lon)
