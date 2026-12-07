# Troubleshooting

## `Permission denied` on `/dev/hidrawN`

```bash
ls -l /dev/hidraw*
sudo ./install.sh
```

After being added to the `dareu` group, log out and back in, or use:

```bash
newgrp dareu
```

If you use systemd-logind, the rule includes `TAG+="uaccess"` — usually
replugging the receiver is enough. You can inspect the rule with:

```bash
udevadm test /sys/class/hidraw/hidraw10
```

## `no Dareu device found`

- `lsusb | grep -i 260d` — you should see `260d:0037` (receiver) or
  `260d:0060` (keyboard over cable);
- `dareu-ek87 probe`, `dareu-ek87 doctor`;
- select the interface manually: `dareu-ek87 --device /dev/hidraw10 info`;
- **the 2.4 GHz receiver sleeps** — press any key and try again.

## `no response from the keyboard (timeout)`

The firmware stops responding briefly after a profile write. The driver
retries commands automatically. If the error persists, wait a second or wake
the keyboard.

## The keyboard does not react to changes

- check the brightness: `dareu-ek87 brightness 100`;
- refresh the state: `dareu-ek87 info`;
- after a profile change the device may spend a moment saving data;
- unplug and replug the power so the firmware reloads the profile from
  storage.

## The custom pattern does not light up

- effect 18 must be supported by the region (`dareu-ek87 info`);
- the pattern is RAM-only — send it again after a power cycle;
- check the map: `dareu-ek87 layout`, `dareu-ek87 frame --test`;
- individual LEDs: `dareu-ek87 frame --cell R,C=FFFFFF`.

## One key shows a different colour

If a single key (for example Esc) ignores the colour used by an effect or shows
a different hue, check whether the cell is addressable and whether its colour
channels are correct. The diagnostic uses a custom frame (effect 18), which
addresses LEDs by raw matrix cell:

```bash
# light one cell with red, green, blue and white, three seconds each
dareu-ek87 test-led --cell 0,0 --channels --hold 3
dareu-ek87 test-led --cell 0,1 --channels --hold 3

# scan row 0 and record which key lights up for each cell
dareu-ek87 test-led --scan-row 0

# clear the pattern and restore normal lighting
dareu-ek87 test-led --clear
dareu-ek87 set static --color FFFFFF
```

Check these cells first: `(0,0)` is Esc and `(0,1)` is a hole. If Esc ignores a
colour, test at full brightness:

```bash
dareu-ek87 test-led --cell 0,0 --color FF0000 --brightness 100
dareu-ek87 test-led --cell 0,0 --color 00FF00 --brightness 100
dareu-ek87 test-led --cell 0,0 --color 0000FF --brightness 100
dareu-ek87 test-led --cell 0,0 --color FFFFFF --brightness 100
```

- red lights green (or another channel appears swapped): that cell uses a
  different channel order;
- one channel never lights while the others work (for example red is always
  off and white looks cyan): the LED die for that channel is faulty — the
  driver cannot compensate for a dead channel;
- nothing lights for any colour: the cell is a hole or the LED is dead.

Report the result with your keyboard PID and firmware so the map can be
corrected.

## The panel does not start

- The panel is single-instance: launching it again from the desktop icon opens
  the already running panel instead of failing with `Address already in use`.
- Stop the panel with the **Stop panel** button in the header (or `Ctrl+C` in a
  terminal) so the next launch starts a fresh instance.
- If a different program occupies the port: `dareu-ek87 gui --port 9000`.
- No browser: `dareu-ek87 gui --no-browser` and open the URL manually.
- Network access: `--host 0.0.0.0` only on a trusted network (the panel has
  no authentication).

## Device busy

The official software (Windows in a VM, the web driver in Chrome) may hold the
HID interface. Close it and try again.
