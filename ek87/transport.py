"""Dependency-free access to Linux hidraw devices.

Uses the HIDIOCSFEATURE / HIDIOCGFEATURE ioctls directly, so neither
hidapi nor libusb has to be installed.

The Dareu firmware speaks a 64-byte feature report with report id 0.
Depending on the kernel/HID descriptor the buffer may or may not carry
the report id as its first byte, so both layouts are auto-detected.
"""

from __future__ import annotations

import errno
import fcntl
import glob
import os
import time
from dataclasses import dataclass

VENDOR_ID = 0x260D

REPORT_SIZE = 64


# _IOWR('H', nr, size)
def _iowr(nr: int, size: int) -> int:
    return (3 << 30) | (size << 16) | (ord("H") << 8) | nr


HIDIOCSFEATURE = lambda size: _iowr(0x06, size)  # noqa: E731
HIDIOCGFEATURE = lambda size: _iowr(0x07, size)  # noqa: E731


class TransportError(RuntimeError):
    pass


@dataclass
class HidrawInfo:
    path: str
    vendor_id: int
    product_id: int
    name: str
    usage_page: int | None = None


def _read_uevent(path: str) -> dict[str, str]:
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            lines = fh.read().splitlines()
    except OSError:
        return {}
    out = {}
    for line in lines:
        if "=" in line:
            key, _, value = line.partition("=")
            out[key] = value
    return out


def _guess_usage_page(sysfs: str) -> int | None:
    try:
        with open(os.path.join(sysfs, "report_descriptor"), "rb") as fh:
            desc = fh.read()
    except OSError:
        return None
    # Look for a top-level "Usage Page (0xFFxx)" item: 0x06 lo hi.
    for i in range(len(desc) - 2):
        if desc[i] == 0x06:
            page = desc[i + 1] | (desc[i + 2] << 8)
            if 0xFF00 <= page <= 0xFFFF:
                return page
    return None


def enumerate_devices(vendor_id: int = VENDOR_ID) -> list[HidrawInfo]:
    devices: list[HidrawInfo] = []
    for sysfs in sorted(glob.glob("/sys/class/hidraw/hidraw*/device")):
        path = "/dev/" + os.path.basename(os.path.dirname(sysfs))
        uevent = _read_uevent(os.path.join(sysfs, "uevent"))
        hid_id = uevent.get("HID_ID", "")
        parts = hid_id.split(":")
        if len(parts) != 3:
            continue
        try:
            vid = int(parts[1], 16)
            pid = int(parts[2], 16)
        except ValueError:
            continue
        if vid != vendor_id:
            continue
        devices.append(
            HidrawInfo(
                path=path,
                vendor_id=vid,
                product_id=pid,
                name=uevent.get("HID_NAME", ""),
                usage_page=_guess_usage_page(sysfs),
            )
        )
    # Prefer the vendor-defined collection (0xFF00) used by the command interface.
    devices.sort(key=lambda d: (d.usage_page != 0xFF00, d.path))
    return devices


class HidrawTransport:
    """Simple synchronous feature-report transport."""

    def __init__(self, path: str, *, timeout: float = 0.35):
        self.path = path
        self.timeout = timeout
        self._fd = os.open(path, os.O_RDWR)
        self.padded = False  # first byte is a real report-id byte
        self.dongle_hint = False

    # -- low level -----------------------------------------------------
    def _send(self, buf: bytearray) -> None:
        fcntl.ioctl(self._fd, HIDIOCSFEATURE(len(buf)), buf, True)

    def _recv(self, size: int) -> bytes:
        buf = bytearray(size)
        fcntl.ioctl(self._fd, HIDIOCGFEATURE(len(buf)), buf, True)
        return bytes(buf)

    def close(self) -> None:
        if self._fd is not None:
            try:
                os.close(self._fd)
            finally:
                self._fd = None  # type: ignore[assignment]

    def __enter__(self) -> HidrawTransport:
        return self

    def __exit__(self, *exc) -> None:
        self.close()

    # -- protocol ------------------------------------------------------
    def command(
        self,
        packet: bytes,
        *,
        retries: int = 14,
        delay: float = 0.008,
        timeout: float | None = None,
    ) -> bytes:
        """Send one 64-byte command and return the first ACKed 64-byte reply."""
        if not self.padded:
            self._send(bytearray(packet))
        else:
            self._send(bytearray(b"\x00" + packet))

        deadline = time.monotonic() + (self.timeout if timeout is None else timeout)
        while True:
            try:
                raw = self._recv(REPORT_SIZE + (1 if self.padded else 0))
            except OSError as exc:
                raise TransportError(f"nie można odczytać odpowiedzi HID: {exc}") from exc

            body = raw[1:] if self.padded else raw
            # A reply is valid when its status nibble is 2.
            if body and (body[0] & 0x0F) == 0x02:
                return body
            # Some stacks keep the report-id byte in front, shifting everything.
            if not self.padded and len(raw) > 1 and raw[0] == 0x00 and (raw[1] & 0x0F) == 0x02:
                return raw[1:]

            if time.monotonic() >= deadline:
                break
            time.sleep(delay)

        raise TransportError("brak odpowiedzi z klawiatury (timeout)")

    def send_only(self, packet: bytes) -> None:
        """Send one feature report without waiting for a reply.

        Custom-frame packets (lighting command 0x04) are fire-and-forget:
        the firmware does not acknowledge them, and polling would only add
        latency between rows.
        """
        try:
            if not self.padded:
                self._send(bytearray(packet))
            else:
                self._send(bytearray(b"\x00" + packet))
        except OSError as exc:
            raise TransportError(f"nie można wysłać pakietu HID: {exc}") from exc

    def probe_layout(self, packet: bytes) -> bytes:
        """Try both buffer layouts with a short timeout; keep the working one."""
        errors = []
        for padded in (False, True):
            self.padded = padded
            try:
                return self.command(packet, retries=4, timeout=0.12)
            except (TransportError, OSError) as exc:
                errors.append(f"{'padded' if padded else 'plain'}: {exc}")
        self.padded = False
        raise TransportError("; ".join(errors))


def describe_permissions(path: str) -> str:
    try:
        st = os.stat(path)
    except OSError as exc:
        return str(exc)
    return f"{oct(st.st_mode & 0o777)} uid={st.st_uid} gid={st.st_gid}"


__all__ = [
    "HidrawInfo",
    "HidrawTransport",
    "TransportError",
    "VENDOR_ID",
    "REPORT_SIZE",
    "enumerate_devices",
    "describe_permissions",
    "errno",
]
