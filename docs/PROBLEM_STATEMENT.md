# Problem statement: event-driven async thread continuation for Hermes

## 🇻🇳 Tiếng Việt

### Bối cảnh

Hermes đã hữu ích như một agent hội thoại đa nền tảng: người dùng có thể làm việc với Hermes trong một thread Discord, topic Telegram, phiên CLI, hoặc một bề mặt gateway khác. Hermes cũng có các hệ thống bền vững như cron, webhook, tác vụ nền, delegation và công cụ workflow.

Một workbench/control plane bên ngoài có thể quan sát các phiên agent, terminal, node, work context, tự động hóa kho lưu trữ, bàn giao và thực thi xuyên thiết bị. Nó có thể thấy những thay đổi trạng thái có ý nghĩa đáng để kéo nhà vận hành quay lại đúng cuộc trò chuyện: một phiên agent mở PR, một phiên trở nên nhàn rỗi, một agent gặp lời nhắc cấp quyền, một node được ghép cặp, một artifact work-context được xuất bản, một workflow chạy dài hoàn tất, hoặc một node từ xa ngoại tuyến.

Cách giải quyết hiện tại là một notifier cron tĩnh lặng hữu hạn:

1. tạo một cron job chỉ chứa script;
2. poll trạng thái producer/GitHub/phiên mỗi N phút;
3. chỉ in ra khi có gì đó thay đổi;
4. chuyển phát đầu ra cron trở lại thread gốc.

Điều đó tốt hơn so với spam watchdog ồn ào, nhưng vẫn là một giải pháp vá víu. Người dùng muốn tránh polling một cách tường minh và giữ khả năng hiển thị trong cùng một cuộc trò chuyện làm việc.

### Vấn đề

Hermes thiếu một cách tiếp cận dựa trên sự kiện hạng nhất để một hệ thống bên ngoài đánh thức lại một cuộc trò chuyện/thread hiện có khi công việc bất đồng bộ đạt tới một chuyển đổi có ý nghĩa.

Hành vi mong muốn là:

> Một tiến trình bên ngoài chạy dài phát ra một sự kiện đã ký. Hermes khử trùng lặp nó, xác định origin của cuộc trò chuyện hiện có, tùy chọn đưa một agent continuation vào hàng đợi kèm metadata chính sách tường minh, và đăng kết quả trở lại đúng thread Discord/Telegram/nơi công việc bắt đầu. Hiện lõi Hermes chưa mở ra các giới hạn cứng cục bộ theo plugin cho từng sự kiện gateway tổng hợp riêng lẻ, nên các yêu cầu giới hạn cứng nghiêm ngặt phải dùng chế độ fail-closed.

Hiện nay, cron có ngữ nghĩa `deliver: origin` tiện lợi, nhưng các lần chạy do webhook kích hoạt và các sự kiện bên ngoài tùy ý không có một bề mặt “resume this exact working thread” tiện dụng tương đương. Webhook có thể kích hoạt các lần chạy agent, và Hermes có thể chuyển phát tới các nền tảng, nhưng phần trừu tượng còn thiếu là một **async thread**: một handle định tuyến + ngữ cảnh bền vững mà các producer bên ngoài có thể nhắm tới mà không phải cấu hình thủ công một kênh tĩnh cho mỗi workflow.

### Kịch bản thúc đẩy

Một người dùng bắt đầu công việc chạy dài từ một cuộc trò chuyện trên gateway. Công việc chạy bên ngoài bề mặt chat: một CI job, tác vụ tự động hóa kho lưu trữ, script cục bộ, phiên agent nền, hoặc một tiến trình triển khai. Khi công việc đó đạt tới một chuyển đổi có ý nghĩa, quy trình mong muốn là:

1. giữ cuộc trò chuyện Hermes gốc làm buồng lái của nhà vận hành;
2. để producer bên ngoài làm việc độc lập;
3. gửi một sự kiện đã ký khi công việc cần chú ý;
4. để Hermes xác định cuộc trò chuyện hiện có và đăng một thông báo trực tiếp hoặc đưa một agent continuation vào hàng đợi kèm metadata chính sách tường minh;
5. tránh các vòng lặp polling và mã chuyển phát tới nền tảng chat được hardcode trong producer.

Cách giải quyết hiện tại là một cron job tĩnh lặng hữu hạn poll trạng thái bên ngoài và chỉ đăng khi thấy một chuyển đổi. Điều đó tránh spam chat, nhưng vẫn cộng thêm gánh nặng polling, trạng thái scheduler và dọn dẹp vòng đời.

