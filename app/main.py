from contextlib import asynccontextmanager
from datetime import datetime, timezone
from typing import List
import asyncio
import json
import logging

import psutil
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import Response, StreamingResponse
from prometheus_client import Counter, Gauge, generate_latest, CONTENT_TYPE_LATEST

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Prometheus metrics
REQUEST_COUNT = Counter("http_requests_total", "Total HTTP requests")
CPU_USAGE = Gauge("system_cpu_percent", "CPU usage percent")
MEMORY_USAGE = Gauge("system_memory_percent", "Memory usage percent")
ACTIVE_WS = Gauge("websocket_active_connections", "Active WebSocket connections")


class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)
        ACTIVE_WS.set(len(self.active_connections))
        logger.info(f"WebSocket connected. Total: {len(self.active_connections)}")

    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
            ACTIVE_WS.set(len(self.active_connections))
            logger.info(f"WebSocket disconnected. Total: {len(self.active_connections)}")

    async def broadcast(self, message: str):
        dead = []
        for connection in self.active_connections:
            try:
                await connection.send_text(message)
            except Exception:
                dead.append(connection)
        for d in dead:
            self.disconnect(d)


manager = ConnectionManager()


async def metrics_collector():
    """Background task that collects system metrics and broadcasts to WebSockets."""
    while True:
        try:
            cpu = psutil.cpu_percent(interval=None)
            mem = psutil.virtual_memory().percent
            CPU_USAGE.set(cpu)
            MEMORY_USAGE.set(mem)
            data = {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "cpu_percent": round(cpu, 2),
                "memory_percent": round(mem, 2),
                "active_connections": len(manager.active_connections),
            }
            await manager.broadcast(json.dumps(data))
            logger.debug(f"Broadcast metrics: {data}")
        except Exception as e:
            logger.error(f"Metrics collector error: {e}")
        await asyncio.sleep(2)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan context: start background collector on startup, cancel on shutdown.
    
    This demonstrates the recommended FastAPI pattern (and aligns with 0.166.0 lifespan improvements).
    """
    logger.info("Starting metrics collector background task")
    task = asyncio.create_task(metrics_collector())
    yield
    logger.info("Shutting down metrics collector")
    task.cancel()
    try:
        await task
    except asyncio.CancelledError:
        logger.info("Metrics collector cancelled cleanly")


app = FastAPI(
    title="FastAPI Real-Time Metrics API",
    description="Learning project: real-time metrics via WebSocket + SSE, Prometheus, health checks. Ideal for DevOps engineers.",
    version="1.0.0",
    lifespan=lifespan,
)


@app.get("/")
async def root():
    REQUEST_COUNT.inc()
    return {
        "message": "Welcome to the FastAPI Real-Time Metrics API",
        "docs": "/docs",
        "websocket": "/ws/metrics",
        "sse": "/stream/events",
        "metrics": "/metrics",
        "health": "/health",
    }


@app.get("/health")
async def health():
    """Liveness probe."""
    return {"status": "healthy", "timestamp": datetime.now(timezone.utc).isoformat()}


@app.get("/ready")
async def ready():
    """Readiness probe."""
    return {"status": "ready"}


@app.get("/metrics")
async def prometheus_metrics():
    """Prometheus scrape endpoint."""
    return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.websocket("/ws/metrics")
async def websocket_metrics(websocket: WebSocket):
    """Real-time metrics stream via WebSocket.
    
    Connect and you will receive JSON metrics every ~2 seconds.
    """
    await manager.connect(websocket)
    try:
        while True:
            # Wait for client messages (optional ping/pong or commands)
            data = await websocket.receive_text()
            logger.info(f"Received from WS client: {data}")
            # Echo back for demo
            await websocket.send_text(json.dumps({"echo": data}))
    except WebSocketDisconnect:
        manager.disconnect(websocket)


async def sse_event_generator():
    """SSE generator for clients that prefer Server-Sent Events."""
    while True:
        cpu = psutil.cpu_percent(interval=None)
        data = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "event": "metrics",
            "cpu_percent": round(cpu, 2),
            "message": "SSE heartbeat + metrics",
        }
        yield f"data: {json.dumps(data)}\n\n"
        await asyncio.sleep(5)


@app.get("/stream/events")
async def stream_events():
    """Server-Sent Events endpoint for real-time updates."""
    return StreamingResponse(sse_event_generator(), media_type="text/event-stream")
