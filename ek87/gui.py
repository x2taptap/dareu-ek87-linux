"""Tiny local web UI for the Dareu EK87 PRO lighting."""

from __future__ import annotations

import json
import os
import socket
import threading
import webbrowser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

from . import layout
from . import protocol as p
from .device import DareuKeyboard, DeviceError
from .effects import percent_to_raw, supports_custom_color

HERE = os.path.dirname(os.path.abspath(__file__))
HTML_PATH = os.path.join(HERE, "webui.html")


class App:
    def __init__(self) -> None:
        self._kb: DareuKeyboard | None = None
        self.lock = threading.RLock()

    def keyboard(self) -> DareuKeyboard:
        if self._kb is None:
            self._kb = DareuKeyboard.open()
        return self._kb

    def drop(self) -> None:
        if self._kb is not None:
            try:
                self._kb.close()
            except Exception:
                pass
            self._kb = None

    def snapshot(self) -> dict:
        with self.lock:
            kb = self.keyboard()
            kb.refresh()
            data = kb.snapshot()
            data["layout"] = layout.as_dict()
            return data

    def apply(self, body: dict) -> dict:
        with self.lock:
            kb = self.keyboard()
            region = kb.select_region(body.get("region"))
            effect = int(body.get("effect", region.effect))
            speed = int(body.get("speed", region.speed or 4))
            flag = body.get("flag")
            flag = region.flag if flag is None else int(flag)
            if "colors" in body:
                colors = [tuple(int(c) for c in item) for item in body["colors"]]
            elif supports_custom_color(effect):
                colors = [tuple(c) for c in region.colors]
            else:
                colors = []
            if "brightness" in body and body["brightness"] is not None:
                kb.set_brightness(region.id, percent_to_raw(float(body["brightness"])))
            kb.set_effect(region.id, effect, flag=flag, speed=speed, colors=colors)
            kb.refresh()
            return kb.snapshot()

    def brightness(self, body: dict) -> dict:
        with self.lock:
            kb = self.keyboard()
            region = kb.select_region(body.get("region"))
            kb.set_brightness(region.id, percent_to_raw(float(body.get("value", 50))))
            kb.refresh()
            return kb.snapshot()

    def profile(self, body: dict) -> dict:
        with self.lock:
            kb = self.keyboard()
            kb.set_profile(int(body["value"]))
            kb.refresh()
            return kb.snapshot()

    def frame(self, body: dict) -> dict:
        with self.lock:
            kb = self.keyboard()
            region = kb.select_region(body.get("region"))
            pixels = body.get("pixels")
            if not isinstance(pixels, list) or not pixels:
                raise ValueError("missing pattern (pixels)")
            packets = kb.send_frame(region.id, pixels)
            return {
                "ok": True,
                "region": region.id,
                "effect": p.FRAME_EFFECT,
                "packets": packets,
            }

    def off(self, body: dict) -> dict:
        with self.lock:
            kb = self.keyboard()
            target = body.get("region")
            regions = [r for r in kb.regions if target is None or r.id == int(target)]
            for region in regions:
                kb.set_effect(region.id, 0, speed=1, colors=[])
            kb.refresh()
            return kb.snapshot()


def make_handler(app: App):
    class Handler(BaseHTTPRequestHandler):
        server_version = "dareu-ek87/1.0"

        # -- helpers ---------------------------------------------------
        def log_message(self, fmt, *args):  # quieter log
            print(f"[ui] {self.address_string()} {fmt % args}")

        def _send(self, status: int, body: bytes, ctype: str) -> None:
            self.send_response(status)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def _json(self, status: int, payload) -> None:
            self._send(
                status,
                json.dumps(payload, ensure_ascii=False).encode("utf-8"),
                "application/json; charset=utf-8",
            )

        def _body(self) -> dict:
            length = int(self.headers.get("Content-Length") or 0)
            if not length:
                return {}
            return json.loads(self.rfile.read(length).decode("utf-8"))

        def _error(self, exc: Exception) -> None:
            app.drop()
            self._json(HTTPStatus.SERVICE_UNAVAILABLE, {"error": str(exc)})

        # -- routes ----------------------------------------------------
        def do_GET(self) -> None:
            path = urlparse(self.path).path
            if path in ("/", "/index.html"):
                with open(HTML_PATH, "rb") as fh:
                    self._send(HTTPStatus.OK, fh.read(), "text/html; charset=utf-8")
                return
            if path == "/api/state":
                try:
                    self._json(HTTPStatus.OK, app.snapshot())
                except (DeviceError, OSError, Exception) as exc:  # noqa: BLE001
                    self._error(exc)
                return
            self._json(HTTPStatus.NOT_FOUND, {"error": "not found"})

        def do_POST(self) -> None:
            path = urlparse(self.path).path
            try:
                body = self._body()
                if path == "/api/effect":
                    self._json(HTTPStatus.OK, app.apply(body))
                elif path == "/api/brightness":
                    self._json(HTTPStatus.OK, app.brightness(body))
                elif path == "/api/profile":
                    self._json(HTTPStatus.OK, app.profile(body))
                elif path == "/api/off":
                    self._json(HTTPStatus.OK, app.off(body))
                elif path == "/api/frame":
                    self._json(HTTPStatus.OK, app.frame(body))
                elif path == "/api/reconnect":
                    app.drop()
                    self._json(HTTPStatus.OK, app.snapshot())
                else:
                    self._json(HTTPStatus.NOT_FOUND, {"error": "not found"})
            except (DeviceError, OSError) as exc:
                self._error(exc)
            except Exception as exc:  # noqa: BLE001
                self._json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})

    return Handler


def serve(host: str = "127.0.0.1", port: int = 8777, open_browser: bool = True) -> int:
    if host not in ("127.0.0.1", "localhost", "::1"):
        print(
            "WARNING: the panel is listening beyond localhost — anyone on the network can "
            "change your lighting. Use only on a trusted network."
        )
    app = App()

    class ReuseAddrServer(ThreadingHTTPServer):
        def server_bind(self):
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            super().server_bind()

    httpd = ReuseAddrServer((host, port), make_handler(app))
    url = f"http://{host}:{port}/"
    print(f"Dareu EK87 PRO – lighting panel: {url}")
    print("Press Ctrl+C to stop.")
    if open_browser:
        threading.Timer(0.4, lambda: webbrowser.open(url)).start()
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down.")
    finally:
        httpd.server_close()
        app.drop()
    return 0
