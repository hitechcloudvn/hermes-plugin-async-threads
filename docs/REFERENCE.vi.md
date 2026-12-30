# Tài liệu tham khảo Hermes Async Threads

[English](REFERENCE.md) · **Tiếng Việt**

Tài liệu chi tiết. Phần giới thiệu ngắn nằm ở [README](../README.vi.md).

## Giới thiệu

> Các callback đã ký do agent tạo ra cho các hội thoại gateway hiện có của Hermes, không cần cron polling.

`hermes-plugin-async-threads` cho phép agent của Hermes tạo một tuyến callback bền vững cho chính hội thoại mà nó đang tham gia, chuyển cho producer một tham chiếu contract/secret-file an toàn, và sau đó đánh thức lại đúng hội thoại đã ánh xạ khi một sự kiện đã ký đến. Receiver xác thực producer, từ chối các sự kiện cũ hoặc trùng lặp, tìm async-thread handle, rồi hoặc đăng một thông báo trực tiếp hoặc xếp một agent continuation với metadata policy tường minh.

Trải nghiệm công khai mặc định là **agent-first**: người dùng hỏi một cách tự nhiên, agent gọi `ath_create_listener` và `ath_generate_producer_handoff`, còn lệnh `/ath` vẫn là đường dự phòng cho admin/debug. Hermes core hiện tại chưa cung cấp hard cap cục bộ theo plugin cho từng continuation của gateway, vì vậy các yêu cầu hard-bound nghiêm ngặt nên chọn chế độ fail-closed cho đến khi lõi Hermes hỗ trợ.

## Trạng thái hiện tại

Kho lưu trữ này là một MVP. Nó hữu ích, nhưng không phải lời hứa rằng mọi runtime Hermes đều có thể được tiếp tục từ mọi producer ngay bây giờ.

| Bề mặt | Trạng thái |
| --- | --- |
| Phiên gateway Discord | Đường dispatch được unit-test cộng với dogfood source-binding Kanban trực tiếp trong một profile gateway |
| Phiên gateway Telegram | Helper metadata được kiểm cho định tuyến DM/topic; smoke gateway trực tiếp còn chờ |
| Phiên gateway Slack | Thread metadata kiểu generic được kiểm; smoke gateway trực tiếp còn chờ |
| Adapter gateway khác | Hướng dự kiến, chưa xác minh |
| CLI | Chỉ có trợ lý producer; không có UX listener `listen here` |
| Hermes Desktop/API server | Chưa xác minh |
| Định tuyến đa gateway hoặc đa profile | MVP không hỗ trợ; receiver giả định adapter đích được kết nối trong cùng tiến trình/profile gateway |

Các khoản kỹ thuật đã biết được theo dõi trong hàng issue công khai trên GitHub.

## Plugin giải quyết vấn đề gì?

Hermes đã có thể chạy trong các hội thoại gateway, và các job theo lịch có thể gửi kết quả về nơi khởi tạo. Cách giải quyết vòng vèo cho công việc bên ngoài chạy dài là một watcher hoặc cron job poll đi poll lại cho đến khi có thay đổi.

Async threads đảo ngược điều đó. Agent thiết lập tuyến một lần, producer chỉ phát một sự kiện đã ký khi có điều gì đó đáng kể xảy ra, và Hermes đánh thức hội thoại đã ánh xạ.

Phù hợp tốt với:

- job CI hoặc deploy báo cáo hoàn tất;
- script cục bộ chạy dài hoặc agent nền;
- tự động hóa GitHub hoặc kho lưu trữ;
- cảnh báo tự động hóa gia đình;
- các hệ thống workflow/control-plane cần thông báo hoặc tiếp tục một hội thoại Hermes mà không phải học API của nền tảng chat.

## Bắt đầu từ đây

