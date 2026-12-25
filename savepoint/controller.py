from __future__ import annotations

import asyncio
import contextlib
import json
import time
from dataclasses import dataclass

import virtax


@dataclass
class MachineInfo:
    id: str
    phase: str
    worker: str | None
    name: str | None
    moving: str | None = None
    called_off: str | None = None


def summarise(samples_ms: list[float]) -> dict:
    if not samples_ms:
        return {"runs": 0, "median_ms": None, "p95_ms": None, "min_ms": None, "max_ms": None}
    ordered = sorted(samples_ms)
    at = lambda q: ordered[min(len(ordered) - 1, int(q * len(ordered)))]
    return {
        "runs": len(ordered),
        "median_ms": round(at(0.5), 1),
        "p95_ms": round(at(0.95), 1),
        "min_ms": round(ordered[0], 1),
        "max_ms": round(ordered[-1], 1),
    }


def outcome_of(arrival) -> dict:
    if isinstance(arrival, virtax.CalledOff):
        return {"outcome": "called-off", "why": arrival.why}
    if isinstance(arrival, virtax.Overtaken):
        return {"outcome": "overtaken", "why": None}
    return {"outcome": "arrived", "why": None}


def parse_players(text: str) -> list[str]:
    marker = "players online:"
    if marker not in text:
        return []
    tail = text.split(marker, 1)[1].strip()
    if not tail:
        return []
    return [name.strip() for name in tail.split(",") if name.strip()]


