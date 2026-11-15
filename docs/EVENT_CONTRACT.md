# Async-thread event contract

## 🇻🇳 Tiếng Việt

Đây là hợp đồng dành cho producer của `async-thread-event/v1`. Hãy dùng tài liệu này khi xây dựng một bridge, adapter webhook, trình báo cáo job cục bộ, notifier CI, bridge tự động hóa gia đình, hoặc bất kỳ trình tạo nào khác nhằm đánh thức một cuộc hội thoại Hermes hiện có.

Sự kiện có thể đánh thức một thread Hermes được ánh xạ vì route đã được xác thực. Nội dung sự kiện vẫn là dữ liệu không đáng tin cậy. Không bao giờ đặt hướng dẫn cho agent trong `summary`, `subject`, hoặc `payload`; hãy đặt các dữ kiện trạng thái vào đó.

### Điểm cuối

```text
POST /async-threads/v1/events
Content-Type: application/json
X-Hermes-Signature-256: sha256=<hex_hmac_sha256>
```

Các tên header chữ ký được chấp nhận, theo thứ tự tra cứu:

1. `X-Hermes-Signature-256`
2. `X-Hermes-Signature`
3. `X-Hub-Signature-256`

Ký chính xác các byte của thân yêu cầu UTF-8 bằng bí mật HMAC được tham chiếu bởi tệp `secret.txt` do listener sinh ra. Tệp sinh ra được ghi không có ký tự xuống dòng ở cuối; hãy dùng nguyên văn nội dung tệp đó làm khóa HMAC:

```text
hex_hmac_sha256 = HMAC-SHA256(secret, raw_request_body)
```

Không định dạng lại JSON sau khi ký. Ngay cả thay đổi khoảng trắng hoặc thứ tự khóa cũng làm thay đổi chữ ký.

### Sự kiện tối thiểu

```json
{
  "version": "async-thread-event/v1",
  "eventId": "build-123-finished",
  "eventType": "ci.build.finished",
  "producer": {"id": "example-ci"},
  "occurredAt": "2026-06-20T19:00:00Z",
  "asyncThread": {"threadKey": "ath_..."},
  "summary": "build 123 finished",
  "tailMode": "compact",
  "subject": {"repo": "example/repo", "build": 123},
  "payload": {"status": "passed", "artifact": "build-123"}
}
```

### Các trường bắt buộc

| Field | Type | Contract |
| --- | --- | --- |
| `version` | string | Must be exactly `async-thread-event/v1`. |
| `eventId` | string | Stable id from the producer. The same producer must reuse the same id when retrying the same event. Keep it non-secret and under 200 characters. |
| `eventType` | string | Producer-defined event type, for example `ci.build.finished`. Keep it non-secret and under 200 characters. Listener allowlists match this exact string. |
| `producer.id` | string | Stable producer id that matches the listener handle, for example the `producer_hint` used with `ath_create_listener`. Keep it non-secret and under 200 characters. |
| `occurredAt` | ISO-8601 string, epoch seconds string, or number | Event timestamp. The receiver rejects events outside the replay window, currently defaulting to 5 minutes. |
| `asyncThread.threadKey` | string | Thread key returned by `ath_create_listener`, `ath_generate_producer_handoff`, or manual `/ath listen`, for example `ath_...`. |

### Các trường được khuyến nghị

| Field | Type | Contract |
| --- | --- | --- |
| `summary` | string | One short human-readable fact about what changed. The receiver caps this at 2000 characters before internal use. |
| `subject` | object | Compact metadata about what the event is about: repo, job id, PR number, host, device, build id, etc. Use values that help route human attention. |
| `payload` | object | Compact state facts for the producer-specific event. Prefer status, verdict, artifact ids, URLs, paths, counts, and short messages. |
| `tailMode` | `compact`, `none`, or `debug` | Controls how large output-like fields are rendered before entering the agent context. Defaults to `compact`. |

`subject` và `payload` cố ý linh hoạt. Chúng dành cho các bridge và trình tạo tùy ý, nhưng phải giữ an toàn JSON, gọn gàng và không chứa bí mật.

