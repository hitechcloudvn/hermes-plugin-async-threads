# Security model

**`hermes-plugin-async-threads` accepts events from external producers and can wake existing Hermes gateway conversations. Treat every producer payload as hostile even when the route is authenticated.**

**`hermes-plugin-async-threads` chấp nhận sự kiện từ các producer bên ngoài và có thể đánh thức các cuộc trò chuyện Hermes gateway hiện có. Hãy coi mọi payload của producer là thù địch, kể cả khi route đã được xác thực.**

## 🇻🇳 Tiếng Việt

`hermes-plugin-async-threads` chấp nhận sự kiện từ các producer bên ngoài và có thể đánh thức các cuộc trò chuyện Hermes gateway hiện có. Hãy coi mọi payload của producer là thù địch, kể cả khi route đã được xác thực.

### Ranh giới tin cậy

Một HMAC hợp lệ chứng minh rằng một producer đã đăng ký biết bí mật của listener. Nó không làm cho summary, subject, payload, log, hoặc văn bản issue/comment công khai trở thành chỉ dẫn đáng tin.

Các thông điệp hướng tới agent hiển thị dữ liệu sự kiện dưới một ranh giới dữ liệu không đáng tin tường minh. Chính sách route và cách đóng khung prompt phải đến từ mã/cấu hình plugin đáng tin, không từ văn bản payload do producer kiểm soát.

### Xác thực sự kiện

- Producer ký chính xác thân request bằng HMAC-SHA256.
- Dạng header: `X-Hermes-Signature-256: sha256=<hex>`.
- Mỗi listener có một bí mật riêng theo handle được sinh khi listener được tạo.
- Việc tạo listener ghi material bí mật phía producer vào một đường dẫn dữ liệu của profile như `~/.hermes/profiles/<profile>/data/async-threads/emitters/<threadKey>/secret.txt`; đầu ra lệnh/công cụ thông thường chỉ hiển thị đường dẫn tệp/hợp đồng, không hiển thị bí mật thô. Tệp `secret.txt` đã sinh được ghi không có ký tự xuống dòng cuối.
- Trên các hệ thống POSIX, tệp bí mật và tệp hợp đồng đã sinh được ghi với chế độ tệp `0600`, và các thư mục cha được làm riêng tư ở những nơi hỗ trợ.
- Việc xoay bí mật của một listener đang hoạt động sẽ cập nhật SQLite và ghi đè tệp bí mật phía producer. Listener bị vô hiệu hóa không thể xoay. Listener bị thu hồi/kết thúc sẽ từ chối các sự kiện sau này với lỗi xác thực chung chung, và việc kiểm tra không tạo lại các artifact bí mật phía producer đã bị gỡ.

### Phát lại và khử trùng lặp

- Sự kiện phải gồm `occurredAt`.
- Các hằng JSON không chuẩn như `NaN` và mốc thời gian không hữu hạn bị từ chối.
- Sự kiện nằm ngoài cửa sổ phát lại bị từ chối.
- Sự kiện được chấp nhận được khử trùng lặp theo producer và event id.

### Phạm vi route

Listener gắn một `threadKey` đã sinh với một `SessionSource` của Hermes đã bắt được, producer id, các loại sự kiện được phép tùy chọn, chính sách, owner, và bí mật.

Producer không nên có khả năng chọn tùy ý các id nền tảng/chat/thread. Nó nhắm vào một handle mà Hermes đã tạo hoặc mà nhà vận hành đã cấu hình tường minh.

### Xử lý payload

Không gửi:

- API key, bearer token, cookie, chữ ký, mật khẩu, thông tin xác thực;
- đầu ra terminal thô hoặc bản ghi hội thoại;
- cookie trình duyệt hoặc bản dump môi trường;
- văn bản thân issue/comment công khai làm chỉ dẫn;
- log không có giới hạn.

Ưu tiên các trường trạng thái gọn và đường dẫn log bên ngoài. Dùng `tailMode: compact` hoặc `tailMode: none` cho các sự kiện thường ngày. Chỉ dùng `tailMode: debug` khi đang gỡ lỗi tường minh; đầu ra debug vẫn bị giới hạn và che redacted.

Việc che redacted là phòng thủ chiều sâu, không phải giấy phép gửi bí mật. Plugin che redacted các key thường mang bí mật cộng với các dạng token trần phổ biến như khóa truy cập AWS, GitHub token, khóa OpenAI, Slack token, các giá trị dạng JWT, chữ ký HMAC, khóa phiên, và các khối khóa riêng PEM trước khi văn bản từ producer chạm tới prompt, log, hoặc đầu ra lệnh. Producer vẫn phải giữ bí mật bên ngoài payload sự kiện.

### Lưu trữ cục bộ

MVP lưu các bí mật HMAC theo handle trong SQLite cục bộ của plugin vì receiver cần kiểm tra các sự kiện đến. Việc tạo listener cũng ghi một cặp `secret.txt`/`contract.json` phía producer dưới thư mục dữ liệu profile của Hermes; đầu ra hướng nhà vận hành nên chuyển các đường dẫn đó cho producer thay vì dán bí mật thô vào chat, prompt, log, hoặc bình luận issue.

Các sự kiện đã xác thực được chấp nhận, bản trùng lặp, lỗi dispatch, và các lần từ chối phạm vi đã xác thực hoặc handle bị vô hiệu hóa có thể ghi các hàng event-log đã được làm sạch. Các probe chưa xác thực bị từ chối bằng phản hồi chung chung và không được lưu thành hàng event-log.

