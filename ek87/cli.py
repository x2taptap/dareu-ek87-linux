"""Dareu EK87 PRO – command line interface."""

from __future__ import annotations

import argparse
import json
import sys
import time

from . import __version__, layout
from . import protocol as p
from .device import DareuKeyboard, DeviceError, model_name
from .effects import (
    EFFECTS,
    SPEED_MAX,
    SPEED_MIN,
    direction_name,
    effect_name,
    find_effect,
    parse_color,
    parse_direction,
    percent_to_raw,
    supports_custom_color,
    supports_direction,
    supports_speed,
)
from .transport import TransportError, describe_permissions, enumerate_devices


def _open(args) -> DareuKeyboard:
    try:
        return DareuKeyboard.open(getattr(args, "device", None))
    except (DeviceError, TransportError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        raise SystemExit(1) from None


def _state(kb: DareuKeyboard, args) -> dict:
    kb.refresh()
    return kb.snapshot()


def cmd_info(args) -> int:
    with _open(args) as kb:
        if args.profile is not None:
            kb.set_profile(args.profile)
        data = _state(kb, args)

    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=2))
        return 0

    prod = data["product"]
    print(f"Device     : {prod['name']}  (PID {prod['pid']}, model {prod['model'] or '-'})")
    print(f"Path       : {prod['path']}   target={prod['target_id']}")
    print(f"Firmware   : {prod['firmware'] or '-'}   S/N: {prod['serial'] or '-'}")
    print(f"Profile    : {data['profile']} of {data['profiles']}")
    print()
    for region in data["regions"]:
        colors = " ".join("#{:02X}{:02X}{:02X}".format(*tuple(c)) for c in region["colors"]) or "-"
        print(f"[{region['id']}] {region['label']}")
        effect_line = (
            f"    effect={region['effect_name']} ({region['effect']})  "
            f"speed={region['speed']}  brightness={region['brightness']}% "
            f"({region['brightness_raw']}/255)"
        )
        if region.get("direction_enabled"):
            effect_line += f"  direction={region['direction']}"
        print(effect_line)
        print(f"    colors={colors}   matrix={region['matrix']}  fps={region['fps']}")
        print(f"    available effects: {len(region['effects'])}")
    return 0


def cmd_effects(args) -> int:
    with _open(args) as kb:
        region = kb.select_region(args.region)
        supported = region.effects or list(EFFECTS)

    if args.json:
        print(
            json.dumps(
                [
                    {
                        "id": eff,
                        "key": EFFECTS.get(eff, ("?",))[0],
                        "name": effect_name(eff),
                        "supported": eff in supported,
                    }
                    for eff in sorted(EFFECTS)
                ],
                ensure_ascii=False,
                indent=2,
            )
        )
        return 0

    print(f"Effects for region {region.id} ({region.label}):")
    for eff in sorted(EFFECTS):
        mark = "x" if eff in supported else " "
        if args.details:
            color = "color" if supports_custom_color(eff) else "     "
            speed = "speed" if supports_speed(eff) else "     "
            direc = "dir." if supports_direction(eff) else "     "
            print(
                f"  [{mark}] {eff:2d}  {EFFECTS[eff][0]:15s} "
                f"{color} {speed} {direc}  {effect_name(eff)}"
            )
        else:
            print(f"  [{mark}] {eff:2d}  {EFFECTS[eff][0]:15s} {effect_name(eff)}")
    return 0


