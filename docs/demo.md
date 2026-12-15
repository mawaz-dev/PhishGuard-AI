# Reproduce the demonstration

Use the README's local backend or Compose setup with a disposable SQLite
database or PostgreSQL instance. Connect using your test analyst token,
enter the synthetic URL shown, save a case, review it, acknowledge its
alert and export a report. Reader tokens cannot save or change cases.

The API walkthrough is generated from executed TestClient requests, with
actual captured values rendered into stills and an MP4 using Pillow and
FFmpeg. From the root, after installing the backend requirements, install
Pillow and FFmpeg, then run:

```sh
PYTHONPATH=backend python scripts/demo_api.py
```

The browser capture script requires Playwright and Chromium
(`python -m playwright install chromium`) and an already running disposable
local server with no cases. Set PHISHGUARD_ANALYST_TOKEN to its analyst token.
Run `python scripts/demo_browser.py` to record the actual workflow. CI
downloads browser dependencies and uploads the screenshots and WebM video
as an Actions artifact. Artifacts expire under GitHub retention rules.
No real emails, credentials or URLs are shown.
