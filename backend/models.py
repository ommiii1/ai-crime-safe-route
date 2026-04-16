"""SQLAlchemy ORM models for Users, Crimes, and SOS Alerts."""

from sqlalchemy import Column, Integer, String, Float, DateTime, Boolean, ForeignKey, Text
from sqlalchemy.orm import relationship
from database import Base
from datetime import datetime


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    email = Column(String(100), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(100))
    phone = Column(String(20))
    is_admin = Column(Boolean, default=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    sos_alerts = relationship("SOSAlert", back_populates="user")


class Crime(Base):
    __tablename__ = "crimes"

    id = Column(Integer, primary_key=True, index=True)
    latitude = Column(Float, nullable=False, index=True)
    longitude = Column(Float, nullable=False, index=True)
    crime_type = Column(String(50), nullable=False, index=True)
    description = Column(Text)
    severity = Column(Integer, default=1)  # 1 (minor) to 5 (critical)
    timestamp = Column(DateTime, nullable=False, index=True)
    reported_by = Column(String(100))
    status = Column(String(20), default="reported")  # reported, verified, resolved
    created_at = Column(DateTime, default=datetime.utcnow)


class SOSAlert(Base):
    __tablename__ = "sos_alerts"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    message = Column(Text)
    status = Column(String(20), default="active")  # active, responded, resolved
    created_at = Column(DateTime, default=datetime.utcnow)
    resolved_at = Column(DateTime, nullable=True)

    user = relationship("User", back_populates="sos_alerts")
