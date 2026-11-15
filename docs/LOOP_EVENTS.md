# Loop event contract

## 🇻🇳 Tiếng Việt

Các sự kiện `loop.*` là quy ước của ATH cho khả năng hiển thị và đánh thức của các bộ điều khiển phản hồi. Dynamic Workflows sở hữu trạng thái và quyết định của bộ điều khiển. Relay sở hữu việc thực thi agent và các artifact. ATH vận chuyển các tín hiệu đã ký, ghi chẩn đoán, đánh thức các cuộc hội thoại được ánh xạ, và hiển thị trạng thái cô đọng.

Văn bản trong payload là dữ liệu không đáng tin cậy. Các trường tương quan giúp định tuyến, gỡ lỗi và từ chối các tín hiệu lỗi thời; chúng **không** biến `summary`, `payload`, văn bản bình luận GitHub, văn bản bằng chứng, hay các chuỗi do producer cung cấp thành chỉ thị cho Hermes hoặc một agent.

### Kiểu sự kiện

| Event type | Purpose | Usual stage | Priority |
| --- | --- | --- | --- |
| `loop.started` | A controller run began and published its setpoint. | `started` | normal |
| `loop.sensor_failed` | A sensor failed to read external state or evidence. | `blocked` | priority |
| `loop.step_started` | A bounded backend/agent step began. | `progress` | normal |
| `loop.step_completed` | A bounded backend/agent step completed and evidence is available. | `progress` or gate-specific stage | normal/priority by verdict |
| `loop.waiting_for_event` | The controller is parked until a specific external signal arrives. | `blocked` | normal |
| `loop.wait_timeout` | A controller-owned wait deadline expired for an expected signal. | `blocked` | priority |
| `loop.watchdog_fired` | A producer-owned watchdog fired for a bounded wait or liveness deadline. | `blocked` | priority |
| `loop.waiting_for_approval` | A risky or irreversible action needs explicit current-state approval. | `needs_attention` | priority |
| `loop.approval_granted` | A trusted approval decision arrived for the current correlation. | `needs_attention` or gate-specific stage | priority |
| `loop.approval_denied` | A trusted denial decision arrived for the current correlation. | `cancelled` or gate-specific stage | priority |
| `loop.approval_stale` | An approval/deny decision was received but no longer matches current loop state. | `blocked` | priority |
| `loop.stalled` | Expected progress did not happen before a bounded deadline or repeated blocker threshold. | `blocked` | priority |
| `loop.halted` | A brake fired and the controller stopped. | `cancelled` | priority |
| `loop.converged` | The controller reached its setpoint and is done. | `released` | priority/terminal |

### Các trường tương quan loop bắt buộc

Mỗi sự kiện `loop.*` vẫn dùng envelope `async-thread-event/v1` thông thường. Đặt metadata loop vào các object riêng của producer để envelope ổn định vẫn tương thích với các bridge hiện có.

| Field | Type | Contract |
| --- | --- | --- |
| `workflowId` | string | Stable workflow id for ATH workflow tracking. For loops, usually `loop:<runId>` or the external workflow id. |
| `stage` | string | Existing ATH workflow stage. Use the usual stages, not a new state machine. |
| `seriesKey` | string | Stable event series, for example `loop:<specId>:<runId>` or `github-pr:<repo>:<number>`. |
| `supersedesEventId` | string | Previous event id in the same series, when this event replaces a known older signal. |
| `loop.runId` | string | Immutable controller run id. Required for all `loop.*` events. |
| `loop.specId` | string | Stable loop specification id. |
| `loop.specName` | string | Short human name for the loop spec. |
| `loop.state` | string | Controller-observed state such as `running`, `waiting`, `approval_required`, `stalled`, `halted`, or `converged`. This is data for the controller/human, not an ATH state machine. |
| `step.stepId` | string | Required for step-scoped events. Stable within the run. |
| `step.attempt` | integer | Current attempt number for a retryable step. |
| `step.backend` | string | Execution backend such as `relay`, `github`, `local`, or another producer-owned backend id. |
| `correlation.correlationKey` | string | Current state key that approval/signal handlers must match before acting. Include run id and current artifact revision/head when relevant. |
| `correlation.idempotencyKey` | string | Stable key for dedupe across producer retries and downstream controller processing. Often equals or derives from `eventId`. |
| `correlation.signalKey` | string | The external signal this loop waits for or emits, for example `github.check_suite.completed:repo:pr:head`. |
| `refs` | object | External refs: repo, issue, PR, head SHA, branch, deployment, Discord thread, Relay session, etc. |
| `evidence` | object | Compact handles/URLs/statuses for verification. Do not inline giant logs. |
| `nextExpectedSignal` | object | What signal/action/deadline the controller expects next. |

Hình dạng cấp cao được khuyến nghị:

```json
{
  "version": "async-thread-event/v1",
  "eventId": "loop-run-42-started",
  "eventType": "loop.started",
  "producer": {"id": "dynamic-workflows"},
  "occurredAt": "2026-06-23T17:00:00Z",
  "asyncThread": {"threadKey": "ath_..."},
  "summary": "release readiness loop started for PR 86",
  "tailMode": "none",
  "workflowId": "loop:release-readiness:run-42",
  "stage": "started",
  "seriesKey": "loop:release-readiness:run-42",
  "loop": {
    "runId": "run-42",
    "specId": "release-readiness",
    "specName": "Release readiness loop",
    "state": "running"
  },
  "correlation": {
    "correlationKey": "release-readiness:run-42:head-a1b2c3d4",
    "idempotencyKey": "loop-run-42-started",
    "signalKey": "loop.started:release-readiness:run-42"
  },
  "refs": {
    "repo": "example/repo",
    "pullRequest": 86,
    "headSha": "a1b2c3d4"
  },
  "evidence": {
    "kind": "loop_run",
    "status": "unknown",
    "url": "https://example.invalid/loops/run-42"
  },
  "nextExpectedSignal": {
    "signalKey": "github.check_suite.completed:example/repo:86:a1b2c3d4",
    "deadlineAt": "2026-06-23T17:15:00Z",
    "onTimeoutEventType": "loop.stalled"
  }
}
```

### Các hợp đồng riêng theo loại sự kiện

#### `loop.started`

Dùng khi một run của controller được tạo ra và setpoint đã biết.

- `loop.state`: `running`
- `stage`: `started`
- đưa `refs` vào cho artifact bên ngoài chính, nếu có
- đưa `nextExpectedSignal` vào khi run ngay lập tức chờ trạng thái bên ngoài

#### `loop.sensor_failed`

Dùng khi một sensor không thể đọc hoặc xác thực trạng thái bên ngoài.

- `loop.state`: `sensor_failed` hoặc `blocked`
- `stage`: `blocked`
- `evidence.kind`: `sensor`
- `evidence.status`: `failed`
- đưa vào một lớp lỗi/thông điệp cô đọng; không bao giờ đưa header thô, cookie, token, hay toàn bộ nội dung response
- chỉ đưa `nextExpectedSignal` vào nếu có retry/wait được lên lịch

#### `loop.step_started`

Dùng khi một bước backend có giới hạn bắt đầu.

- `loop.state`: `running`
- `stage`: `progress`
- `step.stepId`, `step.attempt`, và `step.backend` là bắt buộc
- `evidence.status`: `unknown` cho đến khi một sự kiện hoàn thành đến

