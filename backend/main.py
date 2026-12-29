"""FastAPI application entry point for SEYONEX AI."""

from contextlib import asynccontextmanager
from fastapi import FastAPI, Response, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from backend.api.routes import router
from backend.api.ws import ws_manager
from backend.config import get_settings
from backend.database.models import Incident
from backend.database.session import db_session, init_db
from backend.intelligence.observability_telemetry import render_prometheus_metrics
from backend.orchestration.graph import run_autonomous_investigation
from telemetry_simulator.generator import (
    STANDARD_SCENARIOS,
    materialize_scenario_telemetry,
    sync_scenario_fixtures_to_db,
)

settings = get_settings()


def _bootstrap_initial_simulated_incidents() -> None:
    """Populate initial simulated incidents (starting with Primary Schema Change Demo) if DB is empty."""
    with db_session() as db:
        sync_scenario_fixtures_to_db(db)
        if db.query(Incident).count() > 0:
            return
        for idx, scenario in enumerate(STANDARD_SCENARIOS[:3]):
            sig = materialize_scenario_telemetry(db, scenario, seed=100 + idx)
            run_autonomous_investigation(db, sig, level="LEVEL_02", actor="system:bootstrap_simulator")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    _bootstrap_initial_simulated_incidents()
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=f"{settings.APP_SUBTITLE} — {settings.APP_TAGLINE} (Strictly Read-Only)",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)

app.include_router(router)


@app.get("/metrics", tags=["Observability"])
def prometheus_metrics():
    payload, content_type = render_prometheus_metrics()
    return Response(content=payload, media_type=content_type)


@app.websocket("/ws/live")
async def websocket_live(websocket: WebSocket):
    await ws_manager.connect(websocket)
    try:
        await websocket.send_json({"type": "connected", "read_only_mode": True, "execution_permitted": False})
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        ws_manager.disconnect(websocket)
