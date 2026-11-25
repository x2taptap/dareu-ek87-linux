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

## The panel does not start

- port already in use: `dareu-ek87 gui --port 9000`;
- no browser: `dareu-ek87 gui --no-browser` and open the URL manually;
- network access: `--host 0.0.0.0` only on a trusted network (the panel has
  no authentication).

## Device busy

The official software (Windows in a VM, the web driver in Chrome) may hold the
HID interface. Close it and try again.
