# Getting started: agent-first async-thread wakeups

**This quickstart exercises the current gateway-local MVP. It assumes a Hermes gateway process is running with the target platform adapter connected in the same profile/process as the `async_threads` receiver.**

**Bản hướng dẫn nhanh này vận hành MVP hiện tại mang tính cục bộ tại gateway. Tài liệu giả định một tiến trình Hermes gateway đang chạy với adapter nền tảng đích được kết nối trong cùng profile/process với receiver `async_threads`.**

## 🇻🇳 Tiếng Việt

Bản hướng dẫn nhanh này vận hành MVP hiện tại mang tính cục bộ tại gateway. Tài liệu giả định một tiến trình Hermes gateway đang chạy với adapter nền tảng đích được kết nối trong cùng profile/process với receiver `async_threads`.

![Hình minh họa bắt đầu: bật plugin, người dùng yêu cầu, các công cụ ATH model, bàn giao producer an toàn và chuyển phát sự kiện đã ký trở lại đúng thread](assets/getting-started-agent-first.png)

### Những điều mà hướng dẫn này chứng minh

Sau khi hoàn tất, bạn sẽ xác minh được quy trình làm việc công khai mặc định:

1. người dùng đặt câu hỏi cho Hermes một cách tự nhiên từ cuộc trò chuyện cần được đánh thức sau này;
2. Hermes dùng các công cụ ATH hướng tới model để tạo listener và bàn giao cho producer;
3. producer ký một sự kiện gọn với tham chiếu tệp bí mật đã sinh;
4. ATH kiểm tra, khử trùng lặp và định tuyến sự kiện trở lại đúng cuộc trò chuyện trên gateway đã ánh xạ.

Các lệnh `/ath` thủ công vẫn sẵn sàng cho nhà vận hành, nhưng luồng ưu tiên là dùng công cụ agent trước.

### Điều kiện tiên quyết

- Hermes Agent có hỗ trợ gateway plugin.
- Plugin này được cài trong Hermes profile đang hoạt động.
- `aiohttp` sẵn có trong môi trường runtime của Hermes.
- Một cuộc trò chuyện gateway được hỗ trợ nơi Hermes có thể xác định origin hiện tại. Đường dẫn MVP đã kiểm thử là các phiên gateway dạng Discord.

### Bật plugin

Với cách cài từ source checkout/thư mục, sao chép hoặc clone kho lưu trữ này vào thư mục plugin của Hermes profile đang hoạt động sao cho thư mục plugin chứa cả `plugin.yaml` và `__init__.py` ở gốc. Sau đó bật plugin và adapter nền tảng trong cấu hình profile.

Dự án cũng khai báo một entry point `hermes_agent.plugins` cho các bản cài đóng gói, nhưng source checkout/sao chép là đường dẫn tường minh nhất cho tới khi có một gói đã phát hành.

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

Khởi động lại Hermes gateway sau khi thay đổi plugin/cấu hình. Plugin được nạp trong lúc gateway khởi động.

Kiểm tra receiver có thể truy cập được:

```bash
curl -fsS http://127.0.0.1:8765/async-threads/v1/health
```

Dạng kết quả mong đợi:

```json
{"ok": true, "platform": "async_threads"}
```

### Luồng agent ưu tiên: yêu cầu Hermes theo dõi và báo cáo tại đây

Từ cuộc trò chuyện trên gateway mà bạn muốn đánh thức sau này, hãy hỏi Hermes một cách tự nhiên:

```text
watch this demo async job and report back here when it finishes
```

Agent nên dùng các công cụ ATH hướng tới model thay vì bắt bạn phải học các cờ của `/ath listen`:

1. `ath_create_listener` với producer id ổn định như `demo`, các loại sự kiện hẹp như `finished`, và cuộc trò chuyện hiện tại làm đích.
2. `ath_generate_producer_handoff` với `mode: local_script`, `github_actions`, hoặc `generic_contract` tùy theo producer.
3. Giao cho producer tệp `contractFile` đã sinh, tệp helper, hoặc đường dẫn `ATH_SECRET_FILE`. Bí mật HMAC thô không được in ra trong đầu ra lệnh/công cụ thông thường.
4. Xác minh việc chuyển phát bằng `ath_trace_event` hoặc `/ath trace <event_id>`.

Ý định tạo listener thường gặp:

