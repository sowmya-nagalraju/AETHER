from fastapi import Depends, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api.routes.auth import router as auth_router
from app.api.routes.workspaces import router as workspace_router
from app.api.routes.audit import router as audit_router
from app.core.config import settings
from app.core.csrf import is_trusted_origin
from app.db.database import get_db
from app.api.routes.environments import router as environment_router
from app.api.routes.notifications import router as notification_router
from app.api.routes.environment_relationships import (
    router as environment_relationship_router,
)
from app.api.routes.environment_entities import (
    router as environment_entity_router,
)
from app.api.routes.environment_resources import (
    router as environment_resource_router,
)
from app.api.routes.simulations import router as simulation_router
from app.api.routes.experiments import router as experiment_router
from app.api.routes.agents import router as agent_router
from app.api.routes.teams import router as team_router
from app.api.routes.team_invitations import (
    router as team_invitation_router,
)

trusted_origins = [
    origin.strip()
    for origin in settings.TRUSTED_ORIGINS.split(",")
    if origin.strip()
]


app = FastAPI(
    title="AETHER API",
    description="Backend services for the AETHER virtual experimentation platform.",
    version="1.0.0",
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=trusted_origins,
    allow_credentials=True,
    allow_methods=[
        "GET",
        "POST",
        "PATCH",
        "DELETE",
        "OPTIONS",
    ],
    allow_headers=[
        "Content-Type",
        "Accept",
    ],
)


SAFE_METHODS = {
    "GET",
    "HEAD",
    "OPTIONS",
}


@app.middleware("http")
async def enforce_trusted_origin(
    request: Request,
    call_next,
):
    is_api_request = request.url.path.startswith("/api/")

    is_state_changing_request = (
        request.method.upper() not in SAFE_METHODS
    )

    if is_api_request and is_state_changing_request:
        origin = request.headers.get("origin")

        if not is_trusted_origin(
            origin,
            settings.TRUSTED_ORIGINS,
        ):
            return JSONResponse(
                status_code=403,
                content={
                    "detail": "Request origin is not trusted."
                },
            )

    return await call_next(request)


app.include_router(auth_router)
app.include_router(workspace_router)
app.include_router(audit_router)
app.include_router(environment_router)
app.include_router(environment_relationship_router)
app.include_router(environment_entity_router)
app.include_router(environment_resource_router)
app.include_router(simulation_router)
app.include_router(experiment_router)
app.include_router(agent_router)
app.include_router(team_router)
app.include_router(team_invitation_router)
app.include_router(notification_router)
app.include_router(team_invitation_router)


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