def cmd_set(args) -> int:
    effect = find_effect(args.effect)
    if effect is None:
        print(f"Error: unknown effect {args.effect!r}", file=sys.stderr)
        return 2

    direction = None
    if getattr(args, "direction", None) is not None:
        direction = parse_direction(args.direction)
        if direction is None:
            print(
                f"Error: unknown direction {args.direction!r} "
                "(use: forward/backward, 0/2)",
                file=sys.stderr,
            )
            return 2

    colors: list[tuple[int, int, int]] = []
    if getattr(args, "random_colors", False):
        if args.color:
            print("Note: --random-colors ignores the supplied colours.", file=sys.stderr)
    else:
        for text in args.color or []:
            try:
                colors.append(parse_color(text))
            except ValueError as exc:
                print(f"Error: {exc}", file=sys.stderr)
                return 2

    if colors and not supports_custom_color(effect):
        print(
            f"Note: {effect_name(effect)} does not use a custom colour "
            "— the firmware will ignore the colour.",
            file=sys.stderr,
        )
    if args.speed is not None and not supports_speed(effect):
        print(
            f"Note: {effect_name(effect)} has no speed control "
            "— the firmware will ignore this parameter.",
            file=sys.stderr,
        )

    with _open(args) as kb:
        if args.profile is not None:
            kb.set_profile(args.profile)
        region = kb.select_region(args.region)
        speed = args.speed if args.speed is not None else (region.speed or 4)
        if args.flag is not None:
            flag = args.flag
        elif direction is not None:
            flag = direction
        else:
            flag = region.flag
        kb.set_effect(
            region.id,
            effect,
            flag=flag,
            speed=speed,
            colors=colors,
        )
        if args.brightness is not None:
            kb.set_brightness(region.id, percent_to_raw(args.brightness))
        data = _state(kb, args)

    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=2))
    else:
        state = next(r for r in data["regions"] if r["id"] == region.id)
        palette = (
            " ".join("#{:02X}{:02X}{:02X}".format(*tuple(c)) for c in state["colors"])
            if state["colors"]
            else "random / automatic"
        )
        details = f"speed {state['speed']}, brightness {state['brightness']}%"
        if state.get("direction_enabled"):
            details += f", direction {direction_name(state['flag'])}"
        print(
            f"Applied: {state['label']} -> {state['effect_name']}, {details}, colours: {palette}"
        )
    return 0


def cmd_brightness(args) -> int:
    with _open(args) as kb:
        region = kb.select_region(args.region)
        kb.set_brightness(region.id, percent_to_raw(args.value))
        data = _state(kb, args)
    state = next(r for r in data["regions"] if r["id"] == region.id)
    print(f"Brightness {state['label']}: {state['brightness']}%")
    return 0


def cmd_speed(args) -> int:
    with _open(args) as kb:
        region = kb.select_region(args.region)
        current = kb.get_effect(region.id)
        if not supports_speed(current.effect):
            print(
                f"Effect {effect_name(current.effect)} has no speed control.",
                file=sys.stderr,
            )
            return 1
        kb.set_effect(
            region.id,
            current.effect,
            flag=current.flag,
            speed=args.value,
            colors=current.colors,
        )
        data = _state(kb, args)
    state = next(r for r in data["regions"] if r["id"] == region.id)
    print(f"Speed {state['label']}: {state['speed']}")
    return 0


def cmd_color(args) -> int:
    try:
        rgb = parse_color(args.value)
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
    args.effect = "Static"
    args.color = [f"{rgb[0]:02X}{rgb[1]:02X}{rgb[2]:02X}"]
    if args.speed is None:
        args.speed = SPEED_MIN
    return cmd_set(args)


def cmd_off(args) -> int:
    with _open(args) as kb:
        target = getattr(args, "region", None)
        regions = [r for r in kb.regions if target is None or r.id == target]
        if not regions:
            print(f"Error: region {target} does not exist.", file=sys.stderr)
            return 1
        for region in regions:
            kb.set_effect(region.id, 0, speed=1, colors=[])
        if len(regions) == 1:
            print(f"Backlight off: {regions[0].label}.")
        else:
            print("Backlight off (all regions).")
    return 0


def _test_pattern() -> list[list[tuple[int, int, int]]]:
    """Colour bars: each matrix row gets a different hue, columns fade out.

    Used to verify the key mapping visually (row 0 = red, 1 = green,
    2 = blue, 3 = yellow, 4 = magenta, 5 = cyan).
    """
    hues = [
        (255, 0, 0),
        (0, 255, 0),
        (0, 0, 255),
        (255, 255, 0),
        (255, 0, 255),
        (0, 255, 255),
    ]
    pixels: list[list[tuple[int, int, int]]] = [
        [(0, 0, 0)] * layout.MATRIX_COLS for _ in range(layout.MATRIX_ROWS)
    ]
    for row, hue in enumerate(hues):
        for key in layout.ROWS[row]:
            factor = 0.25 + 0.75 * (key.cell / (layout.MATRIX_COLS - 1))
            pixels[row][key.cell] = tuple(int(v * factor) for v in hue)
    return pixels