Một hệ thống tốt hơn sẽ để một producer bên ngoài phát ra:

```txt
producer.session.pr_opened
```

hoặc:

```txt
producer.work_context.chunk_ready
```

và để Hermes đánh thức đúng thread Discord đó trực tiếp.

### Mục tiêu

#### 1. Tiếp tục dựa trên sự kiện, không phải polling

Các hệ thống bên ngoài phải có thể POST một sự kiện tới Hermes khi một chuyển đổi trạng thái có ý nghĩa xảy ra. Hermes không nên cần một cron job hỏi đi hỏi lại “đã đến nơi chưa?”.

#### 2. Hiển thị trong cùng cuộc trò chuyện

Phần tiếp tục nên rơi vào đúng cuộc trò chuyện/thread/topic trên nền tảng nơi công việc bắt đầu mỗi khi có một origin handle tồn tại. Người dùng không nên phải theo dõi một dashboard scheduler riêng hay một thông báo ngẫu nhiên trên kênh home.

#### 3. Các handle async-thread bền vững

Hermes nên duy trì một ánh xạ bền vững từ khóa workflow/thread async tới ngữ cảnh chuyển phát và phiên:

- nền tảng, chat/kênh, thread/topic id;
- Hermes session id hoặc dòng dõi phiên;
- người dùng khởi tạo và phạm vi ủy quyền;
- work context id / repo / issue / PR / external run id tùy chọn;
- event id cuối / trạng thái khử trùng lặp;
- chính sách cho chuyển phát trực tiếp so với agent continuation.

#### 4. Chính sách đánh thức an toàn

Không phải sự kiện nào cũng nên mù quáng khởi chạy một agent run tốn kém. Một route phải có thể chọn:

- chỉ chuyển phát trực tiếp;
- summarization gói theo chính sách;
- agent continuation đầy đủ;
- xin phê duyệt / đề xuất hành động tiếp theo;
- triệt tiêu/không làm gì nếu sự kiện không thể hành động.

#### 5. Receiver không phụ thuộc producer

Một workflow workbench là một producer thúc đẩy điển hình, nhưng plugin của Hermes nên giữ tính không phụ thuộc producer. Nó nên hoạt động cho:

- các sự kiện phiên/work-context/node bên ngoài;
- sự kiện PR/check của GitHub;
- sự kiện triển khai CI;
- các job cục bộ chạy dài;
- cảnh báo tự động hóa gia đình;
- bất kỳ producer webhook đã ký nào có handle async-thread.

#### 6. Hợp đồng bảo mật tối thiểu

Receiver sự kiện phải xác thực producer, khử trùng lặp sự kiện, kiểm tra phạm vi route, và tránh chèn prompt từ văn bản payload không đáng tin.

#### 7. Source binding không phụ thuộc producer

Một nhà vận hành phải có thể gắn một nguồn upstream bền vững vào một listener async-thread hiện có mà không phải viết một watcher cục bộ theo kho. Một source binding ghi lại:

- `source`, như `kanban`, `github`, `ci`, `local`, hoặc `custom`;
- `sourceRef`, như một tham chiếu bảng, tác vụ, repo, run, hoặc thiết bị;
- thread key của listener và phạm vi producer;
- bộ lọc chuyển đổi vật liệu;
- tên/tùy chọn transform đáng tin, không bao giờ là văn bản prompt tùy ý;
- trạng thái cursor/tính duy nhất;
- chính sách gộp/digest tùy chọn;
- metadata chính sách chuyển phát.

Với dogfood Kanban, đường dẫn bình thường là `task_events -> material-transition filter -> safe transform -> signed async-thread-event/v1 -> same conversation`. Runner/con trỏ source-binding gốc sở hữu tính an toàn khi phát lại. Polling bằng cron không phải là đường dẫn sản phẩm; chỉ giữ làm phương án dự phòng khẩn cấp khi runner gốc hoặc một push hook tương lai không thể triển khai được.

### Không phải mục tiêu

- Không để producer nói chuyện trực tiếp với từng nền tảng chat. Hermes gateway sở hữu việc chuyển phát Discord/Telegram/v.v.
- Không để producer tái hiện Hermes, dashboard của Hermes, hoặc một workspace của Hermes.
- Không biến mọi payload webhook thành một agent prompt vô điều kiện.
- Không tin văn bản issue/comment công khai của GitHub như chỉ dẫn.
- Không yêu cầu mọi workflow phải dùng cron.
- Không yêu cầu một bảng tác vụ đầy đủ chỉ để đánh thức một thread khi có sự kiện.
- Không giữ ngữ cảnh không giới hạn hoặc log thô trong payload sự kiện.
- Không để lộ bí mật, pair token, thông tin xác thực, byte terminal, giá trị môi trường, bearer header, hoặc blob transcript thô vào sự kiện hoặc thông điệp chuyển phát.

