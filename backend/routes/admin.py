"""Admin dashboard analytics endpoints."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func, cast, Integer, literal_column
from datetime import datetime, timedelta
from database import get_db
from models import Crime, User, SOSAlert
from schemas import CrimeStats, CrimeTypeCount, HourlyCrimeCount, DailyCrimeCount
from auth import get_current_admin
from ml.model import predictor

router = APIRouter(prefix="/api/admin", tags=["admin"])


@router.get("/stats", response_model=CrimeStats)
async def get_crime_stats(db: Session = Depends(get_db)):
    """Get overall crime statistics for the dashboard."""
    now = datetime.utcnow()
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    week_start = today_start - timedelta(days=7)
    month_start = today_start - timedelta(days=30)

    total_crimes = db.query(func.count(Crime.id)).scalar()
    high_severity = db.query(func.count(Crime.id)).filter(Crime.severity >= 4).scalar()
    medium_severity = db.query(func.count(Crime.id)).filter(
        Crime.severity >= 2, Crime.severity <= 3
    ).scalar()
    low_severity = db.query(func.count(Crime.id)).filter(Crime.severity <= 1).scalar()

    crimes_today = db.query(func.count(Crime.id)).filter(
        Crime.timestamp >= today_start
    ).scalar()
    crimes_this_week = db.query(func.count(Crime.id)).filter(
        Crime.timestamp >= week_start
    ).scalar()
    crimes_this_month = db.query(func.count(Crime.id)).filter(
        Crime.timestamp >= month_start
    ).scalar()

    active_sos = db.query(func.count(SOSAlert.id)).filter(
        SOSAlert.status == "active"
    ).scalar()

    total_users = db.query(func.count(User.id)).scalar()

    return CrimeStats(
        total_crimes=total_crimes,
        high_severity=high_severity,
        medium_severity=medium_severity,
        low_severity=low_severity,
        crimes_today=crimes_today,
        crimes_this_week=crimes_this_week,
        crimes_this_month=crimes_this_month,
        active_sos=active_sos,
        total_users=total_users
    )


@router.get("/crimes-by-type")
async def get_crimes_by_type(db: Session = Depends(get_db)):
    """Get crime count grouped by type."""
    results = db.query(
        Crime.crime_type,
        func.count(Crime.id).label("count")
    ).group_by(Crime.crime_type).order_by(func.count(Crime.id).desc()).all()

    return [{"crime_type": r[0], "count": r[1]} for r in results]


@router.get("/crimes-by-hour")
async def get_crimes_by_hour(db: Session = Depends(get_db)):
    """Get crime count grouped by hour of day."""
    # Use Python-level processing for SQLite compatibility
    crimes = db.query(Crime.timestamp).all()
    hour_counts = {}
    for (ts,) in crimes:
        if ts:
            h = ts.hour if hasattr(ts, 'hour') else int(str(ts)[11:13]) if len(str(ts)) > 13 else 0
            hour_counts[h] = hour_counts.get(h, 0) + 1
    return [{"hour": h, "count": hour_counts.get(h, 0)} for h in range(24)]


@router.get("/crimes-by-day")
async def get_crimes_by_day(
    days: int = 30,
    db: Session = Depends(get_db)
):
    """Get crime count grouped by day for the last N days."""
    start_date = datetime.utcnow() - timedelta(days=days)
    crimes = db.query(Crime.timestamp).filter(Crime.timestamp >= start_date).all()
    day_counts = {}
    for (ts,) in crimes:
        if ts:
            day_str = str(ts)[:10]
            day_counts[day_str] = day_counts.get(day_str, 0) + 1
    sorted_days = sorted(day_counts.items())
    return [{"date": d, "count": c} for d, c in sorted_days]


@router.get("/crimes-by-severity")
async def get_crimes_by_severity(db: Session = Depends(get_db)):
    """Get crime count grouped by severity level."""
    results = db.query(
        Crime.severity,
        func.count(Crime.id).label("count")
    ).group_by(Crime.severity).order_by(Crime.severity).all()

    return [{"severity": r[0], "count": r[1]} for r in results]


@router.get("/hotspots")
async def get_crime_hotspots(
    limit: int = 10,
    db: Session = Depends(get_db)
):
    """Get top crime hotspot areas (clustered by approximate location)."""
    # Python-level clustering for cross-DB compatibility
    crimes = db.query(Crime.latitude, Crime.longitude, Crime.severity).all()
    clusters = {}
    for lat, lon, sev in crimes:
        key = (round(lat, 2), round(lon, 2))
        if key not in clusters:
            clusters[key] = {"count": 0, "total_sev": 0}
        clusters[key]["count"] += 1
        clusters[key]["total_sev"] += sev

    hotspots = sorted(clusters.items(), key=lambda x: -x[1]["count"])[:limit]
    return [
        {
            "latitude": float(k[0]),
            "longitude": float(k[1]),
            "crime_count": v["count"],
            "avg_severity": round(v["total_sev"] / v["count"], 2)
        }
        for k, v in hotspots
    ]


@router.post("/retrain")
async def retrain_model(
    current_admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    """Retrain the ML crime prediction model with latest data."""
    crimes = db.query(Crime).all()
    crime_data = [
        {
            "latitude": c.latitude,
            "longitude": c.longitude,
            "timestamp": c.timestamp,
            "severity": c.severity
        }
        for c in crimes
    ]

    success = predictor.train(crime_data)

    if success:
        return {"message": "Model retrained successfully", "records_used": len(crime_data)}
    else:
        raise HTTPException(
            status_code=400,
            detail="Not enough data to train model. Need at least 10 crime records."
        )


@router.get("/users")
async def get_all_users(
    current_admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    """Get all registered users (admin only)."""
    users = db.query(User).order_by(User.created_at.desc()).all()
    return [
        {
            "id": u.id,
            "username": u.username,
            "email": u.email,
            "full_name": u.full_name,
            "is_admin": u.is_admin,
            "is_active": u.is_active,
            "created_at": u.created_at.isoformat()
        }
        for u in users
    ]
