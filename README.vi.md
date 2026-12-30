<p align="center"><img src="docs/presentation/images/banner-vi.png" alt="Hermes Async Threads: Để công việc bên ngoài báo kết quả về đúng cuộc chat Hermes đang chờ"></p>

# Hermes Async Threads

[English](README.md) · **Tiếng Việt**

Plugin cho [Hermes Agent](https://hermes-agent.nousresearch.com) chạy ở chế độ gateway. Agent mở một địa chỉ callback có chữ ký cho cuộc trò chuyện hiện tại rồi giao cho một job, script hoặc CI. Khi job gửi sự kiện, Hermes tiếp tục ngay trong cuộc trò chuyện đó, không cần cron hỏi đi hỏi lại. Đây là bản MVP: tới nay mới dùng thực tế với Discord.

**Showcase**: [tính năng, luồng xử lý, thành phần](docs/presentation/SHOWCASE.vi.md) · **Bài giới thiệu**: [PowerPoint](docs/presentation/hermes-plugin-async-threads-vi.pptx), [PDF](docs/presentation/hermes-plugin-async-threads-vi.pdf)

<p align="center">
<img src="docs/assets/baoyu-async-thread-flow.png" width="98%" alt="Luồng agent-first của bản MVP hiện tại">
</p>

## Cách hoạt động

<p align="center"><img src="docs/presentation/images/flow-vi.png" alt="Yêu cầu → Lắng nghe → Gửi → Kiểm tra → Tiếp tục"></p>

## Trạng thái

| Môi trường | Trạng thái |
| --- | --- |
| Phiên gateway Discord | Đường phân phối có unit test, đã dùng thật với Kanban source binding trong một profile gateway |
| Phiên gateway Telegram | Metadata cho DM và topic có unit test; chưa thử trên gateway thật |
| Phiên gateway Slack | Metadata thread chung có unit test; chưa thử trên gateway thật |
| Adapter gateway khác | Có dự kiến, chưa xác minh |
| CLI | Chỉ có script hỗ trợ producer; không tạo được listener |
| Hermes Desktop/API server | Chưa xác minh |
| Định tuyến đa gateway hoặc đa profile | Chưa hỗ trợ; adapter đích phải nằm trong cùng tiến trình và profile gateway |

Cách dùng chính là **agent-first**: người dùng yêu cầu bằng lời bình thường, agent gọi `ath_create_listener` và `ath_generate_producer_handoff`. Lệnh `/ath` dành cho quản trị và gỡ lỗi thủ công.

Hermes core hiện chưa cho plugin đặt hạn mức cứng cho từng lần chạy tiếp. Nếu cần giới hạn chặt, hãy bật chế độ fail-closed.

## Cài đặt

Cần Hermes Agent ở chế độ gateway, Python 3.11 trở lên và `aiohttp` trong môi trường của Hermes.

```bash
git clone https://github.com/hitechcloudvn/hermes-plugin-async-threads.git \
  ~/.hermes/plugins/hermes-plugin-async-threads
```

Bật plugin và bộ nhận trong cấu hình profile:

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

Khởi động lại gateway rồi kiểm tra bộ nhận:

```bash
curl -fsS http://127.0.0.1:8765/async-threads/v1/health
# {"ok": true, "platform": "async_threads"}
```

## Sử dụng

Bạn chỉ cần nói, ví dụ:

```text
watch this demo job and report back here when it finishes
```

Agent sẽ:

1. gọi `ath_create_listener` cho cuộc trò chuyện hiện tại;
2. gọi `ath_generate_producer_handoff` cho producer;
3. đưa cho producer đường dẫn tới `contract.json` và `ATH_SECRET_FILE`, không đưa chính bí mật;
4. kiểm tra sự kiện đã ký bằng `ath_trace_event`.

Lệnh thủ công `/ath listen` vẫn dùng được khi cần gỡ lỗi. Danh sách lệnh nằm trong [tài liệu tham khảo](docs/REFERENCE.vi.md).

## Gửi một sự kiện

Producer gửi JSON tới `/async-threads/v1/events`:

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

và ký đúng phần thân của yêu cầu:

```text
X-Hermes-Signature-256: sha256=<hmac_sha256_hex(body, secret)>
```

Định dạng đầy đủ ở [quy ước sự kiện](docs/EVENT_CONTRACT.md).

## Nối với bảng Kanban

Source binding biến thay đổi trên bảng thành sự kiện có chữ ký, không cần cron. Hãy nhờ agent nối bảng và cho xem bản chạy thử trước. Agent sẽ:

1. gọi `ath_create_source_binding` với bảng, listener, mã producer và danh sách sự kiện cho phép;
2. gọi `ath_dry_run_source_binding` để xem trước sự kiện nào sẽ gửi, bị bỏ qua hoặc được gộp;
3. kiểm tra bằng `ath_get_source_binding`, rồi theo dõi từng lần gửi bằng `ath_trace_event` sau khi bật runner.

Làm bằng tay:

```text
/ath bind-source kanban ath_mg3BQeDs15Gm4DnF --board ath --producer ath-kanban-bridge --events kanban.task.blocked,kanban.task.completed
/ath dry-run-binding <binding_id> --db /absolute/path/to/kanban.db --json
```

Chạy thử không gửi gì. Runner được bật riêng bằng `source_binding_runner_enabled`. Xem [examples/kanban-source-binding](examples/kanban-source-binding/README.md).

## Bảo mật

- Mỗi listener có khoá HMAC-SHA256 riêng cùng danh sách producer và loại sự kiện được phép.
- Sự kiện quá cũ hoặc trùng bị từ chối.
- Nội dung sự kiện được đưa cho agent dưới dạng dữ liệu không tin cậy, không phải chỉ dẫn.
- Công cụ chỉ in đường dẫn tệp bí mật, không in bí mật. Bí mật được lưu trong sổ đăng ký SQLite của plugin.
- Giữ bộ nhận ở `127.0.0.1`, hoặc đặt sau reverse proxy có TLS.

Chi tiết ở [docs/SECURITY.md](docs/SECURITY.md).

## Tài liệu

| Tài liệu | Nội dung |
|---|---|
| [Bắt đầu nhanh](docs/QUICKSTART.md) | Cài đặt và chạy demo có chữ ký |
| [Tài liệu tham khảo](docs/REFERENCE.vi.md) | Toàn bộ tính năng, giới hạn, vòng đời, adapter finalizer |
| [Công thức nối](docs/BRIDGE_RECIPES.md) | Job cục bộ, kho mã nguồn, Kanban, chẩn đoán |
| [Sự kiện vòng lặp](docs/LOOP_EVENTS.md) | Sự kiện cho vòng phản hồi, kèm [tín hiệu](docs/LOOP_SIGNAL_INGESTION.md) và [kịch bản](docs/LOOP_SCENARIO_HARNESS.md) |
| [Skill cho agent](skills/async-thread-agent-tools/SKILL.md) | Quy tắc cho agent dùng các công cụ |

## Kiểm thử

Test cần các module gateway của Hermes. Đặt `HERMES_AGENT_PATH=/path/to/hermes-agent` nếu không tự tìm thấy.

```bash
uv run pytest -q
```

## Giấy phép

MIT, xem [LICENSE](LICENSE).

## Kho mã nguồn

[![CI](https://github.com/hitechcloudvn/hermes-plugin-async-threads/actions/workflows/ci.yml/badge.svg)](https://github.com/hitechcloudvn/hermes-plugin-async-threads/actions/workflows/ci.yml)
[![Release](https://github.com/hitechcloudvn/hermes-plugin-async-threads/actions/workflows/release.yml/badge.svg)](https://github.com/hitechcloudvn/hermes-plugin-async-threads/actions/workflows/release.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

- GitHub: <https://github.com/hitechcloudvn/hermes-plugin-async-threads>
- GitLab: <https://gitlab.com/hitechcloudvn/hermes-plugin-async-threads>

## Tài liệu dự án

[Giấy phép](LICENSE) · [Chính sách bảo mật](docs/SECURITY.md) · [Đóng góp](CONTRIBUTING.md) · [Quy tắc ứng xử](CODE_OF_CONDUCT.md) · [Hỗ trợ](SUPPORT.md) · [Nhật ký thay đổi](CHANGELOG.md)
