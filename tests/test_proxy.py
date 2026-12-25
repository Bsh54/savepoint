from __future__ import annotations

import asyncio

import pytest

from savepoint.proxy import GameProxy


class FakeBackend:
    def __init__(self, phase: str = "hibernated") -> None:
        self.current = phase
        self.wakes = 0
        self.starts = 0
        self.hibernations = 0

    async def phase(self) -> str:
        return self.current

    async def wake(self) -> None:
        self.wakes += 1
        await asyncio.sleep(0.05)
        self.current = "running"

    async def start(self) -> None:
        self.starts += 1
        await asyncio.sleep(0.05)
        self.current = "running"

    async def hibernate(self) -> None:
        self.hibernations += 1
        self.current = "hibernated"


async def echo_server(banner: bytes, port: int = 0):
    async def handle(reader, writer):
        writer.write(banner)
        await writer.drain()
        while True:
            data = await reader.read(65536)
            if not data:
                break
            writer.write(data)
            await writer.drain()
        writer.close()

    server = await asyncio.start_server(handle, "127.0.0.1", port)
    return server, server.sockets[0].getsockname()[1]


async def test_connection_wakes_the_machine_then_pipes_bytes():
    backend = FakeBackend("hibernated")
    echo, echo_port = await echo_server(b"BANNER:")
    proxy = GameProxy(backend, ("127.0.0.1", echo_port), listen_port=0, idle_seconds=60)
    await proxy.start()
    try:
        reader, writer = await asyncio.open_connection("127.0.0.1", proxy.port)
        assert await reader.readexactly(7) == b"BANNER:"
        writer.write(b"hello")
        await writer.drain()
        assert await reader.readexactly(5) == b"hello"
        writer.close()
        await writer.wait_closed()
        assert backend.wakes == 1
        assert backend.current == "running"
        assert proxy.stats.bytes_up == 5
        assert proxy.stats.bytes_down == 12
    finally:
        await proxy.stop()
        echo.close()
        await echo.wait_closed()


async def test_many_connections_share_one_wake():
    backend = FakeBackend("hibernated")
    echo, echo_port = await echo_server(b"OK")
    proxy = GameProxy(backend, ("127.0.0.1", echo_port), listen_port=0, idle_seconds=60)
    await proxy.start()
    try:
        async def one():
            reader, writer = await asyncio.open_connection("127.0.0.1", proxy.port)
            assert await reader.readexactly(2) == b"OK"
            writer.close()
            await writer.wait_closed()

        await asyncio.gather(*(one() for _ in range(4)))
        assert backend.wakes == 1
    finally:
        await proxy.stop()
        echo.close()
        await echo.wait_closed()


async def test_idle_proxy_hibernates_the_machine():
    backend = FakeBackend("running")
    echo, echo_port = await echo_server(b"OK")
    proxy = GameProxy(backend, ("127.0.0.1", echo_port), listen_port=0, idle_seconds=0.2)
    await proxy.start()
    try:
        reader, writer = await asyncio.open_connection("127.0.0.1", proxy.port)
        assert await reader.readexactly(2) == b"OK"
        writer.close()
        await writer.wait_closed()
        await asyncio.sleep(1.6)
        assert backend.hibernations == 1
        assert backend.current == "hibernated"
    finally:
        await proxy.stop()
        echo.close()
        await echo.wait_closed()


async def test_target_switch_sends_new_connections_to_the_new_machine():
    backend = FakeBackend("running")
    first, first_port = await echo_server(b"ONE:")
    second, second_port = await echo_server(b"TWO:")
    proxy = GameProxy(backend, ("127.0.0.1", first_port), listen_port=0, idle_seconds=60)
    await proxy.start()
    try:
        reader, writer = await asyncio.open_connection("127.0.0.1", proxy.port)
        assert await reader.readexactly(4) == b"ONE:"
        writer.close()
        await writer.wait_closed()

        proxy.set_target("127.0.0.1", second_port)
        reader, writer = await asyncio.open_connection("127.0.0.1", proxy.port)
        assert await reader.readexactly(4) == b"TWO:"
        writer.close()
        await writer.wait_closed()
    finally:
        await proxy.stop()
        for server in (first, second):
            server.close()
            await server.wait_closed()


async def test_proxy_waits_for_the_game_port():
    import socket

    backend = FakeBackend("running")
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    proxy = GameProxy(
        backend, ("127.0.0.1", port), listen_port=0, idle_seconds=60, connect_timeout=5
    )
    await proxy.start()
    echo = None
    try:
        reader, writer = await asyncio.open_connection("127.0.0.1", proxy.port)
        await asyncio.sleep(0.5)
        echo, _ = await echo_server(b"LATE:", port)
        assert await reader.readexactly(5) == b"LATE:"
        writer.close()
        await writer.wait_closed()
    finally:
        await proxy.stop()
        if echo is not None:
            echo.close()
            await echo.wait_closed()


async def test_proxy_does_not_hibernate_while_moving():
    backend = FakeBackend("moving")
    echo, echo_port = await echo_server(b"OK")
    proxy = GameProxy(backend, ("127.0.0.1", echo_port), listen_port=0, idle_seconds=0.2)
    await proxy.start()
    try:
        await asyncio.sleep(1.6)
        assert backend.hibernations == 0
        backend.current = "running"
        reader, writer = await asyncio.open_connection("127.0.0.1", proxy.port)
        assert await reader.readexactly(2) == b"OK"
        writer.close()
        await writer.wait_closed()
    finally:
        await proxy.stop()
        echo.close()
        await echo.wait_closed()


async def test_connection_starts_a_stopped_machine():
    backend = FakeBackend("stopped")
    echo, echo_port = await echo_server(b"OK")
    proxy = GameProxy(backend, ("127.0.0.1", echo_port), listen_port=0, idle_seconds=60)
    await proxy.start()
    try:
        reader, writer = await asyncio.open_connection("127.0.0.1", proxy.port)
        assert await reader.readexactly(2) == b"OK"
        writer.close()
        await writer.wait_closed()
        assert backend.starts == 1
        assert backend.wakes == 0
    finally:
        await proxy.stop()
        echo.close()
        await echo.wait_closed()