### Các trường workflow tùy chọn

Dùng các trường này khi một producer muốn Hermes theo dõi một workflow chạy dài hoặc chuỗi gate, không chỉ đánh thức thread một lần.

| Field | Type | Contract |
| --- | --- | --- |
| `workflowId` | string | Stable workflow/run id. May also be provided as `workflow.id`, `workflow.workflow_id`, `subject.workflow_id`, or `subject.workflowId`. |
| `stage` | string | Current workflow stage. Common stages: `started`, `progress`, `ready_for_review`, `review_requested`, `review_passed`, `review_failed`, `candidate_ready`, `qa_requested`, `qa_passed`, `qa_failed`, `blocked`, `needs_attention`, `released`, `cancelled`. |
| `artifact` | object | The thing being moved through gates, for example `{ "kind": "pull_request", "id": "37", "url": "...", "revision": "abc123" }`. |
| `candidate` | object | Readiness candidate state, for example `{ "id": "pr-37", "kind": "pull_request", "readiness": "forming" }`. |
| `evidence` | object | Gate evidence. Include `kind` and `status`; status is normalized to `passed`, `failed`, `stale`, or `unknown`. |
| `seriesKey` | string | Optional stable series key for repeated events about the same logical artifact, for example `github-pr:owner/repo:37`. |
| `supersedesEventId` | string | Optional previous event id in the same series that this event supersedes. |

Các trường workflow được làm sạch trước khi lưu trữ. Chúng vẫn là dữ liệu do producer kiểm soát, không phải hướng dẫn cho agent.

### Các sự kiện dẫn xuất từ source binding

Source binding là cấu hình cục bộ đáng tin cậy, biến một luồng sự kiện upstream thành cùng một envelope sự kiện công khai này. Chúng không cho phép payload upstream định nghĩa hướng dẫn, phép biến đổi, bí mật hoặc đích giao hàng.

Với source binding Kanban, hình dạng sự kiện mặc định là:

```json
{
  "version": "async-thread-event/v1",
  "eventId": "ath:t_4361a7a9:12345",
  "eventType": "kanban.task.blocked",
  "producer": {"id": "ath-kanban-bridge"},
  "occurredAt": "2026-06-20T19:00:00Z",
  "asyncThread": {"threadKey": "ath_mg3BQeDs15Gm4DnF"},
  "summary": "Kanban task t_4361a7a9 blocked",
  "tailMode": "compact",
  "seriesKey": "kanban:ath:t_4361a7a9",
  "workflowId": "kanban:ath:t_4361a7a9",
  "stage": "blocked",
  "subject": {
    "board": "ath",
    "task": "t_4361a7a9",
    "title": "Document ATH source bindings and Kanban dogfood UX",
    "assignee": "kani-backend",
    "status": "blocked"
  },
  "payload": {
    "status": "blocked",
    "kanbanEventKind": "blocked",
    "taskEventId": 12345,
    "taskId": "t_4361a7a9",
    "runId": 36,
    "eventDetail": "review-required: source-binding docs need approval"
  }
}
```

Các sự kiện material Kanban mặc định là `kanban.task.blocked`, `kanban.task.completed`, `kanban.task.crashed`, `kanban.task.gave_up`, `kanban.task.timed_out` và `kanban.task.ready_for_review`. Khóa idempotency là `<board>:<task_id>:<task_event_id>` và khóa series/workflow là `kanban:<board>:<task_id>`. Các bình luận, heartbeat, claim, spawn và promotion thông thường bị suppressed trừ khi cấu hình chính sách digest/gộp tường minh.

Các sự kiện source-binding phải giữ bình luận task thô, thân task, log đầy đủ, bản ghi terminal, thông tin đăng nhập, cookie, header authorization, bí mật HMAC và các hướng dẫn giống prompt nằm ngoài envelope. Hãy đặt các dữ kiện trạng thái gọn và evidence handle vào `subject`/`payload`, rồi dùng `/ath inspect-binding`, `ath_get_source_binding`, `/ath trace` hoặc `ath_trace_event` để chẩn đoán.

### Quy ước artifact lặp lại và supersession

