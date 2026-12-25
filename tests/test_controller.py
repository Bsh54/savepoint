from __future__ import annotations

from types import SimpleNamespace

import pytest

import virtax
from savepoint.controller import Savepoint, parse_players, summarise


class FakeDisk:
    def __init__(self, id: str, name: str = "") -> None:
        self.id = id
        self.name = name


class FakePoint:
    def __init__(self, id: str) -> None:
        self.id = id
        self.disks = (SimpleNamespace(name="boot", disk="dsk_boot"),)
        self.shape = SimpleNamespace(devices=(virtax.NetDevice(network="net_1", name="eth0"),))


class FakeCommand:
    def __init__(self, out: bytes = b"", err: bytes = b"", code: int = 0) -> None:
        self.items = [virtax.Output(bytes=out)]
        if err:
            self.items.append(virtax.Errors(bytes=err))
        self.items.append(virtax.Exited(code=code))

    def __aiter__(self):
        return self

    async def __anext__(self):
        if not self.items:
            raise StopAsyncIteration
        return self.items.pop(0)


class FakeInside:
    def __init__(self, parent) -> None:
        self.parent = parent

    async def exec(self, machine, command, **kwargs):
        self.parent.execs.append({"machine": machine, "command": list(command)})
        return FakeCommand(out=b"ok")


class EmptyStream:
    def __aiter__(self):
        return self

    async def __anext__(self):
        raise StopAsyncIteration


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
        if self.parent.fork_outcome == "called-off":
            return virtax.CalledOff(machine=placed, doing="start", why="no room")
        return virtax.Arrived(machine=placed)

    async def list(self, *, labels=None):
        return list(self.parent.machines)

    async def get(self, machine):
        return SimpleNamespace(
            id=machine,
            phase=self.parent.phase,
            on="worker-1" if self.parent.phase == "running" else None,
            name="mc",
            moving=None,
            called_off=None,
            shape=SimpleNamespace(
                devices=(
                    virtax.NetDevice(
                        network="net_1", name="eth0", address="10.64.0.3"
                    ),
                )
            ),
        )

    async def remove(self, machine, *, disks=None):
        self.parent.removed.append(machine)

    async def move(self, machine, *, to=None, held_still_at_most=None, wait=False):
        if self.parent.move_conflicts > 0:
            self.parent.move_conflicts -= 1
            raise virtax.Conflict(object(), "the machine is changing phase")
        placed = SimpleNamespace(id=machine, phase="running", on=to, name="mc")
        if self.parent.move_outcome == "called-off":
            return virtax.CalledOff(machine=placed, doing="move", why="too slow")
        if self.parent.move_outcome == "overtaken":
            return virtax.Overtaken(machine=placed)
        return virtax.Arrived(machine=placed)

    async def moving(self, machine):
        return EmptyStream()

    async def hibernate(self, machine, *, wait=False):
        self.parent.hibernated += 1
        self.parent.phase = "hibernated"
        return virtax.Arrived(machine=SimpleNamespace(id=machine, phase="hibernated", on=None, name="mc"))

    async def wake(self, machine, *, wait=False):
        self.parent.woke += 1
        self.parent.phase = "running"
        return virtax.Arrived(machine=SimpleNamespace(id=machine, phase="running", on="worker-1", name="mc"))

    async def resume(self, machine, *, wait=False):
        self.parent.resumed += 1
        self.parent.phase = "running"
        return virtax.Arrived(machine=SimpleNamespace(id=machine, phase="running", on="worker-1", name="mc"))

    async def start(self, machine, *, wait=False):
        self.parent.started += 1
        self.parent.phase = "running"
        return virtax.Arrived(machine=SimpleNamespace(id=machine, phase="running", on="worker-1", name="mc"))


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
        self.fork_outcome = "arrived"
        self.move_outcome = "arrived"
        self.move_conflicts = 0
        self.phase = "running"
        self.resumed = 0
        self.woke = 0
        self.started = 0
        self.hibernated = 0
        self.created = []
        self.copied = []
        self.removed = []
        self.execs = []
        self.machines = []
        self.machine = FakeMachines(self)
        self.disk = FakeDisks(self)
        self.point = FakePoints()
        self.port = FakePorts()
        self.inside = FakeInside(self)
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


async def test_fork_reports_called_off():
    controller, fake = make()
    fake.fork_outcome = "called-off"
    with pytest.raises(RuntimeError, match="no room"):
        await controller.fork("mod-test", worker="worker-0", save=False)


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


async def test_move_reports_arrived():
    controller, fake = make()
    result = await controller.move("worker-2")
    assert result["outcome"] == "arrived"
    assert result["worker"] == "worker-2"
    assert controller.last_move == result


