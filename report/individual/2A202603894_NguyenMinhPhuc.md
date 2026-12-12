# Báo cáo cá nhân · Day26 Release gate — NguyenMinhPhuc-2A202603894

## 1. Thông tin

- Họ tên: Nguyễn Minh Phúc
- MSSV (trùng `student.yaml`): 2A202603894
- Email:
- Link repository: https://github.com/NgMinPhuc/K5-Track2-DAY26-NguyenMinhPhuc-2A202603894-LLMOps-AgentOps-Release-Observability
- Dataset version: `ds-067ad5afb7` (main), `ds-5e9527e561` (peak)
- Hệ điều hành / Python: macOS 15.7.9 / Python 3.11.9
- Langfuse: vùng JP (`https://jp.cloud.langfuse.com`)

## 2. CP1 — Trace agent ADK

Log: [cp1-run.log](../../submission/evidence/cp1-run.log). Model: `gemini-3.5-flash-lite` (xem mục 8).

| Example | Trace id | Nội dung |
|---|---|---|
| 1 | `2ee8c62c7d57399daffd3a7dc32b6bae` | `agent_run [hello_agent]` → `call_llm` → `say_hello` → `call_llm` |
| 2 | `fe5136d5eae6581cbf7efdb9ad1701f3` | tên `hello-agent-request`, tag `google-adk`, `cookbook`, metadata `example=named-trace` |
| 3 | `d8cb918b9a1004f6488516ab94068b9f` | `research-pipeline`: `agent_run [researcher]`, rồi `agent_run [writer]` |
| 4 | `3922ddf52da2fb549ef3c82b5242534d` | `adk-request`, score `user-feedback`=1 |

Ảnh: [cp1-trace-example1](../../submission/evidence/cp1-trace-example1.png), [cp1-trace-named](../../submission/evidence/cp1-trace-named.png), [cp1-trace-named-metadata](../../submission/evidence/cp1-trace-named-metadata.png), [cp1-trace-named-list](../../submission/evidence/cp1-trace-named-list.png), [cp1-trace-pipeline](../../submission/evidence/cp1-trace-pipeline.png), [cp1-trace-score](../../submission/evidence/cp1-trace-score.png)

**Vì sao Example 2 dùng `run_async()`:** `propagate_attributes` lưu tên, tag, metadata vào OTel context của luồng/coroutine hiện tại. `run_async()` chạy trong cùng coroutine nên span ADK thừa hưởng context đó. `run()` đẩy agent sang một thread khác, context không đi theo. Trong lần chạy của tôi, `fe5136d5…` (run_async) có tên và tag, còn `2ee8c62c…` (run) không có.

## 3. CP2 — Release unit và baseline

- Digest v1: `sha256:417e8368e80dc27a`.
- **Trong digest:** `model`, `params`, `prompt`, `tools` vì chúng quyết định hành vi. **Ngoài digest:** `name`, `description`, `commit_message` vì chỉ mô tả; sửa chúng không tạo ra bản mới. Key được sắp xếp trước khi băm nên thứ tự viết không ảnh hưởng.

Baseline v1 ([report](../../submission/reports/eval-v1-417e8368.json)):

| score | category | priority | escalate | json_valid | tool_error | p95 | cost/item |
|---|---|---|---|---|---|---|---|
| 70.0% | 85% | 65% | **60%** | 95% | 0% | 1074 ms | $0.000064 |

Field yếu nhất là `escalate`:

- `b0a1a468ea9f41ce6e2d5b32ea671375` (T001, đơn quá hạn 2 ngày): output `escalate=true`, đúng là `false`.
- `f0bf1a84476546fd1d6e8a0c2e3bc5d6` (T046, VIP trễ 7 ngày): output `escalate=false`, đúng là `true`.

Ảnh: [cp2-langfuse-filter-v1](../../submission/evidence/cp2-langfuse-filter-v1.png), [cp2-trace-escalate-T001](../../submission/evidence/cp2-trace-escalate-T001.png), [cp2-trace-escalate-T046](../../submission/evidence/cp2-trace-escalate-T046.png)

v1 không có luật escalate trong prompt nên sai theo cả hai chiều.

**Sửa `v1.yaml` sau khi đăng ký** (temperature 0.2 → 0.3): CLI dừng, báo digest `f749318531a3be89` khác `417e8368e80dc27a` ([log](../../submission/evidence/cp2-v1-tampered.txt)). Như vậy là đúng: nếu cho sửa tại chỗ thì "v1" không còn là thứ đã được đo, và rollback về v1 sẽ chạy một bản chưa ai kiểm tra.

## 4. CP3 — Eval gate