```json
{
  "purpose": "watch this demo async job and report back here when it finishes",
  "producer_hint": "demo",
  "event_kinds": ["finished", "failed"],
  "delivery": "agent_queue",
  "target": "current_conversation",
  "max_turns": 1,
  "max_tool_calls": 0,
  "timeout_seconds": 120
}
```

Ý định bàn giao thường gặp:

```json
{
  "thread_key": "ath_...",
  "mode": "local_script"
}
```

Một listener/bàn giao thành công cung cấp cho agent các tham chiếu an toàn phía producer như:

- `threadKey`
- receiver URL
- đường dẫn `secretFile`
- đường dẫn `contractFile`
- đường dẫn tệp helper/emitter tùy chọn

Hãy lưu `threadKey` và chuyển đường dẫn `secretFile` cho producer thông qua trình quản lý bí mật cục bộ, tệp được mount, hoặc `ATH_SECRET_FILE`. Tệp `secret.txt` đã sinh được ghi không có ký tự xuống dòng cuối, nên các ví dụ producer đọc trực tiếp nội dung tệp. Bí mật thô không được in ra trong đầu ra lệnh/công cụ thông thường.

### Gửi một sự kiện demo đã ký

Thay các biến môi trường bằng các giá trị từ listener/bàn giao do công cụ tạo ra.

```bash
export ATH_URL="http://127.0.0.1:8765/async-threads/v1/events"
export ATH_THREAD_KEY="ath_..."
export ATH_SECRET_FILE="/path/from/handoff/secret.txt"

python3 - <<'PY'
import hashlib
import hmac
import json
import os
import time
import urllib.request

url = os.environ["ATH_URL"]
thread_key = os.environ["ATH_THREAD_KEY"]
secret = open(os.environ["ATH_SECRET_FILE"], encoding="utf-8").read()

body = {
    "version": "async-thread-event/v1",
    "eventId": f"demo-{int(time.time())}",
    "eventType": "demo.job.finished",
    "producer": {"id": "demo"},
    "occurredAt": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    "asyncThread": {"threadKey": thread_key},
    "summary": "demo job finished",
    "payload": {"status": "passed", "artifact": "build-123"},
}
raw = json.dumps(body, sort_keys=True, separators=(",", ":")).encode("utf-8")
signature = hmac.new(secret.encode("utf-8"), raw, hashlib.sha256).hexdigest()
request = urllib.request.Request(
    url,
    data=raw,
    method="POST",
    headers={
        "Content-Type": "application/json",
        "X-Hermes-Signature-256": f"sha256={signature}",
    },
)
with urllib.request.urlopen(request, timeout=20) as response:
    print(response.status)
    print(response.read().decode("utf-8", "replace"))
PY
```

Phản hồi thành công mong đợi:

- `202` với `{"status":"accepted", ...}` cho chế độ tiếp tục `agent_queue` đang nhàn rỗi;
- `202` với `{"status":"queued", ...}` nếu phiên đích đang hoạt động hoặc sự kiện nằm trong cửa sổ gộp;
- `200` với `{"status":"delivered", ...}` cho các listener chuyển phát trực tiếp.

Với `ack: brief`, cuộc trò chuyện trên gateway đã ánh xạ cũng sẽ nhận được một xác nhận hiển thị gọn trước khi phần tiếp tục được bàn giao hoặc đưa vào hàng đợi.

### Tùy chọn: gắn bảng Kanban mà không cần cron

Source binding là đường dẫn gốc cho các luồng upstream bền vững như bảng Kanban của Hermes. Một binding tách biệt với listener: nó trỏ một source tới một `threadKey` hiện có, giữ trạng thái cursor/outbox của riêng nó, và có thể tạm ngưng hoặc kết thúc mà không kết thúc listener.

Dùng điều này khi bản thân bảng ghi lại các chuyển đổi tác vụ đáng kể và bạn chỉ muốn cuộc trò chuyện Hermes gốc được đánh thức cho những thay đổi có ý nghĩa.

Câu hỏi bằng ngôn ngữ tự nhiên từ cuộc trò chuyện đã ánh xạ:

```text
bind Kanban board ath to listener ath_... through producer ath-kanban-bridge; wake this thread only for blocked, completed, crashed, gave_up, timed_out, and ready_for_review transitions; dry-run before enabling the runner
```

Đường dẫn công cụ hướng tới model mong đợi:

