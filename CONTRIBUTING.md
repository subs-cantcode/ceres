# Contributing to Ceres

Thanks for wanting to contribute! Ceres is a small personal project shared publicly. Issues and focused pull requests are welcome.

## Before opening an issue

- Check `README.md` "Known limitations" first.
- For provider sign-in / bot-check issues, mention which provider and include terminal output only. Never paste chat content, cookies, or session tokens.

## Pull requests

- Keep changes small and readable — the code is meant to be learnable.
- Match the existing style: plain PySide6 widgets, no extra third-party dependencies.
- Do not disable the Chromium sandbox, ignore certificate errors, inject scripts into provider sites, or add telemetry.
- Run the tests before opening a PR:

```sh
python tests/test_state.py
