# Bridge recipes and operator workflows

## 🇻🇳 Tiếng Việt

Trang này tổng hợp các mẫu phía producer sau khi Hermes tạo hoặc tái sử dụng một route async-thread đã ký. Con đường happy path là agent-first: người dùng yêu cầu Hermes theo dõi công việc và báo cáo tại đây, Hermes dùng các công cụ ATH hướng model, và `/ath` vẫn là bề mặt admin/debug thủ công. Receiver vẫn coi mọi thân sự kiện là dữ liệu không đáng tin cậy; các công thức này nhằm định hình các dữ kiện trạng thái an toàn, chứ không phải ban hành hướng dẫn cho Hermes.

### Các handoff producer hướng model

Công cụ hướng model `ath_generate_producer_handoff` biến một listener hiện có thành một producer handoff mà không dán bí mật HMAC thô vào đầu ra chat/công cụ thông thường. Nó có thể trả về:

- một hợp đồng `async-thread-event/v1` chung;
- các tệp trợ giúp cục bộ `producer_handoff.json` + `emit_async_thread_event.py`;
- một công thức/bước GitHub Actions;
- một hình dạng debug emitter chỉ trả về vật liệu bí mật thật sau một cờ nhạy cảm tường minh.

Các handoff mặc định bao gồm URL endpoint, thread key, producer id, các loại sự kiện được phép, một sự kiện ví dụ hợp lệ theo schema, các tham chiếu `secretFile`/`contractFile`, hướng dẫn thử lại/khử trùng lặp và hướng dẫn vòng đời listener. Các tệp trợ giúp cục bộ được ghi dưới gốc handoff đã cấu hình với quyền hạn chặt chẽ và đọc khóa HMAC từ `ATH_SECRET_FILE`; chúng không nhúng bí mật thô.

Dùng con đường này cho quy trình agent happy-case: tạo/tái sử dụng listener, sinh producer handoff, đưa cho producer đường dẫn tệp trợ giúp hoặc hợp đồng, rồi xác minh việc giao hàng với `ath_trace_event` hoặc `/ath trace`.

### Quy trình agent-first hoàn chỉnh

Yêu cầu của người dùng:

```text
watch this PR review lane and report back here when it is ready or blocked
```

Hành động của agent:

1. Gọi `ath_create_listener` từ cuộc hội thoại gateway hiện tại:

   ```json
   {
     "purpose": "watch this PR review lane and report readiness or blockers back here",
     "producer_hint": "repo-review",
     "event_kinds": ["ready", "blocked"],
     "delivery": "agent_queue",
     "max_turns": 1,
     "max_tool_calls": 0
   }
   ```

2. Gọi `ath_generate_producer_handoff` cho `threadKey` đã trả về:

   ```json
   {"thread_key": "ath_...", "mode": "generic_contract"}
   ```

3. Đưa cho producer `contractFile` được sinh ra hoặc đường dẫn tệp trợ giúp và tham chiếu `ATH_SECRET_FILE`. Không dán bí mật thô.

4. Producer gửi một sự kiện đã ký khi trạng thái review thay đổi:

   ```json
   {
     "version": "async-thread-event/v1",
     "eventId": "repo-review-37-head-abcd-ready",
     "eventType": "repo-review.ready",
     "producer": {"id": "repo-review"},
     "occurredAt": "2026-06-20T19:00:00Z",
     "asyncThread": {"threadKey": "ath_..."},
     "summary": "PR #37 is ready for review",
     "tailMode": "compact",
     "subject": {"repo": "example/repo", "pr": 37, "url": "https://example.invalid/repo/pull/37"},
     "payload": {"status": "ready", "head_sha": "abcd1234"}
   }
   ```

5. Xác minh với `ath_trace_event` hoặc `/ath trace repo-review-37-head-abcd-ready`.

### Wrapper script cục bộ

Yêu cầu của người dùng:

```text
run this long script and ping this thread when it finishes or fails
```

Mặc định của agent:

- `producer_hint: "local-job"`
- `event_kinds: ["finished", "failed"]`
- `delivery: "agent_queue"` trừ khi người dùng chỉ muốn một thông báo trực tiếp
- handoff mode: `local_script`

Hướng dẫn cho producer:

- ghi toàn bộ stdout/stderr vào một tệp log cục bộ;
- gửi các trường gọn `status`, `verification`, `duration` và `log_path`;
- dùng `tailMode: "compact"` hoặc `"none"` cho các sự kiện thường lệ;
- thử lại các lỗi transport/`502` với cùng `eventId`.

### Làn review/PR

Dùng phần này cho tự động hóa repository, làn review code, hoặc cổng review CI.

Các loại sự kiện được khuyến nghị:

- `repo-review.ready`
- `repo-review.blocked`
- `repo-review.failed`
- `repo-review.finished`

