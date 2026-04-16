"""Safe routing API endpoints."""

from fastapi import APIRouter, Depends
from schemas import RouteRequest
from services.dijkstra import find_routes
from datetime import datetime

router = APIRouter(prefix="/api/routes", tags=["routing"])


@router.post("/find")
async def find_safe_routes(request: RouteRequest):
    """
    Find safest routes between two points using Dijkstra's algorithm
    with crime risk as edge weights.
    Returns up to 3 route alternatives: Safest, Balanced, Shortest.
    """
    routes = find_routes(
        start_lat=request.start_lat,
        start_lng=request.start_lng,
        end_lat=request.end_lat,
        end_lng=request.end_lng,
        hour=request.hour,
        day_of_week=request.day_of_week,
        month=request.month
    )

    return {
        "routes": routes,
        "request": {
            "start": {"lat": request.start_lat, "lng": request.start_lng},
            "end": {"lat": request.end_lat, "lng": request.end_lng},
            "time_context": {
                "hour": request.hour,
                "day_of_week": request.day_of_week,
                "month": request.month
            }
        }
    }


@router.get("/risk-along-path")
async def get_risk_along_path(
    start_lat: float,
    start_lng: float,
    end_lat: float,
    end_lng: float
):
    """Get risk scores along a straight path between two points."""
    from ml.model import predictor
    import numpy as np

    now = datetime.now()
    num_points = 20
    lats = np.linspace(start_lat, end_lat, num_points)
    lngs = np.linspace(start_lng, end_lng, num_points)

    points = []
    for lat, lng in zip(lats, lngs):
        risk = predictor.predict(float(lat), float(lng), now.hour, now.weekday(), now.month)
        points.append({
            "lat": round(float(lat), 6),
            "lng": round(float(lng), 6),
            "risk_score": risk["risk_score"],
            "risk_level": risk["risk_level"]
        })

    return {"points": points}
