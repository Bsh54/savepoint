from __future__ import annotations

from typing import Protocol

import virtax


class Backend(Protocol):
    """What the proxy needs from the thing that runs the game machine."""

    async def phase(self) -> str: ...

    async def wake(self) -> None: ...

    async def start(self) -> None: ...

    async def hibernate(self) -> None: ...


class VirtaxBackend:
    """The real backend: the virtax control API through the Python SDK."""

    def __init__(self, api: str, key: str, machine: str) -> None:
        self._client = virtax.AsyncClient(api=api, proof=key)
        self._machine = machine

    async def phase(self) -> str:
        placed = await self._client.machine.get(self._machine)
        if getattr(placed, "moving", None):
            return "moving"
        return str(placed.phase)

    async def wake(self) -> None:
        arrival = await self._client.machine.wake(self._machine, wait=True)
        if isinstance(arrival, virtax.CalledOff):
            raise RuntimeError(f"the wake was called off: {arrival.why}")

    async def start(self) -> None:
        arrival = await self._client.machine.start(self._machine, wait=True)
        if isinstance(arrival, virtax.CalledOff):
            raise RuntimeError(f"the start was called off: {arrival.why}")

    async def hibernate(self) -> None:
        arrival = await self._client.machine.hibernate(self._machine, wait=True)
        if isinstance(arrival, virtax.CalledOff):
            raise RuntimeError(f"the hibernation was called off: {arrival.why}")

    async def close(self) -> None:
        await self._client.aclose()
