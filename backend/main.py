"""
FastAPI main application entry point.
Registers all routes, CORS, static files, and startup events.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from database import engine, Base
from routes import crime, users, routing, sos, admin
import os

# Create database tables
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="AI Crime Prediction & Safe Route Finder",
    description="Predict crime risk and find safest routes using ML and Dijkstra's algorithm",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register API routes
app.include_router(users.router)
app.include_router(crime.router)
app.include_router(routing.router)
app.include_router(sos.router)
app.include_router(admin.router)


# Health check
@app.get("/api/health")
async def health_check():
    return {"status": "healthy", "service": "Crime Prediction API"}


# Serve frontend static files
frontend_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "frontend")

if os.path.exists(frontend_dir):
    @app.get("/")
    async def serve_index():
        return FileResponse(os.path.join(frontend_dir, "index.html"))

    @app.get("/login")
    async def serve_login():
        return FileResponse(os.path.join(frontend_dir, "login.html"))

    @app.get("/signup")
    async def serve_signup():
        return FileResponse(os.path.join(frontend_dir, "signup.html"))

    @app.get("/admin")
    async def serve_admin():
        return FileResponse(os.path.join(frontend_dir, "admin.html"))

    # Mount static directories
    css_dir = os.path.join(frontend_dir, "css")
    js_dir = os.path.join(frontend_dir, "js")

    if os.path.exists(css_dir):
        app.mount("/css", StaticFiles(directory=css_dir), name="css")
    if os.path.exists(js_dir):
        app.mount("/js", StaticFiles(directory=js_dir), name="js")


@app.on_event("startup")
async def startup_event():
    """Run on application startup."""
    print("=" * 60)
    print("  AI Crime Prediction & Safe Route Finder")
    print("  Server starting up...")
    print("=" * 60)

    # Try to load/train the ML model
    from ml.model import predictor
    if not predictor.is_trained:
        print("[Startup] No trained model found. Will use heuristic predictions.")
        print("[Startup] Run seed_crimes.py to populate data, then retrain via admin.")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
