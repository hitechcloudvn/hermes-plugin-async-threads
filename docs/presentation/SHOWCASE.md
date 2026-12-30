<p align="center"><img src="images/banner-en.png" alt="Hermes Async Threads"></p>

# Hermes Async Threads: showcase

**English** · [Tiếng Việt](SHOWCASE.vi.md) · [Back to README](../../README.md)

Let outside jobs report back to the Hermes chat that is waiting for them.

Download: [PowerPoint](hermes-plugin-async-threads-en.pptx) · [PDF](hermes-plugin-async-threads-en.pdf)

## Why callbacks are better than polling

| Before | With this project |
| --- | --- |
| A cron job wakes the agent to ask "is it done yet?" | The job sends one event when something happens |
| Results arrive in another chat or are never seen | The event returns to the conversation that asked |
| Scripts need chat bot tokens to post a message | They need one HTTP address and one signing secret |

## What the plugin does

<img src="images/features-en.png" alt="Listeners per conversation; Signed events; Notify or continue; Kanban bindings; Trace; Quiet updates">

## Screenshots

**Agent-first flow of the current MVP**

<img src="../../docs/assets/baoyu-async-thread-flow.png" alt="Agent-first flow of the current MVP">

## From a request to the answer

<img src="images/flow-en.png" alt="Ask → Listen → Send → Verify → Continue">

## What is in the repository

| Part | What it does |
| --- | --- |
| async_threads/ | Receiver, registry, tools and source bindings |
| skills/ | Guide that teaches agents to use the tools |
| examples/ | Kanban source binding |
| docs/ | Quick start, event contract, recipes, security |
| tests/ | Unit tests and documentation checks |

## Get the first event

1. Clone into ~/.hermes/plugins and enable async-threads
2. Add the async_threads platform to config.yaml and restart
3. Ask Hermes to watch a demo job, then send the signed event

```bash
# you, in a Hermes gateway chat
watch this demo job and report back here when it finishes

# the job, later: one signed HTTP request
POST http://127.0.0.1:8765/async-threads/v1/events
X-Hermes-Signature-256: sha256=<hmac of the body>

{"version": "async-thread-event/v1",
 "eventType": "demo.job.finished", ...}
```

## What is not ready

- **Telegram and Slack.** Covered by unit tests, live checks are still pending
- **CLI and Desktop.** They cannot create a listener; a live gateway conversation is needed
- **One gateway process.** The target chat adapter must run in the same process and profile
- **No hard caps in Hermes core.** Use fail-closed mode if a continuation must have strict limits

## Deck preview

[<img src="images/deck-en.png" alt="Deck preview">](hermes-plugin-async-threads-en.pdf)
