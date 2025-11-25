"""
Mini-CRM Lead Distribution Service
FastAPI application for distributing leads between operators by sources
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import create_engine

from app.database import Base, engine
from app.routes import operators, sources, leads, contacts

# Create tables
Base.metadata.create_all(bind=engine)

# Initialize FastAPI app
app = FastAPI(title="Mini-CRM Lead Distribution", version="1.0.0")

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(operators.router, prefix="/api/operators", tags=["operators"])
app.include_router(sources.router, prefix="/api/sources", tags=["sources"])
app.include_router(leads.router, prefix="/api/leads", tags=["leads"])
app.include_router(contacts.router, prefix="/api/contacts", tags=["contacts"])


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "ok"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
