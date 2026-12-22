import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api import alerts, auth, devices, predictions, reports, simulation, system, telemetry, transformer
from app.core.config import get_settings
from app.core.database import Base, SessionLocal, engine
from app.core.logging import get_logger, setup_logging
from app.core.security import decode_access_token
from app.mqtt.mqtt_client import mqtt_ingestor
from app.services.connectivity_monitor import check_device_heartbeats
from app.services.seed_service import seed_initial_data
from app.services.websocket_manager import ws_manager
from app.simulation.engine import simulation_engine

settings = get_settings()
setup_logging(settings.LOG_LEVEL)
logger = get_logger(__name__)


async def _heartbeat_loop() -> None:
    while True:
        try:
            await asyncio.sleep(15)
            db = SessionLocal()
            try:
                timed_out = check_device_heartbeats(db)
                if timed_out:
                    await ws_manager.broadcast_json(
                        {"event": "device_offline", "devices": timed_out}
                    )
            finally:
                db.close()
        except asyncio.CancelledError:
            break
        except Exception as exc:
            logger.error("Heartbeat monitor error", extra={"extra_data": {"error": str(exc)}})


@asynccontextmanager
async def lifespan(app: FastAPI):
    ws_manager.set_event_loop(asyncio.get_running_loop())
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_initial_data(db)
    finally:
        db.close()

    mqtt_ingestor.start()
    hb_task = asyncio.create_task(_heartbeat_loop())
    logger.info("Application startup complete")
    try:
        yield
    finally:
        hb_task.cancel()
        simulation_engine.stop()
        mqtt_ingestor.stop()
        logger.info("Application shutdown complete")


app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    description="AI-Based Transformer Health Monitoring and Predictive Maintenance Platform (Edge AI + LoRa)",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    return response


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    logger.error("Unhandled server exception", exc_info=exc)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "Internal server error"},
    )


app.include_router(auth.router, prefix="/api/v1")
app.include_router(telemetry.router, prefix="/api/v1")
app.include_router(transformer.router, prefix="/api/v1")
app.include_router(alerts.router, prefix="/api/v1")
app.include_router(predictions.router, prefix="/api/v1")
app.include_router(devices.router, prefix="/api/v1")
app.include_router(simulation.router, prefix="/api/v1")
app.include_router(reports.router, prefix="/api/v1")
app.include_router(system.router, prefix="/api/v1")


@app.get("/health")
def health_probe():
    return {"status": "ok"}


@app.websocket("/ws/telemetry")
async def telemetry_websocket(websocket: WebSocket):
    token = websocket.query_params.get("token")
    if token:
        try:
            decode_access_token(token)
        except Exception:
            await websocket.close(code=1008)
            return
    else:
        # Require auth token in production; reject anonymous WS unless explicitly provided
        await websocket.close(code=1008)
        return

    await ws_manager.connect(websocket)
    try:
        while True:
            # Keep connection alive and handle client ping messages
            msg = await websocket.receive_text()
            if msg == "ping":
                await websocket.send_text("pong")
    except WebSocketDisconnect:
        ws_manager.disconnect(websocket)
    except Exception:
        ws_manager.disconnect(websocket)