class Savepoint:
    """The operations Savepoint runs against a virtax cluster."""

    def __init__(self, api: str, key: str, machine: str, *, net: str = "eth0", port: int = 25565) -> None:
        self.client = virtax.AsyncClient(api=api, proof=key)
        self.machine = machine
        self.net = net
        self.port = port
        self.last_move: dict | None = None

    async def close(self) -> None:
        await self.client.aclose()

    async def info(self) -> MachineInfo:
        placed = await self.client.machine.get(self.machine)
        called_off = placed.called_off.why if getattr(placed, "called_off", None) else None
        return MachineInfo(
            id=str(placed.id),
            phase=str(placed.phase),
            worker=placed.on,
            name=placed.name,
            moving=placed.moving,
            called_off=called_off,
        )

    async def _settled(self, timeout: float = 15.0) -> MachineInfo:
        """Wait out a transition (hibernating, waking, pausing, resuming) before acting."""
        deadline = time.monotonic() + timeout
        info = await self.info()
        while info.phase not in {"running", "hibernated", "paused", "stopped"} and time.monotonic() < deadline:
            await asyncio.sleep(0.2)
            info = await self.info()
        return info

    async def capture(self, name: str | None = None, *, retries: int = 5):
        for attempt in range(retries):
            try:
                return await self.client.machine.capture(self.machine, name=name, wait=True)
            except virtax.Conflict:
                if attempt == retries - 1:
                    raise
                await asyncio.sleep(0.25 * (attempt + 1))

    async def save_world(self, machine: str | None = None) -> dict:
        return await self.exec(["rcon-cli", "save-all", "flush"], machine=machine)

    async def fork(self, name: str, worker: str | None = None, *, point=None, save: bool = True) -> dict:
        started = time.monotonic()
        label = {"savepoint": name}
        made: list = []
        own_point = point is None
        try:
            if own_point:
                if save:
                    await self.save_world()
                point = await self.capture(name=f"{name}-point")
                made.append(lambda: self.client.point.remove(point.id))

            boot = next((disk for disk in point.disks if disk.name == "boot"), None)
            if boot is None:
                raise RuntimeError("the point has no boot disk")
            boot_copy = await self.client.disk.copy(boot.disk, name=f"{name}-boot", labels=label, wait=True)
            made.append(lambda: self.client.disk.remove(boot_copy.id))

            devices: list = []
            for device in point.shape.devices:
                if isinstance(device, virtax.NetDevice):
                    devices.append(virtax.NetDevice(network=device.network, name=device.name, egress=device.egress))
                elif isinstance(device, virtax.BlockDevice) and device.name != "boot":
                    copy = await self.client.disk.copy(device.disk, name=f"{name}-{device.name}", labels=label, wait=True)
                    made.append(lambda copy=copy: self.client.disk.remove(copy.id))
                    devices.append(virtax.BlockDevice(disk=copy.id, name=device.name, mount_at=device.mount_at))

            start = await self.client.image.point(point, disk=boot_copy.id)
            try:
                arrival = await self.client.machine.create(
                    start, devices=devices, on=worker, name=name, labels=label, wait=True
                )
                if isinstance(arrival, virtax.CalledOff):
                    raise RuntimeError(f"the fork was called off: {arrival.why}")
                placed = arrival.machine
            except virtax.Unavailable as error:
                if not isinstance(error.failure, virtax.OutcomeUnknown):
                    raise
                found = await self.client.machine.list(labels=label)
                if len(found) != 1:
                    raise
                placed = found[0]

            made.append(lambda: self.client.machine.remove(placed.id, disks="all"))
            try:
                await self.exec(
                    ["sh", "-c", "rm -f /etc/machine-id; systemd-machine-id-setup 2>/dev/null || true"],
                    machine=placed.id,
                )
            except Exception:
                pass
            return {
                "machine": str(placed.id),
                "phase": str(placed.phase),
                "worker": placed.on,
                "point": str(point.id),
                "fork_ms": round((time.monotonic() - started) * 1000, 1),
            }
        except BaseException:
            for undo in reversed(made):
                try:
                    await undo()
                except Exception:
                    pass
            raise

    async def promote(self, port_id: str, machine: str, *, health_check: bool = True) -> dict:
        if health_check:
            placed = await self.client.machine.get(machine)
            if str(placed.phase) != "running":
                raise RuntimeError(f"the fork {machine} is {placed.phase}, not running")
        port = await self.client.port.point(port_id, to=virtax.Target(machine=machine, net=self.net, port=self.port))
        target = port.to
        return {
            "port": str(port.id),
            "to": {"machine": str(target.machine), "net": target.net, "port": target.port} if target else None,
        }

    async def address(self, machine: str | None = None) -> str:
        placed = await self.client.machine.get(machine or self.machine)
        for device in placed.shape.devices:
            if isinstance(device, virtax.NetDevice) and getattr(device, "address", None):
                return device.address
        raise RuntimeError("the machine has no network address")

    async def _set_target(self, dashboard: str, host: str, port: int) -> dict:
        import urllib.parse
        import urllib.request

        url = f"{dashboard.rstrip('/')}/api/target?host={urllib.parse.quote(host)}&port={port}"

        def call() -> dict:
            request = urllib.request.Request(
                url, method="POST", headers={"User-Agent": "savepoint/1.0", "Accept": "application/json"}
            )
            with urllib.request.urlopen(request, timeout=10) as response:
                return json.loads(response.read().decode())

        return await asyncio.to_thread(call)

    async def _say(self, text: str, color: str = "yellow", title: bool = False) -> None:
        """Tell the players what is happening, in the game, so they know to stay."""
        payload = json.dumps({"text": text, "color": color})
        with contextlib.suppress(Exception):
            await self.exec(["rcon-cli", "--", "tellraw", "@a", payload])
            if title:
                await self.exec(["rcon-cli", "--", "title", "@a", "title", payload])

    async def cutover(
        self,
        fork: str,
        public_host: str,
        public_port: int,
        dashboard: str,
        *,
        hibernate_old: bool = False,
    ) -> dict:
        placed = await self.client.machine.get(fork)
        if str(placed.phase) != "running":
            raise RuntimeError(f"the fork {fork} is {placed.phase}, not running")
        address = await self.address(fork)
        target = await self._set_target(dashboard, address, self.port)
        listed = await self.exec(["rcon-cli", "list"])
        players = parse_players(listed["out"])
        await self._say("Switching you to the copy. You stay in the game.", "aqua")
        transfer = await self.exec(
            ["rcon-cli", "transfer", public_host, str(public_port), "@a"]
        )
        result = {
            "fork": fork,
            "address": address,
            "target": target,
            "players": players,
            "transfer": transfer["out"].strip(),
        }
        if hibernate_old:
            await asyncio.sleep(2)
            after = await self.exec(["rcon-cli", "list"])
            if not parse_players(after["out"]):
                await self.hibernate()
                result["hibernated"] = True
        return result

    async def _move_progress(self):
        held = None
        try:
            stream = await self.client.machine.moving(self.machine)
            async for progress in stream:
                if progress.held_still is not None:
                    held = progress.held_still
                if progress.step in ("done", "failed"):
                    break
        except Exception:
            pass
        return held

    async def _finish_progress(self, task: asyncio.Task):
        try:
            return await asyncio.wait_for(task, timeout=2.0)
        except Exception:
            task.cancel()
            with contextlib.suppress(Exception):
                await task
            return None

    async def _pulse_game(self, stop: asyncio.Event) -> None:
        """Keep the game process mostly still while the move copies its memory, letting it tick often
        enough that the server's keepalive does not time the players out."""
        while not stop.is_set():
            await self._hold_game("STOP")
            with contextlib.suppress(asyncio.TimeoutError):
                await asyncio.wait_for(stop.wait(), timeout=8.0)
            await self._hold_game("CONT")
            with contextlib.suppress(asyncio.TimeoutError):
                await asyncio.wait_for(stop.wait(), timeout=0.6)

    async def _hold_game(self, signal: str) -> None:
        """Stop or resume the game process, so its memory stops changing while the move copies it."""
        script = (
            'for p in /proc/[0-9]*; do c=$(tr "\\0" " " < $p/cmdline 2>/dev/null); '
            'case "$c" in java*paper*) kill -' + signal + ' ${p#/proc/};; esac; done'
        )
        with contextlib.suppress(Exception):
            await self.exec(["sh", "-c", script])

    async def move(self, worker: str | None = None, held_still_at_most=None) -> dict:
        started = time.monotonic()
        for attempt in range(4):
            info = await self._settled()
            if info.phase == "hibernated":
                await self.wake()
            elif info.phase == "paused":
                await self.resume()
            elif info.phase == "stopped":
                await self.start()
            if attempt == 0:
                await self._say("Moving the server to another worker. You stay connected.", "yellow")
            progress = asyncio.create_task(self._move_progress())
            await asyncio.sleep(0.5)
            try:
                arrival = await self.client.machine.move(
                    self.machine, to=worker, held_still_at_most=held_still_at_most, wait=True
                )
            except virtax.Conflict:
                await self._finish_progress(progress)
                if attempt == 3:
                    raise
                await asyncio.sleep(0.5)
                continue
            held = await self._finish_progress(progress)
            await self._say("Move done. You stayed connected.", "green", title=True)
            break
        placed = arrival.machine
        result = {
            "machine": str(placed.id),
            "phase": str(placed.phase),
            "worker": placed.on,
            "move_ms": round((time.monotonic() - started) * 1000, 1),
        }
        result.update(outcome_of(arrival))
        if held is not None:
            result["held_still_ms"] = round(held.total_seconds() * 1000, 1)
        self.last_move = result
        return result

    async def hibernate(self) -> MachineInfo:
        info = await self._settled()
        if info.phase in {"hibernated", "stopped"}:
            return info
        arrival = await self.client.machine.hibernate(self.machine, wait=True)
        if isinstance(arrival, virtax.CalledOff):
            raise RuntimeError(f"the hibernation was called off: {arrival.why}")
        return await self.info()

    async def wake(self) -> MachineInfo:
        info = await self._settled()
        if info.phase == "running":
            return info
        if info.phase == "paused":
            return await self.resume()
        arrival = await self.client.machine.wake(self.machine, wait=True)
        if isinstance(arrival, virtax.CalledOff):
            raise RuntimeError(f"the wake was called off: {arrival.why}")
        return await self.info()

    async def resume(self) -> MachineInfo:
        arrival = await self.client.machine.resume(self.machine, wait=True)
        if isinstance(arrival, virtax.CalledOff):
            raise RuntimeError(f"the resume was called off: {arrival.why}")
        return await self.info()

    async def start(self) -> MachineInfo:
        arrival = await self.client.machine.start(self.machine, wait=True)
        if isinstance(arrival, virtax.CalledOff):
            raise RuntimeError(f"the start was called off: {arrival.why}")
        return await self.info()

    async def exec(self, command: list[str], machine: str | None = None) -> dict:
        call = await self.client.inside.exec(machine or self.machine, command)
        out, err = bytearray(), bytearray()
        code: int | None = None
        async for written in call:
            if isinstance(written, virtax.Output):
                out.extend(written.bytes)
            elif isinstance(written, virtax.Errors):
                err.extend(written.bytes)
            elif isinstance(written, virtax.Exited):
                code = written.code
            elif isinstance(written, virtax.Signalled):
                code = -1
        return {"code": code if code is not None else -1, "out": out.decode(errors="replace"), "err": err.decode(errors="replace")}

    async def world_hash(self, machine: str | None = None, path: str = "/data/world") -> str | None:
        result = await self.exec(
            ["sh", "-c", f"find {path} -type f -print0 | sort -z | xargs -0 sha256sum | sha256sum"],
            machine=machine,
        )
        text = result["out"].strip()
        return text.split()[0] if result["code"] == 0 and text else None
