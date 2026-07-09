"""High-level driver for Dareu TG keyboards (e.g. EK87 PRO)."""

from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass, field

from . import protocol as p
from .effects import (
    EFFECTS,
    direction_name,
    effect_key,
    effect_name,
    parse_color,
    raw_to_percent,
    supports_custom_color,
    supports_direction,
    supports_speed,
)
from .transport import (
    HidrawInfo,
    HidrawTransport,
    TransportError,
    describe_permissions,
    enumerate_devices,
)

DATA_DIR = os.path.join(os.path.dirname(__file__), "data")
with open(os.path.join(DATA_DIR, "products.json"), encoding="utf-8") as _fh:
    PRODUCTS: dict[str, dict] = json.load(_fh)


class DeviceError(RuntimeError):
    pass


def product_info(pid: int) -> dict:
    return PRODUCTS.get(f"{pid:04X}", {}) or {}


def model_name(pid: int) -> str:
    info = product_info(pid)
    return info.get("name") or info.get("model") or f"PID {pid:04X}"


def is_dongle(pid: int) -> bool:
    return product_info(pid).get("type") == 2


@dataclass
class RegionState:
    id: int
    type: int = 0
    fps: int = 0
    matrix: tuple[int, int] = (0, 0)
    effects: list[int] = field(default_factory=list)
    effect: int = 0
    flag: int = 0
    speed: int = 0
    colors: list[tuple[int, int, int]] = field(default_factory=list)
    brightness: int = 0

    @property
    def label(self) -> str:
        if self.id == 4:
            return "Podświetlenie boczne (sidelight)"
        if self.id in (0, 1):
            return "Podświetlenie klawiszy (backlight)"
        return f"Strefa {self.id}"

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "label": self.label,
            "type": self.type,
            "fps": self.fps,
            "matrix": list(self.matrix),
            "effects": self.effects,
            "frame_capable": p.FRAME_EFFECT in self.effects,
            "effect": self.effect,
            "effect_key": effect_key(self.effect),
            "effect_name": effect_name(self.effect),
            "custom_color": supports_custom_color(self.effect),
            "speed_enabled": supports_speed(self.effect),
            "direction_enabled": supports_direction(self.effect),
            "direction": direction_name(self.flag),
            "flag": self.flag,
            "speed": self.speed,
            "colors": [list(c) for c in self.colors],
            "brightness_raw": self.brightness,
            "brightness": raw_to_percent(self.brightness),
        }


