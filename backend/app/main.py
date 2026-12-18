from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .database import Base, engine, settings
from . import models
from .routes import router

Base.metadata.create_all(bind=engine)
app = FastAPI(title="CareerForge AI API", version="1.0.0",
              description="Career development API for students and early-career engineers.")
app.add_middleware(CORSMiddleware, allow_origins=[settings.frontend_origin],
                   allow_credentials=True, allow_methods=["*"], allow_headers=["*"])
app.include_router(router)

@app.get("/")
def root():
    return {"name": "CareerForge AI", "status": "running", "docs": "/docs"}

@app.get("/health")
def health():
    return {"status": "healthy"}