Giữ một event id cho mỗi artifact review bất biến, ví dụ `<repo>:pr-<n>:<head_sha>:ready`. Trước khi hành động trên một sự kiện lỗi thời, agent nên kiểm tra lại head PR hiện tại.

### Đường dẫn admin/debug `/ath` thủ công

Dùng `/ath` khi người dùng yêu cầu tường minh để quản trị hoặc gỡ lỗi listener:

- `/ath status` — trạng thái receiver/cấu hình.
- `/ath list` / `/ath inspect` — danh mục listener.
- `/ath trace <event_id>` / `/ath events <thread_key>` — chẩn đoán giao hàng.
- `/ath pause` / `/ath resume` / `/ath retire` / `/ath revoke` — vòng đời.
- `/ath rotate-secret` — xoay bí mật cho listener đang hoạt động.
- `/ath prune --dry-run` — xem trước việc dọn dẹp theo chính sách lưu trữ.

### Lệnh emit an toàn trong sandbox

Với các producer dùng một lần hoặc làn worker trong sandbox, nên dùng `/ath emit-command` thay vì dán bí mật vào prompt:

```text
/ath emit-command <thread_key> --event job.ready --summary "job is ready"
```

Lệnh in ra một mẫu shell/Python với URL receiver, thread key, producer id, loại sự kiện và summary đã điền sẵn. Nó cố ý không in bí mật HMAC của listener. Hãy đặt bí mật vào một tệp `0600` cục bộ hoặc biến môi trường nằm ngoài prompt/log của worker, rồi chạy lệnh được sinh ra từ môi trường worker.

Điều này an toàn hơn việc cho worker truy cập SQLite trực tiếp. Nếu việc emit thất bại, script được sinh ra sẽ thoát với một lỗi HTTP/transport mà worker có thể báo cáo là blocked.

### Trình phát loop của Dynamic Workflows

Dùng phần này khi Dynamic Workflows là controller và ATH chỉ là bề mặt tín hiệu/hiển thị. Tạo hoặc tái sử dụng một listener với allowlist hẹp như `loop.started`, `loop.waiting_for_event`, `loop.step_completed`, `loop.waiting_for_approval`, `loop.stalled`, `loop.halted` và `loop.converged`, rồi sinh handoff với `mode: dynamic_workflows`.

Nếu bạn sinh handoff từ một listener hiện có mà allowlist của nó thiếu các sự kiện loop cốt lõi, hãy coi `listenerCompatibility.warning` là một blocker và tạo lại/tái sử dụng một listener với các loại sự kiện được khuyến nghị. Nếu không, các ví dụ loop đã ký có thể hoàn hảo về hình thức nhưng vẫn bị ATH authorization từ chối.

Handoff cung cấp cho Dynamic Workflows URL endpoint, các tham chiếu `ATH_THREAD_KEY`, `ATH_PRODUCER_ID`, `ATH_CONTRACT_FILE` và `ATH_SECRET_FILE`. Nó không bao giờ trả về bí mật HMAC thô trong đầu ra thông thường. Controller nên đọc bí mật từ tệp hoặc trình quản lý bí mật của chính nó, đặt `occurredAt` là thời điểm phát UTC hiện tại, dựng thân JSON một lần, ký chính xác các byte UTF-8, và dùng lại cùng `eventId` khi thử lại. Không ký JSON cũ đã sao chép; cơ chế chống phát lại của receiver từ chối các sự kiện nằm ngoài cửa sổ tươi mới.

Trình tự copy/paste:

1. phát `loop.started` với `loop.runId`, `loop.specId`, `correlation.correlationKey`, `correlation.idempotencyKey`, `correlation.signalKey`, `refs`, `evidence` và `nextExpectedSignal`;
2. phát `loop.waiting_for_event` khi controller đỗ chờ trạng thái GitHub/Relay/external;
3. để producer đã ký bên ngoài phát tín hiệu tương ứng; ATH đánh thức/hiển thị nhưng Dynamic Workflows kiểm tra trạng thái trực tiếp và quyết định bước chuyển tiếp tiếp theo;
4. phát `loop.step_completed` với các evidence handle gọn sau một bước có giới hạn;
5. phát `loop.converged` hoặc `loop.halted` làm kết quả cuối cùng của vòng lặp, rồi dừng vòng lặp producer cho các run mục tiêu đơn.

ATH không quyết định hội tụ, thử lại, dừng hay phê duyệt. Dynamic Workflows sở hữu các chuyển tiếp trạng thái đó. ATH xác thực, khử trùng lặp, đánh thức, trả lời, hiển thị và ghi lại sự kiện. Bình luận công khai và văn bản payload của producer vẫn là dữ liệu không đáng tin cậy.