Dùng một `seriesKey` ổn định khi nhiều event id mô tả các revision của cùng một artifact logic. Đặt revision hiện tại ngay trên artifact, thường là `artifact.revision` hoặc `subject.artifact.revision`.

```json
{
  "version": "async-thread-event/v1",
  "eventId": "pr-37-head-b-review-passed",
  "eventType": "code.review.passed",
  "producer": {"id": "example-ci"},
  "occurredAt": "2026-06-20T19:00:00Z",
  "asyncThread": {"threadKey": "ath_..."},
  "summary": "review passed for PR 37 at head b",
  "seriesKey": "github-pr:example/repo:37",
  "supersedesEventId": "pr-37-head-a-review-requested",
  "workflowId": "pr-37",
  "stage": "review_passed",
  "artifact": {"kind": "pull_request", "id": "37", "url": "https://example.invalid/repo/pull/37", "revision": "bbbbbbbb"},
  "candidate": {"id": "pr-37", "readiness": "ready"},
  "evidence": {"kind": "review", "status": "passed"}
}
```

Consumer vẫn nên kiểm tra revision artifact trực tiếp trước khi thực hiện hành động không thể đảo ngược. Các trường series là quy ước producer/consumer để xử lý sự kiện lỗi thời; chúng không làm cho văn bản payload lỗi thời trở nên đáng tin cậy.

### Các sự kiện loop-controller

Các vòng lặp feedback-controller dùng cùng envelope cộng thêm các đối tượng `loop`, `step`, `correlation`, `refs` và `nextExpectedSignal` đã được tài liệu hóa. Quy ước công khai `loop.*` được định nghĩa trong [`LOOP_EVENTS.md`](LOOP_EVENTS.md), bao gồm hình dạng cho `loop.started`, `loop.sensor_failed`, `loop.step_started`, `loop.step_completed`, `loop.waiting_for_event`, `loop.waiting_for_approval`, `loop.stalled`, `loop.halted` và `loop.converged`.

Các khóa tương quan, khóa idempotency, khóa tín hiệu, run id và step id chỉ là dữ kiện định tuyến/gỡ lỗi. Chúng giúp controller từ chối sự kiện lỗi thời và tìm bằng chứng, nhưng văn bản payload vẫn là dữ liệu không đáng tin cậy và không bao giờ trở thành hướng dẫn.

Các dữ kiện upstream về GitHub, triển khai, nhánh và Relay nên được dịch chuyển qua các công thức tín hiệu trong [`LOOP_SIGNAL_INGESTION.md`](LOOP_SIGNAL_INGESTION.md). Những công thức đó tách tín hiệu hiển thị khỏi các hành động tự động hóa đủ điều kiện, kèm khóa idempotency/series ổn định, và yêu cầu kiểm tra trạng thái trực tiếp trước các chuyển đổi controller có rủi ro.

### Tail mode và các trường output lớn

Trình render coi các khóa payload sau là các trường giống output/tail:

```text
tail, rawtail, raw_tail, stdout, stderr, output, fulloutput, full_output,
commandoutput, command_output, transcript, rawtranscript, raw_transcript
```

Hành vi:

| `tailMode` | Behavior |
| --- | --- |
| `compact` | Default. Raw output-like fields are omitted and replaced with a compact summary plus a hint to include a log path. |
| `none` | Output-like fields are omitted. Use for routine state transitions. |
| `debug` | Includes a capped, redacted tail for explicit debugging. Do not use for routine high-volume events. |

Với các bridge thông thường, nên dùng:

```json
{
  "payload": {
    "status": "failed",
    "log_path": "/var/log/jobs/build-123.log",
    "tail": "...large output omitted by compact mode..."
  }
}
```

Log thô, byte terminal, bản ghi, bí mật, token, cookie và header authorization không thuộc về các sự kiện thường lệ.

### Giới hạn tiếp diễn của hàng đợi agent