- [`docs/QUICKSTART.md`](QUICKSTART.md): cài đặt/cấu hình plugin và chạy demo đã ký theo hướng agent-first.
- [`examples/kanban-source-binding/README.md`](../examples/kanban-source-binding/README.md): gắn một bảng Kanban vào listener hiện có, dry-run, bật native runner, và truy vết phân phối mà không cần cron.
- [`skills/async-thread-agent-tools/SKILL.md`](../skills/async-thread-agent-tools/SKILL.md): hướng dẫn tái sử dụng cho các agent Hermes dùng công cụ ATH.
- [`docs/EVENT_CONTRACT.md`](EVENT_CONTRACT.md): hợp đồng `async-thread-event/v1` dành cho producer và JSON Schema.
- [`docs/BRIDGE_RECIPES.md`](BRIDGE_RECIPES.md): các công thức job cục bộ, lane repo/review, source binding Kanban, chẩn đoán dry-run/runner, emit-command, lifecycle, trace và prune.
- [`docs/LOOP_EVENTS.md`](LOOP_EVENTS.md), [`docs/LOOP_SIGNAL_INGESTION.md`](LOOP_SIGNAL_INGESTION.md) và [`docs/LOOP_SCENARIO_HARNESS.md`](LOOP_SCENARIO_HARNESS.md) - hình dạng sự kiện feedback-controller, công thức ingestion tín hiệu, và kịch bản loop chạy được trong CI.

## Tính năng

Các tính năng triển khai hiện tại:

- sổ đăng ký async-thread SQLite cục bộ theo plugin;
- các công cụ cho mô hình để tạo listener, kiểm tra, kết thúc, truy vết và sinh producer handoff;
- lệnh gateway `/ath listen/list/inspect/status/events/trace/workflows/emit-command/rotate-secret/lifecycle/prune/pause/resume/retire/revoke` cho admin/debug thủ công;
- receiver của gateway platform `async_threads`;
- endpoint HTTP `async-thread-event/v1` đã ký;
- khử trùng lặp theo producer/event id;
- đánh thức phiên nhàn rỗi và hành vi xếp hàng cho phiên đang hoạt động;
- chẩn đoán dispatch bảo vệ quyền riêng tư;
- acknowledgement `agent_queue` tùy chọn;
- hiển thị sự kiện chạy dài dạng compact với `tailMode: none | compact | debug`;
- debounce/coalescing tùy chọn cho các cập nhật cùng thread thông thường;
- theo dõi workflow-stage/candidate/evidence kiểu generic với gate policy tuần tự hoặc song song;
- chính sách lifecycle sự kiện terminal: cảnh báo listener đang bật bị cũ hoặc tự động kết thúc listener một mục tiêu sau khi phân phối terminal thành công;
- sổ đăng ký source-binding không phụ thuộc producer, công cụ kiểm tra, dry-run transform `task_events` của bảng, và native runner được gating bằng config với chẩn đoán outbox/cursor bền vững để gắn bảng workflow bên ngoài vào listener hiện có mà không cần cron của Hermes hay chuyển hướng listener;
- helper adapter finalizer của Dynamic Workflows để đăng handler dọn dẹp `ath.listener.retire` mà không ghép lõi Dynamic Workflows vào nội bộ ATH;
- metadata policy continuation `agent_queue` tường minh, với chế độ fail-closed khi cần hard bound từ lõi Hermes;
- script trợ lý producer cho các sự kiện lane nền dạng compact;
- sinh producer handoff cho mô hình cho contract generic, file emitter cục bộ, công thức GitHub Actions, và emitter debug tường minh;
- kịch bản công cụ agent tổng hợp có thể benchmark cho lane review PR, job dài cục bộ, producer bên ngoài, và workflow debug/admin;
- hợp đồng sự kiện `loop.*`, công thức ingestion tín hiệu, quy ước approval/timeout/watchdog, và harness kịch bản loop end-to-end chạy được trong CI cho các vòng lặp feedback-controller.

Hạn chế đã biết:

- MVP cục bộ theo gateway: dispatch giả định adapter của nền tảng đích được kết nối trong cùng tiến trình/profile gateway.
- Định tuyến ngoài Discord có độ phủ unit-test cho metadata gửi dùng chung, metadata DM/topic của Telegram, và metadata thread kiểu generic của Slack; smoke gateway trực tiếp vẫn còn chờ.
- Phân phối trực tiếp, acknowledgement và thông báo lệnh dùng chung một helper metadata gửi tập trung, nhưng helper đó vẫn gói một hàm private của gateway Hermes cho đến khi [stable continuation API](design/STABLE_CONTINUATION_API.md) xuất hiện.
- Xếp hàng phiên đang hoạt động hiện phụ thuộc vào nội bộ gateway/adapter của Hermes; spike continuation API chỉ ra phần cần bổ sung ở lõi để bỏ phụ thuộc đó.
- CLI và Hermes Desktop chưa thể tạo listener từ “here”; tạo listener cần một cuộc trò chuyện gateway đang mở, và các ngữ cảnh không có source sẽ fail closed.

## Cài đặt

1. Yêu cầu: [Hermes Agent](https://hermes-agent.nousresearch.com) ở chế độ gateway, Python 3.11+, và `aiohttp` trong môi trường runtime của Hermes.
2. Clone hoặc sao chép kho lưu trữ này vào thư mục plugin của profile Hermes đang hoạt động để thư mục plugin chứa cả `plugin.yaml` và `__init__.py` gốc:
   ```bash
   git clone https://github.com/hitechcloudvn/hermes-plugin-async-threads.git ~/.hermes/plugins/hermes-plugin-async-threads
   ```
3. Bật plugin và platform adapter trong cấu hình profile (xem mục Cấu hình bên dưới).
4. Khởi động lại tiến trình gateway của Hermes. Plugin được nạp khi gateway khởi động.
5. Kiểm tra receiver có thể truy cập được:
   ```bash
   curl -fsS http://127.0.0.1:8765/async-threads/v1/health
   ```
   Dạng phản hồi mong đợi:
   ```json
   {"ok": true, "platform": "async_threads"}
   ```

Dự án cũng khai báo entry point `hermes_agent.plugins` cho các bản cài đặt đóng gói, nhưng cài từ source checkout/sao chép là cách tường minh nhất cho đến khi có gói được xuất bản.

## Cấu hình

Bật plugin và receiver trong cấu hình profile của Hermes:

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

Các khóa bổ sung trong `platforms.async_threads.extra`:

- `source_binding_runner_enabled`: bật native runner cho source binding (tắt theo mặc định; runner không phải là cron job của Hermes);
- `event_log_retention_days`, `seen_event_retention_days` - thời gian giữ hàng event-log và marker de-dupe cho `/ath prune`;
- cách hiển thị sự kiện chạy dài được chọn bằng `tailMode: none | compact | debug` trên từng policy.

## Sử dụng

### Cách luồng agent-first hoạt động

![Infographic showing the agent-first ATH workflow: user ask, model-facing tools, safe producer handoff, signed event validation, registry policy routing, and same conversation delivery](assets/baoyu-async-thread-flow.png)

Sơ đồ trên cố tình giới hạn trong MVP hiện tại: dispatch cục bộ theo gateway, các đường dispatch được kiểm bằng test adapter giả, và payload producer được đóng khung là dữ liệu không đáng tin.

1. Người dùng yêu cầu Hermes từ một hội thoại gateway hiện có theo dõi hoặc báo cáo công việc chạy dài.
2. Hermes dùng các công cụ ATH dành cho mô hình để tạo hoặc tái sử dụng một listener và sinh producer handoff an toàn.
3. Plugin lưu một `threadKey` bền vững, `SessionSource` của Hermes đã bắt, phạm vi producer/event được phép, policy, và một bí mật HMAC theo handle.
4. Producer nhận các đường dẫn/contract như `contract.json`, file helper, và `ATH_SECRET_FILE`; đầu ra bình thường không lộ bí mật HMAC thô.
5. Producer gửi JSON `async-thread-event/v1` đến `POST /async-threads/v1/events` và ký đúng phần thân yêu cầu.
6. Receiver kiểm tra mốc thời gian, phạm vi tuyến, HMAC, và trạng thái khử trùng lặp.
7. Policy chọn hoặc phân phối trực tiếp hoặc metadata continuation `agent_queue`, và sự kiện được hiển thị trở lại trong cùng hội thoại gateway đã ánh xạ.
8. Tóm tắt, chủ đề và payload của sự kiện được hiển thị như dữ liệu không đáng tin trước khi vào phiên agent.

### Ví dụ nhanh

Yêu cầu người dùng thường gặp:

```text
watch this demo job and report back here when it finishes
```

Đường agent mong đợi:

1. gọi `ath_create_listener` cho hội thoại hiện tại;
2. gọi `ath_generate_producer_handoff` cho producer;
3. đưa cho producer các đường dẫn `ATH_SECRET_FILE`/contract, không phải bí mật thô;
4. kiểm chứng sự kiện đã ký bằng `ath_trace_event` hoặc `/ath trace`.

Lệnh thủ công `/ath listen` vẫn sẵn sàng cho người dùng nâng cao và gỡ lỗi, nhưng đây không phải đường dẫn bắt đầu chính.

### Dogfood source-binding Kanban, không cần cron

Source binding nối một nguồn sự kiện bên ngoài vào listener hiện có. Kanban là source dogfood đầu tiên: plugin đọc `task_events` bền vững, lọc các chuyển tiếp quan trọng, biến mỗi hàng thành một `async-thread-event/v1` compact đã ký, và chỉ tiến con trỏ binding sau khi xử lý terminal-safe. Đây là đường dẫn dự kiến cho các wakeup bảng công việc; một cron poller im lặng chỉ là phương án dự phòng khẩn cấp khi native runner hoặc push hook tương lai không chạy được trong môi trường mục tiêu.

Đường dẫn ngôn ngữ tự nhiên từ hội thoại sở hữu listener:

```text
bind Kanban board ath to async-thread listener ath_mg3BQeDs15Gm4DnF for blocked, completed, crashed, gave_up, timed_out, and ready_for_review task transitions; show a dry-run before enabling the runner
```

Các công cụ dự kiến được gọi:

1. gọi `ath_create_source_binding` với `source: "kanban"`, `board_ref: "ath"`, `listener_thread_key: "ath_mg3BQeDs15Gm4DnF"`, `producer_id: "ath-kanban-bridge"`, và một `event_filter` allowlist cho `kanban.task.blocked`, `kanban.task.completed`, `kanban.task.crashed`, `kanban.task.gave_up`, `kanban.task.timed_out`, và `kanban.task.ready_for_review`;
2. gọi `ath_dry_run_source_binding` với id binding và đường dẫn DB bảng để xem trước `would_emit`, `suppressed`, `would_coalesce`, `invalid_binding`, và con trỏ sẽ tiến;
3. kiểm tra bằng `ath_get_source_binding` và truy vết từng lần phát bằng `ath_trace_event` sau khi runner được bật.

Tương đương admin/debug thủ công:

```text
/ath bind-source kanban ath_mg3BQeDs15Gm4DnF --board ath --producer ath-kanban-bridge --events kanban.task.blocked,kanban.task.completed,kanban.task.crashed,kanban.task.gave_up,kanban.task.timed_out,kanban.task.ready_for_review
/ath dry-run-binding <binding_id> --db /absolute/path/to/kanban.db --json
/ath inspect-binding <binding_id>
/ath trace <event_id> --json
```

Lệnh binding trả về id binding và trạng thái tương thích; không in hay lộ bí mật HMAC của listener. Dry-run không bao giờ gửi sự kiện và không bao giờ tiến con trỏ. Runner được bật riêng trong `platforms.async_threads.extra.source_binding_runner_enabled`; nó không phải là cron job của Hermes.

Phong bì sự kiện tối giản, khớp [hợp đồng `async-thread-event/v1`](EVENT_CONTRACT.md):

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

Ký đúng phần thân JSON của yêu cầu bằng:

```text
X-Hermes-Signature-256: sha256=<hmac_sha256_hex(body, secret)>
```

### Mô hình bảo mật

- Producer phải xác thực bằng bí mật HMAC-SHA256 theo từng handle.
- Sự kiện kèm mốc thời gian và bị từ chối ngoài cửa sổ replay.
- Sự kiện được khử trùng lặp theo producer/event id.
- Producer bị giới hạn theo handle listener và loại sự kiện được phép tùy chọn.
- Văn bản payload là dữ liệu, không phải hướng dẫn của người dùng.
- Log/transcript thô không nên đặt trong payload sự kiện; dùng trạng thái compact và đường dẫn log.
- MVP lưu bí mật HMAC theo handle trong SQLite cục bộ của plugin vì receiver cần kiểm tra sự kiện đến.
- Tạo listener ghi `secret.txt` và `contract.json` dành cho producer dưới thư mục dữ liệu profile của Hermes với quyền hạn chế ở nơi được hỗ trợ; đầu ra lệnh/công cụ hiển thị đường dẫn, không phải bí mật thô.

Xem [`docs/SECURITY.md`](SECURITY.md) để biết thêm chi tiết.

### Adapter finalizer của Dynamic Workflows

Dynamic Workflows sở hữu hợp đồng resource/finalizer không phụ thuộc backend. ATH sở hữu hành động dọn dẹp listener cụ thể. Dùng `async_threads.finalizers` để đăng handler ATH vào một `ResourceFinalizerRegistry` của Dynamic Workflows:

```python
from async_threads.finalizers import register_ath_finalizers
from hermes_workflows import ResourceFinalizerRegistry

finalizers = ResourceFinalizerRegistry()
register_ath_finalizers(finalizers, registry=async_thread_registry, secret_root=secret_root)
```

Hành động đã đăng là `ath.listener.retire`. Nó kỳ vọng handle tài nguyên workflow chứa `threadKey` hoặc `thread_key`, tắt listener qua sổ đăng ký ATH, gỡ các artefact bí mật dành cho producer, và trả về bằng chứng có giới hạn mà không có bí mật HMAC thô. Adapter idempotent với listener đã kết thúc hoặc không tồn tại và có thể tùy chọn ép khớp `owner_user_id`.

## Vòng đời thread

1. **Tạo listener**: một `threadKey` bền vững được sinh cùng `SessionSource` của Hermes đã bắt, phạm vi producer/event, policy, chủ sở hữu, và bí mật HMAC theo handle; các artefact dành cho producer (`secret.txt`, `contract.json`) được ghi dưới thư mục dữ liệu profile của Hermes.
2. **Chuyển giao producer**: agent đưa cho producer các đường dẫn/contract (`contractFile`, `ATH_SECRET_FILE`, file helper), không in bí mật thô.
3. **Tiếp nhận sự kiện đã ký**: producer POST `async-thread-event/v1` đã ký; receiver kiểm tra HMAC, mốc thời gian/cửa sổ replay, phạm vi tuyến, và khử trùng lặp theo producer/event id.
4. **Phân phối theo policy**: policy chọn phân phối trực tiếp (direct) hoặc continuation `agent_queue` với metadata policy tường minh; dữ liệu payload được hiển thị như dữ liệu không đáng tin trong phiên agent.
5. **Chính sách lifecycle sự kiện terminal**: cảnh báo listener đang bật bị cũ, hoặc tự động kết thúc listener một mục tiêu sau khi phân phối terminal thành công.
6. **Vận hành ngày 2**: `/ath rotate-secret` để xoay bí mật handle đang hoạt động, `/ath pause`/`resume`, `/ath retire`/`revoke`, và `/ath prune` để dọn hàng event-log và marker replay/de-dupe theo phạm vi chủ sở hữu.

## Kiểm thử

Kho lưu trữ này là plugin của Hermes, không phải bot độc lập. Test cần các module gateway của Hermes. Harness test cục bộ tự dò một bản checkout Hermes cạnh bên hoặc trong profile khi có; đặt `HERMES_AGENT_PATH=/path/to/hermes-agent` nếu cần.

```bash
uv run pytest -q
```

## Giấy phép

MIT, xem [`LICENSE`](../LICENSE).