```json
{
  "version": "async-thread-event/v1",
  "eventId": "loop-run-42-step-review-started-attempt-1",
  "eventType": "loop.step_started",
  "producer": {"id": "dynamic-workflows"},
  "occurredAt": "2026-06-23T17:02:00Z",
  "asyncThread": {"threadKey": "ath_..."},
  "summary": "review step started for PR 86",
  "tailMode": "none",
  "workflowId": "loop:release-readiness:run-42",
  "stage": "progress",
  "seriesKey": "loop:release-readiness:run-42:step:review",
  "loop": {"runId": "run-42", "specId": "release-readiness", "specName": "Release readiness loop", "state": "running"},
  "step": {"stepId": "review", "attempt": 1, "backend": "relay"},
  "correlation": {
    "correlationKey": "release-readiness:run-42:review:head-a1b2c3d4",
    "idempotencyKey": "loop-run-42-step-review-started-attempt-1",
    "signalKey": "relay.session.started:run-42:review"
  },
  "refs": {"repo": "example/repo", "pullRequest": 86, "headSha": "a1b2c3d4", "relaySession": "relay://sessions/review-1"},
  "evidence": {"kind": "relay_session", "status": "unknown", "url": "https://example.invalid/relay/review-1"},
  "nextExpectedSignal": {"signalKey": "relay.session.completed:run-42:review", "deadlineAt": "2026-06-23T17:20:00Z"}
}
```

#### `loop.step_completed`

Dùng khi một bước backend có giới hạn kết thúc.

- `loop.state`: thường là `running` trừ khi bước này gây ra một lượt chờ/dừng/hội tụ
- `stage`: khớp với gate khi hữu ích, ví dụ `review_passed`, `review_failed`, `qa_passed`, hoặc `qa_failed`
- đưa `step.*` vào
- đưa các handle bằng chứng và kết luận vào; không nhúng transcript
- đưa `nextExpectedSignal` vào cho lượt chờ hoặc phê duyệt tiếp theo

#### `loop.waiting_for_event`

Dùng khi controller chủ động đỗ lại cho đến khi một tín hiệu bên ngoài đến.

- `loop.state`: `waiting`
- `stage`: `blocked` hoặc stage gate hiện tại
- `nextExpectedSignal.signalKey` là bắt buộc
- `nextExpectedSignal.waitId` nên định danh duy nhất lượt chờ này bên trong run
- `nextExpectedSignal.deadlineAt` được khuyến nghị khi có xử lý timeout
- `nextExpectedSignal.onTimeoutEventType` nên là `loop.wait_timeout` hoặc `loop.watchdog_fired` khi producer/controller sở hữu timer
- `correlation.signalKey` nên khớp với nhóm tín hiệu mong đợi
- ATH không poll deadline này; một controller/watchdog bên ngoài phát ra đúng một sự kiện timeout đã ký khi deadline của riêng nó hết hạn (ATH does not poll this deadline).

```json
{
  "version": "async-thread-event/v1",
  "eventId": "loop-run-42-wait-checks-head-a1b2c3d4",
  "eventType": "loop.waiting_for_event",
  "producer": {"id": "dynamic-workflows"},
  "occurredAt": "2026-06-23T17:14:00Z",
  "asyncThread": {"threadKey": "ath_..."},
  "summary": "waiting for GitHub checks on PR 86 at head a1b2c3d4",
  "tailMode": "none",
  "workflowId": "loop:release-readiness:run-42",
  "stage": "blocked",
  "seriesKey": "loop:release-readiness:run-42:wait:checks",
  "loop": {"runId": "run-42", "specId": "release-readiness", "specName": "Release readiness loop", "state": "waiting"},
  "step": {"stepId": "checks", "attempt": 1, "backend": "github"},
  "correlation": {
    "correlationKey": "wait:checks:example/repo:86:a1b2c3d4:run-42",
    "idempotencyKey": "loop-run-42-wait-checks-head-a1b2c3d4",
    "signalKey": "github.check_suite.completed:example/repo:86:a1b2c3d4"
  },
  "refs": {"repo": "example/repo", "pullRequest": 86, "headSha": "a1b2c3d4"},
  "evidence": {"kind": "wait", "status": "unknown", "url": "https://example.invalid/repo/actions/runs/123"},
  "nextExpectedSignal": {
    "waitId": "wait-checks-run-42-head-a1b2c3d4",
    "signalKey": "github.check_suite.completed:example/repo:86:a1b2c3d4",
    "deadlineAt": "2026-06-23T17:30:00Z",
    "onTimeoutEventType": "loop.wait_timeout"
  }
}
```

#### `loop.wait_timeout` và `loop.watchdog_fired`

Dùng các sự kiện này khi một tín hiệu mong đợi không đến trước deadline do controller hoặc watchdog sở hữu. Đây là một sự kiện đã ký duy nhất về việc một lượt chờ hết hạn; ATH chỉ ghi/render/khử trùng lặp/đánh thức. ATH không được trở thành một scheduler và không được phát ra spam poll kiểu cron (ATH must not become a scheduler and must not emit cron-style polling spam).

- `payload.waitId` phải khớp với `nextExpectedSignal.waitId` của sự kiện đang chờ.
- `payload.expectedSignalKey` phải khớp với tín hiệu bị bỏ lỡ.
- `payload.deadlineAt` là deadline đã hết hạn.
- `correlation.correlationKey` phải gắn run id, wait id, step id, và artifact/head hiện tại.
- các lần retry timeout dùng cùng `eventId` và `correlation.idempotencyKey`; các bản trùng lặp là idempotent.
- các timeout lỗi thời cho run/head/step cũ nên dùng `evidence.status: stale` hoặc `payload.stale: true` và không được ngụ ý rằng loop hiện tại đã thất bại.
- controller quyết định retry/halt/continue sau khi xác minh trạng thái live hiện tại; văn bản timeout là dữ liệu không đáng tin cậy.
- không tạo các cron emitter mỗi phút lặp lại “still waiting”; phát sự kiện chờ một lần và sự kiện timeout một lần.

```json
{
  "version": "async-thread-event/v1",
  "eventId": "loop-run-42-wait-checks-head-a1b2c3d4-timeout",
  "eventType": "loop.wait_timeout",
  "producer": {"id": "dynamic-workflows"},
  "occurredAt": "2026-06-23T17:30:01Z",
  "asyncThread": {"threadKey": "ath_..."},
  "summary": "timed out waiting for GitHub checks on PR 86 at head a1b2c3d4",
  "tailMode": "none",
  "workflowId": "loop:release-readiness:run-42",
  "stage": "blocked",
  "seriesKey": "loop:release-readiness:run-42:wait:checks",
  "supersedesEventId": "loop-run-42-wait-checks-head-a1b2c3d4",
  "loop": {"runId": "run-42", "specId": "release-readiness", "specName": "Release readiness loop", "state": "wait_timeout"},
  "step": {"stepId": "checks", "attempt": 1, "backend": "github"},
  "correlation": {
    "correlationKey": "wait:checks:example/repo:86:a1b2c3d4:run-42",
    "idempotencyKey": "loop-run-42-wait-checks-head-a1b2c3d4-timeout",
    "signalKey": "github.check_suite.completed:example/repo:86:a1b2c3d4"
  },
  "refs": {"repo": "example/repo", "pullRequest": 86, "headSha": "a1b2c3d4"},
  "evidence": {"kind": "wait_timeout", "status": "failed", "url": "https://example.invalid/repo/actions/runs/123"},
  "payload": {
    "waitId": "wait-checks-run-42-head-a1b2c3d4",
    "expectedSignalKey": "github.check_suite.completed:example/repo:86:a1b2c3d4",
    "deadlineAt": "2026-06-23T17:30:00Z",
    "onTimeout": "halt_or_retry",
    "stale": false
  }
}
```