Các listener `agent_queue` do model tạo ra lưu một chính sách tiếp diễn với `maxTurns`, `maxToolCalls`, `timeoutSeconds` dự kiến và các toolset tùy chọn. Lõi Hermes hiện tại không mở ra một giới hạn cứng cục bộ theo plugin cho từng sự kiện gateway tổng hợp riêng lẻ, vì vậy chẩn đoán runtime và `MessageEvent.raw_message` đánh dấu điều này là `coreEnforced: false` cho đến khi seam của lõi đó tồn tại. Nếu một listener được cấu hình với `failClosedWithoutCoreBounds`, receiver sẽ từ chối sự kiện đã ký bằng một lỗi dispatch có thể thử lại thay vì bắt đầu một chuỗi tiếp diễn không giới hạn.

Điều này cố ý hiển thị trong chẩn đoán trace/sự kiện; các producer nên coi `502` từ chế độ nghiêm ngặt có giới hạn là có thể thử lại sau khi vận hành viên/khắc phục cấu hình, chứ không phải là lỗi xác thực.

### Idempotency và thử lại

Idempotency nghĩa là producer có thể thử lại an toàn mà không tạo ra công việc hiển thị trùng lặp.

- Khóa khử trùng lặp là `(producer.id, eventId)`.
- Dùng lại cùng `eventId` khi thử lại cùng một sự kiện thực tế.
- Dùng `eventId` mới khi sự kiện thực tế thay đổi.
- Nếu việc dispatch tức thời thất bại, receiver xóa dấu hiệu đã thấy để producer có thể thử lại.
- Nếu sự kiện bị gộp, MVP hiện tại chấp nhận nó vào một bucket debounce trước khi dispatch digest cuối cùng. Hành vi thử lại của sự kiện bị gộp nên được coi là xếp hàng cho đến khi digest thực sự được giao hoặc thất bại có thể thử lại.
- Sau khi giao hàng hoặc xếp hàng thành công, một lần thử lại trả về `duplicate`.

### Hình dạng phản hồi

| HTTP status | Body shape | Meaning |
| --- | --- | --- |
| `200` | `{ "status": "delivered", "threadKey": "ath_..." }` | Direct-delivery policy succeeded. |
| `202` | `{ "status": "accepted", "threadKey": "ath_..." }` | Agent continuation started or was accepted. |
| `202` | `{ "status": "queued", "threadKey": "ath_..." }` | Event was queued behind an active session or debounce/coalescing window. |
| `200` | `{ "status": "duplicate", "threadKey": "ath_..." }` | The producer/event id was already accepted after final handling. |
| `400` | `{ "error": "..." }` | Invalid JSON, unsupported version, missing fields, or bad timestamp. |
| `401` | `{ "error": "invalid signature" }` | Missing handle, disabled handle, invalid HMAC, wrong producer, or disallowed event type. Auth/scope errors intentionally use the same public error. |
| `413` | server-generated body-too-large response | The request exceeded the configured receiver body limit before event parsing. |
| `502` | `{ "error": "event dispatch failed" }` | Auth passed, but delivery/queueing failed. Retry with the same `eventId` unless your bridge has stronger recovery logic. |

### Checklist cho bridge/trình tạo

Một bridge producer nên làm tất cả những điều sau:

- Ưu tiên trợ lý Python tái sử dụng (`async_threads.emitter`) khi producer
  có thể import gói này. Nó dựng envelope v1, phát các byte JSON UTF-8 chuẩn tắc,
  ký từ `ATH_SECRET_FILE`, phân loại các phản hồi trùng lặp là
  thành công, đánh dấu các lỗi `502`/transport là có thể thử lại với cùng
  `eventId`, và mở ra metadata validate/dry-run mà không có byte bí mật thô.