class DareuKeyboard:
    def __init__(self, transport: HidrawTransport, *, pid: int, info: HidrawInfo):
        self.t = transport
        self.pid = pid
        self.info = info
        self.target = 0
        self.dongle_pid: int | None = None
        self.firmware: tuple[int, int, int] | None = None
        self.serial: str = ""
        self.profiles: list[int] = [1]
        self.profile: int = 1
        self.regions: list[RegionState] = []

    # -- construction --------------------------------------------------
    @classmethod
    def open(cls, path: str | None = None, *, attempts: int = 4) -> DareuKeyboard:
        """Open the keyboard, retrying briefly while the firmware is busy.

        Right after writing a profile the interface can disappear for a few
        milliseconds (USB re-enumeration / flash write), so a single failed
        probe should not be fatal.
        """
        last: DeviceError | None = None
        for attempt in range(attempts):
            try:
                return cls._open_once(path)
            except DeviceError as exc:
                last = exc
                if "brak uprawnień" in str(exc):
                    raise
                if attempt + 1 < attempts:
                    time.sleep(0.15)
        assert last is not None
        raise last

    @classmethod
    def _open_once(cls, path: str | None = None) -> DareuKeyboard:
        devices = enumerate_devices()
        if not devices:
            raise DeviceError(
                "nie znaleziono urządzenia Dareu (VID 260d). "
                "Podłącz klawiaturę lub odbiornik 2.4 GHz."
            )

        if path:
            devices = [d for d in devices if d.path == path] or devices

        errors: list[str] = []
        for info in devices:
            try:
                transport = HidrawTransport(info.path)
            except PermissionError as exc:
                raise DeviceError(
                    f"brak uprawnień do {info.path} ({describe_permissions(info.path)}).\n"
                    "Uruchom instalator: sudo ./install.sh  (doda regułę udev)\n"
                    f"albo wykonaj jednorazowo: sudo chmod a+rw {info.path}"
                ) from exc
            except OSError as exc:
                errors.append(f"{info.path}: {exc}")
                continue

            try:
                fw_probe = p.build(0x00, p.CLASS_DEVICE, p.DEV_FW_VER, get=True, size=3)
                transport.probe_layout(fw_probe)
            except (TransportError, OSError):
                # 2.4 GHz receiver: it does not answer FW_VER itself, only the
                # wireless-connect-status query on the dongle endpoint.
                try:
                    wl_probe = p.build(
                        0x00,
                        p.CLASS_DEVICE,
                        p.DEV_WIRELESS_CONNECT_STATUS,
                        get=True,
                        size=7,
                    )
                    transport.probe_layout(wl_probe)
                    transport.dongle_hint = True
                except (TransportError, OSError):
                    transport.close()
                    errors.append(f"{info.path}: brak odpowiedzi (zajęte?)")
                    continue

            dev = cls(transport, pid=info.product_id, info=info)
            try:
                dev._identify()
            except (DeviceError, TransportError) as exc:
                dev.close()
                errors.append(f"{info.path}: {exc}")
                continue
            return dev

        raise DeviceError(
            "nie udało się otworzyć żadnego interfejsu HID: "
            + "; ".join(errors)
            + "\nJeśli klawiatura jest bezczynna, naciśnij dowolny klawisz "
            "(odbiornik 2.4 GHz usypia) i spróbuj ponownie."
        )

    def close(self) -> None:
        self.t.close()

    def __enter__(self) -> DareuKeyboard:
        return self

    def __exit__(self, *exc) -> None:
        self.close()

    # -- low level helpers --------------------------------------------
    def cmd(
        self,
        cls: int,
        command: int,
        *,
        profile: int = 0,
        payload: bytes | list[int] = b"",
        get: bool = True,
        size: int | None = None,
        target: int | None = None,
    ) -> bytes:
        pkt = p.build(
            self.target if target is None else target,
            cls,
            command,
            profile=profile,
            payload=payload,
            get=get,
            size=size,
        )
        last: Exception | None = None
        for attempt in range(3):
            try:
                reply = self.t.command(pkt)
            except (TransportError, OSError) as exc:
                last = exc
                if attempt < 2:
                    time.sleep(0.15)
                continue
            if p.is_ack(reply):
                return reply
            last = DeviceError(f"urządzenie odrzuciło komendę class={cls} cmd={command:#04x}")
            if attempt < 2:
                time.sleep(0.1)
        raise last  # type: ignore[misc]

    def multi(
        self,
        cls: int,
        command: int,
        *,
        profile: int = 0,
        target: int | None = None,
        chunk: int = 48,
    ) -> bytes:
        """Read a multi-packet answer (used for region/profile id lists)."""
        reply = self.cmd(cls, command, profile=profile, target=target, get=True, size=1)
        total = reply[p.PAYLOAD_BASE]
        out = bytearray()
        offset = 0
        while offset < total:
            n = min(chunk, total - offset)
            payload = bytes((total & 0xFF, offset & 0xFF))
            chunk_reply = self.cmd(
                cls,
                command,
                profile=profile,
                target=target,
                payload=payload,
                get=True,
                size=n + 2,
            )
            out += chunk_reply[p.PAYLOAD_BASE + 2 : p.PAYLOAD_BASE + 2 + n]
            offset += n
        return bytes(out)

    # -- device discovery ---------------------------------------------
    def _identify(self) -> None:
        connected_pid = self.pid
        dongle = (
            is_dongle(self.pid)
            or "receiver" in (self.info.name or "").lower()
            or getattr(self.t, "dongle_hint", False)
        )
        if dongle:
            state = self.wireless_state()
            active = [e for e in state if e["status"] == 1]
            if not active:
                raise DeviceError(
                    "odbiornik 2.4 GHz nie widzi klawiatury – włącz klawiaturę "
                    "albo podłącz ją kablem USB."
                )
            entry = active[0]
            self.target = entry["target_id"]
            self.dongle_pid = entry["pid"]
            connected_pid = entry["pid"]
        self.pid = connected_pid

        self.firmware = self.get_firmware()
        try:
            self.serial = self.get_serial()
        except DeviceError:
            self.serial = ""
        try:
            self.profiles = self.get_profile_ids() or [1]
        except DeviceError:
            self.profiles = [1]
        try:
            self.profile = self.get_active_profile()
        except DeviceError:
            self.profile = self.profiles[0]

        self.refresh()

    def refresh(self) -> None:
        ids = self.get_region_ids()
        regions: list[RegionState] = []
        for rid in ids:
            region = RegionState(id=rid)
            try:
                attr = self.get_region_attribute(rid)
                region.type = attr["type"]
                region.fps = attr["fps"]
                region.matrix = attr["matrix"]
                region.effects = attr["effects"]
            except DeviceError:
                region.effects = list(EFFECTS)
            try:
                light = self.get_effect(rid)
                region.effect = light.effect
                region.flag = light.flag
                region.speed = light.speed
                region.colors = light.colors
            except DeviceError:
                pass
            try:
                region.brightness = self.get_brightness(rid)
            except DeviceError:
                pass
            regions.append(region)
        self.regions = regions

    # -- commands ------------------------------------------------------
    def get_firmware(self) -> tuple[int, int, int] | None:
        reply = self.cmd(p.CLASS_DEVICE, p.DEV_FW_VER, get=True, size=3)
        return (
            reply[p.PAYLOAD_BASE],
            reply[p.PAYLOAD_BASE + 1],
            reply[p.PAYLOAD_BASE + 2],
        )

    def get_serial(self) -> str:
        reply = self.cmd(p.CLASS_DEVICE, p.DEV_SN, get=True, size=3)
        raw = reply[p.PAYLOAD_BASE : p.PAYLOAD_BASE + 16]
        return raw.split(b"\x00", 1)[0].decode("ascii", "replace")

    def wireless_state(self) -> list[dict]:
        reply = self.cmd(
            p.CLASS_DEVICE,
            p.DEV_WIRELESS_CONNECT_STATUS,
            get=True,
            size=7,
            target=0,
        )
        count = reply[p.PAYLOAD_BASE]
        out = []
        pos = p.PAYLOAD_BASE + 1
        for index in range(min(count, 6)):
            status = reply[pos]
            pid = (reply[pos + 1] << 8) | reply[pos + 2]
            out.append(
                {
                    "status": status,
                    "target_id": (index + 1) << 4,
                    "pid": pid,
                }
            )
            pos += 3
        return out

    def get_profile_ids(self) -> list[int]:
        data = self.multi(p.CLASS_PROFILE, p.PFL_ID_LIST, profile=0, target=self.target)
        return [b for b in data if b]

    def get_active_profile(self) -> int:
        reply = self.cmd(p.CLASS_PROFILE, p.PFL_ACTIVE, get=True, size=0)
        return reply[4] or 1

    def set_profile(self, profile: int) -> None:
        self.cmd(p.CLASS_PROFILE, p.PFL_ACTIVE, profile=profile, get=False, size=0)
        self.profile = profile

    def get_region_ids(self) -> list[int]:
        data = self.multi(p.CLASS_LIGHTING, p.LED_ID_LIST, profile=0)
        ids: list[int] = []
        for b in data:
            if b in (0, 1) and any(x in (0, 1) for x in ids):
                continue
            ids.append(b)
        return ids or [0]

    def get_region_attribute(self, region: int) -> dict:
        reply = self.cmd(
            p.CLASS_LIGHTING,
            p.LED_ATTRIBUTE,
            get=True,
            payload=bytes((region,)),
            size=1,
        )
        base = p.PAYLOAD_BASE
        count = reply[base + 5]
        effects = list(reply[base + 6 : base + 6 + count])
        return {
            "region": reply[base],
            "type": reply[base + 1],
            "fps": reply[base + 2],
            "matrix": (reply[base + 3], reply[base + 4]),
            "effects": effects,
        }

    def get_effect(self, region: int, profile: int | None = None) -> p.LightingState:
        profile = self.profile if profile is None else profile
        reply = self.cmd(
            p.CLASS_LIGHTING,
            p.LED_EFFECT,
            profile=profile,
            payload=bytes((region,)),
            get=True,
            size=1,
        )
        base = p.PAYLOAD_BASE
        count = reply[base + 4]
        colors = []
        for i in range(count):
            off = base + 5 + 3 * i
            colors.append((reply[off], reply[off + 1], reply[off + 2]))
        return p.LightingState(
            region=reply[base],
            effect=reply[base + 1],
            flag=reply[base + 2],
            speed=reply[base + 3],
            colors=colors,
        )

    def set_effect(
        self,
        region: int,
        effect: int,
        *,
        flag: int = 0,
        speed: int = 4,
        colors: list[tuple[int, int, int]] | None = None,
        profile: int | None = None,
    ) -> None:
        profile = self.profile if profile is None else profile
        colors = colors or []
        payload = bytearray((region, effect, flag, max(1, min(10, speed)), len(colors)))
        for r, g, b in colors:
            payload += bytes((r, g, b))
        self.cmd(
            p.CLASS_LIGHTING,
            p.LED_EFFECT,
            profile=profile,
            payload=payload,
            get=False,
            size=len(payload),
        )

    def get_brightness(self, region: int, profile: int | None = None) -> int:
        profile = self.profile if profile is None else profile
        reply = self.cmd(
            p.CLASS_LIGHTING,
            p.LED_BRIGHTNESS,
            profile=profile,
            payload=bytes((region,)),
            get=True,
            size=2,
        )
        return reply[p.PAYLOAD_BASE + 1]

    def set_brightness(self, region: int, raw: int, profile: int | None = None) -> None:
        profile = self.profile if profile is None else profile
        raw = max(0, min(255, int(raw)))
        self.cmd(
            p.CLASS_LIGHTING,
            p.LED_BRIGHTNESS,
            profile=profile,
            payload=bytes((region, raw)),
            get=False,
            size=2,
        )

    # -- custom pattern (StreamingFrame) -------------------------------
    @staticmethod
    def _rgb(value) -> tuple[int, int, int]:
        if value is None:
            return (0, 0, 0)
        if isinstance(value, str):
            return parse_color(value)
        r, g, b = value
        return (
            max(0, min(255, int(r))),
            max(0, min(255, int(g))),
            max(0, min(255, int(b))),
        )

    def send_frame(
        self,
        region: int,
        pixels: list[list],
        *,
        ensure: bool = True,
        profile: int | None = None,
    ) -> int:
        """Send a full per-key frame (effect 18, StreamingFrame).

        ``pixels`` is a row-major list: ``pixels[row][column]`` = ``#RRGGBB``,
        ``(r, g, b)`` or ``None`` (off).  Returns the number of packets sent.

        Frames live in the keyboard's RAM: they survive idle backlight-off,
        but disappear after power-off.  Effect 18 itself is stored in the
        profile, so the frame should be re-sent after reconnecting.
        """
        state = self.select_region(region)
        if not pixels:
            raise DeviceError("pusta klatka wzoru")
        rows = len(pixels)
        cols = len(pixels[0])
        if any(len(row) != cols for row in pixels):
            raise DeviceError("wszystkie wiersze wzoru muszą mieć tę samą długość")

        matrix = state.matrix
        if matrix and matrix != (0, 0) and (rows, cols) != matrix:
            raise DeviceError(
                f"matryca strefy {state.id} ma {matrix[0]}×{matrix[1]}, a wzór ma {rows}×{cols}"
            )

        profile = self.profile if profile is None else profile
        if ensure:
            current = self.get_effect(state.id, profile)
            if current.effect != p.FRAME_EFFECT:
                self.set_effect(
                    state.id,
                    p.FRAME_EFFECT,
                    flag=0,
                    speed=1,
                    colors=[],
                    profile=profile,
                )

        sent = 0
        for row in range(rows):
            for first in range(0, cols, p.FRAME_CHUNK):
                chunk = pixels[row][first : first + p.FRAME_CHUNK]
                colors = b"".join(bytes(self._rgb(cell)) for cell in chunk)
                final = row == rows - 1 and first + len(chunk) == cols
                packet = p.frame_packet(
                    self.target,
                    state.id,
                    row,
                    first,
                    colors,
                    final=final,
                    profile=profile,
                )
                last_exc: Exception | None = None
                for attempt in range(2):
                    try:
                        self.t.send_only(packet)
                        last_exc = None
                        break
                    except TransportError as exc:
                        last_exc = exc
                        if attempt == 0:
                            time.sleep(0.05)
                if last_exc is not None:
                    raise last_exc
                sent += 1
        return sent

    # -- info ----------------------------------------------------------
    def snapshot(self) -> dict:
        return {
            "product": {
                "pid": f"{self.pid:04X}",
                "name": model_name(self.pid),
                "model": product_info(self.pid).get("model"),
                "path": self.info.path,
                "target_id": f"{self.target:#04x}",
                "firmware": ".".join(str(x) for x in (self.firmware or ())),
                "serial": self.serial,
            },
            "profile": self.profile,
            "profiles": self.profiles,
            "regions": [r.to_dict() for r in self.regions],
        }

    def select_region(self, region: int | None) -> RegionState:
        if not self.regions:
            raise DeviceError("urządzenie nie zgłosiło żadnej strefy LED")
        if region is None:
            return self.regions[0]
        for state in self.regions:
            if state.id == region:
                return state
        raise DeviceError(
            f"nie ma strefy {region}; dostępne: " + ", ".join(str(r.id) for r in self.regions)
        )


__all__ = [
    "DareuKeyboard",
    "DeviceError",
    "RegionState",
    "model_name",
    "product_info",
    "PRODUCTS",
]
