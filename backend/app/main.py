from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .database import Base, engine, settings
from . import models
from .routes import router

Base.metadata.create_all(bind=engine)
app = FastAPI(title="CareerForge AI API", version="1.0.0",
              description="Career development API for students and early-career engineers.")
allowed_origins = [
    origin.strip()
    for origin in settings.frontend_origin.split(",")
    if origin.strip()
]
for default_origin in ("http://localhost:5173", "https://careerforge-ai-l-frontend.vercel.app"):
    if default_origin not in allowed_origins:
        allowed_origins.append(default_origin)

app.add_middleware(CORSMiddleware, allow_origins=allowed_origins,
                   allow_credentials=True, allow_methods=["*"], allow_headers=["*"])
app.include_router(router)

@app.get("/")
def root():
    return {"name": "CareerForge AI", "status": "running", "docs": "/docs"}

@app.get("/health")
def health():
    return {"status": "healthy"}