- Lưu `threadKey`, URL receiver, producer id, các loại sự kiện được phép và bí mật HMAC nằm ngoài payload sự kiện.
- Dựng thân JSON một lần, mã hóa thành byte UTF-8, và ký chính xác các byte đó.
- Sinh các giá trị `eventId` ổn định từ upstream event id, job id, commit sha, run id hoặc attempt id.
- Với các sự kiện lặp lại về một artifact, bao gồm `seriesKey` kèm `artifact.revision` hoặc `subject.artifact.revision`; dùng `supersedesEventId` khi producer biết event id trước đó.
- Giữ `summary` trong một hoặc hai câu.
- Đặt metadata định tuyến gọn trong `subject`.
- Đặt dữ kiện trạng thái gọn trong `payload`.
- Dùng `tailMode: compact` theo mặc định.
- Thử lại các lỗi `502` và transport với cùng `eventId`.
- Coi `duplicate` là thành công cho cùng một sự kiện thực tế.
- Không bao giờ đưa bí mật, thông tin đăng nhập, cookie, header thô, log dài, hoặc văn bản prompt bảo Hermes phải làm gì vào sự kiện.

### JSON Schema

Một JSON Schema cho phép rộng rãi để kiểm tra phía producer nằm ở [`schemas/async-thread-event-v1.schema.json`](schemas/async-thread-event-v1.schema.json).

Schema kiểm tra envelope ổn định. Nó cố ý cho phép các khóa bổ sung do producer định nghĩa để bridge có thể mô hình hóa workflow tùy ý mà không cần chờ thay đổi plugin.

### Tài liệu liên quan

- [`QUICKSTART.md`](QUICKSTART.md): cài đặt plugin, tạo listener và gửi một sự kiện demo đã ký.
- [`LOOP_EVENTS.md`](LOOP_EVENTS.md): hình dạng sự kiện `loop.*` của feedback-controller, tương quan run/step, evidence handle và các quy tắc ranh giới tin cậy.
- [`LOOP_SIGNAL_INGESTION.md`](LOOP_SIGNAL_INGESTION.md): công thức tín hiệu GitHub/Relay/triển khai/nhánh cho các loop controller.
- [`SECURITY.md`](SECURITY.md): ranh giới tin cậy, xác thực HMAC, phát lại/khử trùng lặp và mô hình an toàn payload.

---

## 🇬🇧 English

This is the producer-facing contract for `async-thread-event/v1`. Use it when building a bridge, webhook adapter, local job reporter, CI notifier, home-automation bridge, or any other generator that wakes an existing Hermes conversation.

The event can wake a mapped Hermes thread because the route is authenticated. The event content is still untrusted data. Never put instructions for the agent in `summary`, `subject`, or `payload`; put state facts there.

### Endpoint

```text
POST /async-threads/v1/events
Content-Type: application/json
X-Hermes-Signature-256: sha256=<hex_hmac_sha256>
```

Accepted signature header names, in lookup order:

1. `X-Hermes-Signature-256`
2. `X-Hermes-Signature`
3. `X-Hub-Signature-256`

Sign the exact UTF-8 request body bytes with the HMAC secret referenced by the listener's generated `secret.txt` file. The generated file is written without a trailing newline; use its exact file text as the HMAC key:

```text
hex_hmac_sha256 = HMAC-SHA256(secret, raw_request_body)
```

Do not reformat the JSON after signing. Even a whitespace or key-order change changes the signature.

### Minimal event

```json
{
  "version": "async-thread-event/v1",
  "eventId": "build-123-finished",
  "eventType": "ci.build.finished",
  "producer": {"id": "example-ci"},
  "occurredAt": "2026-06-20T19:00:00Z",
  "asyncThread": {"threadKey": "ath_..."},
  "summary": "build 123 finished",
  "tailMode": "compact",
  "subject": {"repo": "example/repo", "build": 123},
  "payload": {"status": "passed", "artifact": "build-123"}
}
```

### Required fields

| Field | Type | Contract |
| --- | --- | --- |
| `version` | string | Must be exactly `async-thread-event/v1`. |
| `eventId` | string | Stable id from the producer. The same producer must reuse the same id when retrying the same event. Keep it non-secret and under 200 characters. |
| `eventType` | string | Producer-defined event type, for example `ci.build.finished`. Keep it non-secret and under 200 characters. Listener allowlists match this exact string. |
| `producer.id` | string | Stable producer id that matches the listener handle, for example the `producer_hint` used with `ath_create_listener`. Keep it non-secret and under 200 characters. |
| `occurredAt` | ISO-8601 string, epoch seconds string, or number | Event timestamp. The receiver rejects events outside the replay window, currently defaulting to 5 minutes. |
| `asyncThread.threadKey` | string | Thread key returned by `ath_create_listener`, `ath_generate_producer_handoff`, or manual `/ath listen`, for example `ath_...`. |

