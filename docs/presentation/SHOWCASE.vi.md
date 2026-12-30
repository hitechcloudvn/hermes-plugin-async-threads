<p align="center"><img src="images/banner-vi.png" alt="Hermes Async Threads"></p>

# Showcase: Hermes Async Threads

[English](SHOWCASE.md) · **Tiếng Việt** · [Về README](../../README.vi.md)

Để công việc bên ngoài báo kết quả về đúng cuộc chat Hermes đang chờ.

Tải về: [PowerPoint](hermes-plugin-async-threads-vi.pptx) · [PDF](hermes-plugin-async-threads-vi.pdf)

## Vì sao callback tốt hơn poll

| Trước đây | Với dự án này |
| --- | --- |
| Cron đánh thức agent để hỏi "xong chưa?" | Job gửi một sự kiện khi có việc xảy ra |
| Kết quả về chat khác hoặc không ai thấy | Sự kiện quay về đúng cuộc trò chuyện đã hỏi |
| Script phải giữ token bot chat để gửi tin | Chỉ cần một địa chỉ HTTP và một khoá ký |

## Plugin làm được gì

<img src="images/features-vi.png" alt="Listener theo cuộc trò chuyện; Sự kiện có chữ ký; Báo tin hoặc làm tiếp; Nối với Kanban; Truy vết; Cập nhật gọn">

## Hình ảnh thực tế

**Luồng agent-first của bản MVP hiện tại**

<img src="../../docs/assets/baoyu-async-thread-flow.png" alt="Luồng agent-first của bản MVP hiện tại">

## Từ yêu cầu tới câu trả lời

<img src="images/flow-vi.png" alt="Yêu cầu → Lắng nghe → Gửi → Kiểm tra → Tiếp tục">

## Kho gồm những gì

| Thành phần | Nhiệm vụ |
| --- | --- |
| async_threads/ | Bộ nhận, sổ đăng ký, công cụ và source binding |
| skills/ | Hướng dẫn để agent dùng các công cụ |
| examples/ | Nối với bảng Kanban |
| docs/ | Bắt đầu nhanh, quy ước sự kiện, công thức, bảo mật |
| tests/ | Unit test và kiểm tra tài liệu |

## Nhận sự kiện đầu tiên

1. Clone vào ~/.hermes/plugins và bật async-threads
2. Thêm nền tảng async_threads vào config.yaml rồi khởi động lại
3. Nhờ Hermes theo dõi một job thử, sau đó gửi sự kiện có chữ ký

```bash
# you, in a Hermes gateway chat
watch this demo job and report back here when it finishes

# the job, later: one signed HTTP request
POST http://127.0.0.1:8765/async-threads/v1/events
X-Hermes-Signature-256: sha256=<hmac of the body>

{"version": "async-thread-event/v1",
 "eventType": "demo.job.finished", ...}
```

## Phần chưa sẵn sàng

- **Telegram và Slack.** Đã có unit test, chưa kiểm tra trên gateway thật
- **CLI và Desktop.** Không tạo được listener; cần một cuộc trò chuyện gateway đang mở
- **Một tiến trình gateway.** Adapter chat đích phải chạy cùng tiến trình và profile
- **Hermes core chưa có hạn mức cứng.** Dùng chế độ fail-closed nếu lần chạy tiếp cần giới hạn chặt

## Xem trước bài giới thiệu

[<img src="images/deck-vi.png" alt="Xem trước bài giới thiệu">](hermes-plugin-async-threads-vi.pdf)