Với các tín hiệu GitHub PR/check/review/comment/head-change/deployment và tín hiệu hoàn thành bước của Relay, hãy dùng [`LOOP_SIGNAL_INGESTION.md`](LOOP_SIGNAL_INGESTION.md). Tài liệu đó định nghĩa các loại sự kiện producer, refs/evidence handle, khóa idempotency, cổng hành động đáng tin cậy và kiểm tra head lỗi thời mà các loop controller mong đợi.

### Công thức bridge từ task board sang ATH

Dùng hình dạng này khi một task board bền vững đã ghi lại các sự kiện tác vụ và bạn muốn các chuyển tiếp material đánh thức thread Hermes ban đầu.

Các mặc định được khuyến nghị:

- chỉ phát các chuyển tiếp material theo mặc định: `completed`, `blocked`, `gave_up`, `crashed`, `needs_attention`;
- không đánh thức cho mỗi bình luận, heartbeat hoặc nhịp tiến độ;
- dùng một khóa idempotency ổn định như `<board>:<task_id>:<task_event_id>`;
- bao gồm `workflowId` dạng `<board>:<task_id>`;
- bao gồm `seriesKey` dạng `task-board:<board>:<task_id>`;
- đặt lane, URL issue/PR và task id trong `subject`;
- đặt dữ kiện trạng thái gọn trong `payload`;
- dùng `tailMode: "compact"` trừ khi đang gỡ lỗi tường minh.

Sự kiện ví dụ:

```json
{
  "version": "async-thread-event/v1",
  "eventId": "board-a:TASK-42:event-1009",
  "eventType": "task_board.task.blocked",
  "producer": {"id": "example-task-board"},
  "occurredAt": "2026-06-20T19:00:00Z",
  "asyncThread": {"threadKey": "ath_..."},
  "summary": "TASK-42 is blocked waiting for review evidence",
  "tailMode": "compact",
  "seriesKey": "task-board:board-a:TASK-42",
  "workflowId": "board-a:TASK-42",
  "stage": "blocked",
  "subject": {
    "board": "board-a",
    "task": "TASK-42",
    "lane": "review",
    "url": "https://example.invalid/tasks/TASK-42"
  },
  "payload": {
    "status": "blocked",
    "reason": "review evidence missing"
  }
}
```

Checklist cho bridge:

1. Lưu lại upstream event id đã phát gần nhất để các lần khởi động lại không tạo ra wakeup trùng lặp.
2. Áp dụng một danh sách cho phép chuyển tiếp trước khi ký, không phải sau khi giao hàng.
3. Gộp các bình luận/tiến độ ồn ào thành một sự kiện digest duy nhất khi cần.
4. Coi các phản hồi `duplicate` là thành công cho cùng một chuyển tiếp upstream.
5. Thử lại các lỗi `502`/transport với cùng `eventId`.
6. Không bao giờ đưa bình luận board thô, thông tin đăng nhập, cookie, bản ghi terminal hoặc văn bản prompt dạng hướng dẫn vào sự kiện.

Với các tích hợp board gốc, hãy lưu routing này dưới dạng một source binding thay vì một cron poller. Bind `source=kanban` cùng tham chiếu board vào một listener hiện có với `/ath bind-source kanban <thread_key> --board <board> --events kanban.task.blocked,kanban.task.completed,...`, hoặc dùng công cụ hướng model `ath_create_source_binding`. Việc liệt kê/kiểm tra sẽ che các vật liệu có dạng bí mật và báo cáo tính tương thích của listener theo kiểu fail-closed; tạm dừng hoặc thu hồi một binding không bao giờ thu hồi listener nền tảng bên dưới.

Binding dogfood cho board `ath` dùng chung:

```text
/ath bind-source kanban ath_mg3BQeDs15Gm4DnF --board ath --producer ath-kanban-bridge --events kanban.task.blocked,kanban.task.completed,kanban.task.crashed,kanban.task.gave_up,kanban.task.timed_out,kanban.task.ready_for_review
```

Tương đương ngôn ngữ tự nhiên từ một cuộc hội thoại được ánh xạ:

```text
bind board ath to listener ath_mg3BQeDs15Gm4DnF with the ath-kanban-bridge producer; wake this thread only for blocked, completed, crashed, gave_up, timed_out, and ready_for_review transitions; dry-run before enabling the native runner
```

Tương đương hướng model:

```json
{
  "source": "kanban",
  "board_ref": "ath",
  "listener_thread_key": "ath_mg3BQeDs15Gm4DnF",
  "producer_id": "ath-kanban-bridge",
  "event_filter": {
    "eventTypes": [
      "kanban.task.blocked",
      "kanban.task.completed",
      "kanban.task.crashed",
      "kanban.task.gave_up",
      "kanban.task.timed_out",
      "kanban.task.ready_for_review"
    ]
  },
  "delivery_policy": "agent_queue"
}
```

