
from fastapi import Depends, FastAPI
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api.routes.workspaces import router as workspace_router
from app.db.database import get_db


app = FastAPI(
    title="AETHER API",
    description="Backend services for the AETHER virtual experimentation platform.",
    version="1.0.0",
)


app.include_router(workspace_router)


@app.get("/health", tags=["Health"])
def health_check():
    return {
        "status": "healthy",
        "service": "AETHER API",
    }


@app.get("/health/database", tags=["Health"])
def database_health_check(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))

    return {
        "status": "healthy",
        "database": "connected",
    }