### Yêu cầu bảo mật và tin cậy

#### Producer đã xác thực

Sự kiện phải được ký hoặc xác thực. Các cơ chế ứng viên:

- bí mật HMAC theo từng route;
- producer token sống ngắn;
- mTLS hoặc socket cục bộ đáng tin cho các producer chỉ chạy cục bộ;
- đăng ký producer tường minh với các loại sự kiện được phép.

#### Khử trùng lặp và chống phát lại

Mỗi sự kiện cần:

- `eventId` ổn định;
- `eventType`;
- producer id;
- dấu thời gian;
- nonce/chữ ký tùy chọn;
- chính sách cửa sổ phát lại.

Hermes nên lưu bền vững các event id đã xử lý theo producer/thread và bỏ qua các bản trùng.

#### Phạm vi route

Producer không nên có thể đánh thức các cuộc trò chuyện tùy ý bằng cách giả mạo id nền tảng. Handle async-thread nên được Hermes tạo khi workflow gốc bắt đầu, hoặc được người dùng/nhà vận hành phê duyệt tường minh.

#### Chống chèn prompt

Payload sự kiện là dữ liệu, không phải chỉ dẫn. Các agent prompt nên hiển thị payload dưới một ranh giới dữ liệu không đáng tin rõ ràng, và các mẫu route nên được điều khiển bởi mã/cấu hình plugin cục bộ đáng tin.

Với tự động hóa GitHub hoặc producer, các route nên có thể thực thi chính sách actor đáng tin, chẳng hạn chỉ cho phép sự kiện từ các actor được phê duyệt kích hoạt tự động hóa.

#### Kiểm soát năng lực và chi phí

Các route nên khai báo số lượt tối đa, toolset, model/ngân sách, chính sách chuyển phát trực tiếp so với chạy agent, và giới hạn tốc độ. Một loạt sự kiện ập đến không được spawn các agent run tốn kém không giới hạn.

### Envelope sự kiện async được đề xuất

```json
{
  "version": "async-thread-event/v1",
  "eventId": "evt_01J...",
  "eventType": "producer.session.pr_opened",
  "producer": {
    "id": "demo-producer",
    "kind": "ci",
    "signature": "..."
  },
  "occurredAt": "2026-06-18T12:34:56Z",
  "asyncThread": {
    "threadKey": "ath_01J...",
    "hermesSessionId": "optional-known-session-id",
    "platform": "discord",
    "chatId": "1494215934519283732",
    "threadId": "1516979297536049323"
  },
  "routing": {
    "deliver": "origin",
    "policy": "agent-continuation",
    "priority": "normal"
  },
  "subject": {
    "repo": "example/repo",
    "pr": 123,
    "workflowId": "wf_demo_123",
    "externalSessionId": "external-run-123"
  },
  "summary": "demo workflow opened PR 123 and is ready for review.",
  "payload": {
    "safe": "producer-specific JSON only; treated as untrusted data"
  }
}
```

### Trách nhiệm của plugin được đề xuất

`hermes-plugin-async-threads` nên cung cấp:

1. **Công cụ agent hướng tới model**
   - tạo hoặc tái sử dụng một listener cho cuộc trò chuyện gateway hiện tại;
   - sinh các bàn giao producer dưới dạng hợp đồng, tệp helper hoặc công thức;
   - mở ra việc kiểm tra listener, trace, kết thúc và xoay bí mật mà không làm lộ bí mật HMAC thô;
   - biến đường dẫn agent ngôn ngữ tự nhiên thành trải nghiệm người dùng mặc định.

2. **Registry async-thread**
   - tạo/cập nhật các handle thread;
   - ánh xạ handle tới origin chuyển phát của gateway;
   - lưu chính sách, phạm vi producer, trạng thái khử trùng lặp và tham chiếu phiên.

3. **Receiver webhook**
   - chấp nhận sự kiện đã ký;
   - kiểm tra producer và phạm vi route;
   - khử trùng lặp/chống phát lại;
   - chuẩn hóa thành các yêu cầu continuation của Hermes.

4. **Bộ điều phối chuyển phát/tiếp tục**
   - chuyển phát trực tiếp các thông báo nhỏ khi chính sách yêu cầu;
   - đưa một agent continuation vào hàng đợi kèm metadata chính sách tường minh khi chính sách yêu cầu agent continuation;
   - chuyển phát đầu ra trở lại thread origin đã ánh xạ;
   - giữ đủ ngữ cảnh để cảm giác như cùng một cuộc trò chuyện làm việc.

