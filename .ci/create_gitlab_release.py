#!/usr/bin/env python3
"""Tao GitLab Release qua Releases API / Create the GitLab Release via the Releases API.

Vi sao khong dung keyword `release:` cua GitLab CI / Why not the `release:` keyword:

1. gitlab-runner 19.6+ (SaaS) sinh buoc "step_release" dang
   `if command -v glab; then glab ...; else release-cli ...` — runner doi mot
   trong hai binary co SAN trong image chay job; image nho (python alpine)
   thuong khong co ca hai => exit 127. (Da gap thuc te o repo
   cloud-hermes-management, pipeline tag v0.1.0.)
   / gitlab-runner 19.6+ (SaaS) generates a release step of the form
   `if command -v glab; then glab ...; else release-cli ...` — the runner
   expects one of those binaries INSIDE the job image; slim images have
   neither => exit 127. (Hit live on cloud-hermes-management's v0.1.0 tag.)

2. Buoc do embed mo ta markdown vao script shell — cac backtick trong mo ta
   bi bash hieu la command substitution va duoc THUC THI.
   / That step embeds the markdown description into shell script code —
   backticks in the description are executed by bash as command substitution.

Goi Releases API truc tiep bang CI_JOB_TOKEN (header JOB-TOKEN) la duong dan
on dinh, khong phu thuoc release-cli/glab hoac ki tu dac biet trong mo ta.
/ Calling the Releases API directly with CI_JOB_TOKEN (JOB-TOKEN header) is
stable, independent of release-cli/glab and of special characters in the notes.

Chi dung stdlib — khong can package nao them / stdlib only — no extra packages.
"""

from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request

# Mo ta release song ngu / bilingual release notes
NOTES = """\
## Tiếng Việt

**hermes-plugin-async-threads** — plugin Hermes Agent: tiếp tục thread bất đồng bộ theo sự kiện cho các phiên gateway của Hermes, không cần cron polling.

- Agent tạo tuyến callback bền vững (`ath_create_listener`), producer phát sự kiện đã ký `async-thread-event/v1`
- Receiver xác thực producer, từ chối sự kiện cũ/trùng lặp, đánh thức đúng hội thoại gateway đã ánh xạ
- Lệnh gateway `/ath ...` cho admin/debug; sổ đăng ký async-thread SQLite cục bộ; handoff producer sinh sẵn cho GitHub Actions / script cục bộ
- Kiểm thử: pytest + pytest-asyncio (gateway-free + harness kịch bản loop)

Cài đặt:

```bash
git clone https://github.com/hitechcloudvn/hermes-plugin-async-threads.git ~/.hermes/plugins/hermes-plugin-async-threads
```

Bật plugin `async-threads` và platform `async_threads` trong cấu hình profile Hermes rồi khởi động lại gateway. Yêu cầu: Hermes Agent ở chế độ gateway, Python 3.11+, `aiohttp`. Xem `docs/QUICKSTART.md`.

## English

**hermes-plugin-async-threads** — Hermes Agent plugin: event-driven async thread continuation for gateway sessions, no cron polling.

- The agent creates a durable callback route (`ath_create_listener`); producers emit signed `async-thread-event/v1` events
- The receiver verifies the producer, rejects stale/duplicate events, and wakes the exact mapped gateway conversation
- Gateway `/ath ...` commands for admin/debug; local SQLite async-thread registry; generated producer handoffs for GitHub Actions / local scripts
- Tests: pytest + pytest-asyncio (gateway-free + loop scenario harness)

Install:

```bash
git clone https://github.com/hitechcloudvn/hermes-plugin-async-threads.git ~/.hermes/plugins/hermes-plugin-async-threads
```

Enable the `async-threads` plugin and the `async_threads` platform in the Hermes profile config, then restart the gateway. Requires: Hermes Agent in gateway mode, Python 3.11+, `aiohttp`. See `docs/QUICKSTART.md`.
"""


def api_call(method: str, url: str, token: str, payload: dict | None = None):
    """Moi goi API luon tra ve (status, body) — khong nem loi / never raises."""
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(
        url,
        data=data,
        headers={
            "JOB-TOKEN": token,
            "Content-Type": "application/json",
        },
        method=method,
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            body = resp.read().decode("utf-8", "replace")
            return resp.status, json.loads(body) if body else {}
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace")
        try:
            parsed = json.loads(body) if body else {}
        except json.JSONDecodeError:
            parsed = {"raw": body}
        return e.code, parsed


def save_response(status: int, body: object) -> None:
    with open("release-response.json", "w", encoding="utf-8") as fh:
        json.dump({"http_status": status, "body": body}, fh, ensure_ascii=False, indent=2)


def main() -> int:
    if "--print" in sys.argv:
        # Che do kiem tra payload cuc bo / local payload inspection mode
        tag = os.environ.get("CI_COMMIT_TAG", "v0.0.0-print")
        print(json.dumps({"name": tag, "tag_name": tag, "description": NOTES},
                         ensure_ascii=False, indent=2))
        return 0

    api_v4 = os.environ["CI_API_V4_URL"]
    project_id = os.environ["CI_PROJECT_ID"]
    tag = os.environ["CI_COMMIT_TAG"]
    token = os.environ["CI_JOB_TOKEN"]

    payload = {"name": tag, "tag_name": tag, "description": NOTES}

    print(f"Creating GitLab release for tag {tag}")
    url = f"{api_v4}/projects/{project_id}/releases"
    status, body = api_call("POST", url, token, payload)

    # Release da ton tai (vi du chay lai pipeline) — cap nhat lai / already
    # exists (pipeline re-run): update in place instead of failing the job.
    if status in (409, 422):
        print(f"Release already exists (HTTP {status}) — updating via PUT")
        status, body = api_call("PUT", f"{url}/{tag}", token, payload)

    save_response(status, body)
    if 200 <= status < 300:
        print(f"Release created/updated: {body.get('_links', {}).get('self', url)}")
        return 0

    print(f"ERROR: release API returned HTTP {status}", file=sys.stderr)
    print(json.dumps(body, ensure_ascii=False, indent=2), file=sys.stderr)
    return 1


if __name__ == "__main__":
    # Dam bao stdout/stderr la UTF-8 ke ca khi locale la POSIX/ASCII (Docker)
    # / force UTF-8 stdout/stderr even under POSIX/ASCII locales (Docker)
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except (AttributeError, OSError):
            pass
    sys.exit(main())