- **INCONCLUSIVE** ([log](../../submission/evidence/cp3-gate-inconclusive.txt)): v1 với `--limit 10` so baseline, lý do `n=10 < min_samples=15`, exit 2.
- **Bundle thử** `scratch/v1-temp.yaml` (temperature 0.8) ([log](../../submission/evidence/cp3-gate-scratch.txt)): **PASS**. `escalate` tụt 60% → 55%, score 70.0% → 68.3%, `score_drop=0.0167` ≤ 0.02. Năm check đều đạt, dù chất lượng có giảm nhẹ: ngưỡng 2 điểm với 20 ticket không bắt được mức tụt một field của một ticket.
- **INCONCLUSIVE khác FAIL:** FAIL là đủ bằng chứng và thấy không đạt. INCONCLUSIVE là chưa đủ bằng chứng để nói gì. Coi nó là PASS thì chỉ cần làm hỏng judge hoặc chạy ít mẫu là lọt gate. Ở lần `paused` của tôi, coverage 75% cho score 84.4% so 75.6%, khác hẳn số đo đủ mẫu (81.7% so 70.0%).
- **Vì sao `score_drop` so với baseline:** câu hỏi khi phát hành là bản mới có tệ hơn bản đang chạy không. Ngưỡng tuyệt đối sẽ cho qua một bản tụt vài điểm nhưng vẫn trên ngưỡng.

## 5. CP4 — Candidate và phát hành

`v2.yaml` (`sha256:2ec9cd9efc8e6c43`) thêm vào prompt: định nghĩa từng category, luật P1/P2/P3 và luật escalate (`true` khi P1). Model, params, tools giữ nguyên. Mục tiêu là `escalate` (60%) và `priority` (65%).

| Metric | v1 | v2 |
|---|---|---|
| score | 70.0% | 81.7% |
| category / priority / escalate | 85 / 65 / 60% | 85 / 80 / 80% |
| json_valid | 95% | 95% |
| p95 latency | 1074 ms | 1144 ms |
| cost / item | $0.000064 | $0.000090 |

- **Đánh đổi:** prompt dài hơn làm cost ×1.41 (giới hạn 2.0) và p95 ×1.07 (giới hạn 1.3). `category` không đổi.
- **Còn yếu:** T049 vẫn sai cả ba field và T018 vẫn sai category ở v2. `json_valid` nằm đúng sát ngưỡng 95%.
- `paused`: `rel-d177cb0711` ([log](../../submission/evidence/cp4-release-paused.txt)). `promoted`: `rel-a30d26f5f3` ([log](../../submission/evidence/cp4-release-promoted.txt)).
- PR check xanh: https://github.com/NgMinPhuc/K5-Track2-DAY26-NguyenMinhPhuc-2A202603894-LLMOps-AgentOps-Release-Observability/pull/1 ([ảnh](../../submission/evidence/cp4-pr-green.png))
- So trace cùng ticket:
  - T001: v1 `42f6cff1e270b8bea4e9e444d372203e` (sai escalate) → v2 `7b7c310bcba574948d1c7014cd1d4789` (đúng).
  - T046: v1 `61fa920384077e8abd463aa22108b505` (sai escalate) → v2 `2abe9316105d785f9e0ed7e7ba9ae5bc` (đúng).

Ảnh so sánh T001: [cp4-trace-v1-T001](../../submission/evidence/cp4-trace-v1-T001.png), [cp4-trace-v2-T001](../../submission/evidence/cp4-trace-v2-T001.png)

## 6. CP5 — Báo cáo sự cố hotfix

**Timeline** (UTC, 2026-12-12):

| Giờ | Sự kiện | Release id |
|---|---|---|
| 16:18:36 | `make-fault` sinh `v3-hotfix.yaml`, mở PR #2, check đỏ | — |
| 16:19:25 | `release` → BLOCKED | `rel-323f4b63be` |
| 16:19:31 | override → OVERRIDE-PROMOTED, production = v3 | `rel-51cf620ab9` |
| 16:19:31 | `eval --label production` thấy regression cost/latency | — |
| 16:19:35 | rollback → production = v2 | `rel-6817e6ed3c` |

**Thay đổi** ([diff](../../submission/evidence/cp5-make-fault-diff.txt)): chỉ một trường, `model: logix-mini → logix-pro`, kèm commit message "Nâng model để tăng chất lượng phân loại".

**Nguyên nhân gốc:** `logix-pro` chậm và đắt hơn nhiều. Chất lượng thật sự tăng (score 81.7% → 90.0%, escalate 80% → 95%), nhưng vượt giới hạn vận hành:

| Ticket | Trace v2 | Trace v3 | Latency | Cost |
|---|---|---|---|---|
| T001 | `7b7c310bcba574948d1c7014cd1d4789` | `1fe7fb1b4a71c97790aacbce90d318e1` | 1079 → 1935 ms | $0.0000909 → $0.001515 |
| T046 | `2abe9316105d785f9e0ed7e7ba9ae5bc` | `067ed728bc8d347bc68fde902373867b` | 1047 → 1905 ms | $0.0000925 → $0.0015425 |