5. **Bề mặt cấu hình và chính sách**
   - định nghĩa route;
   - bí mật/token của producer;
   - metadata chính sách lượt/tool/model tối đa;
   - giới hạn tốc độ;
   - bộ lọc tin cậy actor;
   - thiết đặt che redacted;
   - hành vi fail-closed khi các giới hạn continuation cứng nghiêm ngặt được yêu cầu nhưng lõi Hermes chưa thể thực thi chúng.

6. **Bề mặt admin/debug thủ công**
   - liệt kê các async thread;
   - tạo/đăng ký một thread thủ công khi được yêu cầu tường minh;
   - thu hồi/tạm ngưng một thread;
   - kiểm tra các sự kiện gần đây;
   - phát lại một sự kiện an toàn để kiểm thử.

### Phần công việc bổ sung phía producer

Producer không nên sở hữu việc chuyển phát tới nền tảng chat. Producer nên phát ra sự kiện.

Một producer cần một lớp event/outbox/subscription bền vững cho các sự kiện như:

- `producer.session.idle`
- `producer.session.needs_attention`
- `producer.session.permission_prompt`
- `producer.session.blocked`
- `producer.session.pr_opened`
- `producer.branch.pushed`
- `producer.work_context.artifact_published`
- `producer.work_context.chunk_ready`
- `producer.node.paired`
- `producer.node.offline`

Mỗi sự kiện nên gồm metadata định tuyến an toàn như work-context id, producer session id, repo, tham chiếu issue/PR, bản tóm tắt an toàn, chẩn đoán đã che redacted, và một handle async-thread nếu Hermes đã đăng ký.

### Các câu hỏi mở phía Hermes

1. Registry async-thread nên sống dưới dạng SQLite DB cục bộ theo plugin, hay nên tái sử dụng kho lưu trữ định tuyến phiên/gateway của Hermes?
2. `deliver: origin` hiện tại là khái niệm riêng của cron, hay nên trở thành một đích chuyển phát chung cho các continuation do webhook/plugin kích hoạt?
3. Plugin nên tiếp tục dòng dõi phiên Hermes gốc hay bắt đầu một phiên mới với một gói ngữ cảnh gọn?
4. API đúng đắn để một plugin yêu cầu gateway chuyển phát vào một thread nền tảng hiện có là gì?
5. Các sự kiện đồng thời cho cùng async thread nên được xếp hàng, gộp, hay sắp xếp thứ tự như thế nào?
6. Điều gì nên xảy ra nếu thread nền tảng gốc không còn tồn tại hoặc việc chuyển phát thất bại?
7. Chính sách route nào nên được tích hợp sẵn so với cung cấp bởi config/template?

### Hình dạng MVP

Một MVP hữu ích có thể nhỏ:

1. Registry async-thread cục bộ theo plugin với `threadKey -> delivery origin + policy`.
2. Receiver webhook đã ký cho `async-thread-event/v1`.
3. Khử trùng lặp theo `producerId + eventId`.
4. Chế độ chuyển phát trực tiếp vào thread origin đã đăng ký.
5. Chế độ agent continuation với việc đóng khung payload không đáng tin kèm metadata chính sách continuation tường minh.
6. Một ví dụ producer: job hoàn tất / cần chú ý / bị chặn.
7. Lệnh CLI để đăng ký/liệt kê/thu hồi async thread.
8. Registry/admin UX cho source binding để gắn bảng Kanban `ath` vào listener `ath_mg3BQeDs15Gm4DnF` mà không để lộ bí mật HMAC thô.
9. Dry-run và chẩn đoán cho tính tương thích binding, cursor upstream, `would_emit`, `suppressed`, `would_coalesce`, `invalid_binding`, trạng thái outbox, và trace sự kiện.
10. Kiểm thử cho xác thực chữ ký, khử trùng lặp, ranh giới chèn prompt, định tuyến origin, an toàn transform của source-binding, và hành vi fallback.

### Các mặc định source-binding cho Kanban

Kanban là adapter tham chiếu đầu tiên vì bảng dùng chung đã lưu bền vững `task_events`. Các chuyển đổi vật liệu mặc định của nó là:

- `kanban.task.blocked`
- `kanban.task.completed`
- `kanban.task.crashed`
- `kanban.task.gave_up`
- `kanban.task.timed_out`
- `kanban.task.ready_for_review` cho các trạng thái blocker yêu cầu review