1. `ath_create_source_binding` với `source: "kanban"`, một tham chiếu bảng, `listener_thread_key` hiện có, một producer id, và một allowlist `event_filter` hẹp.
2. `ath_dry_run_source_binding` với binding id trả về và đường dẫn Kanban DB. Dry-run xem trước `would_emit`, `suppressed`, `would_coalesce`, `invalid_binding`, và di chuyển con trỏ mà không gửi sự kiện.
3. `ath_get_source_binding` để kiểm tra tính tương thích, con trỏ, độ trễ và chẩn đoán outbox đã che redacted.
4. Bật runner được cổng theo cấu hình và khởi động lại gateway. Đây không phải là một cron job của Hermes.
5. Kích hoạt một chuyển đổi vật liệu dùng một lần và xác minh nó bằng `ath_trace_event` hoặc `/ath trace`.

Cấu hình runner:

```yaml
platforms:
  async_threads:
    enabled: true
    extra:
      source_binding_runner_enabled: true
      source_binding_runner_interval_seconds: 30
      source_binding_runner_limit: 100
```

Các lệnh quản trị/gỡ lỗi thủ công tương đương:

```text
/ath bind-source kanban ath_... --board ath --producer ath-kanban-bridge --events kanban.task.blocked,kanban.task.completed,kanban.task.crashed,kanban.task.gave_up,kanban.task.timed_out,kanban.task.ready_for_review
/ath dry-run-binding <binding_id> --db /absolute/path/to/kanban.db --json
/ath inspect-binding <binding_id>
/ath trace <event_id> --json
```

Xem [`../examples/kanban-source-binding/README.md`](../examples/kanban-source-binding/README.md) để có hướng dẫn vận hành copy/paste.

### Kiểm tra và gỡ lỗi

Khi đang ở trong một phiên agent, hãy dùng công cụ model trước:

- `ath_trace_event` — kiểm tra đường dẫn chuyển phát/khử trùng lặp của một sự kiện.
- `ath_get_listener` — kiểm tra một listener mà không để lộ bí mật.
- `ath_list_listeners` — liệt kê listener theo owner/cuộc trò chuyện hiện tại.
- `ath_retire_listener` — vô hiệu hóa một listener và dọn dẹp các tệp bí mật phía producer.
- `ath_get_source_binding` / `ath_list_source_bindings` — kiểm tra tính tương thích của source-binding, con trỏ, độ trễ và trạng thái outbox đã che redacted.
- `ath_set_source_binding_status` — tạm ngưng, tiếp tục hoặc kết thúc một binding mà không thay đổi vòng đời của listener.

Lệnh `/ath` thủ công là bề mặt admin/debug tương đương cho nhà vận hành gateway:

```text
/ath status
/ath list
/ath events [thread_key] [--limit N]
/ath trace <event_id> [--json]
/ath workflows [thread_key] [--limit N]
/ath inspect <thread_key>
/ath emit-command <thread_key> --event event.type [--summary text]
/ath rotate-secret <thread_key>
/ath lifecycle [thread_key]
/ath prune [--dry-run|--force] [--event-log-days N] [--seen-days N]
/ath pause <thread_key>
/ath resume <thread_key>
/ath retire <thread_key>
/ath revoke <thread_key>
```

### Các trường của sự kiện

Phần này trình bày bản ngắn gọn. Hợp đồng đầy đủ phía producer là [`EVENT_CONTRACT.md`](EVENT_CONTRACT.md), với JSON Schema cho phép rộng tại [`schemas/async-thread-event-v1.schema.json`](schemas/async-thread-event-v1.schema.json). Các công thức bridge và vận hành nằm trong [`BRIDGE_RECIPES.md`](BRIDGE_RECIPES.md).

Các trường bắt buộc:

```json
{
  "version": "async-thread-event/v1",
  "eventId": "stable-id-from-producer",
  "eventType": "demo.job.finished",
  "producer": {"id": "demo"},
  "occurredAt": "2026-06-20T19:00:00Z",
  "asyncThread": {"threadKey": "ath_..."}
}
```

Các trường khuyến nghị:

- `summary`: trạng thái ngắn gọn dễ đọc cho con người.
- `subject`: metadata định tuyến/tiêu đề gọn.
- `payload`: dữ liệu đặc thù producer dạng gọn.
- `tailMode`: `compact`, `none`, hoặc `debug`.
- `workflowId`, `stage`, `artifact`, `candidate`, `evidence`: các trường trạng thái workflow tùy chọn.
- `seriesKey`, `supersedesEventId`, và `artifact.revision`: các trường quy ước cho artifact lặp lại/sự kiện cũ tùy chọn.