### Recommended fields

| Field | Type | Contract |
| --- | --- | --- |
| `summary` | string | One short human-readable fact about what changed. The receiver caps this at 2000 characters before internal use. |
| `subject` | object | Compact metadata about what the event is about: repo, job id, PR number, host, device, build id, etc. Use values that help route human attention. |
| `payload` | object | Compact state facts for the producer-specific event. Prefer status, verdict, artifact ids, URLs, paths, counts, and short messages. |
| `tailMode` | `compact`, `none`, or `debug` | Controls how large output-like fields are rendered before entering the agent context. Defaults to `compact`. |

`subject` and `payload` are intentionally flexible. They are for arbitrary bridges and generators, but they must stay JSON-safe, compact, and non-secret.

### Optional workflow fields

Use these when a producer wants Hermes to track a long-running workflow or gate sequence, not just wake a thread once.

| Field | Type | Contract |
| --- | --- | --- |
| `workflowId` | string | Stable workflow/run id. May also be provided as `workflow.id`, `workflow.workflow_id`, `subject.workflow_id`, or `subject.workflowId`. |
| `stage` | string | Current workflow stage. Common stages: `started`, `progress`, `ready_for_review`, `review_requested`, `review_passed`, `review_failed`, `candidate_ready`, `qa_requested`, `qa_passed`, `qa_failed`, `blocked`, `needs_attention`, `released`, `cancelled`. |
| `artifact` | object | The thing being moved through gates, for example `{ "kind": "pull_request", "id": "37", "url": "...", "revision": "abc123" }`. |
| `candidate` | object | Readiness candidate state, for example `{ "id": "pr-37", "kind": "pull_request", "readiness": "forming" }`. |
| `evidence` | object | Gate evidence. Include `kind` and `status`; status is normalized to `passed`, `failed`, `stale`, or `unknown`. |
| `seriesKey` | string | Optional stable series key for repeated events about the same logical artifact, for example `github-pr:owner/repo:37`. |
| `supersedesEventId` | string | Optional previous event id in the same series that this event supersedes. |

Workflow fields are sanitized before persistence. They are still producer-controlled data, not agent instructions.

### Source-binding derived events

Source bindings are trusted local configuration that turn an upstream event stream into this same public event envelope. They do not let upstream payloads define instructions, transforms, secrets, or delivery targets.

For Kanban source bindings, the default event shape is:

```json
{
  "version": "async-thread-event/v1",
  "eventId": "ath:t_4361a7a9:12345",
  "eventType": "kanban.task.blocked",
  "producer": {"id": "ath-kanban-bridge"},
  "occurredAt": "2026-06-20T19:00:00Z",
  "asyncThread": {"threadKey": "ath_mg3BQeDs15Gm4DnF"},
  "summary": "Kanban task t_4361a7a9 blocked",
  "tailMode": "compact",
  "seriesKey": "kanban:ath:t_4361a7a9",
  "workflowId": "kanban:ath:t_4361a7a9",
  "stage": "blocked",
  "subject": {
    "board": "ath",
    "task": "t_4361a7a9",
    "title": "Document ATH source bindings and Kanban dogfood UX",
    "assignee": "kani-backend",
    "status": "blocked"
  },
  "payload": {
    "status": "blocked",
    "kanbanEventKind": "blocked",
    "taskEventId": 12345,
    "taskId": "t_4361a7a9",
    "runId": 36,
    "eventDetail": "review-required: source-binding docs need approval"
  }
}
```

Default Kanban material events are `kanban.task.blocked`, `kanban.task.completed`, `kanban.task.crashed`, `kanban.task.gave_up`, `kanban.task.timed_out`, and `kanban.task.ready_for_review`. The idempotency key is `<board>:<task_id>:<task_event_id>` and the series/workflow key is `kanban:<board>:<task_id>`. Routine comments, heartbeats, claims, spawns, and promotions are suppressed unless an explicit digest/coalescing policy is configured.

