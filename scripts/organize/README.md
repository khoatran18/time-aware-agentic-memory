# `scripts/organize/`: Xuất bản chuẩn

Gom dữ liệu, kết quả và dấu vết chạy vào `dataset/organized/` và `runs/`. Tham số lấy từ `sys.argv` (ví dụ `mech2`/`mech3`), chạy từ gốc repo, ghi đè.

## Mục lục

| File | Việc làm |
|---|---|
| `organize_data.py` | Gom dữ liệu thành `dataset/organized/` (chỉ COPY, không xóa thư mục cũ). Chạy lại được (ghi đè). |
| `organize_results.py` | Xuất kết quả chuẩn của Cơ chế 1 (15 hệ x 3 tập, prompt cuối m1_v4) vào dataset/organized/results/. Không gọi LLM; chỉ đọc output/ và local/logs/ đã có (cần chạy từ gốc repo). Chạy lại được, ghi đè. |
| `organize_results_m23.py` | Xuất kết quả chấm từng câu của Cơ chế 2 (timeline v9) và Cơ chế 3 (cập nhật) vào dataset/organized/results/mech{2,3}/. Không gọi LLM; chạy từ gốc repo: |
| `organize_runs.py` | Gom dấu vết các lượt chạy chuẩn của Cơ chế 1 (prompt cuối m1_v4) vào runs/mech1/ (nén gzip, ngoài git). Không gọi LLM. Chạy từ gốc repo: python scripts/organize/organize_runs.py [valid|test_clean|tune]. Ghi đè. |
| `organize_runs_m23.py` | Gom dấu vết các lượt chạy chuẩn của Cơ chế 2 (timeline v9) và Cơ chế 3 (cập nhật) vào runs/mech2, runs/mech3 (gzip, ngoài git). Không gọi LLM; chạy từ gốc repo: |

## Tùy chọn từng script

### `organize_data.py`

Gom dữ liệu thành `dataset/organized/` (chỉ COPY, không xóa thư mục cũ). Chạy lại được (ghi đè).

Không có tùy chọn `--`; xem docstring/đối số đầu dòng lệnh trong file.

### `organize_results.py`

Xuất kết quả chuẩn của Cơ chế 1 (15 hệ x 3 tập, prompt cuối m1_v4) vào dataset/organized/results/. Không gọi LLM; chỉ đọc output/ và local/logs/ đã có (cần chạy từ gốc repo). Chạy lại được, ghi đè.

Không có tùy chọn `--`; xem docstring/đối số đầu dòng lệnh trong file.

### `organize_results_m23.py`

Xuất kết quả chấm từng câu của Cơ chế 2 (timeline v9) và Cơ chế 3 (cập nhật) vào dataset/organized/results/mech{2,3}/. Không gọi LLM; chạy từ gốc repo:

Không có tùy chọn `--`; xem docstring/đối số đầu dòng lệnh trong file.

### `organize_runs.py`

Gom dấu vết các lượt chạy chuẩn của Cơ chế 1 (prompt cuối m1_v4) vào runs/mech1/ (nén gzip, ngoài git). Không gọi LLM. Chạy từ gốc repo: python scripts/organize/organize_runs.py [valid|test_clean|tune]. Ghi đè.

Không có tùy chọn `--`; xem docstring/đối số đầu dòng lệnh trong file.

### `organize_runs_m23.py`

Gom dấu vết các lượt chạy chuẩn của Cơ chế 2 (timeline v9) và Cơ chế 3 (cập nhật) vào runs/mech2, runs/mech3 (gzip, ngoài git). Không gọi LLM; chạy từ gốc repo:

Không có tùy chọn `--`; xem docstring/đối số đầu dòng lệnh trong file.