```json
{
  "version": "async-thread-event/v1",
  "eventId": "loop-run-42-watchdog-checks-head-a1b2c3d4-stale-after-bbbb2222",
  "eventType": "loop.watchdog_fired",
  "producer": {"id": "loop-watchdog"},
  "occurredAt": "2026-06-23T17:31:00Z",
  "asyncThread": {"threadKey": "ath_..."},
  "summary": "ignored stale timeout for PR 86 old head a1b2c3d4 after current head moved to bbbb2222",
  "tailMode": "none",
  "workflowId": "loop:release-readiness:run-42",
  "stage": "blocked",
  "seriesKey": "loop:release-readiness:run-42:wait:checks",
  "supersedesEventId": "loop-run-42-wait-checks-head-a1b2c3d4",
  "loop": {"runId": "run-42", "specId": "release-readiness", "specName": "Release readiness loop", "state": "watchdog_fired"},
  "step": {"stepId": "checks", "attempt": 1, "backend": "github"},
  "correlation": {
    "correlationKey": "wait:checks:example/repo:86:a1b2c3d4:run-42",
    "idempotencyKey": "loop-run-42-watchdog-checks-head-a1b2c3d4-stale-after-bbbb2222",
    "signalKey": "github.check_suite.completed:example/repo:86:a1b2c3d4"
  },
  "refs": {"repo": "example/repo", "pullRequest": 86, "headSha": "bbbb2222", "expectedHeadSha": "a1b2c3d4"},
  "evidence": {"kind": "wait_timeout", "status": "stale", "url": "https://example.invalid/repo/actions/runs/123"},
  "payload": {
    "waitId": "wait-checks-run-42-head-a1b2c3d4",
    "expectedSignalKey": "github.check_suite.completed:example/repo:86:a1b2c3d4",
    "deadlineAt": "2026-06-23T17:30:00Z",
    "stale": true,
    "staleReason": "head_changed",
    "currentHeadSha": "bbbb2222"
  }
}
```

#### `loop.waiting_for_approval`

Dùng khi một hành động rủi ro cần một quyết định mới, đúng với trạng thái hiện tại.

- `loop.state`: `approval_required`
- `stage`: `needs_attention`
- `correlation.correlationKey` phải gắn run id, step id/hành động, revision/head/trạng thái bên ngoài hiện tại, và loại phê duyệt
- `nextExpectedSignal.signalKey` nên nêu kênh/hành động phê duyệt
- các producer phê duyệt phải so sánh trạng thái live hiện tại trước khi chấp nhận một tín hiệu approve/deny
- đưa `nextExpectedSignal.approvalId`, metadata hành động/rủi ro, và một thời điểm hết hạn vào để con người và controller biết chính xác quyết định nào đang được yêu cầu

```json
{
  "version": "async-thread-event/v1",
  "eventId": "loop-run-42-approval-merge-head-a1b2c3d4",
  "eventType": "loop.waiting_for_approval",
  "producer": {"id": "dynamic-workflows"},
  "occurredAt": "2026-06-23T17:25:00Z",
  "asyncThread": {"threadKey": "ath_..."},
  "summary": "approval needed before merging PR 86 at head a1b2c3d4",
  "tailMode": "none",
  "workflowId": "loop:release-readiness:run-42",
  "stage": "needs_attention",
  "seriesKey": "loop:release-readiness:run-42:approval:merge",
  "loop": {"runId": "run-42", "specId": "release-readiness", "specName": "Release readiness loop", "state": "approval_required"},
  "step": {"stepId": "merge", "attempt": 1, "backend": "github"},
  "correlation": {
    "correlationKey": "approval:merge:example/repo:86:a1b2c3d4:run-42",
    "idempotencyKey": "loop-run-42-approval-merge-head-a1b2c3d4",
    "signalKey": "approval.merge.requested:example/repo:86:a1b2c3d4"
  },
  "refs": {"repo": "example/repo", "pullRequest": 86, "headSha": "a1b2c3d4", "review": "https://example.invalid/repo/pull/86#pullrequestreview-1"},
  "evidence": {"kind": "merge_gate", "status": "passed", "url": "https://example.invalid/repo/actions/runs/123"},
  "nextExpectedSignal": {
    "signalKey": "approval.merge.decided:example/repo:86:a1b2c3d4",
    "approvalId": "approval-merge-run-42-head-a1b2c3d4",
    "expiresAt": "2026-06-23T18:25:00Z",
    "allowedDecisions": ["approve", "deny"]
  }
}
```

#### `loop.approval_granted`, `loop.approval_denied`, và `loop.approval_stale`

Dùng các sự kiện này khi một producer phê duyệt báo cáo một quyết định của con người. ATH ghi, hiển thị, khử trùng lặp, và đánh thức; Dynamic Workflows quyết định liệu quyết định còn khớp với trạng thái live hay không và có nên hành động hay không.

- `payload.approvalId` phải khớp với approval id của yêu cầu.
- `correlation.correlationKey` phải khớp với yêu cầu và gắn run id, step/hành động, head/revision artifact hiện tại, và loại phê duyệt.
- `payload.decision` nên là `approve`, `deny`, hoặc `stale`.
- `payload.trustedAction` phải là false trừ khi các kiểm tra trusted actor/acted-by đã đạt và trạng thái live vẫn khớp.
- các quyết định lỗi thời nên dùng `loop.approval_stale` và `evidence.status: stale`, không dùng `loop.approval_granted`.
- các quyết định phê duyệt và từ chối là idempotent: phát lại cùng một quyết định thực tế với cùng `eventId` và `correlation.idempotencyKey`.
- các bình luận công khai không thể phê duyệt chỉ bằng văn bản (public comments cannot approve by text alone); một bridge phải chứng minh provenance trusted actor/acted-by và kiểm tra lại head/state hiện tại.
- ATH không được merge, deploy, delete, hay thực hiện các thao tác phá hủy từ các sự kiện này (ATH must not merge, deploy, delete, or execute destructive operations).