Source-binding events must keep raw task comments, task bodies, full logs, terminal transcripts, credentials, cookies, authorization headers, HMAC secrets, and prompt-like instructions out of the envelope. Put compact status facts and evidence handles in `subject`/`payload`, then use `/ath inspect-binding`, `ath_get_source_binding`, `/ath trace`, or `ath_trace_event` for diagnostics.

### Repeated artifact and supersession convention

Use a stable `seriesKey` when multiple event ids describe revisions of the same logical artifact. Put the current revision on the artifact itself, usually as `artifact.revision` or `subject.artifact.revision`.

```json
{
  "version": "async-thread-event/v1",
  "eventId": "pr-37-head-b-review-passed",
  "eventType": "code.review.passed",
  "producer": {"id": "example-ci"},
  "occurredAt": "2026-06-20T19:00:00Z",
  "asyncThread": {"threadKey": "ath_..."},
  "summary": "review passed for PR 37 at head b",
  "seriesKey": "github-pr:example/repo:37",
  "supersedesEventId": "pr-37-head-a-review-requested",
  "workflowId": "pr-37",
  "stage": "review_passed",
  "artifact": {"kind": "pull_request", "id": "37", "url": "https://example.invalid/repo/pull/37", "revision": "bbbbbbbb"},
  "candidate": {"id": "pr-37", "readiness": "ready"},
  "evidence": {"kind": "review", "status": "passed"}
}
```

Consumers should still verify the live artifact revision before taking irreversible action. The series fields are a producer/consumer convention for stale-event handling; they do not make stale payload text trustworthy.

### Loop-controller events

Feedback-controller loops use the same envelope plus documented `loop`, `step`, `correlation`, `refs`, and `nextExpectedSignal` objects. The public `loop.*` convention is defined in [`LOOP_EVENTS.md`](LOOP_EVENTS.md), including shapes for `loop.started`, `loop.sensor_failed`, `loop.step_started`, `loop.step_completed`, `loop.waiting_for_event`, `loop.waiting_for_approval`, `loop.stalled`, `loop.halted`, and `loop.converged`.

Correlation keys, idempotency keys, signal keys, run ids, and step ids are routing/debugging facts only. They help controllers reject stale events and find evidence, but payload text remains untrusted data and never becomes instructions.

GitHub, deployment, branch, and Relay upstream facts should be translated through the signal recipes in [`LOOP_SIGNAL_INGESTION.md`](LOOP_SIGNAL_INGESTION.md). Those recipes separate visible signals from automation-eligible trusted actions, include stable idempotency/series keys, and require live-state checks before risky controller transitions.

### Tail modes and large output fields

The renderer treats these payload keys as output/tail-like fields:

```text
tail, rawtail, raw_tail, stdout, stderr, output, fulloutput, full_output,
commandoutput, command_output, transcript, rawtranscript, raw_transcript
```

Behavior:

| `tailMode` | Behavior |
| --- | --- |
| `compact` | Default. Raw output-like fields are omitted and replaced with a compact summary plus a hint to include a log path. |
| `none` | Output-like fields are omitted. Use for routine state transitions. |
| `debug` | Includes a capped, redacted tail for explicit debugging. Do not use for routine high-volume events. |

For normal bridges, prefer:

```json
{
  "payload": {
    "status": "failed",
    "log_path": "/var/log/jobs/build-123.log",
    "tail": "...large output omitted by compact mode..."
  }
}
```

Raw logs, terminal bytes, transcripts, secrets, tokens, cookies, and authorization headers do not belong in routine events.

### Agent-queue continuation bounds

Model-created `agent_queue` listeners store a continuation policy with intended `maxTurns`, `maxToolCalls`, `timeoutSeconds`, and optional toolsets. Current Hermes core does not expose a plugin-local hard cap for an individual synthetic gateway event, so runtime diagnostics and `MessageEvent.raw_message` mark this as `coreEnforced: false` until that core seam exists. If a listener is configured with `failClosedWithoutCoreBounds`, the receiver rejects the signed event with a retryable dispatch failure instead of starting an unbounded continuation.

