"""Dareu EK87 PRO – command line interface."""

from __future__ import annotations

import argparse
import json
import sys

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
        print(f"Błąd: {exc}", file=sys.stderr)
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
    print(f"Urządzenie : {prod['name']}  (PID {prod['pid']}, model {prod['model'] or '-'})")
    print(f"Ścieżka    : {prod['path']}   target={prod['target_id']}")
    print(f"Firmware   : {prod['firmware'] or '-'}   S/N: {prod['serial'] or '-'}")
    print(f"Profil     : {data['profile']} z {data['profiles']}")
    print()
    for region in data["regions"]:
        colors = " ".join("#{:02X}{:02X}{:02X}".format(*tuple(c)) for c in region["colors"]) or "-"
        print(f"[{region['id']}] {region['label']}")
        effect_line = (
            f"    efekt={region['effect_name']} ({region['effect']})  "
            f"prędkość={region['speed']}  jasność={region['brightness']}% "
            f"({region['brightness_raw']}/255)"
        )
        if region.get("direction_enabled"):
            effect_line += f"  kierunek={region['direction']}"
        print(effect_line)
        print(f"    kolory={colors}   matryca={region['matrix']}  fps={region['fps']}")
        print(f"    dostępne efekty: {len(region['effects'])}")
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

    print(f"Efekty dla strefy {region.id} ({region.label}):")
    for eff in sorted(EFFECTS):
        mark = "x" if eff in supported else " "
        if args.details:
            color = "kolor" if supports_custom_color(eff) else "     "
            speed = "speed" if supports_speed(eff) else "     "
            direc = "kier." if supports_direction(eff) else "     "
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
        print(f"Błąd: nieznany efekt {args.effect!r}", file=sys.stderr)
        return 2

    direction = None
    if getattr(args, "direction", None) is not None:
        direction = parse_direction(args.direction)
        if direction is None:
            print(
                f"Błąd: nieznany kierunek {args.direction!r} "
                "(użyj: forward/backward, do przodu/do tyłu, 0/2)",
                file=sys.stderr,
            )
            return 2

    colors: list[tuple[int, int, int]] = []
    if getattr(args, "random_colors", False):
        if args.color:
            print("Uwaga: --random-colors pomija podane kolory.", file=sys.stderr)
    else:
        for text in args.color or []:
            try:
                colors.append(parse_color(text))
            except ValueError as exc:
                print(f"Błąd: {exc}", file=sys.stderr)
                return 2

    if colors and not supports_custom_color(effect):
        print(
            f"Uwaga: {effect_name(effect)} nie korzysta z własnego koloru "
            "— kolor zostanie zignorowany przez firmware.",
            file=sys.stderr,
        )
    if args.speed is not None and not supports_speed(effect):
        print(
            f"Uwaga: {effect_name(effect)} nie ma regulacji prędkości "
            "— firmware pominie ten parametr.",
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
            else "losowe / automatyczne"
        )
        details = f"prędkość {state['speed']}, jasność {state['brightness']}%"
        if state.get("direction_enabled"):
            details += f", kierunek {direction_name(state['flag'])}"
        print(
            f"Ustawiono: {state['label']} -> {state['effect_name']}, {details}, kolory: {palette}"
        )
    return 0


def cmd_brightness(args) -> int:
    with _open(args) as kb:
        region = kb.select_region(args.region)
        kb.set_brightness(region.id, percent_to_raw(args.value))
        data = _state(kb, args)
    state = next(r for r in data["regions"] if r["id"] == region.id)
    print(f"Jasność {state['label']}: {state['brightness']}%")
    return 0


def cmd_speed(args) -> int:
    with _open(args) as kb:
        region = kb.select_region(args.region)
        current = kb.get_effect(region.id)
        if not supports_speed(current.effect):
            print(
                f"Efekt {effect_name(current.effect)} nie ma regulacji prędkości.",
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
    print(f"Prędkość {state['label']}: {state['speed']}")
    return 0


def cmd_color(args) -> int:
    try:
        rgb = parse_color(args.value)
    except ValueError as exc:
        print(f"Błąd: {exc}", file=sys.stderr)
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
            print(f"Błąd: nie ma strefy {target}.", file=sys.stderr)
            return 1
        for region in regions:
            kb.set_effect(region.id, 0, speed=1, colors=[])
        if len(regions) == 1:
            print(f"Podświetlenie wyłączone: {regions[0].label}.")
        else:
            print("Podświetlenie wyłączone (wszystkie strefy).")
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
            f"plik musi zawierać {layout.MATRIX_ROWS} wierszy po "
            f"{layout.MATRIX_COLS} kolorów (null = wyłączony)"
        )
    rows = []
    for row in data:
        if not isinstance(row, list) or len(row) != layout.MATRIX_COLS:
            raise ValueError(f"każdy wiersz musi mieć {layout.MATRIX_COLS} komórek")
        rows.append(row)
    return rows


