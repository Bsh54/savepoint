from __future__ import annotations

import asyncio
import contextlib
import time
from dataclasses import dataclass, field
from typing import Protocol

from .minecraft import MAX_PACKET, decode_varint, parse_handshake, ping_response, status_response, time_packet


class Backend(Protocol):
    async def phase(self) -> str: ...

    async def wake(self) -> None: ...

    async def start(self) -> None: ...

    async def hibernate(self) -> None: ...


@dataclass
class ProxyStats:
    active: int = 0
    players: int = 0
    total: int = 0
    wakes: int = 0
    hibernations: int = 0
    bytes_up: int = 0
    bytes_down: int = 0
    last_activity: float = field(default_factory=time.monotonic)
    state: str = "unknown"
    target: tuple[str, int] = ("", 0)
    last_wake_ms: float | None = None
    events: list[dict] = field(default_factory=list)

    def as_dict(self) -> dict:
        return {
            "active": self.active,
            "players": self.players,
            "total": self.total,
            "wakes": self.wakes,
            "hibernations": self.hibernations,
            "bytes_up": self.bytes_up,
            "bytes_down": self.bytes_down,
            "state": self.state,
            "target": {"host": self.target[0], "port": self.target[1]},
            "last_wake_ms": self.last_wake_ms,
            "events": self.events[-20:],
        }