def _load_frame(path: str) -> list[list]:
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    if isinstance(data, dict):
        data = data.get("pixels", data.get("frame"))
    if not isinstance(data, list) or len(data) != layout.MATRIX_ROWS:
        raise ValueError(
            f"file must contain {layout.MATRIX_ROWS} rows of "
            f"{layout.MATRIX_COLS} colours (null = off)"
        )
    rows = []
    for row in data:
        if not isinstance(row, list) or len(row) != layout.MATRIX_COLS:
            raise ValueError(f"each row must have {layout.MATRIX_COLS} cells")
        rows.append(row)
    return rows


def _paint_cell(pixels: list[list], spec: str) -> None:
    try:
        position, color = spec.split("=", 1)
        row_text, col_text = position.split(",", 1)
        row, col = int(row_text), int(col_text)
    except ValueError as exc:
        raise ValueError(f"invalid cell {spec!r}; use R,C=RRGGBB") from exc
    if not (0 <= row < layout.MATRIX_ROWS and 0 <= col < layout.MATRIX_COLS):
        raise ValueError(
            f"cell {row},{col} outside the {layout.MATRIX_ROWS}×{layout.MATRIX_COLS} matrix"
        )
    pixels[row][col] = parse_color(color)


def _paint_key(pixels: list[list], spec: str) -> None:
    try:
        label, color = spec.split("=", 1)
    except ValueError as exc:
        raise ValueError(f"invalid key {spec!r}; use NAME=RRGGBB") from exc
    match = next(
        (name for name in layout.KEY_CELLS if name.lower() == label.strip().lower()),
        None,
    )
    if match is None:
        names = ", ".join(sorted(layout.KEY_CELLS))
        raise ValueError(f"unknown key {label!r}; available: {names}")
    row, col = layout.KEY_CELLS[match]
    pixels[row][col] = parse_color(color)


