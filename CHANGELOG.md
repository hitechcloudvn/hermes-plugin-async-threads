# Changelog

## 🇻🇳 Tiếng Việt

### 0.2.1 - 2026-11-16

#### Đã sửa

- Thêm `httpx` và `ruamel.yaml` vào phụ thuộc kiểm thử (`test`/`dev` và mọi dòng `pip install` trong CI): trước đây pytest collect của dàn test cần gateway thất bại với `No module named 'ruamel'`, vì `gateway.config`/`gateway.session` của hermes-agent import `hermes_yaml` (cần `ruamel.yaml`) và `agent.account_usage` (cần `httpx`) ở cấp module.
- Nâng phiên bản lên `0.2.1` — fix-forward: tag `v0.2.0` được giữ nguyên tại chỗ theo nguyên tắc không sửa lịch sử.

### 0.2.0 - 2026-06-26

#### Đã thêm

- Sổ đăng ký liên kết nguồn (source-binding) không phụ thuộc producer, để kết nối các luồng sự kiện bên ngoài vào ATH listener hiện có mà không cần thay đổi đích của listener.
- Adapter nguồn Kanban `task_events` với lọc chuyển trạng thái đáng kể (material transitions) cho các sự kiện nhiệm vụ `blocked`, `completed`, `crashed`, `gave_up`, `timed_out` và `ready_for_review`.
- Các bề mặt dry-run và kiểm tra cho source binding, gồm xem trước con trỏ (cursor preview), kiểm tra tương thích, số sự kiện bị chặn (suppressed), và chẩn đoán đã che redacted.
- Trình chạy source-binding native kiểm soát bằng config với trạng thái con trỏ (cursor) và outbox bền vững; không cần cron job của Hermes cho đường dẫn dự kiến.
- Helper ATH emitter tái sử dụng được và cải tiến producer handoff cho các producer cục bộ và tác giả bridge.
- Tài liệu source-binding Kanban và ví dụ chạy được theo hướng dẫn tại `examples/kanban-source-binding/`.

#### Đã thay đổi

- Tài liệu công khai hiện mô tả dogfood source-binding Kanban, vòng đời runner, chẩn đoán trace, và cron chỉ là phương án dự phòng khẩn cấp.
- Chẩn đoán emit của source-runner hiện phân loại lỗi thay vì lưu thân phản hồi thô (raw receiver bodies) hoặc văn bản sentinel kiểu transcript.
- Lỗi emit không retryable trở thành hàng lỗi terminal làm con trỏ tiến tới, để sự kiện poison không bị phát lại mãi mãi; lỗi transport retryable vẫn ở trạng thái pending và ghim con trỏ (cursor-pinned).

#### Đã sửa

- Adapter gateway `async_threads` hiện chấp nhận các keyword argument của gateway reconnect như `is_reconnect`, sửa lỗi reconnect thất bại sau khi restart trong các bản chạy Hermes gateway mới hơn.

#### Bằng chứng dogfood

- Bảng Kanban `ath` đã được liên kết với listener `ath_mg3BQeDs15Gm4DnF` thông qua source binding `athb_DwdgXejUywToFc95`.
- Việc chuyển phát của native runner sau restart đã được xác minh cho `ath:t_04fc5876:541` với HTTP `202`, trạng thái receiver `queued`, và kết quả ATH trace `queued_active_session`.
- Đường dẫn SQL daemon tạm thời kiểu cũ và polling kiểu cron đã được ngừng dùng cho luồng dogfood.

### 0.1.0 - 2026-06-22

- Bản phát hành MVP ban đầu cho việc chuyển phát sự kiện async-thread có chữ ký vào các cuộc hội thoại Hermes gateway đã ánh xạ.

---

## 🇬🇧 English

### 0.2.1 - 2026-11-16

#### Fixed

- Added `httpx` and `ruamel.yaml` to the test dependencies (`test`/`dev` extras and every CI `pip install` line): gateway-dependent pytest collection previously failed with `No module named 'ruamel'` because hermes-agent's `gateway.config`/`gateway.session` import `hermes_yaml` (needs `ruamel.yaml`) and `agent.account_usage` (needs `httpx`) at module level.
- Version bump to `0.2.1` — fix-forward: the `v0.2.0` tag stays in place per the no-history-rewrite rule.

### 0.2.0 - 2026-06-26

#### Added

- Producer-agnostic source-binding registry for connecting external event streams to existing ATH listeners without retargeting the listener.
- Kanban `task_events` source adapter with material-transition filtering for `blocked`, `completed`, `crashed`, `gave_up`, `timed_out`, and `ready_for_review` task events.
- Dry-run and inspection surfaces for source bindings, including cursor preview, compatibility checks, suppressed-event counts, and redacted diagnostics.
- Config-gated native source-binding runner with durable cursor and outbox state; no Hermes cron job is required for the intended path.
- Reusable ATH emitter helper and producer handoff improvements for local producers and bridge authors.
- Kanban source-binding docs and a runnable example walkthrough under `examples/kanban-source-binding/`.

#### Changed

- Public docs now describe Kanban source-binding dogfood, runner lifecycle, trace diagnostics, and cron as emergency fallback only.
- Source-runner emit diagnostics now classify failures instead of persisting raw receiver bodies or transcript-like sentinel text.
- Nonretryable emit failures become terminal cursor-advancing error rows so poison events do not re-emit forever; retryable transport failures stay pending and cursor-pinned.

#### Fixed

- `async_threads` gateway adapter now accepts gateway reconnect keyword arguments such as `is_reconnect`, fixing post-restart reconnect failures in newer Hermes gateway runs.

#### Dogfood evidence

- The `ath` Kanban board was bound to listener `ath_mg3BQeDs15Gm4DnF` through source binding `athb_DwdgXejUywToFc95`.
- Native post-restart runner delivery was verified for `ath:t_04fc5876:541` with HTTP `202`, receiver status `queued`, and ATH trace outcome `queued_active_session`.
- The old interim SQL daemon and cron-style polling path were retired for the dogfood flow.

### 0.1.0 - 2026-06-22

- Initial MVP release for signed async-thread event delivery into mapped Hermes gateway conversations.