class GameProxy:
    """A TCP proxy that holds player connections while the game machine wakes."""

    def __init__(
        self,
        backend: Backend,
        target: tuple[str, int],
        *,
        listen_host: str = "0.0.0.0",
        listen_port: int = 25565,
        idle_seconds: float = 120.0,
        wake_timeout: float = 30.0,
        connect_timeout: float = 60.0,
        poll_seconds: float = 0.5,
    ) -> None:
        self.backend = backend
        self.listen_host = listen_host
        self.listen_port = listen_port
        self.idle_seconds = idle_seconds
        self.wake_timeout = wake_timeout
        self.connect_timeout = connect_timeout
        self.poll_seconds = poll_seconds
        self.stats = ProxyStats(target=tuple(target))
        self._server: asyncio.AbstractServer | None = None
        self._idle_task: asyncio.Task | None = None
        self._phase_task: asyncio.Task | None = None
        self._tasks: set[asyncio.Task] = set()
        self._wake_lock = asyncio.Lock()
        self._stopping = False

    def _event(self, kind: str, detail: str = "") -> None:
        self.stats.events.append({"at": time.time(), "kind": kind, "detail": detail})
        if len(self.stats.events) > 200:
            del self.stats.events[:-200]

    def touch(self) -> None:
        """Push the idle deadline back, so an action started now is not hibernated under it."""
        self.stats.last_activity = time.monotonic()

    async def wait_ready(self, timeout: float | None = None, settle: float = 0.0) -> bool:
        """Wait until the game port accepts a connection, then let the boot writes settle."""
        host, port = self.stats.target
        deadline = time.monotonic() + (timeout if timeout is not None else self.connect_timeout)
        while time.monotonic() < deadline:
            self.touch()
            try:
                _, writer = await asyncio.wait_for(asyncio.open_connection(host, port), timeout=2.0)
                writer.close()
                with contextlib.suppress(Exception):
                    await writer.wait_closed()
                break
            except (OSError, asyncio.TimeoutError):
                await asyncio.sleep(0.5)
        else:
            return False
        while settle > 0:
            self.touch()
            step = min(0.5, settle)
            await asyncio.sleep(step)
            settle -= step
        return True

    @property
    def port(self) -> int:
        if self._server and self._server.sockets:
            return self._server.sockets[0].getsockname()[1]
        return self.listen_port

    async def start(self) -> "GameProxy":
        self._server = await asyncio.start_server(self._accept, self.listen_host, self.listen_port)
        self._idle_task = asyncio.create_task(self._idle_loop())
        self._phase_task = asyncio.create_task(self._phase_watch())
        return self

    def _accept(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        self.stats.active += 1
        self.stats.total += 1
        self.stats.last_activity = time.monotonic()
        task = asyncio.create_task(self._handle(reader, writer))
        self._tasks.add(task)
        task.add_done_callback(self._done)

    def _done(self, task: asyncio.Task) -> None:
        self._tasks.discard(task)
        with contextlib.suppress(asyncio.CancelledError, Exception):
            task.result()

    async def stop(self) -> None:
        self._stopping = True
        for task in (self._idle_task, self._phase_task):
            if task is not None:
                task.cancel()
                with contextlib.suppress(asyncio.CancelledError):
                    await task
        if self._server is not None:
            self._server.close()
            await self._server.wait_closed()

    def set_target(self, host: str, port: int) -> None:
        self.stats.target = (host, port)

    async def _read_frame(
        self, reader: asyncio.StreamReader
    ) -> tuple[bytes, bytes | None] | None:
        length = 0
        shift = 0
        prefix = bytearray()
        for _ in range(5):
            try:
                byte = await asyncio.wait_for(reader.readexactly(1), timeout=0.5)
            except asyncio.TimeoutError:
                return (bytes(prefix), None) if prefix else None
            prefix.extend(byte)
            value = byte[0]
            length |= (value & 0x7F) << shift
            if not value & 0x80:
                break
            shift += 7
        else:
            return bytes(prefix), None
        if length < 0 or length > MAX_PACKET:
            return bytes(prefix), None
        try:
            data = await asyncio.wait_for(reader.readexactly(length), timeout=0.5)
        except asyncio.TimeoutError:
            return bytes(prefix), None
        return bytes(prefix) + data, data

    async def _serve_status(
        self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter
    ) -> None:
        try:
            request = await asyncio.wait_for(self._read_frame(reader), timeout=2.0)
        except (asyncio.TimeoutError, asyncio.IncompleteReadError, OSError):
            return
        if request is None or not request[1] or request[1][0] != 0x00:
            return
        phase = await self._phase()
        online = self.stats.players
        if phase in ("running", "moving"):
            description = "§bSavepoint§r\n§7Online. Join to play."
        else:
            description = "§bSavepoint§r\n§7Sleeping. Join to wake."
        writer.write(status_response(description, online))
        await writer.drain()
        try:
            ping = await asyncio.wait_for(self._read_frame(reader), timeout=2.0)
        except (asyncio.TimeoutError, asyncio.IncompleteReadError, OSError):
            return
        if ping is not None and ping[1] and ping[1][0] == 0x01 and len(ping[1]) >= 9:
            writer.write(ping_response(ping[1][1:9]))
            await writer.drain()

    async def _handle(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        is_player = False
        try:
            first = None
            try:
                first = await self._read_frame(reader)
            except (asyncio.IncompleteReadError, OSError):
                first = None
            framed = False
            if first is not None and first[1] is not None:
                frame_bytes, data = first
                assert data is not None
                handshake = parse_handshake(data)
                if handshake is not None and handshake.next_state == 1:
                    await self._serve_status(reader, writer)
                    return
                framed = handshake is not None and handshake.next_state == 2
            is_player = True
            self.stats.players += 1
            try:
                await self._ensure_awake()
            except Exception as error:
                self._event("wake-error", str(error))
                return
            host, port = self.stats.target
            try:
                backend_reader, backend_writer = await self._connect_backend(host, port)
            except (OSError, asyncio.TimeoutError):
                self._event("connect-error", f"{host}:{port}")
                return
            if first is not None:
                backend_writer.write(first[0])
                await backend_writer.drain()
            await self._pipe(reader, writer, backend_reader, backend_writer, framed=framed)
        finally:
            if is_player:
                self.stats.players -= 1
            self.stats.active -= 1
            self.stats.last_activity = time.monotonic()
            with contextlib.suppress(Exception):
                writer.close()
                await writer.wait_closed()

    async def _connect_backend(
        self, host: str, port: int
    ) -> tuple[asyncio.StreamReader, asyncio.StreamWriter]:
        deadline = time.monotonic() + self.connect_timeout
        last_error: BaseException | None = None
        last_wake_check = 0.0
        while time.monotonic() < deadline:
            try:
                return await asyncio.wait_for(
                    asyncio.open_connection(host, port), timeout=2.0
                )
            except (OSError, asyncio.TimeoutError) as error:
                last_error = error
                now = time.monotonic()
                if now - last_wake_check >= 1.0:
                    last_wake_check = now
                    try:
                        await self._ensure_awake()
                    except Exception:
                        pass
                await asyncio.sleep(0.25)
        raise last_error or TimeoutError(f"{host}:{port} did not open in time")

    async def _ensure_awake(self) -> None:
        if await self._phase() == "running":
            return
        async with self._wake_lock:
            phase = await self._phase()
            if phase == "running":
                return
            started = time.monotonic()
            if phase == "hibernated":
                await self.backend.wake()
                self.stats.wakes += 1
            elif phase == "stopped":
                await self.backend.start()
            await self._wait_running()
            self.stats.last_wake_ms = round((time.monotonic() - started) * 1000, 1)
            self._event("wake", f"{self.stats.last_wake_ms} ms")

    async def _phase(self) -> str:
        try:
            phase = await self.backend.phase()
        except Exception:
            phase = "unknown"
        self.stats.state = phase
        return phase

    async def _wait_running(self) -> None:
        deadline = time.monotonic() + self.wake_timeout
        while time.monotonic() < deadline:
            if await self._phase() == "running":
                return
            await asyncio.sleep(self.poll_seconds)
        raise TimeoutError("the game machine did not wake in time")

    async def _pipe(
        self,
        client_reader: asyncio.StreamReader,
        client_writer: asyncio.StreamWriter,
        backend_reader: asyncio.StreamReader,
        backend_writer: asyncio.StreamWriter,
        *,
        framed: bool = False,
    ) -> None:
        async def up() -> None:
            while True:
                data = await client_reader.read(65536)
                if not data:
                    break
                self.stats.bytes_up += len(data)
                self.stats.last_activity = time.monotonic()
                backend_writer.write(data)
                await backend_writer.drain()
            with contextlib.suppress(Exception):
                backend_writer.write_eof()

        lock = asyncio.Lock()

        async def down() -> None:
            buffer = bytearray()
            while True:
                data = await backend_reader.read(65536)
                if not data:
                    break
                self.stats.bytes_down += len(data)
                self.stats.last_activity = time.monotonic()
                if not framed:
                    client_writer.write(data)
                    await client_writer.drain()
                    continue
                buffer.extend(data)
                while True:
                    try:
                        length, used = decode_varint(bytes(buffer))
                    except ValueError:
                        break
                    if len(buffer) < used + length:
                        break
                    packet = bytes(buffer[: used + length])
                    del buffer[: used + length]
                    async with lock:
                        client_writer.write(packet)
                        await client_writer.drain()
            with contextlib.suppress(Exception):
                client_writer.write_eof()

        async def keepalive() -> None:
            last = 0.0
            while True:
                await asyncio.sleep(1.0)
                if self.stats.state != "moving" or time.monotonic() - last < 8.0:
                    continue
                last = time.monotonic()
                async with lock:
                    with contextlib.suppress(Exception):
                        client_writer.write(time_packet())
                        await client_writer.drain()

        up_task = asyncio.create_task(up())
        down_task = asyncio.create_task(down())
        keep_task = asyncio.create_task(keepalive())
        _, pending = await asyncio.wait({up_task, down_task, keep_task}, return_when=asyncio.FIRST_COMPLETED)
        for task in pending:
            task.cancel()
            with contextlib.suppress(asyncio.CancelledError, Exception):
                await task
        for writer in (backend_writer, client_writer):
            with contextlib.suppress(Exception):
                writer.close()
                await writer.wait_closed()

    async def _phase_watch(self) -> None:
        while not self._stopping:
            with contextlib.suppress(Exception):
                await self._phase()
            await asyncio.sleep(1.5)

    async def _idle_loop(self) -> None:
        while not self._stopping:
            await asyncio.sleep(1.0)
            if self.stats.active:
                continue
            if time.monotonic() - self.stats.last_activity < self.idle_seconds:
                continue
            async with self._wake_lock:
                if self.stats.active:
                    continue
                try:
                    if await self._phase() == "running":
                        await self.backend.hibernate()
                        self.stats.hibernations += 1
                        self.stats.state = "hibernated"
                        self._event("hibernate", "idle")
                except Exception as error:
                    self._event("hibernate-error", str(error))
