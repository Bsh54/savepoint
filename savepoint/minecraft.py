from __future__ import annotations

import json
from dataclasses import dataclass

MAX_PACKET = 2 * 1024 * 1024


def encode_varint(value: int) -> bytes:
    out = bytearray()
    while True:
        byte = value & 0x7F
        value >>= 7
        if value:
            out.append(byte | 0x80)
        else:
            out.append(byte)
            return bytes(out)


def decode_varint(data: bytes, offset: int = 0) -> tuple[int, int]:
    value = 0
    shift = 0
    for index in range(5):
        if offset + index >= len(data):
            raise ValueError("varint is cut short")
        byte = data[offset + index]
        value |= (byte & 0x7F) << shift
        if not byte & 0x80:
            return value, offset + index + 1
        shift += 7
    raise ValueError("varint is too long")


class PacketReader:
    def __init__(self, data: bytes) -> None:
        self.data = data
        self.offset = 0

    def varint(self) -> int:
        value, self.offset = decode_varint(self.data, self.offset)
        return value

    def string(self) -> str:
        length = self.varint()
        end = self.offset + length
        if end > len(self.data):
            raise ValueError("string is cut short")
        text = self.data[self.offset:end].decode("utf-8", errors="replace")
        self.offset = end
        return text

    def ushort(self) -> int:
        if self.offset + 2 > len(self.data):
            raise ValueError("unsigned short is cut short")
        value = int.from_bytes(self.data[self.offset:self.offset + 2], "big")
        self.offset += 2
        return value

    def remaining(self) -> bytes:
        return self.data[self.offset:]


@dataclass
class Handshake:
    protocol: int
    host: str
    port: int
    next_state: int


def parse_handshake(data: bytes) -> Handshake | None:
    """Parse the first serverbound packet of a Minecraft connection.

    Returns None when the bytes are not a handshake, so the caller can fall
    back to piping raw TCP.
    """
    try:
        reader = PacketReader(data)
        if reader.varint() != 0x00:
            return None
        protocol = reader.varint()
        host = reader.string()
        port = reader.ushort()
        next_state = reader.varint()
    except (ValueError, IndexError):
        return None
    if next_state not in (1, 2, 3):
        return None
    return Handshake(protocol=protocol, host=host, port=port, next_state=next_state)


def frame(packet: bytes) -> bytes:
    return encode_varint(len(packet)) + packet


def status_response(
    description: str,
    online: int,
    *,
    max_players: int = 20,
    protocol: int = 772,
    version: str = "Paper 1.21.8",
) -> bytes:
    payload = {
        "version": {"name": version, "protocol": protocol},
        "players": {"max": max_players, "online": max(0, online), "sample": []},
        "description": {"text": description},
    }
    text = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return frame(b"\x00" + encode_varint(len(text)) + text)


def ping_response(payload: bytes) -> bytes:
    return frame(b"\x01" + payload[:8])


def time_packet(age: int = 1000, time_of_day: int = 1000, tick_day_time: bool = False) -> bytes:
    """A clientbound update_time packet, to keep a client's read timeout from firing while the server is frozen.

    It is written the way a compressed connection carries a packet: a data length of zero
    means the payload that follows is not compressed.
    """
    import struct

    payload = b"\x6a" + struct.pack(">qqB", age, time_of_day, 1 if tick_day_time else 0)
    body = b"\x00" + payload
    return bytes([len(body)]) + body
