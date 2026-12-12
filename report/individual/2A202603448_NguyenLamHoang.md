# Báo cáo cá nhân Day26 · Release gate LogiX-VN

## 1. Thông tin

- Họ tên **Nguyễn Lâm Hoàng**, MSSV **2A202603448**.
- Email liên hệ ghi trong cấu hình Git của repo. [Repo bài lab](https://github.com/hoangnguyenai/K5-Track2-DAY26-NguyenLamHoang-2A202603448-LLMOps-AgentOps-Release-Observability).
- Windows, Python 3.12.10. Dataset chính `ds-6f7e62af05` và dataset cao điểm `ds-18b27c6d8c`, mỗi lần eval đầy đủ gồm 20 ticket.
- MSSV xác định bộ ticket và biến thể hotfix. Trong lần này, bộ `ds-6f7e62af05` đi cùng hotfix đổi model. Mock LLM dùng seed riêng của mỗi ticket, nên cùng bundle và cùng bộ ticket cho ra cùng output và metric khi chạy lại. Mỗi lần chạy có mã run và trace riêng.

## 2. CP1 · Trace Google ADK

Cả bốn ví dụ chạy xong với Gemini. Span, token và score đã được đối chiếu trên Langfuse Cloud. Có thể tra các mã trace trong dự án Langfuse có quyền truy cập. [Ảnh tổng quan Langfuse](../../submission/evidence/langfuse-dashboard-overview.png) · [Log chạy ADK](../../submission/evidence/cp1-adk.txt) · [Span và score từ API Langfuse](../../submission/evidence/cp1-langfuse.txt).

| Ví dụ | Kết quả quan sát |
|---|---|
| 1 · Chào bằng tool | Hai lượt gọi model bao quanh span TOOL `say_hello`. `276cb1adee8b683cbb95fd007e9b2ea1`. [Ảnh span và output của tool](../../submission/evidence/cp1-trace-example1.png) |
| 2 · Trace có tên | Span `say_hello` mang trace name `hello-agent-request`, tags `google-adk`, `cookbook` và metadata `example=named-trace` đối chiếu qua API. `0af0d736de2470d1f23120e8e7258c20`. [Ảnh thẻ trace](../../submission/evidence/cp1-trace-named.png) |
| 3 · Pipeline | `researcher` (436 token tổng) ghi `research_notes` vào session state. `writer` (722 token tổng) đọc lại ghi chú và tóm tắt thành một câu. Hai agent có span riêng. `b4fe78e52b0b6efc4f05b1d4b2b59348`. [Ảnh cây span](../../submission/evidence/cp1-trace-pipeline.png) |
| 4 · Score | Score NUMERIC `user-feedback=1`, comment `The answer was helpful.`, gắn trực tiếp vào trace chứa span `adk-request`. `0262b56fd6b9f84b4bc0ba0bd8b4ce44`. [Ảnh điểm feedback](../../submission/evidence/cp1-trace-score.png) |

`runner.run()` của ví dụ 1 chạy agent trên luồng nền, bên ngoài ngữ cảnh OTel hiện tại của `propagate_attributes`. `runner.run_async()` của ví dụ 2 chạy trong cùng ngữ cảnh nên span con của tool cũng nhận tên, tag và metadata. Có thể so span `say_hello` ở hai trace trên để thấy khác biệt.

## 3. CP2 · Digest và baseline

Digest v1 là `sha256:417e8368e80dc27a`. Digest lấy bốn trường chi phối hành vi (`model`, `params`, `prompt`, `tools`), chuẩn hóa JSON theo thứ tự key rồi lấy 16 ký tự đầu của SHA-256. `name`, `description` và `commit_message` mô tả bundle nên thay chúng vẫn giữ nguyên định danh. Khi thử tăng temperature của một bản sao v1 lên 0,3 trong thư mục tạm, CLI từ chối eval vì digest của file thành `sha256:f749318531a3be89` nhưng registry vẫn ghi digest cũ. Version bất biến giúp tái hiện đúng lần chấm và khôi phục đúng cấu hình. Nhãn `production` có thể di chuyển giữa các version. [Kiểm tra digest](../../submission/evidence/cp2-digest-check.txt) · [Registry](../../release/registry.json).

Baseline chấm đủ 20/20 ticket. Score là **71,6667%**, `category` **100%**, `priority` **45%**, `escalate` **70%**, JSON hợp lệ **100%**, lỗi tool **0%**, p95 **1.070,8 ms**, chi phí trung bình **0,000063 USD/ticket**. Bộ lọc Langfuse theo version `v1-417e8368` và run `eval-main-0a03dd1d` trả về đúng 20 trace. [Report v1](../../submission/reports/eval-v1-417e8368.json) · [Kết quả lọc Langfuse](../../submission/evidence/cp2-langfuse-baseline.txt).

Ảnh giao diện cho thấy các quan sát v1 cùng một số trace ADK do bộ lọc dùng điều kiện loại trừ. Log API ở trên xác nhận riêng 20 trace của run baseline bằng cả version và run ID. [Ảnh bộ lọc Version](../../submission/evidence/cp2-langfuse-filter-v1.png).

Hai lỗi ở trường yếu nhất `priority`:

| Ticket | Gold | v1 | Trace |
|---|---|---|---|
| T002 | P2 | P3 | `5443f2d5cada7455d27f3ba6e4438116` |
| T021 | P1 | P3 | `d7790946e01743b55864c8b58d6e16d7` |

## 4. CP3 · Eval gate

- `eval --bundle release/bundles/v1.yaml --limit 10`, rồi `gate` so với report v1 đầy đủ, trả **INCONCLUSIVE** (exit 2). Candidate có 10 ticket, thiếu 5 ticket so với ngưỡng tối thiểu 15. [Lệnh, log và kết quả](../../submission/evidence/cp3-gate-inconclusive.txt).
- `eval --bundle scratch/v1-temp.yaml` tăng temperature từ 0,2 lên 1,3 rồi `gate` với cùng baseline, trả **FAIL** (exit 1). JSON hợp lệ chỉ 80% so với ngưỡng 95%. Score giảm 25 điểm phần trăm, vượt mức giảm 2 điểm. Lỗi tool 0%, p95 1,0025× và chi phí 1,0000× đều đạt. [Lệnh, log và kết quả](../../submission/evidence/cp3-gate-scratch.txt).

`INCONCLUSIVE` có nghĩa bằng chứng chưa đủ để ra quyết định, như khi mới có 10 mẫu. `FAIL` có nghĩa đã đủ mẫu và ít nhất một kiểm tra trượt. Cả hai đều chặn promote mặc định, nhưng cách xử lý khác nhau. Trường hợp đầu cần bổ sung mẫu hoặc chờ judge. Trường hợp sau cần sửa thay đổi gây lỗi. So score với baseline trên cùng bộ ticket giúp phát hiện mức giảm có ý nghĩa so với chất lượng đang phục vụ, kể cả khi điểm sau khi giảm vẫn cao hơn một sàn cố định.

## 5. CP4 · Candidate và phát hành

Bundle v2 `sha256:1936b3ca86c118bb` thêm mô tả riêng cho P1, P2, P3 theo tác động và thời hạn xử lý. Model vẫn là `logix-mini`. Bảy trong 20 ticket được sửa đúng trường `priority` so với v1, tương ứng tăng 35 điểm phần trăm. Với T002, v1 cho P3 còn v2 cho P2 đúng gold. [Bundle v2](../../release/bundles/v2.yaml) · [Đối chiếu hai trace của T002](../../submission/evidence/cp4-langfuse-comparison.txt) · `Trace v2 49a4551f17d6634054edd6037bfd9dd9`.

[Ảnh T002 ở v1, priority P3](../../submission/evidence/cp4-trace-t002-v1.png) · [Ảnh T002 ở v2, priority P2](../../submission/evidence/cp4-trace-t002-v2.png).

| Metric | v1 | v2 |
|---|---:|---:|
| Score | 71,6667% | 83,3333% |
| Category | 100% | 100% |
| Priority | 45% | 80% |
| Escalate | 70% | 70% |
| JSON hợp lệ | 100% | 100% |
| Lỗi tool | 0% | 0% |
| p95 latency | 1.070,8 ms | 1.092,0 ms |
| Chi phí mỗi ticket | 0,000063 USD | 0,000071 USD |

p95 tăng khoảng 2,0% (1,0198×, trần 1,30×). Chi phí tăng khoảng 12,7% (1,1270×, trần 2,00×). Phần prompt bổ sung làm tăng số token đầu vào trong mock. `--judge-timeout 0.3` khiến cả hai bên chỉ chấm được 15/20 ticket (75%, yêu cầu 90%), nên release `rel-4b01b55428` dừng ở `paused` và production giữ v1. Release `rel-88067ad540` chấm đủ, gate PASS và chuyển production sang v2. [Audit](../../release/audit_log.jsonl) · [Gate lúc pause](../../submission/reports/rel-4b01b55428-gate.json) · [Gate lúc promote](../../submission/reports/rel-88067ad540-gate.json).

GitHub Actions dùng cùng lệnh `ci` đã chạy PASS cục bộ. Chủ repo sẽ push sau. Bằng chứng hiện tại là kết quả cục bộ. [Log CI cục bộ](../../submission/evidence/cp4-ci-local.txt).

## 6. CP5 · Báo cáo sự cố hotfix

Múi giờ trong bảng là GMT+7 ngày 12/12/2026. Mốc sinh hotfix có thứ tự theo log lệnh, các mốc còn lại lấy từ audit hoặc report eval. [Audit](../../release/audit_log.jsonl) · [Log sinh hotfix](../../submission/evidence/cp5-make-fault.txt).

| Giờ | Sự kiện | Mã |
|---|---|---|
| Trước 19:10:33 | `make-fault` sinh v3 từ production v2 | `sha256:cfdfe178570b007b` |
| 19:10:33 | Gate FAIL, release BLOCKED, production v2 | `rel-8641023df6` |
| 19:10:41 | Diễn tập ngoại lệ, production chuyển v3 dù gate vẫn FAIL | `rel-7a49b16c34`, `INC-26448` |
| 19:10:46 | Eval production xác nhận p95 và chi phí tăng | [Report production v3](../../submission/reports/eval-v3-hotfix-production.json) |
| 19:10:49 | Rollback về v2 | `rel-d7b91c4845` |

**Nguyên nhân gốc và tác động.** `diff` xác nhận trường pinned duy nhất thay đổi là `model`, từ `logix-mini` sang `logix-pro`. Trace cùng ticket cho thấy generation chuyển model và chi phí, độ trễ mô phỏng đều tăng. Với T002, output priority vẫn đúng P2 trong cả hai bản nhưng latency tăng từ 1.029,2 lên 1.864,6 ms và chi phí từ 0,00007260 lên 0,00121000 USD. T016 có cùng mức chênh chi phí và latency tăng từ 1.095,1 lên 1.930,5 ms. Score tổng tăng 5 điểm phần trăm lên 88,3333%, song p95 tăng từ 1.092,0 lên 1.922,2 ms (1,7603×, trần 1,30×) và chi phí mỗi ticket tăng từ 0,000071 lên 0,001183 USD (16,6620×, trần 2,00×). [Diff](../../submission/evidence/cp5-diff.txt) · [Gate FAIL](../../submission/reports/rel-8641023df6-gate.json) · [Trace đối chiếu](../../submission/evidence/cp5-langfuse-hotfix.txt).

- T002, candidate `cand-cfdfe178`. `4765107def7eb7f7c3752d34320a4770`. [Ảnh model, digest và độ trễ mô phỏng](../../submission/evidence/cp5-trace-hotfix-t002.png).
- T016, candidate `cand-cfdfe178`. `5f451fcb2d523e78b8ddba061cac1627`. [Ảnh model và chi phí](../../submission/evidence/cp5-trace-hotfix-t016.png).
- T002, production sau override `v3-cfdfe178`. `32585baf865b56e62d3eb21c7c8f3742`.

**Ngưỡng tuyệt đối.** Hai ngưỡng tuyệt đối trong `gate-v1` đều đạt, với JSON hợp lệ 100% ≥ 95% và lỗi tool 0% ≤ 5%. Nếu chỉ giữ hai ngưỡng này, gate sẽ bỏ lọt hotfix. Hai tỷ lệ so baseline đã chặn bản phát hành. Nếu đã có SLO p95 và ngân sách USD/ticket, có thể đặt thêm ngưỡng tuyệt đối cho hai metric đó để giới hạn cả mức tăng từng đợt lẫn mức tổng.

**Override và rollback.** Dùng `emergency-promotion-v1`, ticket `INC-26448`, lý do `Simulate emergency approval to verify latency and cost impact before rollback`. Quy trình thực tế nên giới hạn override cho người trực được phân quyền, yêu cầu một người duyệt, ghi reason và ticket, giới hạn thời gian và traffic, đồng thời định sẵn điều kiện rollback. Lệnh `rollback --to-version 2 --reason "Restore v2 after observing latency and cost regression in v3" --ticket INC-26448` mất **3,040 giây** tính cả thời gian CLI và mirror nhãn. Cần version v2 còn trong registry và digest còn khớp bundle, cùng với reason và ticket. Thao tác đổi con trỏ tới bundle đã đăng ký nên bỏ được các bước build, deploy lại và eval của một lần phát hành mới. [Log override](../../submission/evidence/cp5-override.txt) · [Log rollback](../../submission/evidence/cp5-rollback.txt) · [Trạng thái cuối](../../submission/evidence/cp5-status.txt).

**Phòng ngừa.** Bắt buộc chạy lại gate với baseline hiện hành trước mọi đổi model. Theo dõi p95, chi phí và chất lượng theo version đang phục vụ. Với candidate đã PASS, thử canary theo session và dừng mở session canary khi tỷ lệ vượt ngưỡng.

Check FAIL được ghi từ CI cục bộ. Hotfix được giữ trong repo để nộp và tái hiện sự cố, production cuối cùng trỏ v2. [Log CI cục bộ](../../submission/evidence/cp5-ci-local.txt).

## 7. Bonus

**B1 · Canary.** Test thứ nhất đặt một ticket vào bucket 5–24. Ticket đã mở trước khi ramp từ 5% lên 25% vẫn ở stable. Khi đóng và mở lại, ticket đủ điều kiện vào canary. Test thứ hai xác nhận abort trả đúng danh sách đang drain, giữ các session mở trong canary và đưa session mới về stable ngay cả khi tỉ lệ được tăng sau abort. Hash ổn định chỉ cố định bucket. Ngưỡng mới vẫn có thể cắt qua bucket cũ, nên router phải lưu quyết định tới lúc session đóng. [Test canary](../../tests/test_my_canary.py).

**B2 · Drift.** PSI **0,6617** ở mức drift. `giao_tre` tăng từ 25,0% trong bộ 20 ticket chính lên 57,5% trong toàn bộ pool cao điểm. `khac` giảm từ 30,0% xuống 10,0%. Khi eval cùng digest v2 trên 20 ticket được chọn từ pool cao điểm, score giảm từ 83,3333% xuống 78,3333%, category từ 100% xuống 80%, và JSON hợp lệ từ 100% xuống 90%. Priority tăng từ 80% lên 85%, escalate giữ 70%. Kết quả cho thấy thành phần đầu vào có thể làm metric dịch chuyển khi bundle giữ nguyên. Với cỡ mẫu demo 20, một ticket tương đương 5 điểm phần trăm trong một tỷ lệ đơn lẻ. Có thể cảnh báo theo dõi khi PSI ≥ 0,10, tăng mức cảnh báo khi PSI > 0,20 trong hai cửa sổ đủ mẫu liên tiếp, và đối chiếu thêm JSON hợp lệ, lỗi tool, chất lượng chấm. [Log PSI](../../submission/evidence/b2-drift.txt) · [Report v2 cao điểm](../../submission/reports/eval-v2-peak.json).

## 8. Khó khăn và cách xử lý

- Lần chạy baseline ban đầu diễn ra trước khi cài xong Langfuse. Đã chạy lại bằng CLI sau khi cài xong, rồi xác minh 20 trace theo version. Registry v1 vẫn có `langfuse_version=null` từ lúc khởi tạo cục bộ, còn v2 và v3 có prompt version mirror.
- API trace cũ trả HTTP 410 khi đối chiếu. Bằng chứng được đọc lại bằng Observations API v2 và Scores API v3. [Tài liệu chuyển đổi API](https://langfuse.com/faq/all/deprecated-api-migration).
- Đã xác thực Langfuse và chấm cả bốn ví dụ ADK. Bằng chứng trong repo gồm mã trace, bản trích xuất API và ảnh dashboard. Metadata ví dụ 2 có trong bản trích xuất API. Còn thiếu ảnh hai check GitHub Actions.

## 9. Tự đánh giá

Ước lượng theo bằng chứng hiện có và trước test ẩn. C1 **8/10**, C2 **13/15**, C3 **25/25**, C4 **17/20**, C5 **18/20**, C6 **6/10**. Bonus B1 **5/5**, B2 **5/5**. Điểm phần cần PR, ảnh và quyền truy cập có thể thay đổi khi coach kiểm tra. Bài học chính từ hotfix là một bản có thể cải thiện chất lượng, đồng thời vượt ngân sách vận hành. Gate cần kiểm tra cả hai mặt trên cùng bộ ticket trước khi dời nhãn production.

## 10. Tài liệu tham khảo

- Tài liệu lab và cơ sở chấm. [CHECKPOINTS.md](../../CHECKPOINTS.md) · [RUBRIC.md](../../RUBRIC.md) · [Policy gate-v1](../../release/policy.yaml).
- Tài liệu instrumentation ADK và API đọc bằng chứng. [Langfuse Google ADK Cookbook](https://langfuse.com/integrations/frameworks/google-adk) · [Langfuse Public API](https://langfuse.com/docs/api-and-data-platform/features/public-api).
- OpenAI Codex hỗ trợ triển khai các TODO, thiết kế v2, chạy kiểm thử và checkpoint, xác minh trace và soạn báo cáo từ các số liệu sinh bởi CLI.