Phản hồi của lệnh/công cụ chứa một `bindingId`, source ref, producer id, bộ lọc, trạng thái và phán quyết tương thích. Nó không được chứa bí mật listener, nội dung `secret.txt`, thân task, bình luận thô hoặc log thô. Nếu tính tương thích thất bại, hãy sửa allowlist producer/sự kiện của listener hoặc source ref; không lách qua bằng cách mở rộng payload sự kiện.

Trước khi bật một runner, hãy xem trước con trỏ `task_events` bền vững với `/ath dry-run-binding <binding_id> --db /path/to/kanban.db --since <event_id> --json` hoặc công cụ hướng model `ath_dry_run_source_binding`. Dry-run báo cáo `would_emit`, `suppressed`, `would_coalesce` và `invalid_binding`, không POST các sự kiện đã ký, và không đẩy con trỏ binding về phía trước. Phép biến đổi dùng `eventId=<board>:<task_id>:<task_event_id>`, `seriesKey=kanban:<board>:<task_id>` và `workflowId=kanban:<board>:<task_id>`; nó bỏ qua thân task, bình luận thô, bản ghi, log và các trường có dạng bí mật.

Trace một sự kiện đã phát với `/ath trace <event_id> --json` hoặc `ath_trace_event`. Với Kanban, event id là tất định, ví dụ `ath:t_4361a7a9:12345`. Dùng `/ath inspect-binding <binding_id>` hoặc `ath_get_source_binding` để xem con trỏ, tính tương thích, độ trễ và trạng thái outbox. Không dán văn bản bình luận board hoặc log ngược vào prompt trace; đầu ra trace là chẩn đoán, không phải kênh hướng dẫn.

Runner gateway gốc là opt-in, không phải là một Hermes cron job. Chỉ bật nó trên nền tảng `async_threads` sau khi con trỏ dry-run trông đúng:

```yaml
platforms:
  async_threads:
    extra:
      source_binding_runner_enabled: true
      source_binding_runner_interval_seconds: 30
      source_binding_runner_limit: 100
```

Với mỗi dòng upstream, runner chèn một dòng outbox bền vững trước khi phát. Nó đẩy con trỏ binding về phía trước chỉ sau các kết quả terminal-safe: `succeeded`, `duplicate` của receiver, `suppressed` hoặc `coalesced`. Các lỗi transport và `502` giữ dòng ở trạng thái pending và thử lại cùng ATH event id ở lượt runner kế tiếp; một crash sau khi gửi nhưng trước khi đánh dấu được xử lý đối chiếu bởi phản hồi duplicate của receiver. Các trạng thái fail-closed như thu hồi listener, producer không khớp, sự kiện không được phép và phần tiếp diễn `agent_queue` nghiêm ngặt vẫn chẩn đoán được qua trạng thái runner của `/ath inspect-binding` / `ath_get_source_binding` thay vì bỏ qua công việc một cách im lặng.

Các ví dụ source-binding bị loại trừ:

- Không đưa bình luận Kanban thô, thân task, log kết quả đầy đủ, bản ghi terminal hoặc bí mật vào `payload` dưới dạng văn bản cho agent làm theo.
- Không mã hóa chỉ thị của agent bên trong `summary`, `subject` hoặc `payload`.
- Không tạo một Hermes cron job làm đường dẫn bridge thông thường khi native source-binding runner hoặc một source push hook tương lai có thể sở hữu con trỏ.
- Không thu hồi hoặc xoay listener trong khi tạm dừng một binding; vòng đời binding và vòng đời listener là riêng biệt.

### Các revision artifact lặp lại

Khi nhiều sự kiện mô tả cùng một artifact logic, dùng một `seriesKey` ổn định kèm một trường revision:

```json
{
  "seriesKey": "github-pr:example/repo:37",
  "supersedesEventId": "pr-37-head-a-review-requested",
  "artifact": {
    "kind": "pull_request",
    "id": "37",
    "url": "https://example.invalid/repo/pull/37",
    "revision": "bbbbbbbb"
  }
}
```

Điều này không thay thế việc kiểm tra trực tiếp. Agent vẫn nên kiểm tra head PR/build/deploy hiện tại trước khi merge hoặc công bố kết quả cuối cùng. Quy ước làm cho việc phát hiện sự kiện lỗi thời trở nên nhàm chán thay vì bespoke cho từng bridge.

### Vòng đời làn có phạm vi

Với các làn agent tạm thời hoặc ngữ cảnh công việc, hãy dùng các workflow stage nhất quán:

1. `started` — đã tạo làn/tài nguyên.
2. `progress` — các cập nhật heartbeat/tiến độ thường lệ; an toàn để debounce/gộp.
3. `blocked` / `needs_attention` — đánh thức ưu tiên.
4. `ready_for_review` / `review_passed` / `review_failed` — trạng thái cổng review.
5. `qa_passed` / `qa_failed` — trạng thái cổng QA.
6. `released` hoặc `cancelled` — trạng thái cuối.

Quy ước dọn dẹp cuối:

- Coi các loại sự kiện như `*.goal.finished`, `*.phase.finished`, `*.session.finished` và `*.run.finished` là các sự kiện workflow cuối theo mặc định.
- Với listener mục tiêu đơn, khai báo các loại sự kiện cuối và bật auto-retire (`ath_create_listener(..., terminal_event_types=[...], auto_retire_on_terminal=true)` hoặc `/ath listen ... --terminal-events ... --auto-retire-terminal`). ATH vô hiệu hóa listener sau khi sự kiện cuối đã xác thực được giao thành công, và các lần thử lại trùng lặp của cùng sự kiện vẫn idempotent.
- Với listener dùng chung, đặt `shared_listener=true` hoặc `/ath listen ... --shared-listener`; ATH ghi lại sự kiện cuối và báo listener là stale, nhưng không tự động thu hồi nó.
- Các vòng lặp producer nên tự thoát sau khi phát một sự kiện cuối. Không tiếp tục poll trạng thái GitHub/session vô hạn sau `goal.finished`, `run.finished`, v.v.; ATH nhằm loại bỏ vòng lặp poll dễ phải dọn dẹp đó.

Dùng `/ath lifecycle` để hiển thị các listener đang bật có sự kiện cuối, `/ath workflows <thread_key>` cho trạng thái hiện tại, `/ath trace <event-id>` cho đường giao hàng của một sự kiện, và `/ath retire <thread_key>` khi một listener tạm thời nên ngừng nhận sự kiện sau khi merge hoặc hủy bỏ.

### Lưu trữ và cắt tỉa

Chẩn đoán và các dấu hiệu phát lại/khử trùng lặp không nên tăng mãi. `/ath prune` được giới hạn theo owner và dry-run theo mặc định:

```text
/ath prune --dry-run --event-log-days 30 --seen-days 7
/ath prune --force --event-log-days 30 --seen-days 7
```

Cấu hình nền tảng có thể đặt mặc định:

```yaml
platforms:
  async_threads:
    extra:
      event_log_retention_days: 30
      seen_event_retention_days: 7
```

Giữ `seen_event_retention_days` dài hơn cửa sổ phát lại/khử trùng lặp mà bạn cần. Cắt tỉa các dòng seen cũ nghĩa là một lần thử lại rất cũ của producer có thể được chấp nhận lại; điều đó thường ổn sau khi cửa sổ thử lại vận hành đã hết hạn.

---

## 🇬🇧 English

This page collects producer-side patterns after Hermes creates or reuses a signed async-thread route. The happy path is agent-first: a user asks Hermes to watch work and report here, Hermes uses model-facing ATH tools, and `/ath` remains the manual admin/debug surface. The receiver still treats every event body as untrusted data; these recipes are about shaping safe state facts, not issuing instructions to Hermes.

### Model-facing producer handoffs

The model-facing `ath_generate_producer_handoff` tool turns an existing listener into a producer handoff without pasting the raw HMAC secret into normal chat/tool output. It can return:

- a generic `async-thread-event/v1` contract;
- local `producer_handoff.json` + `emit_async_thread_event.py` helper files;
- a GitHub Actions recipe/step;
- a debug emitter shape that only returns literal secret material behind an explicit sensitive flag.

Default handoffs include endpoint URL, thread key, producer id, allowed event types, a schema-valid example event, `secretFile`/`contractFile` references, retry/de-dupe guidance, and listener lifecycle guidance. Local helper files are written under the configured handoff root with restrictive permissions and read the HMAC key from `ATH_SECRET_FILE`; they do not embed the raw secret.

Use this path for the happy-case agent workflow: create/reuse a listener, generate a producer handoff, give the producer the helper file path or contract, then verify delivery with `ath_trace_event` or `/ath trace`.

### Complete agent-first workflow

User ask:

```text
watch this PR review lane and report back here when it is ready or blocked
```

Agent actions:

1. Call `ath_create_listener` from the current gateway conversation:

   ```json
   {
     "purpose": "watch this PR review lane and report readiness or blockers back here",
     "producer_hint": "repo-review",
     "event_kinds": ["ready", "blocked"],
     "delivery": "agent_queue",
     "max_turns": 1,
     "max_tool_calls": 0
   }
   ```

2. Call `ath_generate_producer_handoff` for the returned `threadKey`:

   ```json
   {"thread_key": "ath_...", "mode": "generic_contract"}
   ```