def cmd_frame(args) -> int:
    """Draw and upload a custom per-key pattern (effect 18)."""
    try:
        if args.from_json:
            pixels = _load_frame(args.from_json)
        elif args.test:
            pixels = _test_pattern()
        else:
            pixels = [[None for _ in range(layout.MATRIX_COLS)] for _ in range(layout.MATRIX_ROWS)]
            if args.fill:
                color = parse_color(args.fill)
                pixels = [
                    [color for _ in range(layout.MATRIX_COLS)] for _ in range(layout.MATRIX_ROWS)
                ]
            for spec in args.cell or []:
                _paint_cell(pixels, spec)
            for spec in args.key or []:
                _paint_key(pixels, spec)
            if not args.fill and not args.cell and not args.key:
                print(
                    "Error: provide --test, --fill COLOUR, --from-json FILE, "
                    "--cell R,C=COLOUR or --key NAME=COLOUR.",
                    file=sys.stderr,
                )
                return 2
    except (OSError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    with _open(args) as kb:
        if args.profile is not None:
            kb.set_profile(args.profile)
        region = kb.select_region(args.region)
        if not region.to_dict().get("frame_capable"):
            print(
                "Note: the firmware does not report the StreamingFrame effect (18); trying anyway.",
                file=sys.stderr,
            )
        packets = kb.send_frame(region.id, pixels)
        if args.brightness is not None:
            kb.set_brightness(region.id, percent_to_raw(args.brightness))

    result = {"region": region.id, "effect": p.FRAME_EFFECT, "packets": packets}
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(
            f"Sent pattern to region {region.id}: {packets} packets, "
            f"StreamingFrame effect ({p.FRAME_EFFECT})."
        )
        print(
            "Note: the pattern is stored in the keyboard's RAM — "
            "it must be sent again after a power cycle."
        )
    return 0


def _blank_frame() -> list[list]:
    return [[None for _ in range(layout.MATRIX_COLS)] for _ in range(layout.MATRIX_ROWS)]


def _parse_cells(specs: list[str]) -> list[tuple[int, int]]:
    cells: list[tuple[int, int]] = []
    for spec in specs:
        try:
            row_text, col_text = spec.split(",", 1)
            row, col = int(row_text), int(col_text)
        except ValueError as exc:
            raise ValueError(f"invalid cell {spec!r}; use R,C") from exc
        if not (0 <= row < layout.MATRIX_ROWS and 0 <= col < layout.MATRIX_COLS):
            raise ValueError(
                f"cell {row},{col} outside the "
                f"{layout.MATRIX_ROWS}×{layout.MATRIX_COLS} matrix"
            )
        cells.append((row, col))
    return cells


def cmd_test_led(args) -> int:
    """Light selected matrix cells for hardware diagnostics (effect 18).

    Unlike effects, a custom frame addresses LEDs by raw cell, so it can show
    whether a key is reachable and whether its colour channels are correct.
    """
    try:
        cells = _parse_cells(args.cell or [])
        sequence: list[tuple[int, int, int]] = []
        if args.channels:
            sequence = [(255, 0, 0), (0, 255, 0), (0, 0, 255), (255, 255, 255)]
        elif not args.clear:
            sequence = [parse_color(args.color)]
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    with _open(args) as kb:
        if args.profile is not None:
            kb.set_profile(args.profile)
        region = kb.select_region(args.region)
        if not region.to_dict().get("frame_capable"):
            print(
                "Note: the firmware does not report the StreamingFrame effect (18); trying anyway.",
                file=sys.stderr,
            )

        if args.brightness is not None:
            kb.set_brightness(region.id, percent_to_raw(args.brightness))

        if args.clear:
            kb.send_frame(region.id, _blank_frame())
            print(f"Cleared region {region.id}.")
            return 0

        if args.scan_row is not None:
            row = args.scan_row
            if not 0 <= row < layout.MATRIX_ROWS:
                print(f"Error: row {row} outside the matrix.", file=sys.stderr)
                return 2
            found: dict[str, tuple[int, int]] = {}
            for col in range(layout.MATRIX_COLS):
                pixels = _blank_frame()
                pixels[row][col] = (255, 255, 255)
                kb.send_frame(region.id, pixels)
                answer = input(f"cell ({row},{col}) — which key lit? ").strip()
                if answer:
                    found[answer] = (row, col)
            print("\nReported map:")
            for label, (r, c) in sorted(found.items()):
                print(f"  {label:10s} -> ({r}, {c})")
            return 0

        if args.all:
            cells = [
                (row, col)
                for row in range(layout.MATRIX_ROWS)
                for col in range(layout.MATRIX_COLS)
            ]

        if not cells:
            print(
                "Error: provide --cell R,C (repeatable), --all or --scan-row R.",
                file=sys.stderr,
            )
            return 2

        for rgb in sequence:
            pixels = _blank_frame()
            for row, col in cells:
                pixels[row][col] = rgb
            packets = kb.send_frame(region.id, pixels)
            hex_color = "#{:02X}{:02X}{:02X}".format(*rgb)
            print(f"Lit {len(cells)} cell(s) with {hex_color} ({packets} packets).")
            if len(sequence) > 1:
                print(f"  showing {hex_color}; next colour in {args.hold:g}s ...")
                time.sleep(args.hold)

    print(
        "Note: the test pattern replaces the current effect and lives in RAM. "
        "Restore normal lighting with: dareu-ek87 set static --color FFFFFF"
    )
    return 0


def cmd_layout(args) -> int:
    """Show the LED-matrix mapping used by the drawing panel."""
    data = layout.as_dict()
    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=2))
        return 0

    print(f"LED matrix: {layout.MATRIX_ROWS}×{layout.MATRIX_COLS}")
    print("(key = column; dot = hole in the matrix)")
    for row, keys in enumerate(layout.ROWS):
        cells: dict[int, str] = {key.cell: key.label for key in keys}
        line = "  ".join(f"{cells.get(col, '·'):>7s}" for col in range(layout.MATRIX_COLS))
        print(f"r{row}: {line}")
    print("\nUse in the CLI: --key NAME=RRGGBB or --cell R,C=RRGGBB")
    return 0


