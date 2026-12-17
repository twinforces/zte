"""Protobuf wire for zte.cqrs. JSON documents stay in json_body."""

from __future__ import annotations


def varint(n: int) -> bytes:
    if n < 0:
        raise ValueError("varint must be non-negative")
    out = bytearray()
    while n > 0x7F:
        out.append((n & 0x7F) | 0x80)
        n >>= 7
    out.append(n)
    return bytes(out)


def read_varint(buf: bytes, i: int) -> tuple[int, int]:
    shift = 0
    n = 0
    while i < len(buf):
        b = buf[i]
        i += 1
        n |= (b & 0x7F) << shift
        if b < 0x80:
            return n, i
        shift += 7
        if shift > 63:
            raise ValueError("varint too long")
    raise ValueError("truncated varint")


def encode_string(field: int, value: str) -> bytes:
    if not value:
        return b""
    raw = value.encode("utf-8")
    return bytes([(field << 3) | 2]) + varint(len(raw)) + raw


def encode_int32(field: int, value: int) -> bytes:
    if value == 0:
        return b""
    return bytes([field << 3]) + varint(value & 0xFFFFFFFF)


def encode_command_request(
    name: str,
    json_body: str = "",
    actor_key_id: str = "",
    idempotency_key: str = "",
) -> bytes:
    return (
        encode_string(1, name)
        + encode_string(2, json_body)
        + encode_string(3, actor_key_id)
        + encode_string(4, idempotency_key)
    )


def encode_query_request(
    name: str,
    id: str = "",
    actor_key_id: str = "",
    precinct_id: str = "",
) -> bytes:
    return (
        encode_string(1, name)
        + encode_string(2, id)
        + encode_string(3, actor_key_id)
        + encode_string(4, precinct_id)
    )


def encode_reply(http_status: int, json_body: str) -> bytes:
    return encode_int32(1, http_status) + encode_string(2, json_body)


def decode_fields(buf: bytes) -> dict[int, str | int]:
    i = 0
    out: dict[int, str | int] = {}
    while i < len(buf):
        key, i = read_varint(buf, i)
        field = key >> 3
        wt = key & 7
        if wt == 0:
            n, i = read_varint(buf, i)
            out[field] = n
        elif wt == 2:
            n, i = read_varint(buf, i)
            raw = buf[i : i + n]
            i += n
            out[field] = raw.decode("utf-8")
        else:
            raise ValueError("unsupported wire type")
    return out


def decode_command_request(buf: bytes) -> dict[str, str]:
    f = decode_fields(buf)
    return {
        "name": str(f.get(1, "")),
        "json_body": str(f.get(2, "")),
        "actor_key_id": str(f.get(3, "")),
        "idempotency_key": str(f.get(4, "")),
    }


def decode_query_request(buf: bytes) -> dict[str, str]:
    f = decode_fields(buf)
    return {
        "name": str(f.get(1, "")),
        "id": str(f.get(2, "")),
        "actor_key_id": str(f.get(3, "")),
        "precinct_id": str(f.get(4, "")),
    }


def decode_reply(buf: bytes) -> dict[str, str | int]:
    f = decode_fields(buf)
    return {"http_status": int(f.get(1, 0) or 0), "json_body": str(f.get(2, ""))}