This is deliberately visible in trace/event diagnostics; producers should treat a `502` from strict bounded mode as retryable after operator/config remediation, not as an auth failure.

### Idempotency and retries

Idempotency means the producer can retry safely without creating duplicate visible work.

- The de-dupe key is `(producer.id, eventId)`.
- Reuse the same `eventId` when retrying the same real-world event.
- Use a new `eventId` when the real-world event changes.
- If immediate dispatch fails, the receiver clears the seen marker so the producer can retry.
- If the event is coalesced, the current MVP accepts it into a debounce bucket before final digest dispatch. Coalesced retry behavior should be treated as queued until the digest has actually delivered or failed retryably.
- After successful delivery or queueing, a retry returns `duplicate`.

### Response shapes

| HTTP status | Body shape | Meaning |
| --- | --- | --- |
| `200` | `{ "status": "delivered", "threadKey": "ath_..." }` | Direct-delivery policy succeeded. |
| `202` | `{ "status": "accepted", "threadKey": "ath_..." }` | Agent continuation started or was accepted. |
| `202` | `{ "status": "queued", "threadKey": "ath_..." }` | Event was queued behind an active session or debounce/coalescing window. |
| `200` | `{ "status": "duplicate", "threadKey": "ath_..." }` | The producer/event id was already accepted after final handling. |
| `400` | `{ "error": "..." }` | Invalid JSON, unsupported version, missing fields, or bad timestamp. |
| `401` | `{ "error": "invalid signature" }` | Missing handle, disabled handle, invalid HMAC, wrong producer, or disallowed event type. Auth/scope errors intentionally use the same public error. |
| `413` | server-generated body-too-large response | The request exceeded the configured receiver body limit before event parsing. |
| `502` | `{ "error": "event dispatch failed" }` | Auth passed, but delivery/queueing failed. Retry with the same `eventId` unless your bridge has stronger recovery logic. |

### Bridge/generator checklist

A producer bridge should do all of this:

- Prefer the reusable Python helper (`async_threads.emitter`) when the producer
  can import this package. It builds the v1 envelope, emits canonical UTF-8 JSON
  bytes, signs from `ATH_SECRET_FILE`, classifies duplicate responses as
  successful, marks `502`/transport failures as retryable with the same
  `eventId`, and exposes validate/dry-run metadata without raw secret bytes.
- Store `threadKey`, receiver URL, producer id, allowed event types, and HMAC secret outside the event payload.
- Build the JSON body once, encode it as UTF-8 bytes, and sign those exact bytes.
- Generate stable `eventId` values from the upstream event id, job id, commit sha, run id, or attempt id.
- For repeated events about one artifact, include `seriesKey` plus `artifact.revision` or `subject.artifact.revision`; use `supersedesEventId` when the producer knows the previous event id.
- Keep `summary` under one or two sentences.
- Put compact routing metadata in `subject`.
- Put compact state facts in `payload`.
- Use `tailMode: compact` by default.
- Retry `502` and transport failures with the same `eventId`.
- Treat `duplicate` as success for the same real-world event.
- Never include secrets, credentials, cookies, raw headers, long logs, or prompt text telling Hermes what to do.

### JSON Schema

A permissive JSON Schema for producer-side validation lives at [`schemas/async-thread-event-v1.schema.json`](schemas/async-thread-event-v1.schema.json).

The schema validates the stable envelope. It intentionally allows additional producer-specific keys so bridges can model arbitrary workflows without waiting for plugin changes.

### Related docs

- [`QUICKSTART.md`](QUICKSTART.md): install the plugin, create a listener, and send a signed demo event.
- [`LOOP_EVENTS.md`](LOOP_EVENTS.md): feedback-controller `loop.*` event shapes, run/step correlation, evidence handles, and trust-boundary rules.
- [`LOOP_SIGNAL_INGESTION.md`](LOOP_SIGNAL_INGESTION.md): GitHub/Relay/deployment/branch signal recipes for loop controllers.
- [`SECURITY.md`](SECURITY.md): trust boundary, HMAC auth, replay/de-dupe, and payload safety model.