async def test_move_retries_when_the_machine_changes_phase_under_it():
    controller, fake = make()
    fake.move_conflicts = 2
    result = await controller.move("worker-2")
    assert result["outcome"] == "arrived"
    assert fake.move_conflicts == 0


async def test_move_resumes_a_paused_machine():
    controller, fake = make()
    fake.phase = "paused"
    result = await controller.move("worker-2")
    assert fake.resumed == 1
    assert result["outcome"] == "arrived"


async def test_move_wakes_a_hibernated_machine():
    controller, fake = make()
    fake.phase = "hibernated"
    result = await controller.move("worker-2")
    assert fake.woke == 1
    assert result["outcome"] == "arrived"


async def test_hibernate_is_idempotent():
    controller, fake = make()
    fake.phase = "hibernated"
    info = await controller.hibernate()
    assert info.phase == "hibernated"
    assert fake.hibernated == 0


async def test_wake_is_idempotent_on_running():
    controller, fake = make()
    info = await controller.wake()
    assert info.phase == "running"
    assert fake.woke == 0


async def test_move_reports_called_off():
    controller, fake = make()
    fake.move_outcome = "called-off"
    result = await controller.move("worker-2")
    assert result["outcome"] == "called-off"
    assert result["why"] == "too slow"


async def test_move_reports_overtaken():
    controller, fake = make()
    fake.move_outcome = "overtaken"
    result = await controller.move("worker-2")
    assert result["outcome"] == "overtaken"


async def test_exec_reads_output_and_exit_code():
    controller, fake = make()
    result = await controller.exec(["echo", "hi"])
    assert result["code"] == 0
    assert result["out"] == "ok"
    assert fake.execs[0]["command"] == ["echo", "hi"]


def test_summarise_gives_median_and_p95():
    stats = summarise([10, 20, 30, 40, 50])
    assert stats["runs"] == 5
    assert stats["median_ms"] == 30
    assert stats["p95_ms"] == 50


def test_parse_players():
    assert parse_players("There are 2 of a max of 20 players online: alice, bob") == [
        "alice",
        "bob",
    ]
    assert parse_players("There are 0 of a max of 20 players online:") == []
    assert parse_players("") == []


async def test_address_reads_the_network_address():
    controller, fake = make()
    assert await controller.address("mch_2") == "10.64.0.3"


async def test_cutover_switches_the_target_and_transfers_players():
    controller, fake = make()
    seen = {}

    async def fake_set_target(dashboard, host, port):
        seen["target"] = (dashboard, host, port)
        return {"target": {"host": host, "port": port}}

    async def fake_exec(command, machine=None):
        seen.setdefault("commands", []).append(list(command))
        if command[:2] == ["rcon-cli", "list"]:
            return {
                "code": 0,
                "out": "There are 2 of a max of 20 players online: alice, bob",
            }
        return {"code": 0, "out": "Transferred 2 players"}

    controller._set_target = fake_set_target
    controller.exec = fake_exec
    result = await controller.cutover("mch_2", "play.example.com", 25565, "http://dash")
    assert seen["target"] == ("http://dash", "10.64.0.3", 25565)
    assert result["players"] == ["alice", "bob"]
    assert ["rcon-cli", "--", "tellraw", "@a", '{"text": "Switching you to the copy. You stay in the game.", "color": "aqua"}'] in seen["commands"]
    assert seen["commands"][-1] == [
        "rcon-cli",
        "transfer",
        "play.example.com",
        "25565",
        "@a",
    ]
    assert result["transfer"] == "Transferred 2 players"


async def test_cutover_refuses_a_fork_that_is_not_running():
    controller, fake = make()
    fake.machine.get = lambda machine: _not_running()
    with pytest.raises(RuntimeError):
        await controller.cutover("mch_2", "play.example.com", 25565, "http://dash")


async def test_move_wakes_a_hibernated_machine_first():
    controller, fake = make()
    state = {"phase": "hibernated"}

    async def get(machine):
        return SimpleNamespace(
            id=machine,
            phase=state["phase"],
            on=None,
            name="mc",
            moving=None,
            called_off=None,
            shape=SimpleNamespace(
                devices=(
                    virtax.NetDevice(network="net_1", name="eth0", address="10.64.0.3"),
                )
            ),
        )

    async def wake(machine, *, wait=False):
        state["phase"] = "running"
        return virtax.Arrived(
            machine=SimpleNamespace(id=machine, phase="running", on="worker-1", name="mc")
        )

    fake.machine.get = get
    fake.machine.wake = wake
    result = await controller.move("worker-0")
    assert state["phase"] == "running"
    assert result["outcome"] == "arrived"
    assert result["worker"] == "worker-0"