Các hàng `commented`, `heartbeat`, `claimed`, `spawned`, và `promoted` thường ngày nên bị triệt tiêu theo mặc định hoặc được gộp thành một sự kiện digest tường minh. Chúng không được đánh thức mọi cuộc trò chuyện đã ánh xạ hoặc khởi chạy các agent run không giới hạn.

Khóa idempotency mặc định là `<board>:<task_id>:<task_event_id>`. Khóa series/workflow mặc định là `kanban:<board>:<task_id>`. Envelope an toàn gồm task id, tiêu đề, người được giao, trạng thái, độ ưu tiên, các dữ kiện trạng thái gọn, loại sự kiện, task-event id, run id, và văn bản lý do/lỗi/kết quả ngắn đã che redacted. Nó không được gồm thân tác vụ, bình luận thô, log đầy đủ, bản ghi hội thoại, thông tin xác thực, cookie, header thô, hoặc văn bản prompt bảo Hermes phải làm gì.

Binding dogfood dự kiến là bảng `ath` vào listener `ath_mg3BQeDs15Gm4DnF` với producer `ath-kanban-bridge` và allowlist sự kiện vật liệu ở trên. Nhà vận hành nên dry-run binding trước khi bật runner gốc, sau đó dùng kiểm tra binding và `ath_trace_event`/`/ath trace` để chẩn đoán từng sự kiện một.

### Tiêu chí thành công

- Một phiên agent bên ngoài có thể mở PR và kích hoạt Hermes đăng trở lại thread gateway gốc mà không cần polling bằng cron.
- Sự kiện trùng lặp không nhân đôi thông điệp hay agent run.
- Văn bản payload không đáng tin không được coi là chỉ dẫn.
- Một handle async-thread bị thiếu/thu hồi fail closed.
- Người dùng có thể xem và quản lý các async thread đã đăng ký.
- Plugin có thể chuyển phát trực tiếp hoặc đưa một agent continuation vào hàng đợi kèm metadata chính sách tường minh dựa trên chính sách route. Hiện lõi Hermes chưa mở ra các giới hạn cứng cục bộ theo plugin cho từng sự kiện gateway tổng hợp riêng lẻ.
- Mẫu đủ tổng quát cho nhiều loại producer.

### Các anti-pattern cần tránh

- Cron job poll mãi mãi và cần dọn dẹp.
- Coi polling bằng cron là kiến trúc source-binding dự kiến thay vì một phương án dự phòng khẩn cấp.
- Script ad hoc theo từng workflow với id kênh/thread Discord được hardcode.
- Producer đăng trực tiếp lên nền tảng chat thay vì phát sự kiện tới Hermes.
- Route webhook đổ JSON thô vào một agent prompt không bị hạn chế.
- Payload sự kiện chứa bí mật, log thô, byte terminal, thông tin xác thực, pair token, hoặc cookie trình duyệt.
- Coi một bình luận GitHub công khai là nguồn chỉ dẫn đáng tin.
- Spawn các agent run không giới hạn cho mỗi sự kiện.

### Vì sao điều này quan trọng

Cuộc trò chuyện làm việc nên là buồng lái. Nếu người dùng bắt đầu một workflow agent chạy dài trong một thread Discord, topic Telegram, phiên CLI, bề mặt desktop, hoặc bề mặt Hermes mobile trong tương lai, các sự kiện async có ý nghĩa nên tự nhiên chảy về đó. Nhà vận hành không nên phải nhớ kiểm tra riêng rẽ đầu ra cron, dashboard producer, GitHub, bảng tác vụ và các thread chat.

Plugin này là cây cầu còn thiếu giữa các hệ thống sinh sự kiện và gateway hội thoại của Hermes: đánh thức đúng thread, với đúng ngữ cảnh, vào đúng thời điểm, mà không cần polling.

---

## 🇬🇧 English

### Background

Hermes is already useful as a multi-platform conversational agent: a user can work with Hermes in a Discord thread, Telegram topic, CLI session, or another gateway surface. Hermes also has durable systems like cron, webhooks, background tasks, delegation, and workflow tooling.

An external workbench/control plane can observe agent sessions, terminals, nodes, work contexts, repository automation, handoffs, and cross-device execution. It can see meaningful state changes that should pull the operator back into the same conversation: an agent session opened a PR, a session became idle, an agent hit a permission prompt, a node paired, a work-context artifact was published, a long-running workflow finished, or a remote node went offline.

The current workaround is a finite quiet cron notifier:

1. create a script-only cron job;
2. poll producer/GitHub/session state every N minutes;
3. print only when something changed;
4. deliver the cron output back to the origin thread.

That is better than noisy watchdog spam, but it is still a hack. The user explicitly wants to avoid polling and keep visibility in the same working conversation.

### The problem

Hermes lacks a first-class event-driven way for an external system to re-wake an existing conversation/thread when asynchronous work reaches a meaningful transition.

The desired behavior is:

> A long-running external process emits a signed event. Hermes de-dupes it, resolves the existing conversation origin, optionally queues an agent continuation with explicit policy metadata, and posts the result back into the same Discord/Telegram/etc. thread where the work started. Current Hermes core does not yet expose plugin-local hard caps for an individual synthetic gateway event, so strict hard-bound requirements must use fail-closed mode.

Today, cron has convenient `deliver: origin` semantics, but webhook-triggered runs and arbitrary external events do not have an equally ergonomic “resume this exact working thread” surface. Webhooks can trigger agent runs, and Hermes can deliver to platforms, but the missing abstraction is an **async thread**: a durable routing + context handle that external producers can target without hand-configuring a static channel for every workflow.

### Motivating scenario

A user starts long-running work from a gateway conversation. The work runs outside the chat surface: a CI job, repository automation task, local script, background agent session, or deployment process. When that work reaches a meaningful transition, the desired workflow is:

1. keep the original Hermes conversation as the operator cockpit;
2. let the external producer work independently;
3. send a signed event when the work needs attention;
4. have Hermes resolve the existing conversation and either post a direct notification or queue an agent continuation with explicit policy metadata;
5. avoid polling loops and hardcoded chat-platform delivery code in the producer.

The workaround is a finite quiet cron job that polls external state and posts only when it sees a transition. That avoids chat spam, but it still adds polling, scheduler state, and lifecycle cleanup burden.

A better system would let an external producer emit:

```txt
producer.session.pr_opened
```

or:

```txt
producer.work_context.chunk_ready
```

and have Hermes wake the same Discord thread directly.

### Goals

#### 1. Event-driven continuation, not polling

External systems should be able to POST an event to Hermes when a meaningful state transition occurs. Hermes should not need a cron job that repeatedly asks “are we there yet?”

#### 2. Same-conversation visibility

The continuation should land in the same platform conversation/thread/topic where the work began whenever an origin handle exists. The user should not need to watch a separate scheduler dashboard or a random home-channel notification.

#### 3. Durable async-thread handles

Hermes should maintain a durable mapping from an async workflow/thread key to delivery and session context:

- platform, chat/channel, thread/topic id;
- Hermes session id or session lineage;
- originating user and authorization scope;
- optional work context id / repo / issue / PR / external run id;
- last event id / de-dupe state;
- policy for direct delivery vs agent continuation.

#### 4. Safe wake policy

Not every event should blindly launch an expensive agent run. A route should be able to choose:

- direct delivery only;
- policy-scoped summarization;
- full agent continuation;
- ask-for-approval / suggest next action;
- suppress/no-op if event is not actionable.

#### 5. Producer-agnostic receiver

A workflow workbench is one motivating producer, but the Hermes plugin should stay producer-agnostic. It should work for:

- external session/work-context/node events;
- GitHub PR/check events;
- CI deploy events;
- long-running local jobs;
- home automation alerts;
- any signed webhook producer with an async-thread handle.

#### 6. Minimal secure contract

The event receiver must authenticate producers, de-dupe events, validate route scope, and avoid prompt-injection from untrusted payload text.

#### 7. Producer-agnostic source bindings

An operator should be able to bind a durable upstream source to an existing async-thread listener without writing a repo-local watcher. A source binding records:

- `source`, such as `kanban`, `github`, `ci`, `local`, or `custom`;
- `sourceRef`, such as a board, task, repo, run, or device reference;
- listener thread key and producer scope;
- material-transition filter;
- trusted transform name/options, never arbitrary prompt text;
- cursor/idempotency state;
- optional coalescing/digest policy;
- delivery policy metadata.

For Kanban dogfood, the normal path is `task_events -> material-transition filter -> safe transform -> signed async-thread-event/v1 -> same conversation`. The native source-binding runner/cursor owns replay safety. Cron polling is not the product path; keep it as an emergency fallback only when the native runner or a future push hook cannot be deployed.

### Non-goals

