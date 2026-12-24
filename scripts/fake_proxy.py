import asyncio

from savepoint.proxy import GameProxy


class FakeBackend:
    def __init__(self) -> None:
        self.current = "hibernated"
        self.wakes = 0
        self.hibernations = 0

    async def phase(self) -> str:
        return self.current

    async def wake(self) -> None:
        self.wakes += 1
        await asyncio.sleep(0.2)
        self.current = "running"

    async def hibernate(self) -> None:
        self.hibernations += 1
        self.current = "hibernated"


async def main() -> None:
    backend = FakeBackend()
    proxy = GameProxy(
        backend,
        ("127.0.0.1", 25565),
        listen_host="127.0.0.1",
        listen_port=25566,
        idle_seconds=10,
    )
    await proxy.start()
    print("proxy on 127.0.0.1:25566 -> 127.0.0.1:25565", flush=True)
    try:
        while True:
            await asyncio.sleep(5)
            print("stats", proxy.stats.as_dict(), flush=True)
    finally:
        await proxy.stop()


asyncio.run(main())
