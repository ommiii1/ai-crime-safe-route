"""Pydantic schemas for request/response validation."""

from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List
from datetime import datetime


# ─── Auth Schemas ─────────────────────────────────────────────

class UserCreate(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    email: str = Field(..., max_length=100)
    password: str = Field(..., min_length=6)
    full_name: Optional[str] = None
    phone: Optional[str] = None


class UserLogin(BaseModel):
    username: str
    password: str


class UserResponse(BaseModel):
    id: int
    username: str
    email: str
    full_name: Optional[str]
    phone: Optional[str]
    is_admin: bool
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True


class Token(BaseModel):
    access_token: str
    token_type: str
    user: UserResponse


# ─── Crime Schemas ────────────────────────────────────────────

class CrimeCreate(BaseModel):
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)
    crime_type: str = Field(..., max_length=50)
    description: Optional[str] = None
    severity: int = Field(default=1, ge=1, le=5)
    timestamp: datetime
    reported_by: Optional[str] = None


class CrimeUpdate(BaseModel):
    crime_type: Optional[str] = None
    description: Optional[str] = None
    severity: Optional[int] = Field(default=None, ge=1, le=5)
    status: Optional[str] = None


class CrimeResponse(BaseModel):
    id: int
    latitude: float
    longitude: float
    crime_type: str
    description: Optional[str]
    severity: int
    timestamp: datetime
    reported_by: Optional[str]
    status: str
    created_at: datetime

    class Config:
        from_attributes = True


# ─── Risk Prediction Schemas ─────────────────────────────────

class RiskPredictionRequest(BaseModel):
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)
    hour: int = Field(default=12, ge=0, le=23)
    day_of_week: int = Field(default=0, ge=0, le=6)
    month: int = Field(default=1, ge=1, le=12)


class RiskPredictionResponse(BaseModel):
    latitude: float
    longitude: float
    risk_score: float
    risk_level: str  # low, medium, high
    hour: int
    day_of_week: int
    month: int


# ─── Routing Schemas ──────────────────────────────────────────

class RouteRequest(BaseModel):
    start_lat: float = Field(..., ge=-90, le=90)
    start_lng: float = Field(..., ge=-180, le=180)
    end_lat: float = Field(..., ge=-90, le=90)
    end_lng: float = Field(..., ge=-180, le=180)
    hour: int = Field(default=12, ge=0, le=23)
    day_of_week: int = Field(default=0, ge=0, le=6)
    month: int = Field(default=1, ge=1, le=12)


class RoutePoint(BaseModel):
    lat: float
    lng: float
    risk_score: float


class RouteResponse(BaseModel):
    route_id: int
    label: str  # "Safest", "Moderate", "Fastest"
    points: List[RoutePoint]
    total_risk: float
    avg_risk: float
    risk_level: str
    distance_km: float
    color: str


# ─── SOS Schemas ──────────────────────────────────────────────

class SOSCreate(BaseModel):
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)
    message: Optional[str] = None


class SOSResponse(BaseModel):
    id: int
    user_id: int
    latitude: float
    longitude: float
    message: Optional[str]
    status: str
    created_at: datetime
    resolved_at: Optional[datetime]
    username: Optional[str] = None

    class Config:
        from_attributes = True


class SOSUpdate(BaseModel):
    status: str = Field(..., pattern="^(active|responded|resolved)$")


# ─── Admin Analytics Schemas ─────────────────────────────────

class CrimeStats(BaseModel):
    total_crimes: int
    high_severity: int
    medium_severity: int
    low_severity: int
    crimes_today: int
    crimes_this_week: int
    crimes_this_month: int
    active_sos: int
    total_users: int


class CrimeTypeCount(BaseModel):
    crime_type: str
    count: int


class HourlyCrimeCount(BaseModel):
    hour: int
    count: int


class DailyCrimeCount(BaseModel):
    date: str
    count: int
