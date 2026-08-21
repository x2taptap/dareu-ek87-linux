"""Hardware-free simulator of a TG-protocol keyboard."""

from __future__ import annotations

from ek87 import protocol as p


class FakeTransport:
    """Minimal TG device simulator used to validate parsing and offsets."""

    def __init__(self) -> None:
        self.target = 0
        self.firmware = (1, 2, 0)
        self.serial = b"EK87TEST00000001"
        self.profiles = [1, 2, 3]
        self.profile = 1
        self.regions = [0, 4]
        self.effects = {0: 1, 4: 1}
        self.flags = {0: 0, 4: 0}
        self.speeds = {0: 4, 4: 4}
        self.colors = {0: [(234, 84, 19)], 4: [(0, 128, 255)]}
        self.brightness = {0: 200, 4: 128}
        self.frames: list[bytes] = []

    def close(self) -> None:
        pass

    def send_only(self, packet: bytes) -> None:
        self.frames.append(bytes(packet))

    def command(self, packet: bytes, **_kwargs) -> bytes:
        cls, cmd = packet[2], packet[3]
        get = bool(cmd & 0x80)
        command = cmd & 0x7F
        profile = packet[4]
        payload = packet[p.PAYLOAD_BASE :]
        reply = bytearray(64)
        reply[0] = 0x02
        reply[4] = profile
        out = reply[p.PAYLOAD_BASE :]

        def finish() -> bytes:
            reply[p.PAYLOAD_BASE :] = out
            return bytes(reply)

        if (cls, command, get) == (p.CLASS_DEVICE, p.DEV_FW_VER, True):
            out[0:3] = bytes(self.firmware)
        elif (cls, command, get) == (p.CLASS_DEVICE, p.DEV_SN, True):
            out[0:16] = self.serial
        elif (cls, command) == (p.CLASS_PROFILE, p.PFL_ID_LIST):
            if get:
                total = len(self.profiles)
                if payload[0] == 0 and payload[1] == 0:
                    out[0] = total
                else:
                    offset, n = payload[1], packet[1] - 2
                    out[0:2] = bytes((total, offset))
                    out[2 : 2 + n] = bytes(self.profiles[offset : offset + n])
        elif (cls, command) == (p.CLASS_PROFILE, p.PFL_ACTIVE):
            reply[4] = self.profile
        elif (cls, command) == (p.CLASS_LIGHTING, p.LED_ID_LIST):
            if get:
                total = len(self.regions)
                if payload[0] == 0 and payload[1] == 0:
                    out[0] = total
                else:
                    offset, n = payload[1], packet[1] - 2
                    out[0:2] = bytes((total, offset))
                    out[2 : 2 + n] = bytes(self.regions[offset : offset + n])
        elif (cls, command) == (p.CLASS_LIGHTING, p.LED_ATTRIBUTE):
            region = payload[0]
            out[0] = region
            out[1] = 1
            out[2] = 60
            out[3], out[4] = 6, 17
            ids = [0, 1, 2, 4, 5, 18, 20, 28]
            out[5] = len(ids)
            out[6 : 6 + len(ids)] = bytes(ids)
        elif (cls, command) == (p.CLASS_LIGHTING, p.LED_EFFECT):
            region = payload[0]
            if get:
                colors = self.colors[region]
                out[0] = region
                out[1] = self.effects[region]
                out[2] = self.flags[region]
                out[3] = self.speeds[region]
                out[4] = len(colors)
                pos = 5
                for r, g, b in colors:
                    out[pos : pos + 3] = bytes((r, g, b))
                    pos += 3
            else:
                self.effects[region] = payload[1]
                self.flags[region] = payload[2]
                self.speeds[region] = payload[3]
                count = payload[4]
                self.colors[region] = [
                    (payload[5 + 3 * i], payload[6 + 3 * i], payload[7 + 3 * i])
                    for i in range(count)
                ]
        elif (cls, command) == (p.CLASS_LIGHTING, p.LED_BRIGHTNESS):
            region = payload[0]
            out[0] = region
            if get:
                out[1] = self.brightness[region]
            else:
                self.brightness[region] = payload[1]
        return finish()
