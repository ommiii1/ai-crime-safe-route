"""SOS alert endpoints with live location."""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List
from datetime import datetime
from database import get_db
from models import SOSAlert, User
from schemas import SOSCreate, SOSResponse, SOSUpdate
from auth import get_current_user, get_current_admin

router = APIRouter(prefix="/api/sos", tags=["sos"])


@router.post("/", response_model=SOSResponse)
async def create_sos_alert(
    sos: SOSCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Create an SOS alert with live location."""
    alert = SOSAlert(
        user_id=current_user.id,
        latitude=sos.latitude,
        longitude=sos.longitude,
        message=sos.message or "Emergency! I need help!"
    )
    db.add(alert)
    db.commit()
    db.refresh(alert)

    return SOSResponse(
        id=alert.id,
        user_id=alert.user_id,
        latitude=alert.latitude,
        longitude=alert.longitude,
        message=alert.message,
        status=alert.status,
        created_at=alert.created_at,
        resolved_at=alert.resolved_at,
        username=current_user.username
    )


@router.get("/", response_model=List[SOSResponse])
async def get_sos_alerts(
    status: str = Query(default=None),
    limit: int = Query(default=50, le=200),
    db: Session = Depends(get_db)
):
    """Get SOS alerts, optionally filtered by status."""
    query = db.query(SOSAlert).join(User)

    if status:
        query = query.filter(SOSAlert.status == status)

    alerts = query.order_by(SOSAlert.created_at.desc()).limit(limit).all()

    return [
        SOSResponse(
            id=a.id,
            user_id=a.user_id,
            latitude=a.latitude,
            longitude=a.longitude,
            message=a.message,
            status=a.status,
            created_at=a.created_at,
            resolved_at=a.resolved_at,
            username=a.user.username
        )
        for a in alerts
    ]


@router.get("/active", response_model=List[SOSResponse])
async def get_active_alerts(db: Session = Depends(get_db)):
    """Get all active SOS alerts."""
    alerts = db.query(SOSAlert).join(User).filter(
        SOSAlert.status == "active"
    ).order_by(SOSAlert.created_at.desc()).all()

    return [
        SOSResponse(
            id=a.id,
            user_id=a.user_id,
            latitude=a.latitude,
            longitude=a.longitude,
            message=a.message,
            status=a.status,
            created_at=a.created_at,
            resolved_at=a.resolved_at,
            username=a.user.username
        )
        for a in alerts
    ]


@router.put("/{alert_id}", response_model=SOSResponse)
async def update_sos_status(
    alert_id: int,
    update: SOSUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update SOS alert status."""
    alert = db.query(SOSAlert).filter(SOSAlert.id == alert_id).first()
    if not alert:
        raise HTTPException(status_code=404, detail="SOS alert not found")

    # Only allow owner or admin to update
    if alert.user_id != current_user.id and not current_user.is_admin:
        raise HTTPException(status_code=403, detail="Not authorized")

    alert.status = update.status
    if update.status == "resolved":
        alert.resolved_at = datetime.utcnow()

    db.commit()
    db.refresh(alert)

    user = db.query(User).filter(User.id == alert.user_id).first()
    return SOSResponse(
        id=alert.id,
        user_id=alert.user_id,
        latitude=alert.latitude,
        longitude=alert.longitude,
        message=alert.message,
        status=alert.status,
        created_at=alert.created_at,
        resolved_at=alert.resolved_at,
        username=user.username if user else None
    )


@router.get("/my-alerts", response_model=List[SOSResponse])
async def get_my_alerts(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get current user's SOS alerts."""
    alerts = db.query(SOSAlert).filter(
        SOSAlert.user_id == current_user.id
    ).order_by(SOSAlert.created_at.desc()).all()

    return [
        SOSResponse(
            id=a.id,
            user_id=a.user_id,
            latitude=a.latitude,
            longitude=a.longitude,
            message=a.message,
            status=a.status,
            created_at=a.created_at,
            resolved_at=a.resolved_at,
            username=current_user.username
        )
        for a in alerts
    ]