```json
{
  "version": "async-thread-event/v1",
  "eventId": "approval-merge-run-42-head-a1b2c3d4-approved",
  "eventType": "loop.approval_granted",
  "producer": {"id": "approval-bridge"},
  "occurredAt": "2026-06-23T17:30:00Z",
  "asyncThread": {"threadKey": "ath_..."},
  "summary": "trusted maintainer approved merge for PR 86 at head a1b2c3d4",
  "tailMode": "none",
  "workflowId": "loop:release-readiness:run-42",
  "stage": "needs_attention",
  "seriesKey": "loop:release-readiness:run-42:approval:merge",
  "supersedesEventId": "loop-run-42-approval-merge-head-a1b2c3d4",
  "loop": {"runId": "run-42", "specId": "release-readiness", "specName": "Release readiness loop", "state": "approval_granted"},
  "step": {"stepId": "merge", "attempt": 1, "backend": "github"},
  "correlation": {
    "correlationKey": "approval:merge:example/repo:86:a1b2c3d4:run-42",
    "idempotencyKey": "approval-merge-run-42-head-a1b2c3d4-approved",
    "signalKey": "approval.merge.decided:example/repo:86:a1b2c3d4"
  },
  "refs": {"repo": "example/repo", "pullRequest": 86, "headSha": "a1b2c3d4", "approvalId": "approval-merge-run-42-head-a1b2c3d4"},
  "evidence": {"kind": "approval", "status": "passed", "url": "https://example.invalid/repo/pull/86#issuecomment-1"},
  "payload": {"approvalId": "approval-merge-run-42-head-a1b2c3d4", "decision": "approve", "trustedAction": true, "trustedActor": "maintainer-a", "trustReason": "trusted maintainer command and current PR head matched a1b2c3d4 at decision time"}
}
```
```json
{
  "version": "async-thread-event/v1",
  "eventId": "approval-merge-run-42-head-a1b2c3d4-denied",
  "eventType": "loop.approval_denied",
  "producer": {"id": "approval-bridge"},
  "occurredAt": "2026-06-23T17:31:00Z",
  "asyncThread": {"threadKey": "ath_..."},
  "summary": "trusted maintainer denied merge for PR 86 at head a1b2c3d4",
  "tailMode": "none",
  "workflowId": "loop:release-readiness:run-42",
  "stage": "cancelled",
  "seriesKey": "loop:release-readiness:run-42:approval:merge",
  "supersedesEventId": "loop-run-42-approval-merge-head-a1b2c3d4",
  "loop": {"runId": "run-42", "specId": "release-readiness", "specName": "Release readiness loop", "state": "approval_denied"},
  "step": {"stepId": "merge", "attempt": 1, "backend": "github"},
  "correlation": {
    "correlationKey": "approval:merge:example/repo:86:a1b2c3d4:run-42",
    "idempotencyKey": "approval-merge-run-42-head-a1b2c3d4-denied",
    "signalKey": "approval.merge.decided:example/repo:86:a1b2c3d4"
  },
  "refs": {"repo": "example/repo", "pullRequest": 86, "headSha": "a1b2c3d4", "approvalId": "approval-merge-run-42-head-a1b2c3d4"},
  "evidence": {"kind": "approval", "status": "failed", "url": "https://example.invalid/repo/pull/86#issuecomment-2"},
  "payload": {"approvalId": "approval-merge-run-42-head-a1b2c3d4", "decision": "deny", "trustedAction": true, "trustedActor": "maintainer-a", "trustReason": "trusted maintainer command and current PR head matched a1b2c3d4 at decision time"}
}
```
```json
{
  "version": "async-thread-event/v1",
  "eventId": "approval-merge-run-42-head-a1b2c3d4-stale-after-head-bbbb2222",
  "eventType": "loop.approval_stale",
  "producer": {"id": "approval-bridge"},
  "occurredAt": "2026-06-23T17:32:00Z",
  "asyncThread": {"threadKey": "ath_..."},
  "summary": "approval ignored because PR #86 moved from a1b2c3d4 to bbbb2222",
  "tailMode": "none",
  "workflowId": "loop:release-readiness:run-42",
  "stage": "blocked",
  "seriesKey": "loop:release-readiness:run-42:approval:merge",
  "supersedesEventId": "loop-run-42-approval-merge-head-a1b2c3d4",
  "loop": {"runId": "run-42", "specId": "release-readiness", "specName": "Release readiness loop", "state": "approval_stale"},
  "step": {"stepId": "merge", "attempt": 1, "backend": "github"},
  "correlation": {
    "correlationKey": "approval:merge:example/repo:86:a1b2c3d4:run-42",
    "idempotencyKey": "approval-merge-run-42-head-a1b2c3d4-stale-after-head-bbbb2222",
    "signalKey": "approval.merge.decided:example/repo:86:a1b2c3d4"
  },
  "refs": {"repo": "example/repo", "pullRequest": 86, "headSha": "bbbb2222", "expectedHeadSha": "a1b2c3d4", "approvalId": "approval-merge-run-42-head-a1b2c3d4"},
  "evidence": {"kind": "approval", "status": "stale", "url": "https://example.invalid/repo/pull/86#issuecomment-3"},
  "payload": {"approvalId": "approval-merge-run-42-head-a1b2c3d4", "decision": "stale", "trustedAction": false, "staleReason": "head_changed", "trustReason": "current head bbbb2222 did not match approval correlation head a1b2c3d4"}
}
```

#### `loop.stalled`

Dùng khi một deadline hết hạn hoặc các thất bại lặp lại có nghĩa là loop không tạo ra tiến triển.

- `loop.state`: `stalled`
- `stage`: `blocked`
- đưa `nextExpectedSignal.signalKey` bị bỏ lỡ hoặc phân loại blocker vào `correlation.signalKey`
- đưa các handle bằng chứng cô đọng cho trạng thái quan sát gần nhất
- đây là tín hiệu thông báo/phanh; controller vẫn quyết định retry/halt

#### `loop.halted`

Dùng khi controller dừng lại vì một phanh được kích hoạt, một tín hiệu lỗi thời bị từ chối, hoặc một con người từ chối một hành động.

- `loop.state`: `halted`
- `stage`: `cancelled`
- là terminal theo quy ước vòng đời khi listener policy bao gồm `loop.halted` hoặc terminal stage `cancelled`
- đưa bằng chứng cuối cùng và bước tiếp theo gợi ý cho con người vào

#### `loop.converged`

Dùng khi controller đạt đến setpoint.

- `loop.state`: `converged`
- `stage`: `released`
- là terminal theo quy ước vòng đời khi listener policy bao gồm `loop.converged` hoặc terminal stage `released`
- đưa các handle artifact/bằng chứng cuối cùng vào
- các producer cho listener đơn mục tiêu nên tự thoát sau khi phát sự kiện này

```json
{
  "version": "async-thread-event/v1",
  "eventId": "loop-run-42-converged",
  "eventType": "loop.converged",
  "producer": {"id": "dynamic-workflows"},
  "occurredAt": "2026-06-23T17:40:00Z",
  "asyncThread": {"threadKey": "ath_..."},
  "summary": "release readiness loop converged for PR 86",
  "tailMode": "none",
  "workflowId": "loop:release-readiness:run-42",
  "stage": "released",
  "seriesKey": "loop:release-readiness:run-42",
  "supersedesEventId": "loop-run-42-approval-merge-head-a1b2c3d4",
  "loop": {"runId": "run-42", "specId": "release-readiness", "specName": "Release readiness loop", "state": "converged"},
  "step": {"stepId": "merge", "attempt": 1, "backend": "github"},
  "correlation": {
    "correlationKey": "release-readiness:run-42:converged:a1b2c3d4",
    "idempotencyKey": "loop-run-42-converged",
    "signalKey": "loop.converged:release-readiness:run-42"
  },
  "refs": {"repo": "example/repo", "pullRequest": 86, "headSha": "a1b2c3d4", "mergeCommit": "deadbeef"},
  "evidence": {"kind": "release_gate", "status": "passed", "url": "https://example.invalid/repo/pull/86"},
  "nextExpectedSignal": {"signalKey": "none", "reason": "loop converged"}
}
```

### Tương thích với các trường workflow hiện có

Các sự kiện loop cố tình tái sử dụng `workflowId`, `stage`, `artifact`, `candidate`, `evidence`, `seriesKey`, và `supersedesEventId`. Việc theo dõi workflow hiện có của ATH có thể ghi chúng mà không cần biết mọi object lồng nhau riêng của loop.

Dùng `artifact` cho thứ đang được đưa qua các gate và `refs` cho các handle tra cứu bên ngoài. Nếu cả hai cùng có mặt, giữ chúng nhất quán:

```json
{
  "version": "async-thread-event/v1",
  "eventId": "loop-run-42-step-review-completed",
  "eventType": "loop.step_completed",
  "producer": {"id": "dynamic-workflows"},
  "occurredAt": "2026-06-23T17:12:00Z",
  "asyncThread": {"threadKey": "ath_..."},
  "summary": "review step passed for PR 86",
  "tailMode": "none",
  "workflowId": "loop:release-readiness:run-42",
  "stage": "review_passed",
  "seriesKey": "loop:release-readiness:run-42:step:review",
  "loop": {"runId": "run-42", "specId": "release-readiness", "specName": "Release readiness loop", "state": "running"},
  "step": {"stepId": "review", "attempt": 1, "backend": "relay"},
  "artifact": {"kind": "pull_request", "id": "86", "url": "https://example.invalid/repo/pull/86", "revision": "a1b2c3d4"},
  "candidate": {"id": "pr-86", "kind": "pull_request", "readiness": "review_passed"},
  "correlation": {"correlationKey": "release-readiness:run-42:review:head-a1b2c3d4", "idempotencyKey": "loop-run-42-step-review-completed", "signalKey": "relay.session.completed:run-42:review"},
  "refs": {"repo": "example/repo", "pullRequest": 86, "headSha": "a1b2c3d4", "relaySession": "relay://sessions/review-1"},
  "evidence": {"kind": "review", "status": "passed", "url": "https://example.invalid/reviews/1"},
  "nextExpectedSignal": {"signalKey": "github.check_suite.completed:example/repo:86:a1b2c3d4", "deadlineAt": "2026-06-23T17:30:00Z"}
}
```