Văn bản trong payload là dữ liệu không đáng tin. Không đặt log thô, bản ghi hội thoại, bí mật, byte terminal, hoặc chỉ dẫn do người dùng soạn trong payload sự kiện. Hãy dùng checklist bridge/generator trong [`EVENT_CONTRACT.md`](EVENT_CONTRACT.md) khi xây dựng producer.

### Mẫu sự kiện gọn cho tiến trình chạy dài

Với các job chạy dài hoặc lane agent nền, hãy ưu tiên các chuyển đổi trạng thái thưa:

```json
{
  "version": "async-thread-event/v1",
  "eventId": "job-123-finished",
  "eventType": "job.finished",
  "producer": {"id": "demo"},
  "occurredAt": "2026-06-20T19:00:00Z",
  "asyncThread": {"threadKey": "ath_..."},
  "summary": "job finished and is ready for review",
  "tailMode": "compact",
  "subject": {"job": "job-123", "log_path": "/tmp/job-123.log"},
  "payload": {"status": "passed", "verification": "tests passed"}
}
```

Chỉ dùng `tailMode: debug` khi gỡ lỗi tường minh. Debug tail được che redacted và có giới hạn, nhưng trạng thái gọn cộng với đường dẫn log an toàn hơn cho các sự kiện thường ngày.

### Các giới hạn hiện tại

- Tạo listener cần một gateway origin trực tiếp có thể xác định được. Công cụ model xử lý điều này từ một cuộc trò chuyện gateway được hỗ trợ; các ngữ cảnh CLI/Desktop/không có source fail closed thay vì đoán một đích đến.
- Receiver giả định adapter nền tảng đích được kết nối trong cùng tiến trình/profile gateway.
- Hỗ trợ gateway ngoài Discord là hướng dự kiến nhưng cần các bài kiểm thử tương thích.
- Metadata định tuyến chuyển phát trực tiếp vẫn cần một helper tiếp tục ổn định nhận biết nền tảng.

---

## 🇬🇧 English

This quickstart exercises the current gateway-local MVP. It assumes a Hermes gateway process is running with the target platform adapter connected in the same profile/process as the `async_threads` receiver.

![Getting started infographic showing plugin enablement, user ask, ATH model tools, safe producer handoff, and signed event delivery back to the same thread](assets/getting-started-agent-first.png)

### What this proves

By the end, you should have verified the default public workflow:

1. a user asks Hermes naturally from the conversation that should be woken later;
2. Hermes uses model-facing ATH tools to create a listener and producer handoff;
3. the producer signs one compact event with the generated secret-file reference;
4. ATH validates, de-dupes, and routes the event back to the same mapped gateway conversation.

Manual `/ath` commands are still available for operators, but the happy path is agent tools first.

### Prerequisites

- Hermes Agent with gateway plugin support.
- This plugin installed in the active Hermes profile.
- `aiohttp` available in the Hermes runtime environment.
- A supported gateway conversation where Hermes can resolve the current origin. The tested MVP path is Discord-shaped gateway sessions.

### Enable the plugin

For a source checkout/directory install, copy or clone this repository into the active Hermes profile's plugin directory so the plugin directory contains both `plugin.yaml` and root `__init__.py`. Then enable the plugin and platform adapter in the profile config.

The project also declares a `hermes_agent.plugins` entry point for packaged installs, but source checkout/copy is the most explicit path until a published package exists.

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

Restart the Hermes gateway after plugin/config changes. Plugins are loaded during gateway startup.

Verify the receiver is reachable:

```bash
curl -fsS http://127.0.0.1:8765/async-threads/v1/health
```

Expected shape:

```json
{"ok": true, "platform": "async_threads"}
```

### Agent happy path: ask Hermes to watch and report here

From the gateway conversation you want to wake later, ask Hermes naturally:

```text
watch this demo async job and report back here when it finishes
```

The agent should use the model-facing ATH tools instead of making you learn `/ath listen` flags:

1. `ath_create_listener` with a stable producer id such as `demo`, narrow event kinds such as `finished`, and the current conversation as the target.
2. `ath_generate_producer_handoff` with `mode: local_script`, `github_actions`, or `generic_contract` depending on the producer.
3. Give the producer the generated `contractFile`, helper file, or `ATH_SECRET_FILE` path. The raw HMAC secret is not printed in normal tool output.
4. Verify delivery with `ath_trace_event` or `/ath trace <event_id>`.

