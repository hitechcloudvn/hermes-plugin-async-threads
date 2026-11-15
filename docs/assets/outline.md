---
illustration_set: async-threads-public-release-assets
style: minimal technical vector, dark-mode friendly
palette: deep navy, electric cyan, violet, warm amber accents
image_count: 3
---

# Async Threads public visuals

## 🇻🇳 Tiếng Việt

### Hình minh họa 1
**Vị trí**: banner đầu README.
**Mục đích**: Cho dự án một hình ảnh nhận dạng được mà không phóng đại mức hỗ trợ.
**Nội dung thị giác**: Luồng hội thoại Hermes trừu tượng kết nối với các xung sự kiện bên ngoài có chữ ký và một nút gateway cục bộ. Không tuyên bố về mọi nền tảng hay hỗ trợ desktop/CLI.
**Tên file**: async-threads-banner.png
**Loại**: banner / scene-infographic hybrid
**Tỷ lệ**: 16:9 landscape

### Hình minh họa 2
**Vị trí**: mục README "How the agent-first flow works".
**Mục đích**: Giải thích luồng MVP agent-first gateway-local trong nháy mắt.
**Nội dung thị giác**: User asks Hermes → các công cụ ATH dành cho model tạo/tái sử dụng listener → producer handoff an toàn với đường dẫn contract/secret-file → producer gửi sự kiện có chữ ký → receiver xác thực/chống trùng lặp → registry và policy định tuyến trực tiếp hoặc metadata continuation `agent_queue` → cùng cuộc hội thoại gateway đã ánh xạ. Bao gồm ranh giới payload không đáng tin rõ ràng, chú thích gateway-local, và ghi chú `/ath` là admin/debug.
**Tên file**: baoyu-async-thread-flow.png
**Loại**: Baoyu infographic / flowchart
**Tỷ lệ**: 16:9 landscape

### Hình minh họa 3
**Vị trí**: phần đầu Quickstart.
**Mục đích**: Cho thấy hành trình getting-started chạy lần đầu cụ thể, không chỉ kiến trúc khái niệm.
**Nội dung thị giác**: Bật plugin → người dùng yêu cầu Hermes trong cuộc hội thoại gateway hiện tại → các công cụ ATH tạo listener/handoff → producer nhận `contract.json`, helper và đường dẫn `ATH_SECRET_FILE` → sự kiện có chữ ký được xác thực qua các lọc HMAC/timestamp/scope/de-dupe và đánh thức cùng cuộc hội thoại. Bao gồm badge cho MVP gateway-local, phân biệt tool-first/admin thủ công, và dữ liệu payload không đáng tin.
**Tên file**: getting-started-agent-first.png
**Loại**: Baoyu infographic / flowchart
**Tỷ lệ**: 16:9 landscape

---

## 🇬🇧 English

### Illustration 1
**Position**: README top banner.
**Purpose**: Give the project an identifiable visual without overstating support.
**Visual Content**: Abstract Hermes conversation thread connected to signed external event pulses and a local gateway node. No claims about every platform or desktop/CLI support.
**Filename**: async-threads-banner.png
**Type**: banner / scene-infographic hybrid
**Aspect**: 16:9 landscape

### Illustration 2
**Position**: README "How the agent-first flow works" section.
**Purpose**: Explain the agent-first gateway-local MVP flow at a glance.
**Visual Content**: User asks Hermes → model-facing ATH tools create/reuse listener → safe producer handoff with contract/secret-file path → producer sends signed event → receiver validates/de-dupes → registry and policy route direct or agent_queue continuation metadata → same mapped gateway conversation. Include explicit untrusted payload boundary, gateway-local caveat, and `/ath` as admin/debug note.
**Filename**: baoyu-async-thread-flow.png
**Type**: Baoyu infographic / flowchart
**Aspect**: 16:9 landscape

### Illustration 3
**Position**: Quickstart top section.
**Purpose**: Show the concrete first-run getting-started path, not just the conceptual architecture.
**Visual Content**: Enable plugin → user asks Hermes in current gateway conversation → ATH tools create listener/handoff → producer gets `contract.json`, helper, and `ATH_SECRET_FILE` path → signed event validates through HMAC/timestamp/scope/de-dupe filters and wakes the same conversation. Include badges for gateway-local MVP, tool-first/manual-admin distinction, and untrusted payload data.
**Filename**: getting-started-agent-first.png
**Type**: Baoyu infographic / flowchart
**Aspect**: 16:9 landscape
