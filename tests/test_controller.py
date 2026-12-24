from __future__ import annotations

from types import SimpleNamespace

import pytest

import virtax
from savepoint.controller import Savepoint, summarise


class FakeDisk:
    def __init__(self, id: str, name: str = "") -> None:
        self.id = id
        self.name = name


class FakePoint:
    def __init__(self, id: str) -> None:
        self.id = id
        self.disks = (SimpleNamespace(name="boot", disk="dsk_boot"),)
        self.shape = SimpleNamespace(devices=(virtax.NetDevice(network="net_1", name="eth0"),))


class FakeMachines:
    def __init__(self, parent) -> None:
        self.parent = parent

    async def capture(self, machine, *, name=None, wait=False):
        self.parent.captures += 1
        if self.parent.conflict_captures > 0:
            self.parent.conflict_captures -= 1
            raise virtax.Conflict(object(), "a disk is being let go")
        return FakePoint("pnt_1")

    async def create(self, start, *, devices=None, on=None, name=None, labels=None, wait=False):
        self.parent.created.append({"name": name, "on": on, "labels": labels})
        if self.parent.outcome_unknown:
            self.parent.outcome_unknown = False
            self.parent.machines.append(SimpleNamespace(id="mch_2", phase="running", on=on, name=name))
            raise virtax.Unavailable(virtax.OutcomeUnknown(why="lost"), "outcome unknown")
        placed = SimpleNamespace(id="mch_2", phase="running", on=on, name=name)
        self.parent.machines.append(placed)
        return SimpleNamespace(machine=placed)

    async def list(self, *, labels=None):
        return list(self.parent.machines)

    async def get(self, machine):
        return SimpleNamespace(id=machine, phase="running", on="worker-1", name="mc")

    async def remove(self, machine, *, disks=None):
        self.parent.removed.append(machine)

    async def move(self, machine, *, to=None, held_still_at_most=None, wait=False):
        placed = SimpleNamespace(id=machine, phase="running", on=to, name="mc")
        return SimpleNamespace(machine=placed)


class FakeDisks:
    def __init__(self, parent) -> None:
        self.parent = parent

    async def copy(self, disk, *, name=None, labels=None, wait=False):
        self.parent.copied.append(name)
        return FakeDisk("dsk_copy", name or "")

    async def remove(self, disk):
        self.parent.removed.append(disk)


class FakePoints:
    async def remove(self, point):
        return point


class FakePorts:
    def __init__(self) -> None:
        self.target = None

    async def point(self, port, *, to=None):
        self.target = to
        return SimpleNamespace(id=port, to=to)


class FakeClient:
    def __init__(self) -> None:
        self.captures = 0
        self.conflict_captures = 0
        self.outcome_unknown = False
        self.created = []
        self.copied = []
        self.removed = []
        self.machines = []
        self.machine = FakeMachines(self)
        self.disk = FakeDisks(self)
        self.point = FakePoints()
        self.port = FakePorts()
        async def _point(point, disk=None):
            return ("point", point.id, disk)

        self.image = SimpleNamespace(point=_point)

    async def aclose(self):
        pass


def make() -> tuple[Savepoint, FakeClient]:
    controller = Savepoint("http://api", "key", "mch_1")
    fake = FakeClient()
    controller.client = fake
    return controller, fake


async def test_capture_retries_the_conflict():
    controller, fake = make()
    fake.conflict_captures = 2
    point = await controller.capture("p")
    assert point.id == "pnt_1"
    assert fake.captures == 3


async def test_fork_copies_disks_and_regenerates_machine_id():
    controller, fake = make()
    result = await controller.fork("mod-test", worker="worker-0", save=False)
    assert result["machine"] == "mch_2"
    assert result["worker"] == "worker-0"
    assert fake.copied == ["mod-test-boot"]
    assert fake.created[0]["labels"] == {"savepoint": "mod-test"}
    assert result["fork_ms"] >= 0


async def test_fork_finds_the_machine_when_the_create_outcome_is_unknown():
    controller, fake = make()
    fake.outcome_unknown = True
    result = await controller.fork("mod-test", worker="worker-1", save=False)
    assert result["machine"] == "mch_2"


async def test_promote_refuses_a_fork_that_is_not_running():
    controller, fake = make()
    fake.machine.get = lambda machine: _not_running()
    with pytest.raises(RuntimeError):
        await controller.promote("prt_1", "mch_2")


async def _not_running():
    return SimpleNamespace(id="mch_2", phase="hibernated", on=None, name="mc")


async def test_promote_points_the_port():
    controller, fake = make()
    result = await controller.promote("prt_1", "mch_2")
    assert result["to"]["machine"] == "mch_2"


def test_summarise_gives_median_and_p95():
    stats = summarise([10, 20, 30, 40, 50])
    assert stats["runs"] == 5
    assert stats["median_ms"] == 30
    assert stats["p95_ms"] == 50
