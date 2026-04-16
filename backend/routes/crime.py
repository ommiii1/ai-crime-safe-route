"""Crime data CRUD API routes."""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import List, Optional
from datetime import datetime
from database import get_db
from models import Crime
from schemas import CrimeCreate, CrimeUpdate, CrimeResponse, RiskPredictionRequest, RiskPredictionResponse
from auth import get_current_user, get_optional_user
from ml.model import predictor

router = APIRouter(prefix="/api/crimes", tags=["crimes"])


@router.get("/", response_model=List[CrimeResponse])
async def get_crimes(
    skip: int = 0,
    limit: int = Query(default=500, le=2000),
    crime_type: Optional[str] = None,
    severity_min: Optional[int] = None,
    severity_max: Optional[int] = None,
    status: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Get all crime records with optional filters."""
    query = db.query(Crime)

    if crime_type:
        query = query.filter(Crime.crime_type == crime_type)
    if severity_min:
        query = query.filter(Crime.severity >= severity_min)
    if severity_max:
        query = query.filter(Crime.severity <= severity_max)
    if status:
        query = query.filter(Crime.status == status)

    return query.order_by(Crime.timestamp.desc()).offset(skip).limit(limit).all()


@router.get("/heatmap")
async def get_heatmap_data(
    db: Session = Depends(get_db)
):
    """Get crime data formatted for heatmap visualization."""
    crimes = db.query(
        Crime.latitude, Crime.longitude, Crime.severity
    ).all()

    return [
        {
            "lat": c.latitude,
            "lng": c.longitude,
            "intensity": c.severity / 5.0
        }
        for c in crimes
    ]


@router.get("/types")
async def get_crime_types(db: Session = Depends(get_db)):
    """Get distinct crime types."""
    types = db.query(Crime.crime_type).distinct().all()
    return [t[0] for t in types]


@router.get("/{crime_id}", response_model=CrimeResponse)
async def get_crime(crime_id: int, db: Session = Depends(get_db)):
    """Get a specific crime record by ID."""
    crime = db.query(Crime).filter(Crime.id == crime_id).first()
    if not crime:
        raise HTTPException(status_code=404, detail="Crime record not found")
    return crime


@router.post("/", response_model=CrimeResponse)
async def create_crime(
    crime: CrimeCreate,
    db: Session = Depends(get_db)
):
    """Create a new crime record."""
    db_crime = Crime(**crime.model_dump())
    db.add(db_crime)
    db.commit()
    db.refresh(db_crime)
    return db_crime


@router.put("/{crime_id}", response_model=CrimeResponse)
async def update_crime(
    crime_id: int,
    crime_update: CrimeUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    """Update a crime record (authenticated users only)."""
    crime = db.query(Crime).filter(Crime.id == crime_id).first()
    if not crime:
        raise HTTPException(status_code=404, detail="Crime record not found")

    update_data = crime_update.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(crime, key, value)

    db.commit()
    db.refresh(crime)
    return crime


@router.delete("/{crime_id}")
async def delete_crime(
    crime_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    """Delete a crime record (authenticated users only)."""
    crime = db.query(Crime).filter(Crime.id == crime_id).first()
    if not crime:
        raise HTTPException(status_code=404, detail="Crime record not found")

    db.delete(crime)
    db.commit()
    return {"message": "Crime record deleted"}


@router.post("/predict", response_model=RiskPredictionResponse)
async def predict_risk(request: RiskPredictionRequest):
    """Predict crime risk for a specific location and time."""
    result = predictor.predict(
        request.latitude,
        request.longitude,
        request.hour,
        request.day_of_week,
        request.month
    )
    return RiskPredictionResponse(
        latitude=request.latitude,
        longitude=request.longitude,
        risk_score=result["risk_score"],
        risk_level=result["risk_level"],
        hour=request.hour,
        day_of_week=request.day_of_week,
        month=request.month
    )


@router.get("/predict/grid")
async def predict_risk_grid(
    lat_min: float = Query(...),
    lat_max: float = Query(...),
    lon_min: float = Query(...),
    lon_max: float = Query(...),
    grid_size: int = Query(default=15, le=30),
    hour: int = Query(default=12, ge=0, le=23),
    day_of_week: int = Query(default=0, ge=0, le=6),
    month: int = Query(default=1, ge=1, le=12)
):
    """Get risk predictions for a grid of points (for heatmap overlay)."""
    results = predictor.predict_grid(
        lat_min, lat_max, lon_min, lon_max,
        grid_size, hour, day_of_week, month
    )
    return results
