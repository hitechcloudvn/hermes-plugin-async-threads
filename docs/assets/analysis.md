---
source: README.md, docs/QUICKSTART.md, and current public docs
illustration_set: async-threads-public-release-assets
updated_for: agent-first ATH positioning and getting-started docs
---

# Async Threads visual analysis

## 🇻🇳 Tiếng Việt

### Loại nội dung

Infographic kỹ thuật/sản phẩm cho README công khai và tài liệu Quickstart.

### Mục đích

Giải thích MVP async-threads hiện tại trong nháy mắt mà không bắt người dùng phải học `/ath listen` trước. Các hình ảnh nên hỗ trợ cách đóng khung của tài liệu công khai: ATH chủ yếu là quy trình công cụ agent dành cho model; `/ath` là bề mặt admin/gỡ lỗi thủ công.

### Thông điệp cốt lõi

1. Người dùng yêu cầu Hermes trong cuộc hội thoại gateway hiện tại theo dõi/báo cáo về một công việc.
2. Hermes dùng các công cụ ATH dành cho model (`ath_create_listener`, `ath_generate_producer_handoff`) để tạo/tái sử dụng route và tạo một producer handoff an toàn.
3. Producer dùng đường dẫn contract/helper/`ATH_SECRET_FILE`, không dùng secret thô dán vào chat.
4. Một sự kiện `async-thread-event/v1` có chữ ký đến local receiver và được xác thực về HMAC, cửa sổ replay, phạm vi route và chống trùng lặp (de-dupe).
5. Registry phân giải `threadKey` thành phiên origin đã lưu, sau đó policy chọn thông báo trực tiếp hoặc metadata continuation `agent_queue`.
6. Sự kiện quay lại đúng cuộc hội thoại gateway đã ánh xạ, với payload được đóng khung là dữ liệu không đáng tin.

### Ghi chú về hình flow hiện có

`baoyu-async-thread-flow.png` dùng phong cách vector kỹ thuật tối mong muốn: nền navy đậm, thẻ màu tím, mũi tên cyan, route active màu amber, và ranh giới dữ liệu không đáng tin màu đỏ. Vision QA xác nhận hình đã được đóng khung là flow agent-first: bắt đầu với "User asks Hermes", hiển thị `ath_create_listener` và `ath_generate_producer_handoff`, trình bày các file handoff an toàn, và giữ `/ath` như một badge admin/gỡ lỗi.

Hình vẫn hữu ích cho mục "How it works" của README. Đây là hình ở mức khái niệm, không phải card thiết lập từng bước.

### Mục tiêu hình getting-started

Quickstart cần một infographic quy trình chạy lần đầu rõ ràng hơn. Hình nên giữ cùng ngôn ngữ thị giác trong khi trình bày hành trình thiết lập cụ thể:

- "Enable plugin"
- "User asks Hermes"
- "ATH tools create listener"
- "Producer gets handoff"
- "Signed event wakes thread"
- Badge an toàn: "MVP: gateway-local", "tool-first; /ath = admin/debug", và "payload is untrusted data"

Tránh logo nền tảng, tuyên bố hỗ trợ phổ quát, hình ảnh desktop/CLI, văn bản secret thô, log thô, hoặc terminal lệnh thủ công theo nghĩa đen làm hình ảnh chính.

### Ghi chú QA hình getting-started đã tạo

`getting-started-agent-first.png` bắt đầu đúng từ việc bật plugin và một yêu cầu tự nhiên của người dùng, giữ `/ath` thủ công như badge an toàn phía dưới, hiển thị các file của producer/tham chiếu secret-file thay vì văn bản secret thô, gồm các lọc HMAC/timestamp/scope/de-dupe, và định tuyến trở lại cuộc hội thoại gateway hiện tại. Chữ đủ dễ đọc để dùng cho Quickstart/README; các lỗi nhỏ về nhãn phụ được tạo ra chỉ giới hạn ở chữ hỗ trợ nhỏ và không thay đổi câu chuyện an toàn công khai.

---

## 🇬🇧 English

### Content type

Technical/product infographics for public README and Quickstart docs.

### Purpose

Explain the current async-threads MVP at a glance without making users learn `/ath listen` first. The visuals should support the public docs framing: ATH is primarily a model-facing agent tool workflow; `/ath` is the manual admin/debug surface.

### Core message

1. A user asks Hermes in the current gateway conversation to watch/report on work.
2. Hermes uses model-facing ATH tools (`ath_create_listener`, `ath_generate_producer_handoff`) to create/reuse the route and generate a safe producer handoff.
3. The producer uses the contract/helper/`ATH_SECRET_FILE` path, not a raw secret pasted into chat.
4. A signed `async-thread-event/v1` arrives at the local receiver and is validated for HMAC, replay window, route scope, and de-dupe.
5. The registry resolves `threadKey` to the stored origin session, then policy chooses direct notification or `agent_queue` continuation metadata.
6. The event returns to the same mapped gateway conversation, with payload boxed as untrusted data.

### Existing flow image notes

`baoyu-async-thread-flow.png` uses the desired dark technical vector style: deep navy background, violet cards, cyan arrows, amber active route, and a red untrusted-data boundary. Vision QA confirmed it is already framed as an agent-first flow: it starts with "User asks Hermes", shows `ath_create_listener` and `ath_generate_producer_handoff`, presents safe handoff files, and keeps `/ath` as an admin/debug badge.

The image remains useful for the README "How it works" section. It is concept-level, not a step-by-step setup card.

### Getting-started image target

The Quickstart needs a more procedural first-run infographic. It should preserve the same visual language while showing the concrete setup journey:

- "Enable plugin"
- "User asks Hermes"
- "ATH tools create listener"
- "Producer gets handoff"
- "Signed event wakes thread"
- Safety badges: "MVP: gateway-local", "tool-first; /ath = admin/debug", and "payload is untrusted data"

Avoid platform logos, universal support claims, desktop/CLI imagery, raw secret text, raw logs, or literal manual command terminals as the primary visual.

### Generated getting-started QA notes

`getting-started-agent-first.png` correctly starts from plugin enablement and a natural user ask, keeps manual `/ath` as a bottom safety badge, shows producer files/secret-file reference rather than raw secret text, includes HMAC/timestamp/scope/de-dupe filters, and routes back to the current gateway conversation. Text is readable enough for Quickstart/README use; minor generated label imperfections are limited to small supporting text and do not change the public safety story.