Ảnh: [cp5-trace-hotfix-1](../../submission/evidence/cp5-trace-hotfix-1.png), [cp5-trace-hotfix-2](../../submission/evidence/cp5-trace-hotfix-2.png)

Check hỏng: `p95_latency_ratio = 1.75` (≤ 1.3) và `cost_ratio = 16.77` (≤ 2.0).

**Tác động:** v3 giữ nhãn production khoảng 4 giây trong lab. Nếu chạy thật, cost mỗi ticket gấp khoảng 17 lần, p95 tăng từ 1144 lên 2004 ms.

**Nếu policy chỉ có ngưỡng tuyệt đối:** không bắt được. `json_valid` 95% ≥ 95% và `tool_error` 0% ≤ 5% đều đạt, score còn cao hơn. Chỉ hai check tương đối về cost và latency chặn được.

**Override:** `emergency-promotion-v1`, ticket `INC-2601`, lý do "Sales yêu cầu lên ngay trong đêm; chấp nhận vượt cost/latency tạm thời, sẽ rollback sau khi quan sát". Nên kiểm soát bằng: người duyệt khác người đề xuất, thời hạn tự hết hiệu lực, ticket được xác thực thật, và cảnh báo ngay khi có override.

**Rollback:** `python src/run.py rollback --to-version 2 --reason "..." --ticket INC-2601`, mất 1.51 giây ([log](../../submission/evidence/cp5-rollback.txt)). Chỉ cần registry và version v2 còn nguyên. Nhanh hơn rollback code vì chỉ dời nhãn, không build, test hay deploy lại.

**Phòng ngừa:** đổi `model` cần người duyệt thứ hai; thêm trần cost tuyệt đối mỗi ticket để cost không trôi dần qua nhiều lần phát hành; override yêu cầu hai người; CODEOWNERS cho `release/`.

PR check đỏ: https://github.com/NgMinPhuc/K5-Track2-DAY26-NguyenMinhPhuc-2A202603894-LLMOps-AgentOps-Release-Observability/pull/2 (không merge, [ảnh](../../submission/evidence/cp5-pr-red.png)).

## 7. Bonus

**B1 — Canary.** `tests/test_my_canary.py` kiểm tra: (1) 200 session giữ nguyên cohort khi tăng 5% → 25% → 50% → 100%; (2) sau `abort`, session mới đi stable, session canary cũ vẫn giữ để drain. Hash ổn định vẫn chưa đủ vì bucket cố định nhưng ngưỡng thì đổi: session có bucket 10 là stable ở 5% và thành canary ở 25%. Phải lưu cohort ở lượt đầu.

**B2 — Drift.** PSI = **0.4013** (> 0.2, mức `drift`), chủ yếu do `giao_tre` 35% → 57.5% và `hang_hong` 20% → 5% ([log](../../submission/evidence/b2-drift.txt)). Cùng bundle v2 trên dữ liệu cao điểm ([log](../../submission/evidence/b2-eval-peak.txt)): score 81.7% → 80.0%, priority 80% → 75%, json_valid **95% → 90%**, thấp hơn ngưỡng gate. Vậy metric có đổi dù bundle không đổi.

Đề xuất cảnh báo: PSI 0.1–0.2 thì theo dõi; cảnh báo khi PSI > 0.2 **liên tục 2–3 cửa sổ**, mỗi cửa sổ vài trăm ticket, hoặc kèm metric giảm. PSI trên 20 ticket dao động mạnh nên không đủ để báo động một mình.

## 8. Khó khăn và cách xử lý

- **Langfuse 401:** `LANGFUSE_BASE_URL` trỏ vùng EU trong khi project ở JP. Đổi sang `https://jp.cloud.langfuse.com`.
- **Gemini 429:** free tier giới hạn 5 request/phút cho model mặc định, script dừng ở Example 4. Chạy lại với `GEMINI_MODEL=gemini-3.5-flash-lite`.
- **Workflow không chạy trên PR:** repo là fork nên phải bật Actions trong tab Actions, rồi đóng/mở lại PR.
- **zsh** không tách biến `$R` thành nhiều từ; đổi sang hàm shell.

## 9. Tự đánh giá

- Điểm tự chấm (dự kiến, coach quyết định): C2–C5 đã đủ code, report, audit và PR; C1 và phần ảnh trace của C2, C4 phụ thuộc ảnh Langfuse. Bonus B1, B2 đã làm.
- Điều học được nhiều nhất: gate phải so cả chất lượng lẫn cost/latency với baseline. Hotfix của tôi tăng score từ 81.7% lên 90.0% nhưng cost gấp 16.77 lần, ngưỡng tuyệt đối về chất lượng không chặn được.

## 10. Tài liệu tham khảo

- Tài liệu: README, CHECKPOINTS, RUBRIC của lab; slide Day26.
- Công cụ AI: Claude Code (Anthropic) viết code TODO CP1–CP4 và bonus, viết `v2.yaml`, chạy các lệnh CLI, mở/merge PR và soạn bản nháp báo cáo này.
