<div align="center">

# hermes-plugin-async-threads

**Event-driven async thread continuation for Hermes gateway sessions**

**Tiếp tục thread bất đồng bộ theo sự kiện cho các phiên gateway của Hermes**

[![CI](https://github.com/hitechcloudvn/hermes-plugin-async-threads/actions/workflows/ci.yml/badge.svg)](https://github.com/hitechcloudvn/hermes-plugin-async-threads/actions/workflows/ci.yml)
[![Release](https://github.com/hitechcloudvn/hermes-plugin-async-threads/actions/workflows/release.yml/badge.svg)](https://github.com/hitechcloudvn/hermes-plugin-async-threads/actions/workflows/release.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Made in Vietnam](https://img.shields.io/badge/Made%20in-Vietnam-DA251D?style=flat-square)](https://hitechcloud.vn)

**Tiếng Việt** | **English**

[GitHub](https://github.com/hitechcloudvn/hermes-plugin-async-threads) · [GitLab](https://gitlab.com/hitechcloudvn/hermes-plugin-async-threads)

</div>

![Async Threads banner showing signed events routed through Hermes back to one mapped conversation](docs/assets/async-threads-banner.png)

---

## 🇻🇳 Tiếng Việt

### Giới thiệu

> Các callback đã ký do agent tạo ra cho các hội thoại gateway hiện có của Hermes, không cần cron polling.

`hermes-plugin-async-threads` cho phép agent của Hermes tạo một tuyến callback bền vững cho chính hội thoại mà nó đang tham gia, chuyển cho producer một tham chiếu contract/secret-file an toàn, và sau đó đánh thức lại đúng hội thoại đã ánh xạ khi một sự kiện đã ký đến. Receiver xác thực producer, từ chối các sự kiện cũ hoặc trùng lặp, giải quyết async-thread handle, rồi hoặc đăng một thông báo trực tiếp hoặc xếp một agent continuation với metadata policy tường minh.

Trải nghiệm công khai mặc định là **agent-first**: người dùng hỏi một cách tự nhiên, agent gọi `ath_create_listener` và `ath_generate_producer_handoff`, còn lệnh `/ath` vẫn là lối thoát admin/debug. Hermes core hiện tại chưa cung cấp hard cap cục bộ theo plugin cho từng continuation gateway tổng hợp, vì vậy các yêu cầu hard-bound nghiêm ngặt nên chọn chế độ fail-closed cho đến khi seam lõi đó tồn tại.

### Trạng thái hiện tại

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

### Vấn đề nào được giải quyết?

Hermes đã có thể chạy trong các hội thoại gateway, và các job theo lịch có thể gửi kết quả về nơi khởi tạo. Cách giải quyết vòng vèo cho công việc bên ngoài chạy dài là một watcher hoặc cron job poll đi poll lại cho đến khi có thay đổi.

Async threads đảo ngược điều đó. Agent thiết lập tuyến một lần, producer chỉ phát một sự kiện đã ký khi có điều gì đó đáng kể xảy ra, và Hermes đánh thức hội thoại đã ánh xạ.

Phù hợp tốt với:

- job CI hoặc deploy báo cáo hoàn tất;
- script cục bộ chạy dài hoặc agent nền;
- tự động hóa GitHub hoặc kho lưu trữ;
- cảnh báo tự động hóa gia đình;
- các hệ thống workflow/control-plane cần thông báo hoặc tiếp tục một hội thoại Hermes mà không phải học API của nền tảng chat.

### Bắt đầu từ đây

- [`docs/QUICKSTART.md`](docs/QUICKSTART.md) — cài đặt/cấu hình plugin và chạy demo đã ký theo hướng agent-first.
- [`examples/kanban-source-binding/README.md`](examples/kanban-source-binding/README.md) — gắn một bảng Kanban vào listener hiện có, dry-run, bật native runner, và truy vết phân phối mà không cần cron.
- [`skills/async-thread-agent-tools/SKILL.md`](skills/async-thread-agent-tools/SKILL.md) — hướng dẫn tái sử dụng cho các agent Hermes dùng công cụ ATH.
- [`docs/EVENT_CONTRACT.md`](docs/EVENT_CONTRACT.md) — hợp đồng `async-thread-event/v1` hướng producer và JSON Schema.
- [`docs/BRIDGE_RECIPES.md`](docs/BRIDGE_RECIPES.md) — các công thức job cục bộ, lane repo/review, source binding Kanban, chẩn đoán dry-run/runner, emit-command, lifecycle, trace và prune.
- [`docs/LOOP_EVENTS.md`](docs/LOOP_EVENTS.md), [`docs/LOOP_SIGNAL_INGESTION.md`](docs/LOOP_SIGNAL_INGESTION.md) và [`docs/LOOP_SCENARIO_HARNESS.md`](docs/LOOP_SCENARIO_HARNESS.md) — hình dạng sự kiện feedback-controller, công thức ingestion tín hiệu, và kịch bản loop chạy được trong CI.

### Tính năng

Các tính năng triển khai hiện tại:

- sổ đăng ký async-thread SQLite cục bộ theo plugin;
- các công cụ hướng model để tạo listener, kiểm tra, nghỉ hưu, truy vết và sinh producer handoff;
- lệnh gateway `/ath listen/list/inspect/status/events/trace/workflows/emit-command/rotate-secret/lifecycle/prune/pause/resume/retire/revoke` cho admin/debug thủ công;
- receiver của gateway platform `async_threads`;
- endpoint HTTP `async-thread-event/v1` đã ký;
- khử trùng lặp theo producer/event id;
- đánh thức phiên nhàn rỗi và hành vi xếp hàng cho phiên đang hoạt động;
- chẩn đoán dispatch bảo vệ quyền riêng tư;
- acknowledgement `agent_queue` tùy chọn;
- hiển thị sự kiện chạy dài dạng compact với `tailMode: none | compact | debug`;
- debounce/coalescing tùy chọn cho các cập nhật cùng thread thông thường;
- theo dõi workflow-stage/candidate/evidence kiểu generic với gate policy tuần tự/t song song;
- chính sách lifecycle sự kiện terminal: cảnh báo listener đang bật bị cũ hoặc tự động nghỉ hưu listener một-mục-tiêu sau khi phân phối terminal thành công;
- sổ đăng ký source-binding không phụ thuộc producer, công cụ kiểm tra, dry-run transform `task_events` của bảng, và native runner được gating bằng config với chẩn đoán outbox/cursor bền vững để gắn bảng workflow bên ngoài vào listener hiện có mà không cần cron của Hermes hay chuyển hướng listener;
- helper adapter finalizer của Dynamic Workflows để đăng handler dọn dẹp `ath.listener.retire` mà không ghép lõi Dynamic Workflows vào nội bộ ATH;
- metadata policy continuation `agent_queue` tường minh, với chế độ fail-closed khi cần hard bound từ lõi Hermes;
- script trợ lý producer cho các sự kiện lane nền dạng compact;
- sinh producer handoff hướng model cho contract generic, file emitter cục bộ, công thức GitHub Actions, và emitter debug tường minh;
- kịch bản công cụ agent tổng hợp có thể benchmark cho lane review PR, job dài cục bộ, producer bên ngoài, và workflow debug/admin;
- hợp đồng sự kiện `loop.*`, công thức ingestion tín hiệu, quy ước approval/timeout/watchdog, và harness kịch bản loop end-to-end chạy được trong CI cho các vòng lặp feedback-controller.

Hạn chế đã biết:

- MVP cục bộ theo gateway: dispatch giả định adapter của nền tảng đích được kết nối trong cùng tiến trình/profile gateway.
- Định tuyến ngoài Discord có độ phủ unit-test cho metadata gửi dùng chung, metadata DM/topic của Telegram, và metadata thread kiểu generic của Slack; smoke gateway trực tiếp vẫn còn chờ.
- Phân phối trực tiếp, acknowledgement và thông báo lệnh dùng chung một helper metadata gửi tập trung, nhưng helper đó vẫn gói một hàm private của gateway Hermes cho đến khi [stable continuation API](docs/design/STABLE_CONTINUATION_API.md) xuất hiện.
- Xếp hàng phiên đang hoạt động hiện phụ thuộc vào nội bộ gateway/adapter của Hermes; spike continuation API chỉ ra seam lõi nhỏ nhất để gỡ ghép nối đó.
- CLI và Hermes Desktop chưa thể tạo listener từ “here”; tạo listener cần một nguồn gốc gateway đang sống, và các ngữ cảnh không có source sẽ fail closed.

### Cài đặt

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

### Cấu hình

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

- `source_binding_runner_enabled` — bật native runner cho source binding (tắt theo mặc định; runner không phải là cron job của Hermes);
- `event_log_retention_days`, `seen_event_retention_days` — thời gian giữ hàng event-log và marker de-dupe cho `/ath prune`;
- cách hiển thị sự kiện chạy dài được chọn bằng `tailMode: none | compact | debug` trên từng policy.

### Sử dụng

#### Cách luồng agent-first hoạt động

![Infographic showing the agent-first ATH workflow: user ask, model-facing tools, safe producer handoff, signed event validation, registry policy routing, and same conversation delivery](docs/assets/baoyu-async-thread-flow.png)

Sơ đồ trên cố tình giới hạn trong MVP hiện tại: dispatch cục bộ theo gateway, các đường dispatch được kiểm bằng test adapter giả, và payload producer được đóng khung là dữ liệu không đáng tin.

1. Người dùng yêu cầu Hermes từ một hội thoại gateway hiện có theo dõi hoặc báo cáo công việc chạy dài.
2. Hermes dùng các công cụ ATH hướng model để tạo hoặc tái sử dụng một listener và sinh producer handoff an toàn.
3. Plugin lưu một `threadKey` bền vững, `SessionSource` của Hermes đã bắt, phạm vi producer/event được phép, policy, và một bí mật HMAC theo handle.
4. Producer nhận các đường dẫn/contract như `contract.json`, file helper, và `ATH_SECRET_FILE`; đầu ra bình thường không lộ bí mật HMAC thô.
5. Producer gửi JSON `async-thread-event/v1` đến `POST /async-threads/v1/events` và ký đúng phần thân yêu cầu.
6. Receiver kiểm tra mốc thời gian, phạm vi tuyến, HMAC, và trạng thái khử trùng lặp.
7. Policy chọn hoặc phân phối trực tiếp hoặc metadata continuation `agent_queue`, và sự kiện được hiển thị trở lại trong cùng hội thoại gateway đã ánh xạ.
8. Tóm tắt, chủ đề và payload của sự kiện được hiển thị như dữ liệu không đáng tin trước khi vào phiên agent.

#### Ví dụ nhanh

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

#### Dogfood source-binding Kanban, không cần cron

Source binding nối một luồng sự kiện thượng nguồn vào listener hiện có. Kanban là source dogfood đầu tiên: plugin đọc `task_events` bền vững, lọc các chuyển tiếp quan trọng, biến mỗi hàng thành một `async-thread-event/v1` compact đã ký, và chỉ tiến con trỏ binding sau khi xử lý terminal-safe. Đây là đường dẫn dự kiến cho các wakeup bảng công việc; một cron poller im lặng chỉ là phương án dự phòng khẩn cấp khi native runner hoặc push hook tương lai không chạy được trong môi trường mục tiêu.

Đường dẫn ngôn ngữ tự nhiên từ hội thoại sở hữu listener:

```text
bind Kanban board ath to async-thread listener ath_mg3BQeDs15Gm4DnF for blocked, completed, crashed, gave_up, timed_out, and ready_for_review task transitions; show a dry-run before enabling the runner
```

Đường công cụ hướng model mong đợi:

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

Lệnh binding trả về id binding và trạng độ tương thích; không in hay lộ bí mật HMAC của listener. Dry-run không bao giờ gửi sự kiện và không bao giờ tiến con trỏ. Runner được bật riêng trong `platforms.async_threads.extra.source_binding_runner_enabled`; nó không phải là cron job của Hermes.

Phong bì sự kiện tối giản, khớp [hợp đồng `async-thread-event/v1`](docs/EVENT_CONTRACT.md):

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

#### Mô hình bảo mật

- Producer phải xác thực bằng bí mật HMAC-SHA256 theo từng handle.
- Sự kiện kèm mốc thời gian và bị từ chối ngoài cửa sổ replay.
- Sự kiện được khử trùng lặp theo producer/event id.
- Producer bị giới hạn theo handle listener và loại sự kiện được phép tùy chọn.
- Văn bản payload là dữ liệu, không phải hướng dẫn của người dùng.
- Log/transcript thô không nên đặt trong payload sự kiện; dùng trạng thái compact và đường dẫn log.
- MVP lưu bí mật HMAC theo handle trong SQLite cục bộ của plugin vì receiver cần kiểm tra sự kiện đến.
- Tạo listener ghi `secret.txt` và `contract.json` hướng producer dưới thư mục dữ liệu profile của Hermes với quyền hạn chế ở nơi được hỗ trợ; đầu ra lệnh/công cụ hiển thị đường dẫn, không phải bí mật thô.

Xem [`docs/SECURITY.md`](docs/SECURITY.md) để biết thêm chi tiết.

#### Adapter finalizer của Dynamic Workflows

Dynamic Workflows sở hữu hợp đồng resource/finalizer không phụ thuộc backend. ATH sở hữu hành động dọn dẹp listener cụ thể. Dùng `async_threads.finalizers` để đăng handler ATH vào một `ResourceFinalizerRegistry` của Dynamic Workflows:

```python
from async_threads.finalizers import register_ath_finalizers
from hermes_workflows import ResourceFinalizerRegistry

finalizers = ResourceFinalizerRegistry()
register_ath_finalizers(finalizers, registry=async_thread_registry, secret_root=secret_root)
```

Hành động đã đăng là `ath.listener.retire`. Nó kỳ vọng handle tài nguyên workflow chứa `threadKey` hoặc `thread_key`, tắt listener qua sổ đăng ký ATH, gỡ các artefact bí mật hướng producer, và trả về bằng chứng có giới hạn mà không có bí mật HMAC thô. Adapter idempotent với listener đã nghỉ hưu hoặc không tồn tại và có thể tùy chọn ép khớp `owner_user_id`.

### Vòng đời thread

1. **Tạo listener** — một `threadKey` bền vững được sinh cùng `SessionSource` của Hermes đã bắt, phạm vi producer/event, policy, chủ sở hữu, và bí mật HMAC theo handle; các artefact hướng producer (`secret.txt`, `contract.json`) được ghi dưới thư mục dữ liệu profile của Hermes.
2. **Chuyển giao producer** — agent đưa cho producer các đường dẫn/contract (`contractFile`, `ATH_SECRET_FILE`, file helper), không in bí mật thô.
3. **Tiếp nhận sự kiện đã ký** — producer POST `async-thread-event/v1` đã ký; receiver kiểm tra HMAC, mốc thời gian/cửa sổ replay, phạm vi tuyến, và khử trùng lặp theo producer/event id.
4. **Phân phối theo policy** — policy chọn phân phối trực tiếp (direct) hoặc continuation `agent_queue` với metadata policy tường minh; dữ liệu payload được hiển thị như dữ liệu không đáng tin trong phiên agent.
5. **Chính sách lifecycle sự kiện terminal** — cảnh báo listener đang bật bị cũ, hoặc tự động nghỉ hưu listener một-mục-tiêu sau khi phân phối terminal thành công.
6. **Vận hành ngày 2** — `/ath rotate-secret` để xoay bí mật handle đang hoạt động, `/ath pause`/`resume`, `/ath retire`/`revoke`, và `/ath prune` để dọn hàng event-log và marker replay/de-dupe theo phạm vi chủ sở hữu.

### Kiểm thử

Kho lưu trữ này là plugin của Hermes, không phải bot độc lập. Test cần các module gateway của Hermes. Harness test cục bộ tự dò một bản checkout Hermes cạnh bên hoặc trong profile khi có; đặt `HERMES_AGENT_PATH=/path/to/hermes-agent` nếu cần.

```bash
uv run pytest -q
```

### Giấy phép

MIT — xem [`LICENSE`](LICENSE).

---

## 🇬🇧 English

### Overview

> Agent-created signed callbacks for existing Hermes gateway conversations, without cron polling.

`hermes-plugin-async-threads` lets a Hermes agent create a durable callback route for the conversation it is already in, hand a producer a safe contract/secret-file reference, and later wake that same mapped conversation when a signed event arrives. The receiver authenticates the producer, rejects stale or duplicate events, resolves the async-thread handle, and either posts a direct notification or queues an agent continuation with explicit policy metadata.

The default public UX is **agent-first**: users ask naturally, agents call `ath_create_listener` and `ath_generate_producer_handoff`, and `/ath` commands remain the admin/debug escape hatch. Current Hermes core does not expose plugin-local hard caps for individual synthetic gateway continuations, so strict hard-bound requirements should opt into fail-closed mode until that core seam exists.

#### Current status

This repository is an MVP. It is useful, but it is not a blanket promise that every Hermes runtime can be resumed from every producer yet.

| Surface | Status |
| --- | --- |
| Discord gateway sessions | Unit-tested dispatch path plus live Kanban source-binding dogfood in a gateway profile |
| Telegram gateway sessions | Metadata helper covered for DM/topic routing; live gateway smoke pending |
| Slack gateway sessions | Generic thread metadata covered; live gateway smoke pending |
| Other gateway adapters | Intended, unverified |
| CLI | Producer helper only; no `listen here` listener UX |
| Hermes Desktop/API server | Unverified |
| Multi-gateway or multi-profile routing | Unsupported in the MVP; receiver assumes the target adapter is connected in the same gateway process/profile |

Known technical debt is tracked in the public GitHub issue queue.

#### What problem does this solve?

Hermes can already run in gateway conversations, and scheduled jobs can deliver back to an origin. The awkward workaround for long-running external work is a watcher or cron job that repeatedly polls until something changes.

Async threads invert that. The agent sets up a route once, the producer emits a signed event only when something meaningful happens, and Hermes wakes the mapped conversation.

Good fits:

- CI or deploy jobs reporting completion;
- long-running local scripts or background agents;
- GitHub or repository automation;
- home automation alerts;
- workflow/control-plane systems that should notify or resume a Hermes conversation without learning chat-platform APIs.

#### Start here

- [`docs/QUICKSTART.md`](docs/QUICKSTART.md) — install/configure the plugin and run an agent-first signed demo.
- [`examples/kanban-source-binding/README.md`](examples/kanban-source-binding/README.md) — bind a Kanban board to an existing listener, dry-run, enable the native runner, and trace delivery without cron.
- [`skills/async-thread-agent-tools/SKILL.md`](skills/async-thread-agent-tools/SKILL.md) — reusable guidance for Hermes agents using ATH tools.
- [`docs/EVENT_CONTRACT.md`](docs/EVENT_CONTRACT.md) — producer-facing `async-thread-event/v1` contract and JSON Schema.
- [`docs/BRIDGE_RECIPES.md`](docs/BRIDGE_RECIPES.md) — local jobs, repo/review lanes, Kanban source bindings, dry-run/runner diagnostics, emit-command, lifecycle, trace, and prune recipes.
- [`docs/LOOP_EVENTS.md`](docs/LOOP_EVENTS.md), [`docs/LOOP_SIGNAL_INGESTION.md`](docs/LOOP_SIGNAL_INGESTION.md), and [`docs/LOOP_SCENARIO_HARNESS.md`](docs/LOOP_SCENARIO_HARNESS.md) — feedback-controller event shapes, signal-ingestion recipes, and CI-runnable loop scenarios.

### Features

Current implementation features:

- plugin-local SQLite async-thread registry;
- model-facing tools for listener creation, inspection, retirement, tracing, and producer handoff generation;
- `/ath listen/list/inspect/status/events/trace/workflows/emit-command/rotate-secret/lifecycle/prune/pause/resume/retire/revoke` gateway commands for manual admin/debug;
- `async_threads` gateway platform receiver;
- signed `async-thread-event/v1` HTTP endpoint;
- de-dupe by producer/event id;
- idle-session wake and active-session queue behavior;
- privacy-safe dispatch diagnostics;
- opt-in `agent_queue` acknowledgements;
- compact long-running event rendering with `tailMode: none | compact | debug`;
- optional debounce/coalescing for routine same-thread updates;
- generic workflow-stage/candidate/evidence tracking with serial/parallel gate policy;
- terminal-event lifecycle policy for warning on stale enabled listeners or auto-retiring single-goal listeners after successful terminal delivery;
- producer-agnostic source-binding registry, inspection tools, board `task_events` dry-run transforms, and a config-gated native runner with durable outbox/cursor diagnostics for binding external workflow boards to existing listeners without Hermes cron or listener retargeting;
- Dynamic Workflows finalizer adapter helpers for registering `ath.listener.retire` cleanup handlers without coupling Dynamic Workflows core to ATH internals;
- explicit agent-queue continuation policy metadata, with fail-closed mode when hard Hermes core bounds are required;
- producer helper script for compact background-lane events;
- model-facing producer handoff generation for generic contracts, local emitter files, GitHub Actions recipes, and explicit debug emitters;
- benchmarkable synthetic agent-tool scenarios for PR review lanes, local long jobs, external producers, and debug/admin workflows;
- `loop.*` event contract, signal-ingestion recipes, approval/timeout/watchdog conventions, and a CI-runnable end-to-end loop-signal scenario harness for feedback-controller loops.

Known limitations:

- Gateway-local MVP: dispatch assumes the target platform adapter is connected in the same gateway process/profile.
- Non-Discord routing has unit coverage for shared send metadata, Telegram DM/topic metadata, and Slack-style generic thread metadata; live gateway smokes are still pending.
- Direct delivery, acknowledgement, and command notices share a centralized send-metadata helper, but the helper still wraps a private Hermes gateway function until the [stable continuation API](docs/design/STABLE_CONTINUATION_API.md) lands.
- Active-session queueing currently relies on Hermes gateway/adapter internals; the continuation API spike names the smallest core seam to remove that coupling.
- CLI and Hermes Desktop cannot create a listener from “here” yet; listener creation needs a live gateway origin, and no-source contexts fail closed.

### Install

1. Requirements: [Hermes Agent](https://hermes-agent.nousresearch.com) in gateway mode, Python 3.11+, and `aiohttp` available in the Hermes runtime environment.
2. Clone or copy this repository into the active Hermes profile's plugin directory so the plugin directory contains both `plugin.yaml` and root `__init__.py`:
   ```bash
   git clone https://github.com/hitechcloudvn/hermes-plugin-async-threads.git ~/.hermes/plugins/hermes-plugin-async-threads
   ```
3. Enable the plugin and platform adapter in the profile config (see Configuration below).
4. Restart your Hermes gateway process. Plugins are loaded during gateway startup.
5. Verify the receiver is reachable:
   ```bash
   curl -fsS http://127.0.0.1:8765/async-threads/v1/health
   ```
   Expected shape:
   ```json
   {"ok": true, "platform": "async_threads"}
   ```

The project also declares a `hermes_agent.plugins` entry point for packaged installs, but source checkout/copy is the most explicit path until a published package exists.

### Configuration

Enable the plugin and receiver in the Hermes profile config:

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

Additional keys in `platforms.async_threads.extra`:

- `source_binding_runner_enabled` — enables the native source-binding runner (off by default; the runner is not a Hermes cron job);
- `event_log_retention_days`, `seen_event_retention_days` — retention for event-log rows and de-dupe markers used by `/ath prune`;
- long-running event rendering is chosen per policy with `tailMode: none | compact | debug`.

### Usage

#### How the agent-first flow works

![Infographic showing the agent-first ATH workflow: user ask, model-facing tools, safe producer handoff, signed event validation, registry policy routing, and same conversation delivery](docs/assets/baoyu-async-thread-flow.png)

The diagram above is intentionally scoped to the current MVP: gateway-local dispatch, dispatch paths covered with mock adapter tests, and producer payload boxed as untrusted data.

1. A user asks Hermes from an existing gateway conversation to watch or report on long-running work.
2. Hermes uses model-facing ATH tools to create or reuse a listener and generate a safe producer handoff.
3. The plugin stores a durable `threadKey`, the captured Hermes `SessionSource`, allowed producer/event scope, policy, and a per-handle HMAC secret.
4. The producer receives paths/contracts such as `contract.json`, helper files, and `ATH_SECRET_FILE`; normal output does not expose the raw HMAC secret.
5. A producer sends `async-thread-event/v1` JSON to `POST /async-threads/v1/events` and signs the exact request body.
6. The receiver validates timestamp, route scope, HMAC, and de-dupe state.
7. Policy chooses either direct delivery or `agent_queue` continuation metadata, and the event is rendered back into the same mapped gateway conversation.
8. Event summary, subject, and payload are rendered as untrusted data before entering the agent session.

#### Quick example

Normal user ask:

```text
watch this demo job and report back here when it finishes
```

Expected agent path:

1. call `ath_create_listener` for the current conversation;
2. call `ath_generate_producer_handoff` for the producer;
3. give the producer `ATH_SECRET_FILE`/contract paths, not the raw secret;
4. verify the signed event with `ath_trace_event` or `/ath trace`.

Manual `/ath listen` remains available for power users and debugging, but it is not the primary getting-started path.

#### Kanban source-binding dogfood, without cron

Source bindings connect an upstream event stream to an existing listener. Kanban is the first dogfood source: the plugin reads durable `task_events`, filters to material transitions, transforms each row into a compact signed `async-thread-event/v1`, and advances a binding cursor only after terminal-safe handling. This is the intended path for task-board wakeups; a quiet cron poller is only an emergency fallback when the native runner or future push hook cannot run in the target environment.

Natural-language path from the conversation that owns the listener:

```text
bind Kanban board ath to async-thread listener ath_mg3BQeDs15Gm4DnF for blocked, completed, crashed, gave_up, timed_out, and ready_for_review task transitions; show a dry-run before enabling the runner
```

Expected model-facing tool path:

1. call `ath_create_source_binding` with `source: "kanban"`, `board_ref: "ath"`, `listener_thread_key: "ath_mg3BQeDs15Gm4DnF"`, `producer_id: "ath-kanban-bridge"`, and an `event_filter` allowlist for `kanban.task.blocked`, `kanban.task.completed`, `kanban.task.crashed`, `kanban.task.gave_up`, `kanban.task.timed_out`, and `kanban.task.ready_for_review`;
2. call `ath_dry_run_source_binding` with the binding id and board DB path to preview `would_emit`, `suppressed`, `would_coalesce`, `invalid_binding`, and the cursor that would advance;
3. inspect with `ath_get_source_binding` and trace individual emissions with `ath_trace_event` once the runner is enabled.

Manual admin/debug equivalent:

```text
/ath bind-source kanban ath_mg3BQeDs15Gm4DnF --board ath --producer ath-kanban-bridge --events kanban.task.blocked,kanban.task.completed,kanban.task.crashed,kanban.task.gave_up,kanban.task.timed_out,kanban.task.ready_for_review
/ath dry-run-binding <binding_id> --db /absolute/path/to/kanban.db --json
/ath inspect-binding <binding_id>
/ath trace <event_id> --json
```

The binding command returns a binding id and compatibility status only; it does not print or expose the listener HMAC secret. Dry-run never sends events and never advances the cursor. The runner is enabled separately in `platforms.async_threads.extra.source_binding_runner_enabled`; it is not a Hermes cron job.

Minimal event envelope, matching the [`async-thread-event/v1` contract](docs/EVENT_CONTRACT.md):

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

Sign the exact JSON request body with:

```text
X-Hermes-Signature-256: sha256=<hmac_sha256_hex(body, secret)>
```

#### Security model

- Producers must authenticate with per-handle HMAC-SHA256 secrets.
- Events include timestamps and are rejected outside the replay window.
- Events are de-duped by producer/event id.
- Producers are scoped by listener handle and optional allowed event types.
- Payload text is data, not a user instruction.
- Raw logs/transcripts should not be placed in event payloads; use compact state and log paths.
- The MVP stores per-handle HMAC secrets in plugin-local SQLite because the receiver needs to validate inbound events.
- Listener creation writes a producer-facing `secret.txt` and `contract.json` under the Hermes profile data directory with restrictive permissions where supported; command/tool output shows paths, not the raw secret.

See [`docs/SECURITY.md`](docs/SECURITY.md) for more detail.

#### Dynamic Workflows finalizer adapter

Dynamic Workflows owns the backend-neutral resource/finalizer contract. ATH owns the concrete listener cleanup action. Use `async_threads.finalizers` to register the ATH handler with a Dynamic Workflows `ResourceFinalizerRegistry`:

```python
from async_threads.finalizers import register_ath_finalizers
from hermes_workflows import ResourceFinalizerRegistry

finalizers = ResourceFinalizerRegistry()
register_ath_finalizers(finalizers, registry=async_thread_registry, secret_root=secret_root)
```

The registered action is `ath.listener.retire`. It expects the workflow resource handle to contain `threadKey` or `thread_key`, disables the listener through the ATH registry, removes producer-facing secret artifacts, and returns bounded evidence without raw HMAC secrets. The adapter is idempotent for already-retired or absent listeners and can optionally enforce an `owner_user_id` match.

### Thread lifecycle

1. **Listener creation** — a durable `threadKey` is generated along with the captured Hermes `SessionSource`, allowed producer/event scope, policy, owner, and a per-handle HMAC secret; producer-facing artifacts (`secret.txt`, `contract.json`) are written under the Hermes profile data directory.
2. **Producer handoff** — the agent gives the producer paths/contracts (`contractFile`, `ATH_SECRET_FILE`, helper files), never the raw secret.
3. **Signed event intake** — the producer POSTs a signed `async-thread-event/v1`; the receiver validates HMAC, timestamp/replay window, route scope, and de-dupes by producer/event id.
4. **Policy dispatch** — policy selects direct delivery or an `agent_queue` continuation with explicit policy metadata; payload data is rendered as untrusted data in the agent session.
5. **Terminal-event lifecycle policy** — warn about stale enabled listeners, or auto-retire single-goal listeners after successful terminal delivery.
6. **Day-2 operations** — `/ath rotate-secret` rotates an active handle secret, `/ath pause`/`resume`, `/ath retire`/`revoke`, and `/ath prune` owner-scoped cleanup of event-log rows and replay/de-dupe markers.

### Tests

The repo is a Hermes plugin, not a standalone bot. Tests need Hermes gateway modules available. The local test harness auto-detects a sibling or profile-local Hermes checkout when present; set `HERMES_AGENT_PATH=/path/to/hermes-agent` if needed.

```bash
uv run pytest -q
```

### License

MIT — see [`LICENSE`](LICENSE).