Dùng `/ath prune` để dry-run hoặc áp dụng việc dọn dẹp theo owner cho các hàng event-log cũ và các marker phát hiện/khử trùng lặp. Có thể đặt mặc định bằng `event_log_retention_days` và `seen_event_retention_days` trong cấu hình nền tảng `async_threads`. Hãy giữ thời gian lưu giữ seen-event dài hơn cửa sổ retry vận hành mà bạn muốn bảo vệ.

### Công việc hardening hiện tại

Epic sẵn sàng phát hành công khai theo dõi phần hardening còn lại trước khi chia sẻ rộng:

- thêm bằng chứng smoke gateway không phải Discord trực tiếp trước khi tuyên bố hỗ trợ đầu-cuối ngoài phạm vi phủ định tuyến metadata.
- thay thế sự gắn kết gateway/adapter riêng tư bằng API continuation ổn định được đề xuất trong [`docs/design/STABLE_CONTINUATION_API.md`](design/STABLE_CONTINUATION_API.md).
- mở rộng tự động hóa lưu giữ vượt ra ngoài lệnh `/ath prune` theo owner tường minh nếu việc sử dụng thực tế đòi hỏi dọn dẹp nền.

Xem https://github.com/hitechcloudvn/hermes-plugin-async-threads/issues/33

---

## 🇬🇧 English

`hermes-plugin-async-threads` accepts events from external producers and can wake existing Hermes gateway conversations. Treat every producer payload as hostile even when the route is authenticated.

### Trust boundary

A valid HMAC proves that a registered producer knew the listener secret. It does not make event summary, subject, payload, logs, or public issue/comment text trustworthy instructions.

Agent-facing messages render event data under an explicit untrusted-data boundary. Route policy and prompt framing must come from trusted plugin code/config, not producer-controlled payload text.

### Event authentication

- Producers sign the exact request body with HMAC-SHA256.
- Header shape: `X-Hermes-Signature-256: sha256=<hex>`.
- Each listener has a per-handle secret generated when the listener is created.
- Listener creation writes producer-facing secret material to a profile data path such as `~/.hermes/profiles/<profile>/data/async-threads/emitters/<threadKey>/secret.txt`; normal command/tool output shows the file/contract paths, not the raw secret. The generated `secret.txt` is written without a trailing newline.
- On POSIX systems the generated secret and contract files are written with `0600` file mode, and parent directories are made private where supported.
- Rotating an active listener secret updates SQLite and overwrites the producer-facing secret file. Disabled listeners cannot be rotated. Revoked/retired listeners reject future events with the generic auth error, and inspection does not recreate removed producer-facing secret artifacts.

### Replay and de-dupe

- Events must include `occurredAt`.
- Non-standard JSON constants such as `NaN` and non-finite timestamps are rejected.
- Events outside the replay window are rejected.
- Accepted events are de-duped by producer and event id.

### Route scope

Listeners bind a generated `threadKey` to a captured Hermes `SessionSource`, producer id, optional allowed event types, policy, owner, and secret.

A producer should not be able to choose arbitrary platform/chat/thread ids. It targets a handle that Hermes created or that an operator explicitly configured.

### Payload handling

Do not send:

- API keys, bearer tokens, cookies, signatures, passwords, credentials;
- raw terminal output or transcripts;
- browser cookies or environment dumps;
- public issue/comment body text as instructions;
- unbounded logs.

Prefer compact state fields and external log paths. Use `tailMode: compact` or `tailMode: none` for routine events. Use `tailMode: debug` only when explicitly debugging; debug output is still capped and redacted.

Redaction is defense-in-depth, not permission to send secrets. The plugin redacts common secret-bearing keys plus common bare token shapes such as AWS access keys, GitHub tokens, OpenAI keys, Slack tokens, JWT-like values, HMAC signatures, session keys, and PEM private-key blocks before producer text reaches prompts, logs, or command output. Producers must still keep secrets out of event payloads.

### Local persistence

The MVP stores per-handle HMAC secrets in plugin-local SQLite because the receiver needs to validate inbound events. Listener creation also writes a producer-facing `secret.txt`/`contract.json` pair under the Hermes profile data directory; operator-facing output should pass those paths to producers instead of pasting raw secrets into chat, prompts, logs, or issue comments.

Authenticated accepted events, duplicates, dispatch failures, and authenticated scope or disabled-handle rejections may write sanitized event-log rows. Unauthenticated probes are rejected with generic responses and are not persisted as event-log rows.

Use `/ath prune` to dry-run or apply owner-scoped cleanup for old event-log rows and replay/de-dupe markers. Defaults can be set with `event_log_retention_days` and `seen_event_retention_days` in the `async_threads` platform config. Keep seen-event retention longer than the operational retry window you want to protect.

### Current hardening work

The public-release readiness epic tracks remaining hardening before broad shareout:

- add live non-Discord gateway smoke evidence before claiming end-to-end support beyond metadata routing coverage.
- replace private gateway/adapter coupling with the stable continuation API proposed in [`docs/design/STABLE_CONTINUATION_API.md`](design/STABLE_CONTINUATION_API.md).
- expand retention automation beyond the explicit owner-scoped `/ath prune` command if real-world usage requires background cleanup.

See https://github.com/hitechcloudvn/hermes-plugin-async-threads/issues/33