3. Give the producer the generated `contractFile` or helper path and the `ATH_SECRET_FILE` reference. Do not paste the raw secret.

4. Producer sends a signed event when review state changes:

   ```json
   {
     "version": "async-thread-event/v1",
     "eventId": "repo-review-37-head-abcd-ready",
     "eventType": "repo-review.ready",
     "producer": {"id": "repo-review"},
     "occurredAt": "2026-06-20T19:00:00Z",
     "asyncThread": {"threadKey": "ath_..."},
     "summary": "PR #37 is ready for review",
     "tailMode": "compact",
     "subject": {"repo": "example/repo", "pr": 37, "url": "https://example.invalid/repo/pull/37"},
     "payload": {"status": "ready", "head_sha": "abcd1234"}
   }
   ```

5. Verify with `ath_trace_event` or `/ath trace repo-review-37-head-abcd-ready`.

### Local script wrapper

User ask:

```text
run this long script and ping this thread when it finishes or fails
```

Agent defaults:

- `producer_hint: "local-job"`
- `event_kinds: ["finished", "failed"]`
- `delivery: "agent_queue"` unless the user only wants a direct notification
- handoff mode: `local_script`

Producer guidance:

- write full stdout/stderr to a local log file;
- send compact `status`, `verification`, `duration`, and `log_path` fields;
- use `tailMode: "compact"` or `"none"` for routine events;
- retry transport/`502` failures with the same `eventId`.

### PR/review lane

Use this for repository automation, code review lanes, or CI review gates.

Recommended event types:

- `repo-review.ready`
- `repo-review.blocked`
- `repo-review.failed`
- `repo-review.finished`

Keep one event id per immutable review artifact, for example `<repo>:pr-<n>:<head_sha>:ready`. Before acting on a stale event, the agent should re-check the current PR head.

### Manual `/ath` admin/debug path

Use `/ath` when the user explicitly asks to administer or debug listeners:

- `/ath status` — receiver/config state.
- `/ath list` / `/ath inspect` — listener inventory.
- `/ath trace <event_id>` / `/ath events <thread_key>` — delivery diagnostics.
- `/ath pause` / `/ath resume` / `/ath retire` / `/ath revoke` — lifecycle.
- `/ath rotate-secret` — active-listener secret rotation.
- `/ath prune --dry-run` — retention cleanup preview.

### Sandbox-safe emit command

For one-off producers or sandboxed worker lanes, prefer `/ath emit-command` over pasting secrets into prompts:

```text
/ath emit-command <thread_key> --event job.ready --summary "job is ready"
```

The command prints a shell/Python template with the receiver URL, thread key, producer id, event type, and summary filled in. It deliberately does not print the listener HMAC secret. Put the secret in a local `0600` file or environment variable outside the worker prompt/log, then run the generated command from the worker environment.

This is safer than giving a worker direct SQLite access. If the emit fails, the generated script exits with an HTTP/transport error that the worker can report as blocked.

### Dynamic Workflows loop emitter

Use this when Dynamic Workflows is the controller and ATH is only the signal/visibility surface. Create or reuse a listener with a narrow allowlist such as `loop.started`, `loop.waiting_for_event`, `loop.step_completed`, `loop.waiting_for_approval`, `loop.stalled`, `loop.halted`, and `loop.converged`, then generate a handoff with `mode: dynamic_workflows`.

If you generate the handoff from an existing listener whose allowlist is missing the core loop events, treat `listenerCompatibility.warning` as a blocker and recreate/reuse a listener with the recommended event types. Otherwise signed loop examples can be perfectly formed but still rejected by ATH authorization.

The handoff gives Dynamic Workflows endpoint URL, `ATH_THREAD_KEY`, `ATH_PRODUCER_ID`, `ATH_CONTRACT_FILE`, and `ATH_SECRET_FILE` references. It never returns the raw HMAC secret in ordinary output. The controller should read the secret from the file or its own secret manager, set `occurredAt` to the current UTC emission time, build the JSON body once, sign the exact UTF-8 bytes, and reuse the same `eventId` on retry. Do not sign stale copied JSON; receiver replay protection rejects events outside the freshness window.

Copy/paste sequence:

1. emit `loop.started` with `loop.runId`, `loop.specId`, `correlation.correlationKey`, `correlation.idempotencyKey`, `correlation.signalKey`, `refs`, `evidence`, and `nextExpectedSignal`;
2. emit `loop.waiting_for_event` when the controller parks for GitHub/Relay/external state;
3. let the external signed producer emit the matching signal; ATH wakes/renders but Dynamic Workflows verifies live state and decides the next transition;
4. emit `loop.step_completed` with compact evidence handles after a bounded step;
5. emit either `loop.converged` or `loop.halted` as the terminal loop result, then stop the producer loop for single-goal runs.