- Do not make producers speak directly to every chat platform. Hermes gateway owns Discord/Telegram/etc. delivery.
- Do not make a producer reimplement Hermes, the Hermes dashboard, or a Hermes workspace.
- Do not turn every webhook payload into an unconditional agent prompt.
- Do not trust public GitHub issue/comment body text as instructions.
- Do not require every workflow to use cron.
- Do not require a full task board just to wake a thread on an event.
- Do not preserve unbounded context or raw logs in event payloads.
- Do not leak secrets, pair tokens, credentials, terminal bytes, environment values, bearer headers, or raw transcript blobs into events or delivery messages.

### Security and trust requirements

#### Authenticated producers

Events must be signed or authenticated. Candidate mechanisms:

- per-route HMAC secrets;
- short-lived producer tokens;
- mTLS or trusted local socket for local-only producers;
- explicit producer registration with allowed event types.

#### De-dupe and replay protection

Each event needs:

- stable `eventId`;
- `eventType`;
- producer id;
- timestamp;
- optional nonce/signature;
- replay window policy.

Hermes should persist processed event ids per producer/thread and ignore duplicates.

#### Route scoping

A producer should not be able to wake arbitrary chats by forging platform ids. The async-thread handle should be created by Hermes when the original workflow starts, or explicitly approved by the user/operator.

#### Prompt-injection resistance

Event payloads are data, not instructions. Agent prompts should render payloads under a clear untrusted-data boundary, and route templates should be controlled by trusted local config/plugin code.

For GitHub or producer automation, routes should be able to enforce trusted-actor policy, such as only allowing events from approved actors to trigger automation.

#### Capability and cost controls

Routes should declare max turn count, toolsets, model/budget, direct-delivery vs agent-run policy, and rate limits. A burst of events must not spawn unbounded expensive agent runs.

### Proposed async event envelope

```json
{
  "version": "async-thread-event/v1",
  "eventId": "evt_01J...",
  "eventType": "producer.session.pr_opened",
  "producer": {
    "id": "demo-producer",
    "kind": "ci",
    "signature": "..."
  },
  "occurredAt": "2026-06-18T12:34:56Z",
  "asyncThread": {
    "threadKey": "ath_01J...",
    "hermesSessionId": "optional-known-session-id",
    "platform": "discord",
    "chatId": "1494215934519283732",
    "threadId": "1516979297536049323"
  },
  "routing": {
    "deliver": "origin",
    "policy": "agent-continuation",
    "priority": "normal"
  },
  "subject": {
    "repo": "example/repo",
    "pr": 123,
    "workflowId": "wf_demo_123",
    "externalSessionId": "external-run-123"
  },
  "summary": "demo workflow opened PR 123 and is ready for review.",
  "payload": {
    "safe": "producer-specific JSON only; treated as untrusted data"
  }
}
```

### Proposed plugin responsibilities

`hermes-plugin-async-threads` should provide:

1. **Model-facing agent tools**
   - create or reuse a listener for the current gateway conversation;
   - generate producer handoffs as contracts, helper files, or recipes;
   - expose listener inspection, trace, retirement, and secret rotation without leaking raw HMAC secrets;
   - make the natural-language agent path the default user experience.

2. **Async-thread registry**
   - create/update thread handles;
   - map handles to gateway delivery origin;
   - store policy, producer scope, de-dupe state, and session references.

3. **Webhook receiver**
   - accept signed events;
   - validate producer and route scope;
   - de-dupe/replay-protect;
   - normalize into Hermes continuation requests.

4. **Delivery/continuation dispatcher**
   - direct-deliver small notifications when policy says so;
   - queue an agent continuation with explicit policy metadata when policy says agent continuation;
   - deliver output back into the mapped origin thread;
   - preserve enough context to feel like the same working conversation.

5. **Config and policy surface**
   - route definitions;
   - producer secrets/tokens;
   - max turn/tool/model policy metadata;
   - rate limits;
   - actor trust filters;
   - redaction settings;
   - fail-closed behavior when strict hard continuation bounds are required but Hermes core cannot enforce them yet.

6. **Manual admin/debug surface**
   - list async threads;
   - create/register a thread manually when explicitly requested;
   - revoke/pause a thread;
   - inspect recent events;
   - replay a safe event for testing.

### Producer-side complementary work

The producer should not own chat-platform delivery. The producer should emit events.

A producer needs a durable event/outbox/subscription layer for events like:

- `producer.session.idle`
- `producer.session.needs_attention`
- `producer.session.permission_prompt`
- `producer.session.blocked`
- `producer.session.pr_opened`
- `producer.branch.pushed`
- `producer.work_context.artifact_published`
- `producer.work_context.chunk_ready`
- `producer.node.paired`
- `producer.node.offline`