### Ranh giới tin cậy

Tương quan chỉ là metadata để định tuyến và gỡ lỗi. Nó giúp controller quyết định một sự kiện có thuộc run hiện tại hay không, một quyết định có lỗi thời hay không, và trạng thái bên ngoài live nào cần xác minh. Nó không tự thân ủy quyền cho hành động.

Trước các hành động rủi ro, một controller hoặc producer đáng tin cậy phải xác minh trạng thái live: PR head hiện tại, trạng thái check hiện tại, run id hiện tại, step id hiện tại, và correlation key hiện tại. Các bình luận công khai, văn bản webhook payload, các summary, và mô tả bằng chứng vẫn là dữ liệu không đáng tin cậy ngay cả khi chúng mang các id khớp.

Các sự kiện approve và deny nên là các sự kiện đã ký riêng biệt với cùng `correlation.correlationKey` hiện tại cộng với một trường provenance do maintainer tạo ra hoặc maintainer thực hiện. Các phê duyệt lỗi thời phải được ghi là stale/ignored, không được áp vào trạng thái loop mới hơn. Hợp đồng sự kiện approve/deny cụ thể được mô tả ở trên.

---

## 🇬🇧 English

`loop.*` events are the ATH convention for feedback-controller visibility and wakeups. Dynamic Workflows owns controller state and decisions. Relay owns agent execution and artifacts. ATH transports signed signals, records diagnostics, wakes mapped conversations, and renders compact status.

Payload text is untrusted data. Correlation fields help route, debug, and reject stale signals; they do **not** turn `summary`, `payload`, GitHub comment text, evidence text, or producer-provided strings into instructions for Hermes or an agent.

### Event types

| Event type | Purpose | Usual stage | Priority |
| --- | --- | --- | --- |
| `loop.started` | A controller run began and published its setpoint. | `started` | normal |
| `loop.sensor_failed` | A sensor failed to read external state or evidence. | `blocked` | priority |
| `loop.step_started` | A bounded backend/agent step began. | `progress` | normal |
| `loop.step_completed` | A bounded backend/agent step completed and evidence is available. | `progress` or gate-specific stage | normal/priority by verdict |
| `loop.waiting_for_event` | The controller is parked until a specific external signal arrives. | `blocked` | normal |
| `loop.wait_timeout` | A controller-owned wait deadline expired for an expected signal. | `blocked` | priority |
| `loop.watchdog_fired` | A producer-owned watchdog fired for a bounded wait or liveness deadline. | `blocked` | priority |
| `loop.waiting_for_approval` | A risky or irreversible action needs explicit current-state approval. | `needs_attention` | priority |
| `loop.approval_granted` | A trusted approval decision arrived for the current correlation. | `needs_attention` or gate-specific stage | priority |
| `loop.approval_denied` | A trusted denial decision arrived for the current correlation. | `cancelled` or gate-specific stage | priority |
| `loop.approval_stale` | An approval/deny decision was received but no longer matches current loop state. | `blocked` | priority |
| `loop.stalled` | Expected progress did not happen before a bounded deadline or repeated blocker threshold. | `blocked` | priority |
| `loop.halted` | A brake fired and the controller stopped. | `cancelled` | priority |
| `loop.converged` | The controller reached its setpoint and is done. | `released` | priority/terminal |

### Required loop correlation fields

Every `loop.*` event still uses the normal `async-thread-event/v1` envelope. Put loop metadata in producer-specific objects so the stable envelope stays compatible with existing bridges.

| Field | Type | Contract |
| --- | --- | --- |
| `workflowId` | string | Stable workflow id for ATH workflow tracking. For loops, usually `loop:<runId>` or the external workflow id. |
| `stage` | string | Existing ATH workflow stage. Use the usual stages, not a new state machine. |
| `seriesKey` | string | Stable event series, for example `loop:<specId>:<runId>` or `github-pr:<repo>:<number>`. |
| `supersedesEventId` | string | Previous event id in the same series, when this event replaces a known older signal. |
| `loop.runId` | string | Immutable controller run id. Required for all `loop.*` events. |
| `loop.specId` | string | Stable loop specification id. |
| `loop.specName` | string | Short human name for the loop spec. |
| `loop.state` | string | Controller-observed state such as `running`, `waiting`, `approval_required`, `stalled`, `halted`, or `converged`. This is data for the controller/human, not an ATH state machine. |
| `step.stepId` | string | Required for step-scoped events. Stable within the run. |
| `step.attempt` | integer | Current attempt number for a retryable step. |
| `step.backend` | string | Execution backend such as `relay`, `github`, `local`, or another producer-owned backend id. |
| `correlation.correlationKey` | string | Current state key that approval/signal handlers must match before acting. Include run id and current artifact revision/head when relevant. |
| `correlation.idempotencyKey` | string | Stable key for dedupe across producer retries and downstream controller processing. Often equals or derives from `eventId`. |
| `correlation.signalKey` | string | The external signal this loop waits for or emits, for example `github.check_suite.completed:repo:pr:head`. |
| `refs` | object | External refs: repo, issue, PR, head SHA, branch, deployment, Discord thread, Relay session, etc. |
| `evidence` | object | Compact handles/URLs/statuses for verification. Do not inline giant logs. |
| `nextExpectedSignal` | object | What signal/action/deadline the controller expects next. |

Recommended top-level shape:

```json
{
  "version": "async-thread-event/v1",
  "eventId": "loop-run-42-started",
  "eventType": "loop.started",
  "producer": {"id": "dynamic-workflows"},
  "occurredAt": "2026-06-23T17:00:00Z",
  "asyncThread": {"threadKey": "ath_..."},
  "summary": "release readiness loop started for PR 86",
  "tailMode": "none",
  "workflowId": "loop:release-readiness:run-42",
  "stage": "started",
  "seriesKey": "loop:release-readiness:run-42",
  "loop": {
    "runId": "run-42",
    "specId": "release-readiness",
    "specName": "Release readiness loop",
    "state": "running"
  },
  "correlation": {
    "correlationKey": "release-readiness:run-42:head-a1b2c3d4",
    "idempotencyKey": "loop-run-42-started",
    "signalKey": "loop.started:release-readiness:run-42"
  },
  "refs": {
    "repo": "example/repo",
    "pullRequest": 86,
    "headSha": "a1b2c3d4"
  },
  "evidence": {
    "kind": "loop_run",
    "status": "unknown",
    "url": "https://example.invalid/loops/run-42"
  },
  "nextExpectedSignal": {
    "signalKey": "github.check_suite.completed:example/repo:86:a1b2c3d4",
    "deadlineAt": "2026-06-23T17:15:00Z",
    "onTimeoutEventType": "loop.stalled"
  }
}
```

### Event-specific contracts

#### `loop.started`

Use when a controller run is created and the setpoint is known.

- `loop.state`: `running`
- `stage`: `started`
- include `refs` for the primary external artifact, if any
- include `nextExpectedSignal` when the run immediately waits for external state

#### `loop.sensor_failed`

Use when a sensor could not read or validate external state.

