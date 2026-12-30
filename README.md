<p align="center"><img src="docs/presentation/images/banner-en.png" alt="Hermes Async Threads: Let outside jobs report back to the Hermes chat that is waiting for them"></p>

# Hermes Async Threads

**English** · [Tiếng Việt](README.vi.md)

A plugin for [Hermes Agent](https://hermes-agent.nousresearch.com) in gateway mode. The agent opens a signed callback address for the current conversation and hands it to a job, a script or a CI run. When the job sends an event, Hermes continues in that same conversation. No cron job has to keep asking. This is an MVP: Discord is the path used in practice so far.

**Showcase**: [features, flow, components](docs/presentation/SHOWCASE.md) · **Overview deck**: [PowerPoint](docs/presentation/hermes-plugin-async-threads-en.pptx), [PDF](docs/presentation/hermes-plugin-async-threads-en.pdf)

<p align="center">
<img src="docs/assets/baoyu-async-thread-flow.png" width="98%" alt="Agent-first flow of the current MVP">
</p>

## How it works

<p align="center"><img src="docs/presentation/images/flow-en.png" alt="Ask → Listen → Send → Verify → Continue"></p>

## Status

| Surface | Status |
| --- | --- |
| Discord gateway sessions | Unit-tested dispatch path plus live Kanban source-binding dogfood in a gateway profile |
| Telegram gateway sessions | Metadata helper covered for DM/topic routing; live gateway smoke pending |
| Slack gateway sessions | Generic thread metadata covered; live gateway smoke pending |
| Other gateway adapters | Intended, unverified |
| CLI | Producer helper only; no `listen here` listener UX |
| Hermes Desktop/API server | Unverified |
| Multi-gateway or multi-profile routing | Unsupported in the MVP; receiver assumes the target adapter is connected in the same gateway process/profile |

The default public UX is **agent-first**: people ask in plain words, and the agent calls `ath_create_listener` and `ath_generate_producer_handoff`. The `/ath` commands are gateway commands for manual admin/debug.

Current Hermes core does not expose plugin-local hard caps for a single continuation. If you need strict limits, turn on fail-closed mode.

## Install

You need Hermes Agent in gateway mode, Python 3.11 or newer, and `aiohttp` in the Hermes environment.

```bash
git clone https://github.com/hitechcloudvn/hermes-plugin-async-threads.git \
  ~/.hermes/plugins/hermes-plugin-async-threads
```

Enable the plugin and the receiver in the profile configuration:

```yaml
plugins:
  enabled:
    - async-threads

platforms:
  async_threads:
    enabled: true
    extra:
      host: "127.0.0.1"
      port: 8765
      # Optional when exposing through a reverse proxy:
      # public_url: "https://example.com"
      # Optional explicit registry path:
      # registry_path: "/absolute/path/to/registry.sqlite3"
```

Restart the gateway and check the receiver:

```bash
curl -fsS http://127.0.0.1:8765/async-threads/v1/health
# {"ok": true, "platform": "async_threads"}
```

## Use

Normal user ask:

```text
watch this demo job and report back here when it finishes
```

What the agent does:

1. call `ath_create_listener` for the current conversation;
2. call `ath_generate_producer_handoff` for the producer;
3. give the producer the paths of `contract.json` and `ATH_SECRET_FILE`, never the secret itself;
4. check the signed event with `ath_trace_event`.

Manual `/ath listen` remains available for power users and debugging. All commands are listed in the [reference](docs/REFERENCE.md).

## Send an event

The producer posts JSON to `/async-threads/v1/events`:

```json
{
  "version": "async-thread-event/v1",
  "eventId": "demo-001",
  "eventType": "demo.job.finished",
  "producer": {"id": "demo"},
  "occurredAt": "2026-06-20T19:00:00Z",
  "asyncThread": {"threadKey": "ath_..."},
  "summary": "demo job finished",
  "payload": {"status": "passed", "artifact": "build-123"}
}
```

and signs the exact request body:

```text
X-Hermes-Signature-256: sha256=<hmac_sha256_hex(body, secret)>
```

The complete format is in the [event contract](docs/EVENT_CONTRACT.md).

## Connect a Kanban board

A source binding turns board changes into signed events, without a cron job. Ask the agent to bind the board and to show a dry run first. It will:

1. call `ath_create_source_binding` with `source: "kanban"`, `board_ref: "ath"`, `listener_thread_key: "ath_mg3BQeDs15Gm4DnF"`, `producer_id: "ath-kanban-bridge"`, and an `event_filter` allowlist for `kanban.task.blocked`, `kanban.task.completed`, `kanban.task.crashed`, `kanban.task.gave_up`, `kanban.task.timed_out`, and `kanban.task.ready_for_review`;
2. call `ath_dry_run_source_binding` with the binding id and board DB path to preview `would_emit`, `suppressed`, `would_coalesce`, `invalid_binding`, and the cursor that would advance;
3. inspect with `ath_get_source_binding` and trace individual emissions with `ath_trace_event` once the runner is enabled.

The same by hand:

```text
/ath bind-source kanban ath_mg3BQeDs15Gm4DnF --board ath --producer ath-kanban-bridge --events kanban.task.blocked,kanban.task.completed
/ath dry-run-binding <binding_id> --db /absolute/path/to/kanban.db --json
```

The dry run sends nothing. The runner is switched on separately with `source_binding_runner_enabled`. See [examples/kanban-source-binding](examples/kanban-source-binding/README.md).

## Security

- Every listener has its own HMAC-SHA256 secret and a list of allowed producers and event types.
- Old events and duplicates are rejected.
- Event text is shown to the agent as untrusted data, not as an instruction.
- Tools print the path of the secret file, not the secret. The secret is stored in the SQLite registry of the plugin.
- Keep the receiver on `127.0.0.1`, or put it behind a reverse proxy with TLS.

More in [docs/SECURITY.md](docs/SECURITY.md).

## Documentation

| Document | Content |
|---|---|
| [Quick start](docs/QUICKSTART.md) | Install and run a signed demo |
| [Reference](docs/REFERENCE.md) | All features, limits, life cycle, finalizer adapter |
| [Bridge recipes](docs/BRIDGE_RECIPES.md) | Local jobs, repositories, Kanban, diagnostics |
| [Loop events](docs/LOOP_EVENTS.md) | Events for feedback loops, with [signals](docs/LOOP_SIGNAL_INGESTION.md) and [scenarios](docs/LOOP_SCENARIO_HARNESS.md) |
| [Agent skill](skills/async-thread-agent-tools/SKILL.md) | Rules for agents that use the tools |

## Tests

The tests need the gateway modules of Hermes. Set `HERMES_AGENT_PATH=/path/to/hermes-agent` if they are not found.

```bash
uv run pytest -q
```

## License

MIT, see [LICENSE](LICENSE).

## Repositories

[![CI](https://github.com/hitechcloudvn/hermes-plugin-async-threads/actions/workflows/ci.yml/badge.svg)](https://github.com/hitechcloudvn/hermes-plugin-async-threads/actions/workflows/ci.yml)
[![Release](https://github.com/hitechcloudvn/hermes-plugin-async-threads/actions/workflows/release.yml/badge.svg)](https://github.com/hitechcloudvn/hermes-plugin-async-threads/actions/workflows/release.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

- GitHub: <https://github.com/hitechcloudvn/hermes-plugin-async-threads>
- GitLab: <https://gitlab.com/hitechcloudvn/hermes-plugin-async-threads>

## Project documents

[License](LICENSE) · [Security policy](docs/SECURITY.md) · [Contributing](CONTRIBUTING.md) · [Code of conduct](CODE_OF_CONDUCT.md) · [Support](SUPPORT.md) · [Changelog](CHANGELOG.md)