def _paint_cell(pixels: list[list], spec: str) -> None:
    try:
        position, color = spec.split("=", 1)
        row_text, col_text = position.split(",", 1)
        row, col = int(row_text), int(col_text)
    except ValueError as exc:
        raise ValueError(f"nieprawidłowa komórka {spec!r}; użyj R,C=RRGGBB") from exc
    if not (0 <= row < layout.MATRIX_ROWS and 0 <= col < layout.MATRIX_COLS):
        raise ValueError(
            f"komórka {row},{col} poza matrycą {layout.MATRIX_ROWS}×{layout.MATRIX_COLS}"
        )
    pixels[row][col] = parse_color(color)


def _paint_key(pixels: list[list], spec: str) -> None:
    try:
        label, color = spec.split("=", 1)
    except ValueError as exc:
        raise ValueError(f"nieprawidłowy klawisz {spec!r}; użyj NAZWA=RRGGBB") from exc
    match = next(
        (name for name in layout.KEY_CELLS if name.lower() == label.strip().lower()),
        None,
    )
    if match is None:
        names = ", ".join(sorted(layout.KEY_CELLS))
        raise ValueError(f"nieznany klawisz {label!r}; dostępne: {names}")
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
                    "Błąd: podaj --test, --fill KOLOR, --from-json PLIK, "
                    "--cell R,C=KOLOR lub --key NAZWA=KOLOR.",
                    file=sys.stderr,
                )
                return 2
    except (OSError, ValueError) as exc:
        print(f"Błąd: {exc}", file=sys.stderr)
        return 2

    with _open(args) as kb:
        if args.profile is not None:
            kb.set_profile(args.profile)
        region = kb.select_region(args.region)
        if not region.to_dict().get("frame_capable"):
            print(
                "Uwaga: firmware nie zgłasza efektu StreamingFrame (18); próbuję mimo to.",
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
            f"Wysłano wzór do strefy {region.id}: {packets} pakietów, "
            f"efekt StreamingFrame ({p.FRAME_EFFECT})."
        )
        print(
            "Uwaga: wzór jest przechowywany w RAM klawiatury — "
            "po odłączeniu zasilania trzeba go wysłać ponownie."
        )
    return 0


def cmd_layout(args) -> int:
    """Show the LED-matrix mapping used by the drawing panel."""
    data = layout.as_dict()
    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=2))
        return 0

    print(f"Matryca LED: {layout.MATRIX_ROWS}×{layout.MATRIX_COLS}")
    print("(klawisz = kolumna; kropka = dziura w matrycy)")
    for row, keys in enumerate(layout.ROWS):
        cells: dict[int, str] = {key.cell: key.label for key in keys}
        line = "  ".join(f"{cells.get(col, '·'):>7s}" for col in range(layout.MATRIX_COLS))
        print(f"r{row}: {line}")
    print("\nUżyj w CLI: --key NAZWA=RRGGBB albo --cell R,C=RRGGBB")
    return 0


def cmd_profile(args) -> int:
    with _open(args) as kb:
        if args.value is None:
            print(f"Aktywny profil: {kb.profile} (dostępne: {kb.profiles})")
            return 0
        kb.set_profile(args.value)
        print(f"Przełączono na profil {args.value}.")
    return 0


def cmd_probe(args) -> int:
    devices = enumerate_devices()
    if not devices:
        print("Brak urządzeń VID 260d w /sys/class/hidraw.")
        return 1
    print("Znalezione interfejsy hidraw:")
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
        print("Połączenie OK:")
        print(json.dumps(data, ensure_ascii=False, indent=2))
        return 0
    except (DeviceError, TransportError) as exc:
        print(f"Nie udało się otworzyć: {exc}")
        return 1