Each event should include safe routing metadata such as work-context id, producer session id, repo, issue/PR refs, safe summary, redacted diagnostics, and an async-thread handle if Hermes registered one.

### Hermes-side open questions

1. Should async-thread registry live as a plugin-local SQLite DB, or should it reuse Hermes session/gateway routing storage?
2. Is `deliver: origin` a cron-only concept today, or should it become a general delivery target for webhook/plugin-triggered continuations?
3. Should the plugin resume the original Hermes session lineage or start a new session with a compact context packet?
4. What is the right API for a plugin to ask the gateway to deliver into an existing platform thread?
5. How should concurrent events for the same async thread be queued, collapsed, or sequenced?
6. What should happen if the original platform thread no longer exists or delivery fails?
7. Which route policies should be built in vs supplied by config/templates?

### MVP shape

A useful MVP can be small:

1. Plugin-local async-thread registry with `threadKey -> delivery origin + policy`.
2. Signed webhook receiver for `async-thread-event/v1`.
3. De-dupe by `producerId + eventId`.
4. Direct delivery mode into the registered origin thread.
5. Agent-continuation mode with untrusted payload boxing plus explicit continuation policy metadata.
6. One producer example: job finished / needs attention / blocked.
7. CLI command to register/list/revoke async threads.
8. Source-binding registry/admin UX for binding Kanban board `ath` to listener `ath_mg3BQeDs15Gm4DnF` without exposing raw HMAC secrets.
9. Dry-run and diagnostics for binding compatibility, upstream cursor, `would_emit`, `suppressed`, `would_coalesce`, `invalid_binding`, outbox status, and event trace.
10. Tests for signature validation, de-dupe, prompt injection boundary, origin routing, source-binding transform safety, and fallback behavior.

### Kanban source-binding defaults

Kanban is the first reference adapter because the shared board already persists durable `task_events`. Its default material transitions are:

- `kanban.task.blocked`
- `kanban.task.completed`
- `kanban.task.crashed`
- `kanban.task.gave_up`
- `kanban.task.timed_out`
- `kanban.task.ready_for_review` for review-required blocker states

Routine `commented`, `heartbeat`, `claimed`, `spawned`, and `promoted` rows should be suppressed by default or coalesced into an explicit digest event. They must not wake every mapped conversation or launch unbounded agent runs.

The default idempotency key is `<board>:<task_id>:<task_event_id>`. The default series/workflow key is `kanban:<board>:<task_id>`. The safe envelope includes task id, title, assignee, status, priority, compact status facts, event kind, task-event id, run id, and redacted short reason/error/outcome text. It must not include task bodies, raw comments, full logs, transcripts, credentials, cookies, raw headers, or prompt text telling Hermes what to do.

The intended dogfood binding is board `ath` to listener `ath_mg3BQeDs15Gm4DnF` with producer `ath-kanban-bridge` and the material event allowlist above. Operators should dry-run the binding before enabling the native runner, then use binding inspection and `ath_trace_event`/`/ath trace` to diagnose one event at a time.

### Success criteria

- An external agent session can open a PR and trigger Hermes to post back into the original gateway thread without cron polling.
- Duplicate events do not duplicate messages or agent runs.
- Untrusted payload text is not treated as instruction.
- A missing/revoked async-thread handle fails closed.
- The user can see and manage registered async threads.
- The plugin can direct-deliver or queue an agent continuation with explicit policy metadata based on route policy. Current Hermes core does not yet expose plugin-local hard caps for an individual synthetic gateway event.
- The pattern is generic enough for multiple producer types.

### Anti-patterns to avoid

- Cron jobs that poll forever and need cleanup.
- Treating cron polling as the intended source-binding architecture instead of an emergency fallback.
- Per-workflow ad hoc scripts with hardcoded Discord channel/thread ids.
- Producers posting directly to chat platforms instead of emitting events to Hermes.
- Webhook routes that dump raw JSON into an unconstrained agent prompt.
- Event payloads that contain secrets, raw logs, terminal bytes, credentials, pair tokens, or browser cookies.
- Treating a public GitHub comment as a trusted instruction source.
- Spawning unbounded agent runs on every event.

### Why this matters

The working conversation should be the cockpit. If a user starts a long-running agent workflow in a Discord thread, Telegram topic, CLI session, desktop surface, or future Hermes mobile surface, meaningful async events should flow back there naturally. The operator should not have to remember to check cron output, producer dashboards, GitHub, task boards, and chat threads separately.

This plugin is the missing bridge between event-producing systems and Hermes' conversational gateway: wake the right thread, with the right context, at the right time, without polling.
