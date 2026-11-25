# Contributing

Thanks for your interest in the project! The most useful reports come with
hardware details: PID, firmware, and the output of `dareu-ek87 info` and
`dareu-ek87 frame --test`.

## Reporting bugs

Use the issue template. Include:

```bash
uname -a
python3 --version
lsusb | grep -i 260d
dareu-ek87 doctor
dareu-ek87 info
```

Do not publish serial numbers if you do not want to — they are not needed.

## Pull requests

1. Fork the repository and create a branch (`fix/...`, `feat/...`).
2. Run the tests:

   ```bash
   python3 -m unittest discover -s tests -t . -v
   python3 tests/selftest.py
   ```

3. Add a test for the new logic (no hardware, using `tests/fakes.py`).
4. Update `docs/` and `CHANGELOG.md` when the change is user-visible.
5. Describe in the PR which hardware you tested.

## Guidelines

- no runtime dependencies beyond the standard library,
- code, names, CLI/GUI messages and documentation in English,
- Conventional Commits,
- do not commit `__pycache__`, `.venv` or private data.

## Security

The driver writes settings to the firmware. Test new commands on your own
hardware and do not send unknown DFU/reset commands.