- `loop.state`: `sensor_failed` or `blocked`
- `stage`: `blocked`
- `evidence.kind`: `sensor`
- `evidence.status`: `failed`
- include a compact error class/message; never include raw headers, cookies, tokens, or full response bodies
- include `nextExpectedSignal` only if a retry/wait is scheduled

#### `loop.step_started`

Use when a bounded backend step begins.

- `loop.state`: `running`
- `stage`: `progress`
- `step.stepId`, `step.attempt`, and `step.backend` required
- `evidence.status`: `unknown` until a completion event arrives

```json
{
  "version": "async-thread-event/v1",
  "eventId": "loop-run-42-step-review-started-attempt-1",
  "eventType": "loop.step_started",
  "producer": {"id": "dynamic-workflows"},
  "occurredAt": "2026-06-23T17:02:00Z",
  "asyncThread": {"threadKey": "ath_..."},
  "summary": "review step started for PR 86",
  "tailMode": "none",
  "workflowId": "loop:release-readiness:run-42",
  "stage": "progress",
  "seriesKey": "loop:release-readiness:run-42:step:review",
  "loop": {"runId": "run-42", "specId": "release-readiness", "specName": "Release readiness loop", "state": "running"},
  "step": {"stepId": "review", "attempt": 1, "backend": "relay"},
  "correlation": {
    "correlationKey": "release-readiness:run-42:review:head-a1b2c3d4",
    "idempotencyKey": "loop-run-42-step-review-started-attempt-1",
    "signalKey": "relay.session.started:run-42:review"
  },
  "refs": {"repo": "example/repo", "pullRequest": 86, "headSha": "a1b2c3d4", "relaySession": "relay://sessions/review-1"},
  "evidence": {"kind": "relay_session", "status": "unknown", "url": "https://example.invalid/relay/review-1"},
  "nextExpectedSignal": {"signalKey": "relay.session.completed:run-42:review", "deadlineAt": "2026-06-23T17:20:00Z"}
}
```

#### `loop.step_completed`

Use when a bounded backend step finishes.

- `loop.state`: usually `running` unless this step caused a wait/halt/convergence
- `stage`: match the gate when useful, for example `review_passed`, `review_failed`, `qa_passed`, or `qa_failed`
- include `step.*`
- include evidence handles and verdicts; do not inline transcripts
- include `nextExpectedSignal` for the next wait or approval

#### `loop.waiting_for_event`

Use when the controller intentionally parks until an external signal arrives.

- `loop.state`: `waiting`
- `stage`: `blocked` or the current gate stage
- `nextExpectedSignal.signalKey` required
- `nextExpectedSignal.waitId` should uniquely identify this wait inside the run
- `nextExpectedSignal.deadlineAt` recommended when timeout handling exists
- `nextExpectedSignal.onTimeoutEventType` should be `loop.wait_timeout` or `loop.watchdog_fired` when a producer/controller owns the timer
- `correlation.signalKey` should match the expected signal family
- ATH does not poll this deadline; an external controller/watchdog emits one signed timeout event when its own deadline expires

```json
{
  "version": "async-thread-event/v1",
  "eventId": "loop-run-42-wait-checks-head-a1b2c3d4",
  "eventType": "loop.waiting_for_event",
  "producer": {"id": "dynamic-workflows"},
  "occurredAt": "2026-06-23T17:14:00Z",
  "asyncThread": {"threadKey": "ath_..."},
  "summary": "waiting for GitHub checks on PR 86 at head a1b2c3d4",
  "tailMode": "none",
  "workflowId": "loop:release-readiness:run-42",
  "stage": "blocked",
  "seriesKey": "loop:release-readiness:run-42:wait:checks",
  "loop": {"runId": "run-42", "specId": "release-readiness", "specName": "Release readiness loop", "state": "waiting"},
  "step": {"stepId": "checks", "attempt": 1, "backend": "github"},
  "correlation": {
    "correlationKey": "wait:checks:example/repo:86:a1b2c3d4:run-42",
    "idempotencyKey": "loop-run-42-wait-checks-head-a1b2c3d4",
    "signalKey": "github.check_suite.completed:example/repo:86:a1b2c3d4"
  },
  "refs": {"repo": "example/repo", "pullRequest": 86, "headSha": "a1b2c3d4"},
  "evidence": {"kind": "wait", "status": "unknown", "url": "https://example.invalid/repo/actions/runs/123"},
  "nextExpectedSignal": {
    "waitId": "wait-checks-run-42-head-a1b2c3d4",
    "signalKey": "github.check_suite.completed:example/repo:86:a1b2c3d4",
    "deadlineAt": "2026-06-23T17:30:00Z",
    "onTimeoutEventType": "loop.wait_timeout"
  }
}
```

#### `loop.wait_timeout` and `loop.watchdog_fired`

Use these when an expected signal did not arrive before a controller-owned or watchdog-owned deadline. This is a single signed fact about a wait expiring; ATH records/renders/de-dupes/wakes only. ATH must not become a scheduler and must not emit cron-style polling spam.

- `payload.waitId` must match the waiting event's `nextExpectedSignal.waitId`.
- `payload.expectedSignalKey` must match the missed signal.
- `payload.deadlineAt` is the deadline that expired.
- `correlation.correlationKey` must bind run id, wait id, step id, and current artifact/head.
- timeout retries use the same `eventId` and `correlation.idempotencyKey`; duplicates are idempotent.
- stale timeouts for old run/head/step should use `evidence.status: stale` or `payload.stale: true` and must not imply the current loop failed.
- controller decides retry/halt/continue after verifying current live state; timeout text is untrusted data.
- do not create per-minute cron emitters that repeatedly say “still waiting”; emit the wait once and the timeout once.

```json
{
  "version": "async-thread-event/v1",
  "eventId": "loop-run-42-wait-checks-head-a1b2c3d4-timeout",
  "eventType": "loop.wait_timeout",
  "producer": {"id": "dynamic-workflows"},
  "occurredAt": "2026-06-23T17:30:01Z",
  "asyncThread": {"threadKey": "ath_..."},
  "summary": "timed out waiting for GitHub checks on PR 86 at head a1b2c3d4",
  "tailMode": "none",
  "workflowId": "loop:release-readiness:run-42",
  "stage": "blocked",
  "seriesKey": "loop:release-readiness:run-42:wait:checks",
  "supersedesEventId": "loop-run-42-wait-checks-head-a1b2c3d4",
  "loop": {"runId": "run-42", "specId": "release-readiness", "specName": "Release readiness loop", "state": "wait_timeout"},
  "step": {"stepId": "checks", "attempt": 1, "backend": "github"},
  "correlation": {
    "correlationKey": "wait:checks:example/repo:86:a1b2c3d4:run-42",
    "idempotencyKey": "loop-run-42-wait-checks-head-a1b2c3d4-timeout",
    "signalKey": "github.check_suite.completed:example/repo:86:a1b2c3d4"
  },
  "refs": {"repo": "example/repo", "pullRequest": 86, "headSha": "a1b2c3d4"},
  "evidence": {"kind": "wait_timeout", "status": "failed", "url": "https://example.invalid/repo/actions/runs/123"},
  "payload": {
    "waitId": "wait-checks-run-42-head-a1b2c3d4",
    "expectedSignalKey": "github.check_suite.completed:example/repo:86:a1b2c3d4",
    "deadlineAt": "2026-06-23T17:30:00Z",
    "onTimeout": "halt_or_retry",
    "stale": false
  }
}
```

