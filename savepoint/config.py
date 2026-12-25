from __future__ import annotations

import os
from dataclasses import dataclass


def _env(name: str, default: str | None = None) -> str:
    value = os.environ.get(name, default)
    if value is None:
        raise SystemExit(f"missing environment variable {name}")
    return value


@dataclass(frozen=True)
class Settings:
    api: str
    key: str
    machine: str
    net: str = "eth0"
    listen_host: str = "0.0.0.0"
    listen_port: int = 25565
    backend_host: str = "10.64.0.2"
    backend_port: int = 25565
    idle_seconds: float = 120.0
    wake_timeout: float = 30.0
    connect_timeout: float = 60.0
    poll_seconds: float = 0.5
    dashboard_port: int = 8080

    @classmethod
    def from_env(cls) -> "Settings":
        return cls(
            api=_env("VIRTAX_API"),
            key=_env("VIRTAX_API_KEY"),
            machine=_env("SAVEPOINT_MACHINE"),
            net=os.environ.get("SAVEPOINT_NET", "eth0"),
            listen_host=os.environ.get("SAVEPOINT_LISTEN_HOST", "0.0.0.0"),
            listen_port=int(os.environ.get("SAVEPOINT_LISTEN_PORT", "25565")),
            backend_host=_env("SAVEPOINT_BACKEND_HOST", "10.64.0.2"),
            backend_port=int(os.environ.get("SAVEPOINT_BACKEND_PORT", "25565")),
            idle_seconds=float(os.environ.get("SAVEPOINT_IDLE_SECONDS", "120")),
            wake_timeout=float(os.environ.get("SAVEPOINT_WAKE_TIMEOUT", "30")),
            connect_timeout=float(os.environ.get("SAVEPOINT_CONNECT_TIMEOUT", "60")),
            poll_seconds=float(os.environ.get("SAVEPOINT_POLL_SECONDS", "0.5")),
            dashboard_port=int(os.environ.get("SAVEPOINT_DASHBOARD_PORT", "8080")),
        )
