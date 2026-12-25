from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import HTMLResponse

from .controller import Savepoint
from .proxy import GameProxy

INDEX = Path(__file__).with_name("index.html")


def create_app(controller: Savepoint, proxy: GameProxy | None = None) -> FastAPI:
    app = FastAPI(title="Savepoint")

    @app.get("/", response_class=HTMLResponse)
    async def index() -> str:
        return INDEX.read_text()

    @app.get("/api/status")
    async def status() -> dict:
        info = await controller.info()
        return {
            "machine": {
                "id": info.id,
                "phase": info.phase,
                "worker": info.worker,
                "name": info.name,
                "moving": info.moving,
                "called_off": info.called_off,
            },
            "last_move": controller.last_move,
            "proxy": proxy.stats.as_dict() if proxy else None,
        }

    @app.post("/api/move")
    async def move(worker: str | None = None) -> dict:
        if proxy is not None:
            proxy.touch()
            info = await controller.info()
            if info.phase == "hibernated":
                await controller.wake()
                await proxy.wait_ready()
            elif info.phase == "stopped":
                await controller.start()
                await proxy.wait_ready()
            elif info.phase == "paused":
                await controller.resume()
                await proxy.wait_ready()
        return await controller.move(worker)

    @app.post("/api/capture")
    async def capture(name: str | None = None) -> dict:
        if proxy is not None:
            proxy.touch()
        point = await controller.capture(name)
        return {"point": str(point.id), "ready": point.ready}

    @app.post("/api/fork")
    async def fork(name: str, worker: str | None = None) -> dict:
        if proxy is not None:
            proxy.touch()
        return await controller.fork(name, worker)

    @app.post("/api/promote")
    async def promote(port: str, machine: str) -> dict:
        return await controller.promote(port, machine)

    @app.post("/api/hibernate")
    async def hibernate() -> dict:
        info = await controller.hibernate()
        return {"phase": info.phase}

    @app.post("/api/wake")
    async def wake() -> dict:
        if proxy is not None:
            proxy.touch()
        info = await controller.wake()
        return {"phase": info.phase}

    @app.post("/api/target")
    async def target(host: str, port: int) -> dict:
        if proxy is None:
            return {"error": "no proxy in this process"}
        proxy.set_target(host, port)
        return {"target": {"host": host, "port": port}}

    return app
