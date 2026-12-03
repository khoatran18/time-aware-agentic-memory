# Các bản prompt ingest M1 (q1 đến q8) và các sửa đi kèm

Ngày ghi: 2026-12-02. File prompt: `src/tam/llm/prompts/archive/ingest_extra_m1_q<N>.md` (q9 đang dùng là `src/tam/llm/prompts/ingest_extra_m1.md`; `base` = `ingest_m1.md`; trước 2026-12-02 nằm ở `docs/eval/17_ingest_prompt_tune/prompts/ingest_m1_q<N>.md`, đã xóa vì trùng). Kết quả chi tiết, bảng và nhận xét: `../17_INGEST_PROMPT_TUNE_20PAGES.md` (mục 2 đến 17). Prompt viết bằng tiếng Anh theo quy ước ingest; ghi chú này bằng tiếng Việt.

Chung cho mọi lần chạy: mỗi cấu hình một lần, thinking tắt, cache riêng mỗi tag (`data/llm_cache/ingest_<model>_<tag>/`). Model: `base`, `q1`, `q2` chạy trên Qwen2.5-14B (Kaggle); các bản `gpt_*` chạy trên GPT-4o-mini (Surplus, ghim nhà cung cấp OpenAI). Prompt mặc định hiện tại của repo là v3 (`decisions/03_PROMPT_CHANGELOG.md`); các bản dưới đây chưa vào repo.

## 1. Dòng phả hệ các bản prompt

| Bản | Dựng trên | Thay đổi so với bản trước | Lý do (lỗi đã thấy) |
|---|---|---|---|
| `base` (= v3) | | prompt ingest chính thức hiện tại | |
| **q1** | v3 | (1) mỗi chunk phải có một mục trả về; (2) ngày viết thành chuỗi JSON, không phải số trần | LLM bỏ mục, hoặc trả `1976` dạng số làm hỏng phân tích |
| **q2** | q1 | liệt kê mọi ngày trong chunk, `end` không sớm hơn ngày muộn nhất; thêm 3 ví dụ ngắn | chunk giới thiệu có sự nghiệp bị gán `end` = ngày sinh hoặc ngày đầu |
| **q3** | q2 | thêm trường `dates` viết TRƯỚC `start`; sửa ví dụ đầu ra | ép model đọc hết ngày trước khi chọn `start`, `end` |
| **q4** | q3 | (1) chunk có từ hai năm khác nhau thì `end` bắt buộc có giá trị; (2) chunk không ngày kế thừa mốc từ chunk gần nhất cùng tiêu đề; thêm 2 ví dụ | `end` null dù chunk nhiều năm; chunk không ngày bị bỏ |
| **q5** | q4 | thêm mục "Worked examples in the full output format": 2 tài liệu mẫu tự bịa (Tomas Brandt, Port of Valmora), mỗi tài liệu 6 chunk, đầu vào `[i] ...` đúng định dạng và JSON đầy đủ các trường | các bản trước chỉ có ví dụ rời, chưa có ví dụ trọn vẹn |
| q6 | **q5** | viết lại mô tả `reason_end_date` (null chỉ khi chunk có đúng một mốc); thêm ví dụ "since 2014" thành `ongoing` | `end` null dù lý do nêu mốc muộn |
| q7 | **q5** (không phải q6) | `dates` được mô tả là quét hết văn bản, rỗng chỉ khi không có năm; mục "Reading dates written in words" (mid-2009, late June 2013, thập niên, đầu mục danh sách); mục "Check before you answer" (đủ mục, không để `dates` rỗng khi chunk có năm, lý do viết riêng); đổi hai câu lý do mẫu "No date anywhere..." | model chép câu lý do mẫu rồi bỏ qua năm có sẵn |
| **q8** | q7 | mục "The year checklist under each chunk": dưới mỗi chunk có dòng `(Years found in this chunk by a text scan: ...)`, mỗi năm phải nằm trong `dates` hoặc bị loại kèm lý do | q7 vẫn còn 19 chunk có năm mà `dates` rỗng; phần quét năm giao cho mã, model chỉ quyết năm nào là ngày của sự kiện |

## 2. Sửa trong mã thử nghiệm (không phải prompt)

