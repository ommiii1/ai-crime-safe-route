# 🛡️ SafeRoute AI - Crime Prediction & Safe Route Finder

An AI-powered system that predicts crime risk using machine learning and finds the safest routes using Dijkstra's algorithm with crime risk as edge weights.

![Python](https://img.shields.io/badge/Python-3.10+-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-0.104-green)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-15+-blue)
![scikit-learn](https://img.shields.io/badge/ML-scikit--learn-orange)

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    Frontend (Leaflet + JS)                  │
│  ┌──────────┐ ┌───────────┐ ┌────────┐ ┌───────────────┐   │
│  │ Map +    │ │ Route     │ │ SOS    │ │ Admin         │   │
│  │ Heatmap  │ │ Finder    │ │ Alert  │ │ Dashboard     │   │
│  └──────────┘ └───────────┘ └────────┘ └───────────────┘   │
└────────────────────────┬────────────────────────────────────┘
                         │ REST API
┌────────────────────────▼────────────────────────────────────┐
│                  FastAPI Backend                            │
│  ┌──────────┐ ┌───────────┐ ┌────────┐ ┌───────────────┐   │
│  │ Auth     │ │ Crime     │ │ ML     │ │ Dijkstra      │   │
│  │ (JWT)    │ │ CRUD API  │ │ Engine │ │ Router        │   │
│  └──────────┘ └───────────┘ └────────┘ └───────────────┘   │
└────────────────────────┬────────────────────────────────────┘
                         │
              ┌──────────▼──────────┐
              │    PostgreSQL DB    │
              │  Users | Crimes    │
              │  SOS Alerts        │
              └─────────────────────┘
```

## ✨ Features

### 🤖 Machine Learning
- **Gradient Boosting Classifier** trained on crime data
- Features: location (lat/lng), time (cyclical encoding), night/weekend indicators
- Risk score (0-100) classified as Low / Medium / High

### 🗺️ Route Finding
- **Dijkstra's Algorithm** with crime risk as edge weights
- Grid-based graph over city area
- 3 route alternatives: Safest, Balanced, Shortest

### 🔐 Authentication
- JWT token-based auth
- User signup/login
- Admin role with elevated permissions

### 🆘 SOS Alert System
- One-tap emergency alerts with live geolocation
- Real-time SOS markers on map
- Admin can track and resolve alerts

### 📊 Admin Dashboard
- Crime statistics and analytics
- Chart.js visualizations (crime types, hourly trends, severity)
- Crime data table with CRUD
- ML model retraining

## 🚀 Quick Start

### Prerequisites
- Python 3.10+
- PostgreSQL 15+
- pip

### 1. Create PostgreSQL Database
```sql
CREATE DATABASE crime_prediction_db;
```

### 2. Install Dependencies
```bash
cd backend
pip install -r requirements.txt
```

### 3. Configure Environment
Edit `backend/.env`:
```env
DATABASE_URL=postgresql://postgres:YOUR_PASSWORD@localhost:5432/crime_prediction_db
SECRET_KEY=your-secret-key-here
```

### 4. Seed Database & Train Model
```bash
cd data
python seed_crimes.py
```
This will:
- Create admin user (`admin` / `admin123`)
- Create test user (`testuser` / `test123`)
- Insert 800 crime records around Pune
- Train the ML model

### 5. Start the Server
```bash
cd backend
uvicorn main:app --reload
```

### 6. Open the App
Visit: **http://localhost:8000**

## 📁 Project Structure

```
DYP/
├── backend/
│   ├── main.py              # FastAPI entry point
│   ├── config.py             # Settings
│   ├── database.py           # DB connection
│   ├── models.py             # SQLAlchemy models
│   ├── schemas.py            # Pydantic schemas
│   ├── auth.py               # JWT authentication
│   ├── routes/
│   │   ├── crime.py          # Crime CRUD + prediction
│   │   ├── users.py          # Auth endpoints
│   │   ├── routing.py        # Safe route API
│   │   ├── sos.py            # SOS alerts
│   │   └── admin.py          # Analytics API
│   ├── ml/
│   │   └── model.py          # ML predictor
│   └── services/
│       ├── dijkstra.py       # Routing algorithm
│       └── risk_scorer.py    # Risk classification
├── frontend/
│   ├── index.html            # Map & route finder
│   ├── login.html            # Login page
│   ├── signup.html           # Registration
│   ├── admin.html            # Admin dashboard
│   ├── css/style.css         # Dark theme styles
│   └── js/
│       ├── app.js            # Main initialization
│       ├── auth.js           # Auth utilities
│       ├── map.js            # Leaflet map
│       ├── routing.js        # Route display
│       ├── sos.js            # SOS feature
│       └── admin.js          # Dashboard charts
├── data/
│   └── seed_crimes.py        # Database seeder
└── README.md
```

## 🔌 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/users/signup` | Register new user |
| POST | `/api/users/login` | Login & get JWT |
| GET | `/api/crimes/` | List crime records |
| GET | `/api/crimes/heatmap` | Heatmap data |
| POST | `/api/crimes/predict` | Predict risk at location |
| POST | `/api/routes/find` | Find safe routes |
| POST | `/api/sos/` | Create SOS alert |
| GET | `/api/admin/stats` | Dashboard stats |
| POST | `/api/admin/retrain` | Retrain ML model |

## 📐 Algorithms

### Crime Risk Prediction
- **Model**: Gradient Boosting Classifier
- **Features**: lat, lon, hour (cyclical), day (cyclical), month (cyclical), is_night, is_weekend
- **Output**: Risk score (0-100) → Low (<33) / Medium (33-66) / High (>66)

### Dijkstra Safe Routing
- **Graph**: NxN grid overlaid on city bounding box
- **Edge Weight**: `distance × (1 + α × risk_score)`
- **Alternatives**: Edge penalization after finding each route
- **3 Routes**: Safest (α=2.0), Balanced (α=1.0), Shortest (α=0.2)

## 🎨 Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend | FastAPI, SQLAlchemy |
| Database | PostgreSQL |
| ML | scikit-learn (GradientBoosting) |
| Auth | JWT (python-jose), bcrypt |
| Frontend | HTML/CSS/JS (vanilla) |
| Maps | Leaflet.js + Leaflet.heat |
| Charts | Chart.js |
| Design | Dark Glassmorphism, Inter font |