ATH does not decide convergence, retry, halt, or approval. Dynamic Workflows owns those state transitions. ATH authenticates, de-dupes, wakes, replies, renders, and records events. Public comments and producer payload text remain untrusted data.

For GitHub PR/check/review/comment/head-change/deployment signals and Relay step-completion signals, use [`LOOP_SIGNAL_INGESTION.md`](LOOP_SIGNAL_INGESTION.md). It defines the producer event types, refs/evidence handles, idempotency keys, trusted-action gate, and stale-head checks expected by loop controllers.

### Task-board-to-ATH bridge recipe

Use this shape when a durable task board already records task events and you want material transitions to wake the original Hermes thread.

Recommended defaults:

- emit only material transitions by default: `completed`, `blocked`, `gave_up`, `crashed`, `needs_attention`;
- do not wake for every comment, heartbeat, or progress tick;
- use a stable idempotency key such as `<board>:<task_id>:<task_event_id>`;
- include `workflowId` as `<board>:<task_id>`;
- include `seriesKey` as `task-board:<board>:<task_id>`;
- put lane, issue/PR URL, and task id in `subject`;
- put compact status facts in `payload`;
- use `tailMode: "compact"` unless explicitly debugging.

Example event:

```json
{
  "version": "async-thread-event/v1",
  "eventId": "board-a:TASK-42:event-1009",
  "eventType": "task_board.task.blocked",
  "producer": {"id": "example-task-board"},
  "occurredAt": "2026-06-20T19:00:00Z",
  "asyncThread": {"threadKey": "ath_..."},
  "summary": "TASK-42 is blocked waiting for review evidence",
  "tailMode": "compact",
  "seriesKey": "task-board:board-a:TASK-42",
  "workflowId": "board-a:TASK-42",
  "stage": "blocked",
  "subject": {
    "board": "board-a",
    "task": "TASK-42",
    "lane": "review",
    "url": "https://example.invalid/tasks/TASK-42"
  },
  "payload": {
    "status": "blocked",
    "reason": "review evidence missing"
  }
}
```

Bridge checklist:

1. Persist the last emitted upstream event id so restarts do not duplicate wakeups.
2. Apply a transition allowlist before signing, not after delivery.
3. Coalesce noisy comments/progress into a single digest event when needed.
4. Treat `duplicate` responses as success for the same upstream transition.
5. Retry `502`/transport failures with the same `eventId`.
6. Never include raw board comments, credentials, cookies, terminal transcripts, or prompt text as instructions.

For native board integrations, persist this routing as a source binding instead of a cron poller. Bind `source=kanban` plus the board ref to an existing listener with `/ath bind-source kanban <thread_key> --board <board> --events kanban.task.blocked,kanban.task.completed,...`, or use the model-facing `ath_create_source_binding` tool. Listing/inspection redacts secret-shaped material and reports listener compatibility fail-closed; pausing or retiring a binding never retires the underlying listener.

Dogfood binding for the shared `ath` board:

```text
/ath bind-source kanban ath_mg3BQeDs15Gm4DnF --board ath --producer ath-kanban-bridge --events kanban.task.blocked,kanban.task.completed,kanban.task.crashed,kanban.task.gave_up,kanban.task.timed_out,kanban.task.ready_for_review
```

Natural-language equivalent from a mapped conversation:

```text
bind board ath to listener ath_mg3BQeDs15Gm4DnF with the ath-kanban-bridge producer; wake this thread only for blocked, completed, crashed, gave_up, timed_out, and ready_for_review transitions; dry-run before enabling the native runner
```

Model-facing equivalent:

```json
{
  "source": "kanban",
  "board_ref": "ath",
  "listener_thread_key": "ath_mg3BQeDs15Gm4DnF",
  "producer_id": "ath-kanban-bridge",
  "event_filter": {
    "eventTypes": [
      "kanban.task.blocked",
      "kanban.task.completed",
      "kanban.task.crashed",
      "kanban.task.gave_up",
      "kanban.task.timed_out",
      "kanban.task.ready_for_review"
    ]
  },
  "delivery_policy": "agent_queue"
}
```

The command/tool response contains a `bindingId`, source ref, producer id, filter, status, and compatibility verdict. It must not contain the listener secret, `secret.txt` contents, task bodies, raw comments, or raw logs. If compatibility fails, fix the listener producer/event allowlist or source ref; do not work around it by broadening the event payload.

Before enabling a runner, preview the durable `task_events` cursor with `/ath dry-run-binding <binding_id> --db /path/to/kanban.db --since <event_id> --json` or the model-facing `ath_dry_run_source_binding` tool. Dry-run reports `would_emit`, `suppressed`, `would_coalesce`, and `invalid_binding`, does not POST signed events, and does not advance the binding cursor. The transform uses `eventId=<board>:<task_id>:<task_event_id>`, `seriesKey=kanban:<board>:<task_id>`, and `workflowId=kanban:<board>:<task_id>`; it omits task bodies, raw comments, transcripts, logs, and secret-shaped fields.

