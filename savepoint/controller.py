from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass

import virtax


@dataclass
class MachineInfo:
    id: str
    phase: str
    worker: str | None
    name: str | None


def summarise(samples_ms: list[float]) -> dict:
    """Median and p95 of a list of timings, as forkyard does for fork times."""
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


class Savepoint:
    """The operations Savepoint runs against a virtax cluster.

    Every call maps to one virtax operation: capture a point, fork a machine
    from it, move the running machine, hibernate or wake it, and point a public
    port at another machine.

    The fork follows the recipe proven by forkyard and branchbox: retry a
    capture refused while a disk is being let go, copy every disk of the point
    (image.point copies the boot disk alone), find a machine by label when the
    create outcome is unknown, roll back in reverse order on failure, and give
    the fork its own machine id.
    """

    def __init__(self, api: str, key: str, machine: str, *, net: str = "eth0", port: int = 25565, vx: str = "vx") -> None:
        self.client = virtax.AsyncClient(api=api, proof=key)
        self.machine = machine
        self.net = net
        self.port = port
        self.vx = vx

    async def close(self) -> None:
        await self.client.aclose()

    async def info(self) -> MachineInfo:
        placed = await self.client.machine.get(self.machine)
        return MachineInfo(id=str(placed.id), phase=str(placed.phase), worker=placed.on, name=placed.name)

    async def capture(self, name: str | None = None, *, retries: int = 5):
        """Capture a point, retrying the conflict a capture can hit while a disk is being let go."""
        for attempt in range(retries):
            try:
                return await self.client.machine.capture(self.machine, name=name, wait=True)
            except virtax.Conflict:
                if attempt == retries - 1:
                    raise
                await asyncio.sleep(0.25 * (attempt + 1))

    async def save_world(self, machine: str | None = None) -> dict:
        """Flush the Minecraft world to disk before a capture."""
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
                placed = arrival.machine
            except virtax.Unavailable as error:
                # The create may have happened. Look for it by label before retrying,
                # or a blind retry makes a second machine.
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

    async def move(self, worker: str | None = None, held_still_at_most=None) -> dict:
        started = time.monotonic()
        arrival = await self.client.machine.move(
            self.machine, to=worker, held_still_at_most=held_still_at_most, wait=True
        )
        placed = arrival.machine
        return {
            "machine": str(placed.id),
            "phase": str(placed.phase),
            "worker": placed.on,
            "called_off": getattr(arrival, "why", None),
            "move_ms": round((time.monotonic() - started) * 1000, 1),
        }

    async def hibernate(self) -> MachineInfo:
        await self.client.machine.hibernate(self.machine, wait=True)
        return await self.info()

    async def wake(self) -> MachineInfo:
        await self.client.machine.wake(self.machine, wait=True)
        return await self.info()

    async def exec(self, command: list[str], machine: str | None = None) -> dict:
        proc = await asyncio.create_subprocess_exec(
            self.vx, "machine", "exec", machine or self.machine, "--", *command,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        out, err = await proc.communicate()
        return {"code": proc.returncode, "out": out.decode(errors="replace"), "err": err.decode(errors="replace")}

    async def world_hash(self, machine: str | None = None, path: str = "/data/world") -> str | None:
        result = await self.exec(
            ["sh", "-c", f"find {path} -type f -print0 | sort -z | xargs -0 sha256sum | sha256sum"],
            machine=machine,
        )
        text = result["out"].strip()
        return text.split()[0] if result["code"] == 0 and text else None
