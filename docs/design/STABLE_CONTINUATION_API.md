# Stable Hermes continuation API spike

**Status: design spike for public-release phase 5**
**Issue: [#32](https://github.com/hitechcloudvn/hermes-plugin-async-threads/issues/32)**

**Trạng thái: spike thiết kế cho giai đoạn 5 của đợt phát hành công khai**
**Vấn đề: [#32](https://github.com/hitechcloudvn/hermes-plugin-async-threads/issues/32)**

## 🇻🇳 Tiếng Việt

Trạng thái: spike thiết kế cho giai đoạn 5 của đợt phát hành công khai

Vấn đề: [#32](https://github.com/hitechcloudvn/hermes-plugin-async-threads/issues/32)

### Khuyến nghị

Thêm một continuation service công khai nhỏ vào lõi Hermes gateway và di chuyển Async Threads để gọi service đó thay vì đọc các phần bên trong của adapter.

Seam nhỏ nhất hữu ích là một object do gateway sở hữu, được expose dưới dạng `gateway.continuations`, với hai async operation:

```python
await gateway.continuations.deliver(
    source,
    content,
    reply_to_message_id=None,
    notify=False,
)

await gateway.continuations.inject(
    source,
    event,
    active_policy="queue",
    merge_text=True,
)
```

Service nên sở hữu:

- việc phân giải target adapter có nhận thức profile;
- send metadata có nhận thức nền tảng;
- việc suy ra session key;
- chính sách queue/drain cho session đang hoạt động;
- việc chuyển đổi an toàn từ runtime event sang các instance `MessageEvent` nội bộ.

Async Threads nên tiếp tục sở hữu:

- vòng đời HTTP listener;
- xác thực HMAC và replay/idempotency;
- ủy quyền producer/kiểu sự kiện;
- việc hiển thị/redaction event;
- trạng thái workflow và ghi log sự kiện;
- chính sách coalescing.

**Không** để các producer gọi trực tiếp các phần bên trong của Hermes agent. Producer nên tiếp tục phát các sự kiện async-thread đã ký; plugin nên là ranh giới xác thực và chuyển đổi các sự kiện đó thành một lệnh continuation của lõi.

### Sự phụ thuộc riêng tư hiện tại cần loại bỏ

Plugin hiện cần một back-reference tới gateway và sau đó với vào bên trong để chạm các platform adapter. Sự phụ thuộc cụ thể như sau:

| Current access | Why it exists | Proposed owner |
| --- | --- | --- |
| `adapter.gateway_runner` injected by Hermes plugin adapter creation | locate connected target adapters | gateway continuation service |
| `runner.adapters.get(source.platform)` | find the destination platform adapter | gateway continuation service, profile-aware |
| `target_adapter.send(source.chat_id, ..., metadata=...)` | visible direct delivery and acknowledgement notices | `continuations.deliver()` |
| `send_metadata_for_source()` wrapping Hermes `_thread_metadata_for_source()` | route Discord threads, Slack threads, Telegram DM topics | gateway continuation service |
| `build_session_key(source, group_sessions_per_user=..., thread_sessions_per_user=...)` | resolve the session that should receive an injected event | gateway continuation service |
| `target_adapter._active_sessions` | decide whether an agent is already running for the session | gateway continuation service or adapter public method |
| `target_adapter._pending_messages` | queue runtime follow-ups while the session is active | gateway continuation service or adapter public method |
| `merge_pending_message_event(...)` | merge queued text/media follow-ups safely | gateway continuation service or adapter public method |
| `target_adapter.handle_message(event)` | start/resume the agent turn when idle | gateway continuation service |
| `commands.py` direct `gateway.adapters.get(source.platform)` / `adapter.send(...)` | send `/ath` command notices back to the invoking thread | `continuations.deliver()` |
| `commands.py` direct `build_session_key(...)` plus `gateway.config.group_sessions_per_user/thread_sessions_per_user` | persist the listener's target session identity from `/ath listen` | gateway continuation service |
| plugin imports of `BasePlatformAdapter`, `MessageEvent`, `MessageType`, `SendResult`, and `SessionSource.from_dict(...)` | adapter subclassing, synthetic runtime events, and stored source hydration | stable gateway/plugin type surface |

Helper định tuyến của phase 4 đã giảm sự trùng lặp metadata nền tảng, nhưng nó vẫn wrap một helper riêng tư của Hermes. Đó là việc dọn dẹp, không phải public API cuối cùng.

### Hình dạng API đề xuất

#### Các kiểu

```python
@dataclass(frozen=True)
class ContinuationDeliveryResult:
    outcome: Literal["delivered", "target_unavailable", "delivery_failed"]
    target_platform: str
    session_key: str | None = None
    message_id: str | None = None
    error: str | None = None


@dataclass(frozen=True)
class ContinuationInjectResult:
    outcome: Literal[
        "agent_started",
        "queued_active_session",
        "rejected_active_session",
        "target_unavailable",
        "dispatch_failed",
    ]
    target_platform: str
    session_key: str | None
    active_session: bool
    queued: bool
    error: str | None = None
```

#### `deliver(...)`

Dùng cho đầu ra hiển thị cho người dùng mà **không** bắt đầu một lượt agent: chính sách async-thread trực tiếp, các thông báo ack, thông báo trạng thái, và các admin message trong tương lai.

```python
async def deliver(
    self,
    source: SessionSource,
    content: str,
    *,
    reply_to_message_id: str | None = None,
    notify: bool = False,
) -> ContinuationDeliveryResult:
    ...
```

Hành vi bắt buộc:

1. Phân giải target adapter từ `source.platform` và `source.profile`.
2. Xây platform metadata từ cùng logic mà Hermes dùng cho các reply thông thường.
3. Gọi send path của adapter.
4. Trả về một kết quả có cấu trúc; không ép các plugin parse nội bộ `SendResult`.

Điều này loại bỏ việc plugin dùng trực tiếp `runner.adapters`, `adapter.send(...)` của adapter, và `_thread_metadata_for_source`.

#### `inject(...)`

Dùng cho một runtime event đã xác thực cần đi vào một cuộc hội thoại hiện có dưới dạng một message nội bộ.

```python
async def inject(
    self,
    source: SessionSource,
    event: MessageEvent,
    *,
    active_policy: Literal["queue", "reject"] = "queue",
    merge_text: bool = True,
) -> ContinuationInjectResult:
    ...
```

Hành vi bắt buộc:

1. Xác thực rằng `event.internal is True` cho các injection runtime.
2. Phân giải target adapter từ `source.platform` và `source.profile`.
3. Áp dụng topic recovery, nếu adapter dùng nó, trước khi suy ra session key.
4. Suy ra session key bằng config của gateway/adapter.
5. Nếu session đang hoạt động và `active_policy == "queue"`, queue/merge event qua cùng cơ chế mà các inbound message thông thường dùng.
6. Nếu session idle, gọi message-processing path của adapter.
7. Trả về một kết quả có cấu trúc gồm session key hash/safe key metadata, trạng thái active/queued, và lý do thất bại.

Điều này loại bỏ việc plugin dùng `build_session_key`, `_active_sessions`, `_pending_messages`, `merge_pending_message_event`, và các lệnh `handle_message(...)` trực tiếp.

### Ranh giới tin cậy của runtime event

Một runtime async-thread event không phải là một user message. Ngay cả với chữ ký HMAC hợp lệ:

- các trường envelope chỉ được xác thực cho danh tính producer và replay/idempotency;
- `summary`, `subject`, và `payload` vẫn là dữ liệu không đáng tin cậy;
- văn bản event được inject phải giữ nguyên cảnh báo hiện có rằng nội dung payload là không đáng tin cậy;
- `raw_message` nên là metadata allowlisted cô đọng, không phải toàn bộ payload gốc;
- các injection runtime không được bypass ủy quyền người dùng như thể chúng là slash command;
- các injection runtime nên mặc định là `active_policy="queue"`, không interrupt.

Continuation API nên làm cho việc dùng sai trở nên khó khăn bằng cách yêu cầu `MessageEvent.internal=True` hoặc một wrapper nguồn runtime tường minh cho `inject(...)`.

### Chính sách session đang hoạt động

Mặc định cho các async runtime event nên là `queue`:

- Nếu session đích đang bận, append hoặc merge event nội bộ vào pending slot.
- Không ngắt một lượt agent do người dùng khởi tạo theo mặc định.
- Không định tuyến các runtime event qua các đường bypass lệnh của session đang hoạt động (`/stop`, `/approve`, clarify responses, v.v.).
- Giữ các bất biến queue/drain hiện có: một agent task đang hoạt động cho mỗi session key, các follow-up pending được drain sau lượt hiện tại, và việc coalescing văn bản do adapter/lõi sở hữu.

Một chính sách `reject` trong tương lai hữu ích cho các caller chỉ muốn dispatch vào session idle, nhưng Async Threads không cần ngữ nghĩa interrupt cho đợt phát hành công khai.

### Hệ quả đối với nền tảng và bề mặt

#### Discord, Telegram, Slack, và các gateway adapter khác

Continuation service nên dùng cùng metadata builder như các gateway reply thông thường. Điều đó giữ các chi tiết như Telegram DM-topic `direct_messages_topic_id` và các reply anchor nằm ngoài plugin.

Phase 4 đã thêm bằng chứng unit cho hình dạng metadata. Một core API ổn định nên thay thế wrapper cục bộ của plugin đó bằng một method công khai của gateway.

#### CLI

CLI không có platform adapter always-on theo nghĩa của các gateway session. Một local source có thể được biểu diễn dưới dạng `Platform.LOCAL`, nhưng một background HTTP receiver không thể giả định có một terminal live để ghi vào.

Với đợt phát hành công khai, stable API nên:

- trả về `target_unavailable` cho các local/CLI source khi không có local adapter live nào tồn tại; hoặc
- yêu cầu một local-session bridge tường minh do Hermes core sở hữu.

Không được claim continuation end-to-end cho CLI cho tới khi bridge đó tồn tại.

#### API server và Hermes Desktop

Các session của API-server và desktop cần cùng abstraction source/session-key, nhưng chúng cũng cần các quy tắc sở hữu:

- process nào sở hữu adapter/session live;
- liệu một continuation có thể vượt qua ranh giới process;
- cách các kết quả delivery được surfaced tới UI;
- cách config và credentials theo profile được chọn.

MVP nên giữ gateway-local. Continuation xuyên process nên là một thiết kế delivery-router/outbox sau này, không giấu bên trong plugin này.

#### Multi-gateway và multi-profile routing

`SessionSource.profile` đã tồn tại trong Hermes core. Continuation service nên dùng nó khi phân giải target adapter. Nếu adapter theo profile đó không live trong process này, trả về `target_unavailable` với lý do mà caller có thể ghi log.

Một triển khai distributed/multi-gateway trong tương lai có thể xây trên cùng hình dạng kết quả bằng cách thêm một outbox hoặc remote delivery backend phía sau service.

### Lộ trình di chuyển cho Async Threads

1. Thêm `GatewayContinuationService` trong Hermes core với `deliver(...)` và `inject(...)`.
2. Expose nó từ `GatewayRunner` dưới dạng `self.continuations`.
3. Đưa việc xây platform send metadata ra phía sau `deliver(...)`.
4. Đưa việc phân giải session key và queueing cho session đang hoạt động ra phía sau `inject(...)`.
5. Thêm các test cho Hermes core:
   - delivery metadata cho Discord/thread;
   - delivery metadata cho Telegram DM-topic;
   - injection vào session không hoạt động gọi message handling của adapter;
   - injection vào session đang hoạt động queue mà không ngắt;
   - phân giải adapter theo `source.profile`;
   - các kết quả target-unavailable.
6. Di chuyển Async Threads `dispatch_event(...)`:
   - chính sách direct gọi `gateway.continuations.deliver(...)`;
   - các thông báo ack gọi `gateway.continuations.deliver(...)`;
   - chính sách agent-queue xây một internal `MessageEvent` đã sanitize và gọi `gateway.continuations.inject(...)`.
7. Xóa wrapper `send_metadata_for_source()` cục bộ của plugin khi Hermes expose một metadata path công khai.

### Các vấn đề triển khai follow-up

Các follow-up được khuyến nghị sau spike này:

1. **Hermes core:** thêm gateway continuation service với `deliver(...)` và `inject(...)`.
2. **Hermes core:** thêm các test continuation cho việc queueing ở session đang hoạt động và metadata Telegram DM-topic.
3. **Async Threads:** di chuyển `dispatch_event(...)` và các đường dẫn ack/direct send sang continuation service công khai.
4. **Async Threads:** thêm các smoke test gateway live cho ít nhất Discord và một adapter không phải Discord trước khi claim hỗ trợ end-to-end vượt ra ngoài phạm vi metadata.
5. **Async Threads:** giữ CLI/API-server/Desktop ở trạng thái unverified cho tới khi Hermes có một live local/desktop/API continuation bridge hoặc một hợp đồng `target_unavailable` tường minh.

### Các mục tiêu không hướng tới

- Không đổi hợp đồng producer. Producer vẫn phát JSON `async-thread-event/v1` đã ký.
- Không có cross-process outbox trong issue này.
- Không có model tool mới.
- Không viết lại gateway rộng rãi.
- Không claim rằng việc continuation end-to-end cho Telegram, Slack, CLI, desktop, hay API-server được hỗ trợ đầy đủ bởi spike này.

### Kiểm tra chấp nhận

Spike này đề xuất một seam hẹp: hai continuation operation cộng với các kết quả có cấu trúc. Nó loại bỏ sự phụ thuộc riêng tư hiện tại mà không đổi hành vi producer hay mở rộng bề mặt tool hướng model của Hermes.

---

## 🇬🇧 English

Status: design spike for public-release phase 5
Issue: [#32](https://github.com/hitechcloudvn/hermes-plugin-async-threads/issues/32)

### Recommendation

Add a small public continuation service to Hermes gateway core and migrate Async Threads to call that service instead of reading adapter internals.

The smallest useful seam is a gateway-owned object, exposed as `gateway.continuations`, with two async operations:

```python
await gateway.continuations.deliver(
    source,
    content,
    reply_to_message_id=None,
    notify=False,
)

await gateway.continuations.inject(
    source,
    event,
    active_policy="queue",
    merge_text=True,
)
```

The service should own:

- profile-aware target adapter resolution;
- platform-aware send metadata;
- session-key derivation;
- active-session queue/drain policy;
- safe conversion from runtime events into internal `MessageEvent` instances.

Async Threads should keep owning:

- HTTP listener lifecycle;
- HMAC authentication and replay/idempotency;
- producer/event-type authorization;
- event rendering/redaction;
- workflow state and event logging;
- coalescing policy.

Do **not** make producers call Hermes agent internals directly. Producers should keep emitting signed async-thread events; the plugin should be the boundary that validates and translates those events into a core continuation call.

### Current private coupling to remove

The plugin currently needs a gateway back-reference and then reaches through it into platform adapters. The exact coupling is:

| Current access | Why it exists | Proposed owner |
| --- | --- | --- |
| `adapter.gateway_runner` injected by Hermes plugin adapter creation | locate connected target adapters | gateway continuation service |
| `runner.adapters.get(source.platform)` | find the destination platform adapter | gateway continuation service, profile-aware |
| `target_adapter.send(source.chat_id, ..., metadata=...)` | visible direct delivery and acknowledgement notices | `continuations.deliver()` |
| `send_metadata_for_source()` wrapping Hermes `_thread_metadata_for_source()` | route Discord threads, Slack threads, Telegram DM topics | gateway continuation service |
| `build_session_key(source, group_sessions_per_user=..., thread_sessions_per_user=...)` | resolve the session that should receive an injected event | gateway continuation service |
| `target_adapter._active_sessions` | decide whether an agent is already running for the session | gateway continuation service or adapter public method |
| `target_adapter._pending_messages` | queue runtime follow-ups while the session is active | gateway continuation service or adapter public method |
| `merge_pending_message_event(...)` | merge queued text/media follow-ups safely | gateway continuation service or adapter public method |
| `target_adapter.handle_message(event)` | start/resume the agent turn when idle | gateway continuation service |
| `commands.py` direct `gateway.adapters.get(source.platform)` / `adapter.send(...)` | send `/ath` command notices back to the invoking thread | `continuations.deliver()` |
| `commands.py` direct `build_session_key(...)` plus `gateway.config.group_sessions_per_user/thread_sessions_per_user` | persist the listener's target session identity from `/ath listen` | gateway continuation service |
| plugin imports of `BasePlatformAdapter`, `MessageEvent`, `MessageType`, `SendResult`, and `SessionSource.from_dict(...)` | adapter subclassing, synthetic runtime events, and stored source hydration | stable gateway/plugin type surface |

The phase-4 routing helper reduced platform-metadata duplication, but it still wraps a private Hermes helper. That is a cleanup, not the final public API.

### Proposed API shape

#### Types

```python
@dataclass(frozen=True)
class ContinuationDeliveryResult:
    outcome: Literal["delivered", "target_unavailable", "delivery_failed"]
    target_platform: str
    session_key: str | None = None
    message_id: str | None = None
    error: str | None = None


@dataclass(frozen=True)
class ContinuationInjectResult:
    outcome: Literal[
        "agent_started",
        "queued_active_session",
        "rejected_active_session",
        "target_unavailable",
        "dispatch_failed",
    ]
    target_platform: str
    session_key: str | None
    active_session: bool
    queued: bool
    error: str | None = None
```

#### `deliver(...)`

Use for user-visible output that does **not** start an agent turn: direct async-thread policy, acknowledgement notices, status notices, and future admin messages.

```python
async def deliver(
    self,
    source: SessionSource,
    content: str,
    *,
    reply_to_message_id: str | None = None,
    notify: bool = False,
) -> ContinuationDeliveryResult:
    ...
```

Required behavior:

1. Resolve the target adapter from `source.platform` and `source.profile`.
2. Build platform metadata from the same logic Hermes uses for normal replies.
3. Call the adapter send path.
4. Return a structured result; do not force plugins to parse `SendResult` internals.

This removes direct plugin use of `runner.adapters`, adapter `.send(...)`, and `_thread_metadata_for_source`.

#### `inject(...)`

Use for an authenticated runtime event that should enter an existing conversation as an internal message.

```python
async def inject(
    self,
    source: SessionSource,
    event: MessageEvent,
    *,
    active_policy: Literal["queue", "reject"] = "queue",
    merge_text: bool = True,
) -> ContinuationInjectResult:
    ...
```

Required behavior:

1. Validate that `event.internal is True` for runtime injections.
2. Resolve the target adapter from `source.platform` and `source.profile`.
3. Apply topic recovery, if the adapter uses it, before session-key derivation.
4. Derive the session key using the gateway/adapter config.
5. If the session is active and `active_policy == "queue"`, queue/merge the event through the same mechanism normal inbound messages use.
6. If the session is idle, call the adapter's message-processing path.
7. Return a structured result including the session key hash/safe key metadata, active/queued state, and failure reason.

This removes plugin use of `build_session_key`, `_active_sessions`, `_pending_messages`, `merge_pending_message_event`, and direct `handle_message(...)` calls.

### Runtime event trust boundary

A runtime async-thread event is not a user message. Even with a valid HMAC signature:

- envelope fields are authenticated for producer identity and replay/idempotency only;
- `summary`, `subject`, and `payload` remain untrusted data;
- injected event text must preserve the existing warning that payload content is untrusted;
- `raw_message` should be compact allowlisted metadata, not the full original payload;
- runtime injections should not bypass user authorization as if they were slash commands;
- runtime injections should default to `active_policy="queue"`, not interrupt.

The continuation API should make this hard to misuse by requiring `MessageEvent.internal=True` or an explicit runtime-origin wrapper for `inject(...)`.

### Active-session policy

The default for async runtime events should be `queue`:

- If the target session is busy, append or merge the internal event into the pending slot.
- Do not interrupt a user-initiated agent turn by default.
- Do not route runtime events through active-session command bypass paths (`/stop`, `/approve`, clarify responses, etc.).
- Preserve existing queue/drain invariants: one active agent task per session key, pending follow-ups drain after the current turn, and text coalescing is owned by the adapter/core.

A future `reject` policy is useful for callers that only want idle-session dispatch, but Async Threads does not need interrupt semantics for public release.

### Platform and surface implications

#### Discord, Telegram, Slack, and other gateway adapters

The continuation service should use the same metadata builder as normal gateway replies. That keeps details such as Telegram DM-topic `direct_messages_topic_id` and reply anchors out of plugins.

Phase 4 added unit evidence for metadata shape. A stable core API should replace that plugin-local wrapper with a public gateway method.

#### CLI

The CLI has no always-on platform adapter in the same sense as gateway sessions. A local source can be represented as `Platform.LOCAL`, but a background HTTP receiver cannot assume there is a live terminal to write to.

For public release, the stable API should either:

- return `target_unavailable` for local/CLI sources when no live local adapter exists; or
- require an explicit local-session bridge owned by Hermes core.

Do not claim CLI end-to-end continuation until that bridge exists.

#### API server and Hermes Desktop

API-server and desktop sessions need the same source/session-key abstraction, but they also need ownership rules:

- which process owns the live adapter/session;
- whether a continuation can cross process boundaries;
- how delivery results are surfaced to the UI;
- how profile-specific config and credentials are selected.

The MVP should stay gateway-local. Cross-process continuation should be a later delivery-router/outbox design, not hidden inside this plugin.

#### Multi-gateway and multi-profile routing

`SessionSource.profile` already exists in Hermes core. The continuation service should use it when resolving target adapters. If the profile-specific adapter is not live in this process, return `target_unavailable` with a reason that the caller can log.

A future distributed/multi-gateway implementation can build on the same result shape by adding an outbox or remote delivery backend behind the service.

### Migration path for Async Threads

1. Add `GatewayContinuationService` in Hermes core with `deliver(...)` and `inject(...)`.
2. Expose it from `GatewayRunner` as `self.continuations`.
3. Move platform send metadata building behind `deliver(...)`.
4. Move session-key resolution and active-session queueing behind `inject(...)`.
5. Add Hermes core tests for:
   - Discord/thread metadata delivery;
   - Telegram DM-topic metadata delivery;
   - inactive-session injection calls adapter message handling;
   - active-session injection queues without interrupting;
   - `source.profile` adapter resolution;
   - target-unavailable results.
6. Migrate Async Threads `dispatch_event(...)`:
   - direct policy calls `gateway.continuations.deliver(...)`;
   - ack notices call `gateway.continuations.deliver(...)`;
   - agent-queue policy builds a sanitized internal `MessageEvent` and calls `gateway.continuations.inject(...)`.
7. Delete the plugin-local `send_metadata_for_source()` wrapper when Hermes exposes a public metadata path.

### Follow-up implementation issues

Recommended follow-ups after this spike:

1. **Hermes core:** add gateway continuation service with `deliver(...)` and `inject(...)`.
2. **Hermes core:** add continuation tests for active-session queueing and Telegram DM-topic metadata.
3. **Async Threads:** migrate `dispatch_event(...)` and ack/direct send paths to the public continuation service.
4. **Async Threads:** add live gateway smoke tests for at least Discord and one non-Discord adapter before claiming end-to-end support beyond metadata coverage.
5. **Async Threads:** keep CLI/API-server/Desktop marked unverified until Hermes has a live local/desktop/API continuation bridge or explicit `target_unavailable` contract.

### Non-goals

- No producer contract change. Producers still emit signed `async-thread-event/v1` JSON.
- No cross-process outbox in this issue.
- No new model tool.
- No broad gateway rewrite.
- No claim that Telegram, Slack, CLI, desktop, or API-server end-to-end continuation is fully supported by this spike.

### Acceptance check

This spike recommends a narrow seam: two continuation operations plus structured results. It removes the current private coupling without changing producer behavior or widening Hermes' model-facing tool surface.