def cmd_profile(args) -> int:
    with _open(args) as kb:
        if args.value is None:
            print(f"Active profile: {kb.profile} (available: {kb.profiles})")
            return 0
        kb.set_profile(args.value)
        print(f"Switched to profile {args.value}.")
    return 0


def cmd_probe(args) -> int:
    devices = enumerate_devices()
    if not devices:
        print("No VID 260d devices in /sys/class/hidraw.")
        return 1
    print("Found hidraw interfaces:")
    for d in devices:
        print(
            f"  {d.path:16s} pid={d.product_id:04X} usage_page="
            f"{(f'0x{d.usage_page:04X}') if d.usage_page else '?':8s} "
            f"{describe_permissions(d.path):24s} {d.name}"
        )
    print()
    try:
        with DareuKeyboard.open(getattr(args, "device", None)) as kb:
            data = kb.snapshot()
        print("Connection OK:")
        print(json.dumps(data, ensure_ascii=False, indent=2))
        return 0
    except (DeviceError, TransportError) as exc:
        print(f"Could not open: {exc}")
        return 1


def cmd_doctor(args) -> int:
    print("Dareu EK87 PRO diagnostics\n")
    print(f"Python: {sys.version.split()[0]}")
    devices = enumerate_devices()
    print(f"VID 260d devices: {len(devices)}")
    for d in devices:
        print(
            f"  {d.path}  PID {d.product_id:04X}  {d.name}  "
            f"permissions: {describe_permissions(d.path)}"
        )
    if not devices:
        print("\n-> Connect the keyboard with a cable or the 2.4 GHz receiver.")
        return 1
    try:
        with DareuKeyboard.open(getattr(args, "device", None)) as kb:
            print("\nConnection and command read: OK")
            print(f"Model: {model_name(kb.pid)}")
            print(f"Firmware: {kb.firmware}  regiony LED: {[r.id for r in kb.regions]}")
        return 0
    except (DeviceError, TransportError) as exc:
        print(f"\n-> {exc}")
        print("\nIf this is a permissions error: sudo ./install.sh")
        return 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="dareu-ek87",
        description="Dareu EK87 PRO lighting driver (Linux, HID).",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    parser.add_argument("--device", help="select /dev/hidrawN")
    parser.add_argument("--json", action="store_true", help="JSON output")
    parser.add_argument("--profile", type=int, help="device profile (active by default)")
    sub = parser.add_subparsers(dest="command", required=True)

    sp = sub.add_parser("info", help="show device and backlight state")
    sp.add_argument("--region", type=int, help="LED region")
    sp.set_defaults(func=cmd_info)

    sp = sub.add_parser("effects", help="list effects and support")
    sp.add_argument("--region", type=int, help="LED region")
    sp.add_argument(
        "--details",
        action="store_true",
        help="show which effects support colour, speed and direction",
    )
    sp.set_defaults(func=cmd_effects)

    sp = sub.add_parser("set", help="set the lighting effect")
    sp.add_argument("effect", help="effect name or number")
    sp.add_argument("--region", type=int, help="LED region")
    sp.add_argument("--color", action="append", help="RRGGBB colour (repeatable)")
    sp.add_argument(
        "--random-colors",
        "--random",
        dest="random_colors",
        action="store_true",
        help="clear the custom colour (random/automatic mode)",
    )
    sp.add_argument("--speed", type=int, choices=range(SPEED_MIN, SPEED_MAX + 1))
    sp.add_argument("--brightness", type=float, help="brightness 0-100 %%")
    sp.add_argument(
        "--direction",
        "--dir",
        dest="direction",
        help="effect direction: forward/backward, 0/2 (Wave)",
    )
    sp.add_argument(
        "--flag",
        type=int,
        default=None,
        help="raw effect flag (0 = forward, 2 = backward); overrides --direction",
    )
    sp.set_defaults(func=cmd_set)

    sp = sub.add_parser("color", help="set a solid colour (shortcut)")
    sp.add_argument("value", help="RRGGBB colour")
    sp.add_argument("--region", type=int, help="LED region")
    sp.add_argument("--speed", type=int, choices=range(SPEED_MIN, SPEED_MAX + 1))
    sp.add_argument("--brightness", type=float, help="brightness 0-100 %%")
    sp.add_argument("--direction", "--dir", dest="direction")
    sp.add_argument("--flag", type=int, default=None)
    sp.set_defaults(func=cmd_color)

    sp = sub.add_parser("brightness", help="set brightness 0-100 %%")
    sp.add_argument("value", type=float)
    sp.add_argument("--region", type=int, help="LED region")
    sp.set_defaults(func=cmd_brightness)

    sp = sub.add_parser("speed", help="set effect speed 1-10")
    sp.add_argument("value", type=int, choices=range(SPEED_MIN, SPEED_MAX + 1))
    sp.add_argument("--region", type=int, help="LED region")
    sp.set_defaults(func=cmd_speed)

    sp = sub.add_parser("off", help="turn the backlight off")
    sp.add_argument("--region", type=int, help="LED region")
    sp.set_defaults(func=cmd_off)

    sp = sub.add_parser(
        "frame", help="draw a custom pattern (StreamingFrame, per-key control)"
    )
    sp.add_argument("--region", type=int, help="LED region (keys by default)")
    sp.add_argument("--test", action="store_true", help="test pattern (colour bars)")
    sp.add_argument("--fill", metavar="RRGGBB", help="fill the whole matrix with one colour")
    sp.add_argument(
        "--cell", action="append", metavar="R,C=RRGGBB", help="set one cell (repeatable)"
    )
    sp.add_argument(
        "--key",
        action="append",
        metavar="NAME=RRGGBB",
        help="set a key by name, e.g. Esc=FF0000 (repeatable)",
    )
    sp.add_argument("--from-json", metavar="FILE", help="load a 6×17 pattern from a JSON file")
    sp.add_argument("--brightness", type=float, help="brightness 0-100 %%")
    sp.set_defaults(func=cmd_frame)

    sp = sub.add_parser(
        "test-led",
        help="light selected LEDs for hardware colour diagnostics",
    )
    sp.add_argument("--region", type=int, help="LED region (keys by default)")
    sp.add_argument(
        "--cell",
        action="append",
        metavar="R,C",
        help="matrix cell to light (repeatable), e.g. 0,1",
    )
    sp.add_argument("--all", action="store_true", help="light every matrix cell")
    sp.add_argument("--color", metavar="RRGGBB", default="FFFFFF", help="colour (default FFFFFF)")
    sp.add_argument(
        "--channels",
        action="store_true",
        help="cycle red, green, blue and white to check channel order",
    )
    sp.add_argument(
        "--hold",
        type=float,
        default=3.0,
        help="seconds per colour with --channels (default 3)",
    )
    sp.add_argument(
        "--scan-row",
        type=int,
        metavar="R",
        help="light each cell of row R and ask which key lights up",
    )
    sp.add_argument("--clear", action="store_true", help="clear the test pattern")
    sp.add_argument("--brightness", type=float, help="brightness 0-100 %%")
    sp.add_argument("--profile", type=int, help="device profile (active by default)")
    sp.set_defaults(func=cmd_test_led)

    sp = sub.add_parser("profile", help="show / switch profile")
    sp.add_argument("value", type=int, nargs="?")
    sp.set_defaults(func=cmd_profile)

    sp = sub.add_parser("layout", help="show the key-to-LED-matrix mapping")
    sp.set_defaults(func=cmd_layout)

    sp = sub.add_parser("probe", help="raw device discovery")
    sp.set_defaults(func=cmd_probe)

    sp = sub.add_parser("doctor", help="permissions and connection diagnostics")
    sp.set_defaults(func=cmd_doctor)

    sp = sub.add_parser("gui", help="start the local web UI (browser)")
    sp.add_argument("--port", type=int, default=8777)
    sp.add_argument("--host", default="127.0.0.1")
    sp.add_argument("--no-browser", action="store_true")
    sp.set_defaults(func=_cmd_gui)

    return parser


def _cmd_gui(args) -> int:
    from .gui import serve

    return serve(host=args.host, port=args.port, open_browser=not args.no_browser)


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
