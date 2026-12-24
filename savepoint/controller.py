from __future__ import annotations

import asyncio
from dataclasses import dataclass

import virtax


@dataclass
class MachineInfo:
    id: str
    phase: str
    worker: str | None
    name: str | None


class Savepoint:
    """The operations Savepoint runs against a virtax cluster.

    Every call maps to one virtax operation: capture a point, fork a machine
    from it, move the running machine, hibernate or wake it, and point a public
    port at another machine.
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

    async def capture(self, name: str | None = None):
        return await self.client.machine.capture(self.machine, name=name, wait=True)

    async def fork(self, name: str, worker: str | None = None) -> dict:
        point = await self.capture(name=f"{name}-point")
        boot = next((disk for disk in point.disks if disk.name == "boot"), None)
        if boot is None:
            raise RuntimeError("the point has no boot disk")
        boot_copy = await self.client.disk.copy(boot.disk, name=f"{name}-boot", wait=True)
        devices: list = []
        for device in point.shape.devices:
            if isinstance(device, virtax.NetDevice):
                devices.append(virtax.NetDevice(network=device.network, name=device.name, egress=device.egress))
            elif isinstance(device, virtax.BlockDevice) and device.name != "boot":
                copy = await self.client.disk.copy(device.disk, name=f"{name}-{device.name}", wait=True)
                devices.append(virtax.BlockDevice(disk=copy.id, name=device.name, mount_at=device.mount_at))
        start = self.client.image.point(point, disk=boot_copy.id)
        arrival = await self.client.machine.create(start, devices=devices, on=worker, name=name, wait=True)
        placed = arrival.machine
        return {
            "machine": str(placed.id),
            "phase": str(placed.phase),
            "worker": placed.on,
            "point": str(point.id),
        }

    async def promote(self, port_id: str, machine: str) -> dict:
        port = await self.client.port.point(port_id, to=virtax.Target(machine=machine, net=self.net, port=self.port))
        target = port.to
        return {
            "port": str(port.id),
            "to": {"machine": str(target.machine), "net": target.net, "port": target.port} if target else None,
        }

    async def move(self, worker: str | None = None, held_still_at_most=None) -> dict:
        arrival = await self.client.machine.move(
            self.machine, to=worker, held_still_at_most=held_still_at_most, wait=True
        )
        placed = arrival.machine
        return {
            "machine": str(placed.id),
            "phase": str(placed.phase),
            "worker": placed.on,
            "called_off": getattr(arrival, "why", None),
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
