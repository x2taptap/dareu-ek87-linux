# Security policy

## Supported versions

The latest release from the `main` branch.

## Reporting

If you find a security issue (for example, remote control of the web panel, a
udev permission bug, or an unexpected firmware write), open a private report
through GitHub Security Advisories or contact the maintainer. Do not publish
an exploit before a fix is available.

## Scope

The project talks only to the local `/dev/hidraw*` and sends no data over the
network. The web panel listens on `127.0.0.1` by default and has no
authentication — do not expose it publicly.

## Safe testing

- do not send DFU/reset commands to unknown hardware,
- back up the state (`dareu-ek87 --json info`) before experimenting,
- do not use `--host 0.0.0.0` on a public network.