Tất cả nằm ở `scripts/run.py` (bản sao của `local/tune_ingest/run.py`); repo `src/` chưa đổi.
- `--profile`, `--batch-size`, đếm token vào/ra/cache đọc, thời gian (callback `UsageMetadataCallbackHandler`).
- Trường `dates` thêm vào schema cục bộ (`ChunkTime` của repo không có trường này nên pydantic bỏ qua và cache không lưu `dates`; mọi lần chạy trước q6 có `dates` rỗng trong cache). Mô tả trường được viết lại ở q7: "quét hết các năm của sự kiện trong văn bản".
- `--retry-missing`: sau mỗi lệnh gọi, nếu thiếu mục cho một số chỉ số thì gọi lại chỉ cho các chunk đó (tối đa 2 lần). Cần vì model dừng sớm cuối lô (Mellon 8/11, Rezidor 16/17).
- `--year-hints`: thêm dòng quét năm bằng regex dưới mỗi chunk (dùng cho q8).
- `scripts/end_from_dates.py` (không gọi LLM, chỉ đo): `end` rỗng và `dates` có từ hai năm thì `end` = mốc muộn nhất của `dates`. q8: T20 14 lên 20, T20b 16 lên 17, A20 30 lên 32 (mục 19 note chính; chưa kiểm bằng truy hồi vì chấm không phạt `end` quá dài).
- `scripts/regex_rescue.py` (không gọi LLM, chỉ đo): chunk model trả null mà văn bản có năm thì gán `start` = năm sớm nhất, `end` = muộn nhất. Cộng 2 chunk vàng ở cả ba tập (mục 16).
- `local/tune_ingest/inherit_test.py` (suy mốc bằng `infer_time.py`): không giúp T20b (mục 15); cộng ở T20 nhưng chưa kiểm bằng truy hồi thật.

## 3. Kết quả theo bản (chunk vàng đạt cả hai, nhãn Claude tự đọc)

| Tập (số chunk chấm) | M1 gốc | base | q1 | q2 | q3 | q4 | q5 | q6 (lô 30 / lô 12) | q7 | q8 |
|---|---|---|---|---|---|---|---|---|---|---|
| A20 dev.hard (38) | | 14 | 16 | 21 Qwen / 16 GPT | 20 | 20 | 28 | | | **30** |
| T20 tune (24) | 18 | | | 14 | 14 | 14 | 15 | 12 / 11 | | 14 |
| T20b tune mới (23) | 16 | | | | | | 14 | | 13 | **16** |
| (tham chiếu) v3 gốc trên GPT: T20 / T20b | 18 / 16 | | | | | | | | | v3: 11 / 11 |

Lỗi lọc cứng trên A20 (60 câu): base 19, q1 5, q2 Qwen 5, q2 GPT 8, q3 8, q4 8, q5 9, q8 **5**. Chunk không mốc: ingest gốc T20 90/541, T20b 56/319; q8 207/541 và 100/319.

## 4. Điều đã học (ngắn)

- `end` ảnh hưởng điểm xếp hạng, không phải bộ lọc cứng; lọc cứng chỉ do `start` (null hoặc muộn hơn mốc hỏi). Số liệu "lọc nhầm" cũ gộp hai việc (mục 6 note chính).
- Đưa quy tắc "nếu lý do nói không biết thì `end` null" làm model chép lý do ra ngoài rồi bỏ trống `end`; nhưng viết lại mô tả (q6) và đổi cỡ lô (12 thay 30) đều không cải thiện điểm vàng.
- Ví dụ trong prompt bị chép nguyên văn (câu lý do "No date anywhere for this fact..."): ví dụ cần đa dạng và không chứa câu kết luận dùng chung.
- Model chỉ nghe lệnh viết thêm ở mức hạn chế; chỗ đo được hiệu quả là khi phần cơ học (quét năm, hỏi lại chunk thiếu) giao cho mã.
- Cảnh báo: T20b, T20, A đều đã được dùng để tìm lỗi hoặc tune, chưa có tập hoàn toàn chưa thấy; chưa kết luận khác biệt giữa q8 và M1 gốc (chênh 0 đến 4 chunk trên 23 đến 38 chunk).

## 5. Việc còn lại

1. Sửa `end` của q8 (dòng quét năm chỉ để kiểm `dates`, không quyết định `end`); mất 6 chunk trên T20.
2. Kiểm trên 20 trang `tune` mới (cần chọn và đọc nhãn), đo bằng truy hồi thật (`hit@5`, `mrr`) thay cho chỉ nhãn chunk.
3. Nếu chọn q8: thêm `dates`, bước hỏi lại và dòng quét năm vào `src/tam/ingestion/time_extraction.py` (hiện chỉ có ở script thử), tạo `ingestion_time_v4.md` theo quy ước `decisions/03`.


## 6. Đối chứng v3 gốc trên GPT (mục 18 note chính)

Cùng prompt M1 v3 chạy trên GPT-4o-mini: không mốc T20 256/541, T20b 129/319 (nhãn cũ 90 và 56); chunk vàng 11/24 và 11/23. Nghĩa là chênh số chunk không mốc với nhãn cũ chủ yếu do model khác (nhãn cũ do DeepSeek); q8 cải thiện so với v3 trên cả hai tập (null 207 và 100; chunk vàng 14 và 16).
