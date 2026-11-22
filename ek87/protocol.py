"""Dareu TG (FwType 0) feature-report protocol.

Reversed from the official web driver at https://dr.dareu.com/ (v1.3.26),
files js/device/tgdevice.js and pages/subpage/tg/*.

Every command is a 64-byte HID feature report (report id 0):

    [0] target id      0x00 for wired, 0x10/0x20/... when talking through
                       the 2.4 GHz dongle
    [1] size           payload length (mostly)
    [2] class          see CLASS_*
    [3] command        low 7 bits = command, bit 7 = 1 for GET, 0 for SET
    [4] profile        1-based profile id
    [5] reserved
    [6..] payload

A reply is acknowledged when ``reply[0] & 0x0F == 0x02``.
"""

from __future__ import annotations

from dataclasses import dataclass

REPORT_SIZE = 64
PAYLOAD_BASE = 6

GET = 0x80
SET = 0x00

CLASS_DEVICE = 0
CLASS_KEY = 1
CLASS_BUTTON = 2
CLASS_LIGHTING = 3
CLASS_SENSOR = 4
CLASS_PROFILE = 5
CLASS_MACRO = 6
CLASS_POWER = 7

# CLASS_DEVICE
DEV_FW_VER = 0
DEV_HW_VER = 1
DEV_SN = 2
DEV_POLLING_PERIOD = 4
DEV_RESET = 8
DEV_WIRELESS_CONNECT_STATUS = 32

# CLASS_LIGHTING
LED_ID_LIST = 0
LED_ATTRIBUTE = 1
LED_EFFECT = 2
LED_BRIGHTNESS = 3
LED_FRAME = 4
LED_CUSTOM = 8

# CLASS_PROFILE
PFL_ID_LIST = 0
PFL_ACTIVE = 3

ACK_MASK = 0x0F
ACK_OK = 0x02


class ProtocolError(RuntimeError):
    pass


def build(
    target: int,
    cls: int,
    command: int,
    profile: int = 0,
    payload: bytes | bytearray | list[int] = b"",
    get: bool = False,
    size: int | None = None,
) -> bytes:
    """Build one 64-byte feature report."""
    payload = bytes(payload)
    if len(payload) > REPORT_SIZE - PAYLOAD_BASE:
        raise ValueError("payload too long")
    buf = bytearray(REPORT_SIZE)
    buf[0] = target & 0xFF
    buf[1] = (len(payload) if size is None else size) & 0xFF
    buf[2] = cls & 0xFF
    buf[3] = (command & 0x7F) | (GET if get else SET)
    buf[4] = profile & 0xFF
    buf[PAYLOAD_BASE : PAYLOAD_BASE + len(payload)] = payload
    return bytes(buf)


FRAME_EFFECT = 18  # StreamingFrame / custom pattern
# An EK87 row has 17 LEDs: 5 header bytes + 17*3 RGB = 56 payload bytes,
# which still fits in a 64-byte report. Sending a whole row in one packet
# also makes it possible to address the last column (16).
FRAME_CHUNK = 17  # max. LEDs in one packet
FRAME_FLAG_NORMAL = 0x01
FRAME_FLAG_FINAL = 0x81  # 0x80 = last packet of the whole frame


def frame_packet(
    target: int,
    region: int,
    row: int,
    first: int,
    rgb: list[tuple[int, int, int]] | bytes,
    *,
    final: bool = False,
    profile: int = 0,
) -> bytes:
    """Build one LED_FRAME packet (class 3, command 0x04, SET only).

    ``rgb`` holds colours for consecutive columns starting at ``first``.
    The size byte is ``6 + 3*n`` (one larger than the payload), matching the
    value used by the official firmware and the BA-KEY308 implementation.
    """
    if isinstance(rgb, (bytes, bytearray)):
        colors = bytes(rgb)
    else:
        colors = bytes(value for pixel in rgb for value in pixel)
    count = len(colors) // 3
    if count < 1 or count > FRAME_CHUNK:
        raise ValueError(f"frame chunk must contain 1..{FRAME_CHUNK} LEDs")
    last = first + count - 1
    payload = (
        bytes((region, FRAME_FLAG_FINAL if final else FRAME_FLAG_NORMAL, row, first, last)) + colors
    )
    return build(
        target,
        CLASS_LIGHTING,
        LED_FRAME,
        profile=profile,
        payload=payload,
        get=False,
        size=6 + 3 * count,
    )


def is_ack(reply: bytes) -> bool:
    return bool(reply) and (reply[0] & ACK_MASK) == ACK_OK


def payload_of(reply: bytes) -> bytes:
    return bytes(reply[PAYLOAD_BASE:])


def as_int(reply: bytes, offset: int, length: int = 1) -> int:
    """Big-endian integer at PAYLOAD_BASE + offset."""
    start = PAYLOAD_BASE + offset
    value = 0
    for b in reply[start : start + length]:
        value = (value << 8) | b
    return value


@dataclass
class LightingState:
    region: int
    effect: int
    flag: int
    speed: int
    colors: list[tuple[int, int, int]]


@dataclass
class RegionInfo:
    id: int
    type: int
    fps: int
    matrix: tuple[int, int]
    effects: list[int]