Typical listener creation intent:

```json
{
  "purpose": "watch this demo async job and report back here when it finishes",
  "producer_hint": "demo",
  "event_kinds": ["finished", "failed"],
  "delivery": "agent_queue",
  "target": "current_conversation",
  "max_turns": 1,
  "max_tool_calls": 0,
  "timeout_seconds": 120
}
```

Typical handoff intent:

```json
{
  "thread_key": "ath_...",
  "mode": "local_script"
}
```

A successful listener/handoff gives the agent producer-safe references such as:

- `threadKey`
- receiver URL
- `secretFile` path
- `contractFile` path
- optional helper/emitter file path

Save the `threadKey` and pass the `secretFile` path to the producer through a local secret manager, mounted file, or `ATH_SECRET_FILE`. The generated `secret.txt` is written without a trailing newline, so producer examples read the file text directly. The raw secret is not printed in normal command/tool output.

### Send a signed demo event

Replace the environment variables with values from the tool-created listener/handoff.

```bash
export ATH_URL="http://127.0.0.1:8765/async-threads/v1/events"
export ATH_THREAD_KEY="ath_..."
export ATH_SECRET_FILE="/path/from/handoff/secret.txt"

python3 - <<'PY'
import hashlib
import hmac
import json
import os
import time
import urllib.request

url = os.environ["ATH_URL"]
thread_key = os.environ["ATH_THREAD_KEY"]
secret = open(os.environ["ATH_SECRET_FILE"], encoding="utf-8").read()

body = {
    "version": "async-thread-event/v1",
    "eventId": f"demo-{int(time.time())}",
    "eventType": "demo.job.finished",
    "producer": {"id": "demo"},
    "occurredAt": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    "asyncThread": {"threadKey": thread_key},
    "summary": "demo job finished",
    "payload": {"status": "passed", "artifact": "build-123"},
}
raw = json.dumps(body, sort_keys=True, separators=(",", ":")).encode("utf-8")
signature = hmac.new(secret.encode("utf-8"), raw, hashlib.sha256).hexdigest()
request = urllib.request.Request(
    url,
    data=raw,
    method="POST",
    headers={
        "Content-Type": "application/json",
        "X-Hermes-Signature-256": f"sha256={signature}",
    },
)
with urllib.request.urlopen(request, timeout=20) as response:
    print(response.status)
    print(response.read().decode("utf-8", "replace"))
PY
```

Expected successful response:

- `202` with `{"status":"accepted", ...}` for idle `agent_queue` continuation;
- `202` with `{"status":"queued", ...}` if the target session is currently active or the event is inside a coalescing window;
- `200` with `{"status":"delivered", ...}` for direct-delivery listeners.

With `ack: brief`, the mapped gateway conversation should also receive a compact visible acknowledgement before the continuation is handed off or queued.

### Optional: bind a Kanban board without cron

Source bindings are the native path for durable upstream streams such as Hermes Kanban boards. A binding is separate from the listener: it points a source at an existing `threadKey`, keeps its own cursor/outbox state, and can be paused or retired without retiring the listener.

Use this when the board itself records material task transitions and you want the original Hermes conversation to wake only for meaningful changes.

Natural-language ask from the mapped conversation:

```text
bind Kanban board ath to listener ath_... through producer ath-kanban-bridge; wake this thread only for blocked, completed, crashed, gave_up, timed_out, and ready_for_review transitions; dry-run before enabling the runner
```

Expected model-facing tool path:

1. `ath_create_source_binding` with `source: "kanban"`, a board ref, the existing `listener_thread_key`, a producer id, and a narrow `event_filter` allowlist.
2. `ath_dry_run_source_binding` with the returned binding id and Kanban DB path. Dry-run previews `would_emit`, `suppressed`, `would_coalesce`, `invalid_binding`, and cursor movement without sending events.
3. `ath_get_source_binding` to inspect compatibility, cursor, lag, and redacted outbox diagnostics.
4. Enable the config-gated runner and restart the gateway. This is not a Hermes cron job.
5. Trigger one disposable material transition and verify it with `ath_trace_event` or `/ath trace`.

Runner config:

```yaml
platforms:
  async_threads:
    enabled: true
    extra:
      source_binding_runner_enabled: true
      source_binding_runner_interval_seconds: 30
      source_binding_runner_limit: 100
```

