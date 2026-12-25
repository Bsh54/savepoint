from __future__ import annotations

import argparse
import asyncio
import json
from datetime import timedelta

from .backend import VirtaxBackend
from .config import Settings
from .controller import Savepoint
from .proxy import GameProxy


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="savepoint")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("proxy", help="run the TCP hold-and-wake proxy")
    sub.add_parser("dashboard", help="run the dashboard and the proxy together")
    sub.add_parser("status", help="show the game machine")
    move = sub.add_parser("move", help="live-migrate the game machine")
    move.add_argument("--worker")
    capture = sub.add_parser("capture", help="capture a point of the game machine")
    capture.add_argument("--name")
    fork = sub.add_parser("fork", help="fork the game machine from a fresh point")
    fork.add_argument("--name", required=True)
    fork.add_argument("--worker")
    promote = sub.add_parser("promote", help="point a public port at another machine")
    promote.add_argument("--port", required=True)
    promote.add_argument("--machine", required=True)
    cutover = sub.add_parser(
        "cutover", help="switch the proxy to a fork and transfer the players to it"
    )
    cutover.add_argument("--fork", required=True)
    cutover.add_argument("--public-host", required=True)
    cutover.add_argument("--public-port", type=int, required=True)
    cutover.add_argument("--dashboard", default="http://127.0.0.1:8080")
    cutover.add_argument("--hibernate-old", action="store_true")
    sub.add_parser("hibernate", help="hibernate the game machine")
    sub.add_parser("wake", help="wake the game machine")
    return parser


async def run(args: argparse.Namespace) -> None:
    settings = Settings.from_env()
    controller = Savepoint(settings.api, settings.key, settings.machine, net=settings.net, port=settings.listen_port)
    backend = VirtaxBackend(settings.api, settings.key, settings.machine)
    proxy = GameProxy(
        backend,
        (settings.backend_host, settings.backend_port),
        listen_host=settings.listen_host,
        listen_port=settings.listen_port,
        idle_seconds=settings.idle_seconds,
        wake_timeout=settings.wake_timeout,
        connect_timeout=settings.connect_timeout,
        poll_seconds=settings.poll_seconds,
    )

    if args.command == "proxy":
        await proxy.start()
        print(f"savepoint proxy on {settings.listen_host}:{proxy.port} -> {settings.backend_host}:{settings.backend_port}")
        await asyncio.Event().wait()
    elif args.command == "dashboard":
        import uvicorn
        from .dashboard import create_app
        await proxy.start()
        app = create_app(controller, proxy)
        config = uvicorn.Config(app, host=settings.listen_host, port=settings.dashboard_port, log_level="info")
        await uvicorn.Server(config).serve()
    elif args.command == "status":
        info = await controller.info()
        print(json.dumps(info.__dict__, indent=2))
    elif args.command == "move":
        for attempt in range(3):
            result = await controller.move(args.worker, held_still_at_most=timedelta(seconds=2))
            print(json.dumps(result, indent=2))
            if result.get("outcome") != "called-off" or attempt == 2:
                break
            print("called off, trying again", flush=True)
            await asyncio.sleep(2)
    elif args.command == "capture":
        point = await controller.capture(args.name)
        print(json.dumps({"point": str(point.id), "ready": point.ready}, indent=2))
    elif args.command == "fork":
        print(json.dumps(await controller.fork(args.name, args.worker), indent=2))
    elif args.command == "promote":
        print(json.dumps(await controller.promote(args.port, args.machine), indent=2))
    elif args.command == "cutover":
        result = await controller.cutover(
            args.fork,
            args.public_host,
            args.public_port,
            args.dashboard,
            hibernate_old=args.hibernate_old,
        )
        print(json.dumps(result, indent=2))
    elif args.command == "hibernate":
        info = await controller.hibernate()
        print(json.dumps(info.__dict__, indent=2))
    elif args.command == "wake":
        info = await controller.wake()
        print(json.dumps(info.__dict__, indent=2))
    await controller.close()
    if hasattr(backend, "close"):
        await backend.close()


def main() -> None:
    asyncio.run(run(build_parser().parse_args()))