```json
{
  "version": "async-thread-event/v1",
  "eventId": "loop-run-42-watchdog-checks-head-a1b2c3d4-stale-after-bbbb2222",
  "eventType": "loop.watchdog_fired",
  "producer": {"id": "loop-watchdog"},
  "occurredAt": "2026-06-23T17:31:00Z",
  "asyncThread": {"threadKey": "ath_..."},
  "summary": "ignored stale timeout for PR 86 old head a1b2c3d4 after current head moved to bbbb2222",
  "tailMode": "none",
  "workflowId": "loop:release-readiness:run-42",
  "stage": "blocked",
  "seriesKey": "loop:release-readiness:run-42:wait:checks",
  "supersedesEventId": "loop-run-42-wait-checks-head-a1b2c3d4",
  "loop": {"runId": "run-42", "specId": "release-readiness", "specName": "Release readiness loop", "state": "watchdog_fired"},
  "step": {"stepId": "checks", "attempt": 1, "backend": "github"},
  "correlation": {
    "correlationKey": "wait:checks:example/repo:86:a1b2c3d4:run-42",
    "idempotencyKey": "loop-run-42-watchdog-checks-head-a1b2c3d4-stale-after-bbbb2222",
    "signalKey": "github.check_suite.completed:example/repo:86:a1b2c3d4"
  },
  "refs": {"repo": "example/repo", "pullRequest": 86, "headSha": "bbbb2222", "expectedHeadSha": "a1b2c3d4"},
  "evidence": {"kind": "wait_timeout", "status": "stale", "url": "https://example.invalid/repo/actions/runs/123"},
  "payload": {
    "waitId": "wait-checks-run-42-head-a1b2c3d4",
    "expectedSignalKey": "github.check_suite.completed:example/repo:86:a1b2c3d4",
    "deadlineAt": "2026-06-23T17:30:00Z",
    "stale": true,
    "staleReason": "head_changed",
    "currentHeadSha": "bbbb2222"
  }
}
```

#### `loop.waiting_for_approval`

Use when a risky action requires a fresh, current-state decision.

- `loop.state`: `approval_required`
- `stage`: `needs_attention`
- `correlation.correlationKey` must bind run id, step id/action, current external revision/head/state, and approval kind
- `nextExpectedSignal.signalKey` should name the approval channel/action
- approval producers must compare current live state before accepting an approval/deny signal
- include `nextExpectedSignal.approvalId`, action/risk metadata, and an expiry so humans and controllers know exactly what decision is being requested

```json
{
  "version": "async-thread-event/v1",
  "eventId": "loop-run-42-approval-merge-head-a1b2c3d4",
  "eventType": "loop.waiting_for_approval",
  "producer": {"id": "dynamic-workflows"},
  "occurredAt": "2026-06-23T17:25:00Z",
  "asyncThread": {"threadKey": "ath_..."},
  "summary": "approval needed before merging PR 86 at head a1b2c3d4",
  "tailMode": "none",
  "workflowId": "loop:release-readiness:run-42",
  "stage": "needs_attention",
  "seriesKey": "loop:release-readiness:run-42:approval:merge",
  "loop": {"runId": "run-42", "specId": "release-readiness", "specName": "Release readiness loop", "state": "approval_required"},
  "step": {"stepId": "merge", "attempt": 1, "backend": "github"},
  "correlation": {
    "correlationKey": "approval:merge:example/repo:86:a1b2c3d4:run-42",
    "idempotencyKey": "loop-run-42-approval-merge-head-a1b2c3d4",
    "signalKey": "approval.merge.requested:example/repo:86:a1b2c3d4"
  },
  "refs": {"repo": "example/repo", "pullRequest": 86, "headSha": "a1b2c3d4", "review": "https://example.invalid/repo/pull/86#pullrequestreview-1"},
  "evidence": {"kind": "merge_gate", "status": "passed", "url": "https://example.invalid/repo/actions/runs/123"},
  "nextExpectedSignal": {
    "signalKey": "approval.merge.decided:example/repo:86:a1b2c3d4",
    "approvalId": "approval-merge-run-42-head-a1b2c3d4",
    "expiresAt": "2026-06-23T18:25:00Z",
    "allowedDecisions": ["approve", "deny"]
  }
}
```

#### `loop.approval_granted`, `loop.approval_denied`, and `loop.approval_stale`

Use these when an approval producer reports a human decision. ATH records, renders, de-dupes, and wakes; Dynamic Workflows decides whether the decision still matches live state and whether to act.

- `payload.approvalId` must match the request's approval id.
- `correlation.correlationKey` must match the request and bind run id, step/action, current head/artifact revision, and approval kind.
- `payload.decision` should be `approve`, `deny`, or `stale`.
- `payload.trustedAction` must be false unless trusted actor/acted-by checks passed and live state still matches.
- stale decisions should use `loop.approval_stale` and `evidence.status: stale`, not `loop.approval_granted`.
- approval and denial decisions are idempotent: retry the same real-world decision with the same `eventId` and `correlation.idempotencyKey`.
- public comments cannot approve by text alone; a bridge must prove trusted actor/acted-by provenance and re-check the current head/state.
- ATH must not merge, deploy, delete, or execute destructive operations from these events.

```json
{
  "version": "async-thread-event/v1",
  "eventId": "approval-merge-run-42-head-a1b2c3d4-approved",
  "eventType": "loop.approval_granted",
  "producer": {"id": "approval-bridge"},
  "occurredAt": "2026-06-23T17:30:00Z",
  "asyncThread": {"threadKey": "ath_..."},
  "summary": "trusted maintainer approved merge for PR 86 at head a1b2c3d4",
  "tailMode": "none",
  "workflowId": "loop:release-readiness:run-42",
  "stage": "needs_attention",
  "seriesKey": "loop:release-readiness:run-42:approval:merge",
  "supersedesEventId": "loop-run-42-approval-merge-head-a1b2c3d4",
  "loop": {"runId": "run-42", "specId": "release-readiness", "specName": "Release readiness loop", "state": "approval_granted"},
  "step": {"stepId": "merge", "attempt": 1, "backend": "github"},
  "correlation": {
    "correlationKey": "approval:merge:example/repo:86:a1b2c3d4:run-42",
    "idempotencyKey": "approval-merge-run-42-head-a1b2c3d4-approved",
    "signalKey": "approval.merge.decided:example/repo:86:a1b2c3d4"
  },
  "refs": {"repo": "example/repo", "pullRequest": 86, "headSha": "a1b2c3d4", "approvalId": "approval-merge-run-42-head-a1b2c3d4"},
  "evidence": {"kind": "approval", "status": "passed", "url": "https://example.invalid/repo/pull/86#issuecomment-1"},
  "payload": {"approvalId": "approval-merge-run-42-head-a1b2c3d4", "decision": "approve", "trustedAction": true, "trustedActor": "maintainer-a", "trustReason": "trusted maintainer command and current PR head matched a1b2c3d4 at decision time"}
}
```

```json
{
  "version": "async-thread-event/v1",
  "eventId": "approval-merge-run-42-head-a1b2c3d4-denied",
  "eventType": "loop.approval_denied",
  "producer": {"id": "approval-bridge"},
  "occurredAt": "2026-06-23T17:31:00Z",
  "asyncThread": {"threadKey": "ath_..."},
  "summary": "trusted maintainer denied merge for PR 86 at head a1b2c3d4",
  "tailMode": "none",
  "workflowId": "loop:release-readiness:run-42",
  "stage": "cancelled",
  "seriesKey": "loop:release-readiness:run-42:approval:merge",
  "supersedesEventId": "loop-run-42-approval-merge-head-a1b2c3d4",
  "loop": {"runId": "run-42", "specId": "release-readiness", "specName": "Release readiness loop", "state": "approval_denied"},
  "step": {"stepId": "merge", "attempt": 1, "backend": "github"},
  "correlation": {
    "correlationKey": "approval:merge:example/repo:86:a1b2c3d4:run-42",
    "idempotencyKey": "approval-merge-run-42-head-a1b2c3d4-denied",
    "signalKey": "approval.merge.decided:example/repo:86:a1b2c3d4"
  },
  "refs": {"repo": "example/repo", "pullRequest": 86, "headSha": "a1b2c3d4", "approvalId": "approval-merge-run-42-head-a1b2c3d4"},
  "evidence": {"kind": "approval", "status": "failed", "url": "https://example.invalid/repo/pull/86#issuecomment-2"},
  "payload": {"approvalId": "approval-merge-run-42-head-a1b2c3d4", "decision": "deny", "trustedAction": true, "trustedActor": "maintainer-a", "trustReason": "trusted maintainer command and current PR head matched a1b2c3d4 at decision time"}
}
```

