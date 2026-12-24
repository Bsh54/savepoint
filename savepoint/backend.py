from __future__ import annotations

from typing import Protocol

import virtax


class Backend(Protocol):
    """What the proxy needs from the thing that runs the game machine."""

    async def phase(self) -> str: ...

    async def wake(self) -> None: ...

    async def hibernate(self) -> None: ...


class VirtaxBackend:
    """The real backend: the virtax control API through the Python SDK."""

    def __init__(self, api: str, key: str, machine: str) -> None:
        self._client = virtax.AsyncClient(api=api, proof=key)
        self._machine = machine

    async def phase(self) -> str:
        placed = await self._client.machine.get(self._machine)
        return str(placed.phase)

    async def wake(self) -> None:
        await self._client.machine.wake(self._machine, wait=True)

    async def hibernate(self) -> None:
        await self._client.machine.hibernate(self._machine, wait=True)

    async def close(self) -> None:
        await self._client.aclose()