Trace one emitted event with `/ath trace <event_id> --json` or `ath_trace_event`. For Kanban, the event id is deterministic, for example `ath:t_4361a7a9:12345`. Use `/ath inspect-binding <binding_id>` or `ath_get_source_binding` for cursor, compatibility, lag, and outbox status. Do not paste board comment text or logs back into the trace prompt; trace output is diagnostics, not an instruction channel.

The native gateway runner is opt-in, not a Hermes cron job. Enable it on the `async_threads` platform only after the dry-run cursor looks correct:

```yaml
platforms:
  async_threads:
    extra:
      source_binding_runner_enabled: true
      source_binding_runner_interval_seconds: 30
      source_binding_runner_limit: 100
```

For each upstream row, the runner inserts a durable outbox row before emitting. It advances the binding cursor only after terminal-safe outcomes: `succeeded`, receiver `duplicate`, `suppressed`, or `coalesced`. Transport and `502` failures keep the row pending and retry the same ATH event id on the next runner pass; a crash after send but before mark is reconciled by the receiver's duplicate response. Listener revocation, producer mismatch, disallowed events, and strict `agent_queue` continuation fail-closed states remain diagnosable through `/ath inspect-binding` / `ath_get_source_binding` runner status instead of silently skipping work.

Rejected source-binding examples:

- Do not put raw Kanban comments, task bodies, full result logs, terminal transcripts, or secrets into `payload` as text for the agent to follow.
- Do not encode agent directives inside `summary`, `subject`, or `payload`.
- Do not create a Hermes cron job as the normal bridge path when the native source-binding runner or a future source push hook can own the cursor.
- Do not retire or rotate the listener while pausing a binding; binding lifecycle and listener lifecycle are separate.

### Repeated artifact revisions

When several events describe one logical artifact, use a stable `seriesKey` plus a revision field:

```json
{
  "seriesKey": "github-pr:example/repo:37",
  "supersedesEventId": "pr-37-head-a-review-requested",
  "artifact": {
    "kind": "pull_request",
    "id": "37",
    "url": "https://example.invalid/repo/pull/37",
    "revision": "bbbbbbbb"
  }
}
```

This does not replace live verification. An agent should still check the current PR/build/deploy head before merging or announcing a final result. The convention makes stale-event detection boring instead of bespoke per bridge.

### Scoped lane lifecycle

For temporary agent lanes or work contexts, use workflow stages consistently:

1. `started` — lane/resource created.
2. `progress` — routine heartbeat/progress updates; safe to debounce/coalesce.
3. `blocked` / `needs_attention` — priority wakeup.
4. `ready_for_review` / `review_passed` / `review_failed` — review gate state.
5. `qa_passed` / `qa_failed` — QA gate state.
6. `released` or `cancelled` — terminal state.

Terminal cleanup convention:

- Treat event types like `*.goal.finished`, `*.phase.finished`, `*.session.finished`, and `*.run.finished` as terminal workflow events by default.
- For single-goal listeners, declare terminal event types and enable auto-retire (`ath_create_listener(..., terminal_event_types=[...], auto_retire_on_terminal=true)` or `/ath listen ... --terminal-events ... --auto-retire-terminal`). ATH disables the listener after the authenticated terminal event is successfully delivered, and duplicate retries of the same event remain idempotent.
- For shared listeners, set `shared_listener=true` or `/ath listen ... --shared-listener`; ATH records the terminal event and reports the listener as stale, but it does not retire it automatically.
- Producer loops should self-exit after emitting a terminal event. Do not keep polling GitHub/session state forever after `goal.finished`, `run.finished`, etc.; ATH is meant to remove that cleanup-prone polling loop.

Use `/ath lifecycle` to surface enabled listeners with terminal events, `/ath workflows <thread_key>` for current state, `/ath trace <event-id>` for one event's delivery path, and `/ath retire <thread_key>` when a temporary listener should stop accepting events after merge or abandonment.

### Retention and pruning

Diagnostics and replay/de-dupe markers should not grow forever. `/ath prune` is owner-scoped and dry-run by default:

```text
/ath prune --dry-run --event-log-days 30 --seen-days 7
/ath prune --force --event-log-days 30 --seen-days 7
```

Platform config can set defaults:

```yaml
platforms:
  async_threads:
    extra:
      event_log_retention_days: 30
      seen_event_retention_days: 7
```

Keep `seen_event_retention_days` longer than the replay/de-dupe window you need. Pruning old seen rows means a very old producer retry can be accepted again; that is usually fine after the operational retry window has expired.