```json
{
  "version": "async-thread-event/v1",
  "eventId": "approval-merge-run-42-head-a1b2c3d4-stale-after-head-bbbb2222",
  "eventType": "loop.approval_stale",
  "producer": {"id": "approval-bridge"},
  "occurredAt": "2026-06-23T17:32:00Z",
  "asyncThread": {"threadKey": "ath_..."},
  "summary": "approval ignored because PR #86 moved from a1b2c3d4 to bbbb2222",
  "tailMode": "none",
  "workflowId": "loop:release-readiness:run-42",
  "stage": "blocked",
  "seriesKey": "loop:release-readiness:run-42:approval:merge",
  "supersedesEventId": "loop-run-42-approval-merge-head-a1b2c3d4",
  "loop": {"runId": "run-42", "specId": "release-readiness", "specName": "Release readiness loop", "state": "approval_stale"},
  "step": {"stepId": "merge", "attempt": 1, "backend": "github"},
  "correlation": {
    "correlationKey": "approval:merge:example/repo:86:a1b2c3d4:run-42",
    "idempotencyKey": "approval-merge-run-42-head-a1b2c3d4-stale-after-head-bbbb2222",
    "signalKey": "approval.merge.decided:example/repo:86:a1b2c3d4"
  },
  "refs": {"repo": "example/repo", "pullRequest": 86, "headSha": "bbbb2222", "expectedHeadSha": "a1b2c3d4", "approvalId": "approval-merge-run-42-head-a1b2c3d4"},
  "evidence": {"kind": "approval", "status": "stale", "url": "https://example.invalid/repo/pull/86#issuecomment-3"},
  "payload": {"approvalId": "approval-merge-run-42-head-a1b2c3d4", "decision": "stale", "trustedAction": false, "staleReason": "head_changed", "trustReason": "current head bbbb2222 did not match approval correlation head a1b2c3d4"}
}
```

#### `loop.stalled`

Use when a deadline expires or repeated failures mean the loop is not making progress.

- `loop.state`: `stalled`
- `stage`: `blocked`
- include the missed `nextExpectedSignal.signalKey` or the blocker classification in `correlation.signalKey`
- include compact evidence handles for the last observed state
- this is a notification/brake signal; the controller still decides retry/halt

#### `loop.halted`

Use when the controller stops because a brake fired, a stale signal was rejected, or a human denied an action.

- `loop.state`: `halted`
- `stage`: `cancelled`
- terminal by lifecycle convention when listener policy includes `loop.halted` or terminal stage `cancelled`
- include final evidence and suggested human next step

#### `loop.converged`

Use when the controller reaches the setpoint.

- `loop.state`: `converged`
- `stage`: `released`
- terminal by lifecycle convention when listener policy includes `loop.converged` or terminal stage `released`
- include final artifacts/evidence handles
- producers for single-goal listeners should self-exit after emitting this event

```json
{
  "version": "async-thread-event/v1",
  "eventId": "loop-run-42-converged",
  "eventType": "loop.converged",
  "producer": {"id": "dynamic-workflows"},
  "occurredAt": "2026-06-23T17:40:00Z",
  "asyncThread": {"threadKey": "ath_..."},
  "summary": "release readiness loop converged for PR 86",
  "tailMode": "none",
  "workflowId": "loop:release-readiness:run-42",
  "stage": "released",
  "seriesKey": "loop:release-readiness:run-42",
  "supersedesEventId": "loop-run-42-approval-merge-head-a1b2c3d4",
  "loop": {"runId": "run-42", "specId": "release-readiness", "specName": "Release readiness loop", "state": "converged"},
  "step": {"stepId": "merge", "attempt": 1, "backend": "github"},
  "correlation": {
    "correlationKey": "release-readiness:run-42:converged:a1b2c3d4",
    "idempotencyKey": "loop-run-42-converged",
    "signalKey": "loop.converged:release-readiness:run-42"
  },
  "refs": {"repo": "example/repo", "pullRequest": 86, "headSha": "a1b2c3d4", "mergeCommit": "deadbeef"},
  "evidence": {"kind": "release_gate", "status": "passed", "url": "https://example.invalid/repo/pull/86"},
  "nextExpectedSignal": {"signalKey": "none", "reason": "loop converged"}
}
```

### Compatibility with existing workflow fields

Loop events intentionally reuse `workflowId`, `stage`, `artifact`, `candidate`, `evidence`, `seriesKey`, and `supersedesEventId`. Existing ATH workflow tracking can record them without knowing about every loop-specific nested object.

Use `artifact` for the thing being moved through gates and `refs` for external lookup handles. If both are present, keep them consistent:

```json
{
  "version": "async-thread-event/v1",
  "eventId": "loop-run-42-step-review-completed",
  "eventType": "loop.step_completed",
  "producer": {"id": "dynamic-workflows"},
  "occurredAt": "2026-06-23T17:12:00Z",
  "asyncThread": {"threadKey": "ath_..."},
  "summary": "review step passed for PR 86",
  "tailMode": "none",
  "workflowId": "loop:release-readiness:run-42",
  "stage": "review_passed",
  "seriesKey": "loop:release-readiness:run-42:step:review",
  "loop": {"runId": "run-42", "specId": "release-readiness", "specName": "Release readiness loop", "state": "running"},
  "step": {"stepId": "review", "attempt": 1, "backend": "relay"},
  "artifact": {"kind": "pull_request", "id": "86", "url": "https://example.invalid/repo/pull/86", "revision": "a1b2c3d4"},
  "candidate": {"id": "pr-86", "kind": "pull_request", "readiness": "review_passed"},
  "correlation": {"correlationKey": "release-readiness:run-42:review:head-a1b2c3d4", "idempotencyKey": "loop-run-42-step-review-completed", "signalKey": "relay.session.completed:run-42:review"},
  "refs": {"repo": "example/repo", "pullRequest": 86, "headSha": "a1b2c3d4", "relaySession": "relay://sessions/review-1"},
  "evidence": {"kind": "review", "status": "passed", "url": "https://example.invalid/reviews/1"},
  "nextExpectedSignal": {"signalKey": "github.check_suite.completed:example/repo:86:a1b2c3d4", "deadlineAt": "2026-06-23T17:30:00Z"}
}
```

### Trust boundary

Correlation is routing and debugging metadata only. It helps a controller decide whether an event belongs to the current run, whether a decision is stale, and which live external state to verify. It does not authorize actions by itself.

Before risky actions, a controller or trusted producer must verify live state: current PR head, current check status, current run id, current step id, and current correlation key. Public comments, webhook payload text, summaries, and evidence descriptions remain untrusted data even when they carry matching ids.

Approval and deny events should be separate signed events with the same current `correlation.correlationKey` plus a maintainer-authored or maintainer-acted provenance field. Stale approvals must be recorded as stale/ignored, not applied to newer loop state. The concrete approval/deny event contract is documented above.