def cmd_doctor(args) -> int:
    print("Diagnostyka Dareu EK87 PRO\n")
    print(f"Python: {sys.version.split()[0]}")
    devices = enumerate_devices()
    print(f"Urządzenia VID 260d: {len(devices)}")
    for d in devices:
        print(
            f"  {d.path}  PID {d.product_id:04X}  {d.name}  "
            f"uprawnienia: {describe_permissions(d.path)}"
        )
    if not devices:
        print("\n-> Podłącz klawiaturę kablem albo odbiornik 2.4 GHz.")
        return 1
    try:
        with DareuKeyboard.open(getattr(args, "device", None)) as kb:
            print("\nPołączenie i odczyt komend: OK")
            print(f"Model: {model_name(kb.pid)}")
            print(f"Firmware: {kb.firmware}  regiony LED: {[r.id for r in kb.regions]}")
        return 0
    except (DeviceError, TransportError) as exc:
        print(f"\n-> {exc}")
        print("\nJeśli to błąd uprawnień: sudo ./install.sh")
        return 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="dareu-ek87",
        description="Sterownik podświetlenia Dareu EK87 PRO (Linux, HID).",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    parser.add_argument("--device", help="wybierz /dev/hidrawN")
    parser.add_argument("--json", action="store_true", help="wyjście JSON")
    parser.add_argument("--profile", type=int, help="profil urządzenia (domyślnie aktywny)")
    sub = parser.add_subparsers(dest="command", required=True)

    sp = sub.add_parser("info", help="pokaż stan urządzenia i podświetlenia")
    sp.add_argument("--region", type=int, help="strefa LED")
    sp.set_defaults(func=cmd_info)

    sp = sub.add_parser("effects", help="lista efektów i wsparcia")
    sp.add_argument("--region", type=int, help="strefa LED")
    sp.add_argument(
        "--details",
        action="store_true",
        help="pokaż, które efekty mają kolor, prędkość i kierunek",
    )
    sp.set_defaults(func=cmd_effects)

    sp = sub.add_parser("set", help="ustaw efekt podświetlenia")
    sp.add_argument("effect", help="nazwa lub numer efektu")
    sp.add_argument("--region", type=int, help="strefa LED")
    sp.add_argument("--color", action="append", help="kolor RRGGBB (można wiele)")
    sp.add_argument(
        "--random-colors",
        "--random",
        dest="random_colors",
        action="store_true",
        help="usuń własny kolor (tryb losowy/automatyczny)",
    )
    sp.add_argument("--speed", type=int, choices=range(SPEED_MIN, SPEED_MAX + 1))
    sp.add_argument("--brightness", type=float, help="jasność 0-100 %%")
    sp.add_argument(
        "--direction",
        "--dir",
        dest="direction",
        help="kierunek efektu: forward/backward, do przodu/do tyłu, 0/2 (Fala)",
    )
    sp.add_argument(
        "--flag",
        type=int,
        default=None,
        help="surowa flaga efektu (0 = przód, 2 = tył); nadpisuje --direction",
    )
    sp.set_defaults(func=cmd_set)

    sp = sub.add_parser("color", help="ustaw stały kolor (skrót)")
    sp.add_argument("value", help="kolor RRGGBB")
    sp.add_argument("--region", type=int, help="strefa LED")
    sp.add_argument("--speed", type=int, choices=range(SPEED_MIN, SPEED_MAX + 1))
    sp.add_argument("--brightness", type=float, help="jasność 0-100 %%")
    sp.add_argument("--direction", "--dir", dest="direction")
    sp.add_argument("--flag", type=int, default=None)
    sp.set_defaults(func=cmd_color)

    sp = sub.add_parser("brightness", help="ustaw jasność 0-100 %%")
    sp.add_argument("value", type=float)
    sp.add_argument("--region", type=int, help="strefa LED")
    sp.set_defaults(func=cmd_brightness)

    sp = sub.add_parser("speed", help="ustaw prędkość efektu 1-10")
    sp.add_argument("value", type=int, choices=range(SPEED_MIN, SPEED_MAX + 1))
    sp.add_argument("--region", type=int, help="strefa LED")
    sp.set_defaults(func=cmd_speed)

    sp = sub.add_parser("off", help="wyłącz podświetlenie")
    sp.add_argument("--region", type=int, help="strefa LED")
    sp.set_defaults(func=cmd_off)

    sp = sub.add_parser(
        "frame", help="narysuj własny wzór (StreamingFrame, sterowany po klawiszach)"
    )
    sp.add_argument("--region", type=int, help="strefa LED (domyślnie klawisze)")
    sp.add_argument("--test", action="store_true", help="wzór testowy (paski kolorów)")
    sp.add_argument("--fill", metavar="RRGGBB", help="wypełnij całą matrycę kolorem")
    sp.add_argument(
        "--cell", action="append", metavar="R,C=RRGGBB", help="ustaw jedną komórkę (można wiele)"
    )
    sp.add_argument(
        "--key",
        action="append",
        metavar="NAZWA=RRGGBB",
        help="ustaw klawisz po nazwie, np. Esc=FF0000 (można wiele)",
    )
    sp.add_argument("--from-json", metavar="PLIK", help="wczytaj wzór 6×17 z pliku JSON")
    sp.add_argument("--brightness", type=float, help="jasność 0-100 %%")
    sp.set_defaults(func=cmd_frame)

    sp = sub.add_parser("profile", help="pokaż / przełącz profil")
    sp.add_argument("value", type=int, nargs="?")
    sp.set_defaults(func=cmd_profile)

    sp = sub.add_parser("layout", help="pokaż mapowanie klawiszy na matrycę LED")
    sp.set_defaults(func=cmd_layout)

    sp = sub.add_parser("probe", help="surowe wykrywanie urządzeń")
    sp.set_defaults(func=cmd_probe)

    sp = sub.add_parser("doctor", help="diagnostyka uprawnień i połączenia")
    sp.set_defaults(func=cmd_doctor)

    sp = sub.add_parser("gui", help="uruchom lokalny interfejs graficzny (przeglądarka)")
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
