from __future__ import annotations

import json

from savepoint.minecraft import (
    PacketReader,
    decode_varint,
    encode_varint,
    frame,
    parse_handshake,
    ping_response,
    status_response,
    time_packet,
)


def handshake_data(
    next_state: int = 1, protocol: int = 772, host: str = "localhost", port: int = 25565
) -> bytes:
    host_bytes = host.encode()
    return (
        b"\x00"
        + encode_varint(protocol)
        + encode_varint(len(host_bytes))
        + host_bytes
        + port.to_bytes(2, "big")
        + encode_varint(next_state)
    )


def test_varint_round_trip():
    for value in (0, 1, 127, 128, 255, 25565, 2097151, 2147483647):
        encoded = encode_varint(value)
        assert decode_varint(encoded) == (value, len(encoded))


def test_parse_handshake():
    parsed = parse_handshake(handshake_data(2, 772, "play.example.com", 25565))
    assert parsed is not None
    assert parsed.protocol == 772
    assert parsed.host == "play.example.com"
    assert parsed.port == 25565
    assert parsed.next_state == 2


def test_parse_handshake_rejects_other_packets():
    assert parse_handshake(b"\x01\x02\x03") is None
    assert parse_handshake(b"") is None


def test_status_response_carries_the_motd_and_players():
    packet = status_response("§bSavepoint§r\n§7Sleeping. Join to wake.", 3)
    length, offset = decode_varint(packet)
    assert offset + length == len(packet)
    reader = PacketReader(packet[offset:])
    assert reader.varint() == 0x00
    payload = json.loads(reader.string())
    assert payload["description"]["text"].startswith("§bSavepoint")
    assert payload["players"]["online"] == 3
    assert payload["players"]["max"] == 20
    assert payload["version"]["protocol"] == 772


def test_ping_response_echoes_the_payload():
    packet = ping_response(b"12345678")
    length, offset = decode_varint(packet)
    assert offset + length == len(packet)
    assert packet[offset:] == b"\x01" + b"12345678"


def test_time_packet_is_a_well_formed_update_time():
    packet = time_packet()
    assert packet[0] == len(packet) - 1
    assert packet[1] == 0x00
    assert packet[2] == 0x6A
    assert len(packet) == 20