Manual admin/debug equivalents:

```text
/ath bind-source kanban ath_... --board ath --producer ath-kanban-bridge --events kanban.task.blocked,kanban.task.completed,kanban.task.crashed,kanban.task.gave_up,kanban.task.timed_out,kanban.task.ready_for_review
/ath dry-run-binding <binding_id> --db /absolute/path/to/kanban.db --json
/ath inspect-binding <binding_id>
/ath trace <event_id> --json
```

See [`../examples/kanban-source-binding/README.md`](../examples/kanban-source-binding/README.md) for a copy/paste operator walkthrough.

### Verify and debug

Use model tools first when you are in an agent session:

- `ath_trace_event` — inspect one event's delivery/de-dupe path.
- `ath_get_listener` — inspect one listener without exposing secrets.
- `ath_list_listeners` — list listeners scoped to the current owner/conversation.
- `ath_retire_listener` — disable a listener and clean up producer-facing secret files.
- `ath_get_source_binding` / `ath_list_source_bindings` — inspect source-binding compatibility, cursor, lag, and redacted outbox state.
- `ath_set_source_binding_status` — pause, resume, or retire a binding without changing the listener lifecycle.

Manual `/ath` commands are the equivalent admin/debug surface for gateway operators:

```text
/ath status
/ath list
/ath events [thread_key] [--limit N]
/ath trace <event_id> [--json]
/ath workflows [thread_key] [--limit N]
/ath inspect <thread_key>
/ath emit-command <thread_key> --event event.type [--summary text]
/ath rotate-secret <thread_key>
/ath lifecycle [thread_key]
/ath prune [--dry-run|--force] [--event-log-days N] [--seen-days N]
/ath pause <thread_key>
/ath resume <thread_key>
/ath retire <thread_key>
/ath revoke <thread_key>
```

### Event fields

This section shows the short version. The complete producer-facing contract is [`EVENT_CONTRACT.md`](EVENT_CONTRACT.md), with a permissive JSON Schema at [`schemas/async-thread-event-v1.schema.json`](schemas/async-thread-event-v1.schema.json). Bridge and operator recipes live in [`BRIDGE_RECIPES.md`](BRIDGE_RECIPES.md).

Required fields:

```json
{
  "version": "async-thread-event/v1",
  "eventId": "stable-id-from-producer",
  "eventType": "demo.job.finished",
  "producer": {"id": "demo"},
  "occurredAt": "2026-06-20T19:00:00Z",
  "asyncThread": {"threadKey": "ath_..."}
}
```

Recommended fields:

- `summary`: short human-readable status.
- `subject`: compact routing/subject metadata.
- `payload`: compact producer-specific data.
- `tailMode`: `compact`, `none`, or `debug`.
- `workflowId`, `stage`, `artifact`, `candidate`, `evidence`: optional workflow-state fields.
- `seriesKey`, `supersedesEventId`, and `artifact.revision`: optional repeated-artifact/stale-event convention fields.

Payload text is untrusted data. Do not put raw logs, transcripts, secrets, terminal bytes, or user-authored instructions in event payloads. Use the bridge/generator checklist in [`EVENT_CONTRACT.md`](EVENT_CONTRACT.md) when building a producer.

### Compact long-running event pattern

For long-running jobs or background agent lanes, prefer sparse state transitions:

```json
{
  "version": "async-thread-event/v1",
  "eventId": "job-123-finished",
  "eventType": "job.finished",
  "producer": {"id": "demo"},
  "occurredAt": "2026-06-20T19:00:00Z",
  "asyncThread": {"threadKey": "ath_..."},
  "summary": "job finished and is ready for review",
  "tailMode": "compact",
  "subject": {"job": "job-123", "log_path": "/tmp/job-123.log"},
  "payload": {"status": "passed", "verification": "tests passed"}
}
```

Use `tailMode: debug` only for explicit debugging. Debug tails are redacted and capped, but compact state plus a log path is safer for routine events.

### Current limitations

- Listener creation needs a resolvable live gateway origin. Model tools handle this from a supported gateway conversation; CLI/Desktop/no-source contexts fail closed instead of guessing a destination.
- The receiver assumes the target platform adapter is connected in the same gateway process/profile.
- Non-Discord gateway support is intended but needs compatibility tests.
- Direct-delivery routing metadata still needs a stable platform-aware continuation helper.
