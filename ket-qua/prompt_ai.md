# Nhờ trợ lý AI viết quy tắc kiểm — Day 23 · Chặng 4

- **Người thực hiện:** Nguyễn Quốc Hưng (`2A202604038`, Vai trò D — Nhóm 36, L2)
- **Quy tắc chọn viết & kiểm chứng:** Đối chiếu EAR hai mắt với nhãn `eye=open` theo ngưỡng từng clip (`ear_vs_nhan` — `TODO-4`, `DMS × Bài 3` trong [`src/kiem_cabin.py`](../src/kiem_cabin.py)).
- **Bảo mật dữ liệu:** Chỉ cung cấp tên tệp, tên cột, định nghĩa quy tắc từ [`src/cabin_chuan.py`](../src/cabin_chuan.py) và tọa độ giả danh tổng hợp; **không dán ảnh mặt hay video** vào trợ lý AI.

---

## 1. Prompt 4 phần gửi trợ lý AI

1. **Dữ liệu vào:**
   - Đọc `dms/frames.csv` (các cột `clip`, `frame`, `eye`, …; 30 fps) và `dms/face_points.csv` (các cột `clip`, `frame`, `point_id`, `x`, `y`, `occluded`, `outside`).
   - Khoảng frame `start-end` tính cả hai đầu (inclusive). Chỉ dùng schema và tọa độ đã giả danh hóa, tuyệt đối không dùng ảnh mặt hoặc video.
2. **Quy tắc (chép chuẩn từ guideline và `src/cabin_chuan.py`):**
   - Quy ước trái/phải **tính theo ảnh**:
     - `mattrai`: point ID `14–21` (khoé `14` và `18`; hai cặp đứng `15–21` và `17–19`).
     - `matphai`: point ID `22–29` (khoé `22` và `26`; hai cặp đứng `23–29` và `25–27`).
   - Công thức EAR mỗi mắt: `EAR = (kc(p_a1, p_b1) + kc(p_a2, p_b2)) / (2 * kc(khoe_1, khoe_2))`, trong đó `diem_dung_duoc` phải loại bỏ các điểm có `occluded == 1` hoặc `outside == 1`.
   - Ngưỡng theo **từng clip** (không dùng ngưỡng cứng `0.2` cho mọi người): tính `baseline = median(EAR)` trên các frame `eye == "open"` của chính clip đó (xét riêng từng mắt).
   - Gắn cờ mỗi đoạn liên tiếp có độ dài **`>= 5` frame** mà `eye == "open"` nhưng `EAR < 0.45 * baseline`. Nếu cả hai mắt đều dưới ngưỡng trên cùng một khoảng `(start, end)` thì gộp thành 1 cờ chung để tránh trùng cờ.
3. **Kết quả ra:**
   - Thêm dòng vào `ket-qua/report_CAB-B01.csv` theo đúng 7 cột `phan, doi_tuong, vi_tri, quy_tac, muc, bai, chi_tiet`:
     - `phan = "dms"`, `doi_tuong = clip`, `vi_tri = f"{start}-{end}"`, `quy_tac = "ear_vs_nhan"`, `muc = "tb"`, `bai = "DMS × Bài 3"`, `chi_tiet = "EAR thấp khi eye=open ở " + ", ".join(sorted(eyes))`.
4. **Ràng buộc:**
   - Chỉ sử dụng thư viện chuẩn Python (`math`, `statistics`, `csv`, `collections`).
   - Không đọc ảnh/video; viết gọn, rõ ràng (hàm kiểm tra ngắn, tái sử dụng `ear_mat` và `runs` từ `src/cabin_chuan.py`).

---

## 2. Đoạn code quy tắc được tích hợp vào `src/kiem_cabin.py`

```python
for eye, baseline in baselines.items():
    if baseline <= 0:
        continue
    low_frames = {
        frame for frame, value in ears[eye].items()
        if frame_by_id.get(frame, {}).get("eye") == "open" and value < baseline * 0.45
    }
    mask = [frame in low_frames for frame in range(first_frame, last_frame + 1)]
    for start_index, end_index in runs(mask):
        if end_index - start_index + 1 >= 5:
            flagged_ranges.add((first_frame + start_index, first_frame + end_index, eye))
by_interval = defaultdict(list)
for start, end, eye in flagged_ranges:
    by_interval[start, end].append(eye)
for (start, end), eyes in sorted(by_interval.items()):
    flag("dms", clip, f"{start}-{end}", "ear_vs_nhan", "tb", "DMS × Bài 3",
         "EAR thấp khi eye=open ở " + ", ".join(sorted(eyes)))
```

---

## 3. Thử trước khi tin (5 ca SAI cố ý & 5 ca ĐÚNG)

Chạy kiểm thử độc lập trên 10 clip giả danh tổng hợp (dùng đúng `ear_mat` và `runs` trong [`src/cabin_chuan.py`](../src/cabin_chuan.py)):

### 5 ca SAI cố ý (kỳ vọng ra đủ 5 cờ → kết quả: **5/5 cờ**)

| Mã thử | Mô tả tình huống lỗi giả lập (tọa độ tổng hợp) | Kỳ vọng | Kết quả chạy thật |
|---|---|---|---|
| `S1` | `mattrai` tụt EAR từ `0.33` xuống `0.10` trong đúng 5 frame `eye=open` (`10–14`) | 1 cờ | **1 cờ:** `('synth_S1', '10-14', 'mattrai')` |
| `S2` | Clip đeo kính (`baseline=0.22`), `matphai` tụt xuống `0.08` (`< 45% = 0.099`) trong 8 frame `eye=open` (`20–27`) | 1 cờ | **1 cờ:** `('synth_S2', '20-27', 'matphai')` |
| `S3` | Cả `mattrai` và `matphai` cùng tụt xuống `0.09` trong 6 frame `eye=open` (`15–20`) | 1 cờ gộp | **1 cờ:** `('synth_S3', '15-20', 'matphai, mattrai')` |
| `S4` | Clip có 1 đoạn `eye=closed` hợp lệ (`5–12`) và 1 đoạn `eye=open` bị tụt EAR `mattrai` (`30–36`, 7 frame) | 1 cờ | **1 cờ:** `('synth_S4', '30-36', 'mattrai')` |
| `S5` | `matphai` bị lóa/sập landmark (`EAR=0.05`) suốt 10 frame `eye=open` (`5–14`) | 1 cờ | **1 cờ:** `('synth_S5', '5-14', 'matphai')` |

### 5 ca ĐÚNG (kỳ vọng ra 0 cờ → kết quả: **0/5 cờ**)

| Mã thử | Mô tả tình huống hợp lệ | Kỳ vọng | Kết quả chạy thật |
|---|---|---|---|
| `D1` | Mắt mở bình thường suốt clip (`EAR=0.33` ổn định trên `eye=open`) | 0 cờ | **0 cờ (`[]`)** |
| `D2` | Người đeo kính có EAR mở mắt tự nhiên thấp (`EAR=0.18 < 0.20`, ổn định quanh `baseline=0.18`) | 0 cờ | **0 cờ (`[]`)** |
| `D3` | Chớp mắt/tụt EAR ngắn chỉ 4 frame (`10–13`, `< 5` frame tối thiểu) | 0 cờ | **0 cờ (`[]`)** |
| `D4` | Đoạn EAR rất thấp (`0.04`, 12 frame `10–21`) nhưng đã được gán đúng `eye=closed` | 0 cờ | **0 cờ (`[]`)** |
| `D5` | Tọa độ mắt thấp trong 8 frame (`10–17`) nhưng các điểm đều gắn cờ `occluded=1` (bị che khuất hợp lệ) | 0 cờ | **0 cờ (`[]`)** |

### Đối chiếu thêm trên dữ liệu bài lab
- **`luyen/CAB-L01`:** Sinh `1` cờ `ear_vs_nhan`, grader [`src/cham_report.py`](../src/cham_report.py) chấm **`1/1` (`bat_buoc dms nhan_mat_sai`)**, góp phần giúp phần bắt buộc đạt **recall `100.0%` (`26/26`), precision `86.7%` (`40/40` điểm)**.
- **`lo/CAB-B01`:** Sinh `2` cờ `ear_vs_nhan` trong [`report_CAB-B01.csv`](report_CAB-B01.csv):
  - `cab_1003` (`154-171`, `mattrai`) → Đã xác nhận là lỗi thật trong [`issue_list.csv`](issue_list.csv) (`I-023`: lóa tròng kính làm sập điểm `mattrai`, giữ `eye=open`, sửa điểm Bài 3).
  - `cab_1004` (`92-109`, `matphai, mattrai`) → Đã xác nhận là lỗi thật (`I-024`: hai mắt nhắm kín, sửa `eye=closed`).

---

## 4. Các chỗ phải sửa lại từ code AI gợi ý ban đầu

1. **Bỏ ngưỡng cứng `EAR < 0.20` sang ngưỡng tương đối `0.45 * median(EAR_open)` theo từng clip:** Code nháp ban đầu của AI thường mặc định ngưỡng `0.20` (hoặc `0.25`), làm cờ nhầm toàn bộ người đeo kính có mắt mở nhỏ tự nhiên (`D2` ở trên hoặc clip đeo kính trong `CAB-L01`).
2. **Lọc điểm `occluded == 1` hoặc `outside == 1` trước khi tính `ear_mat`:** Nếu không loại các điểm bị che/ngoài khung, các tọa độ mặc định/ước lượng bị che sẽ kéo EAR tụt giả như ca `D5`.
3. **Gộp cờ theo khoảng `(start, end)` khi cả hai mắt cùng vi phạm:** Nếu không gộp `matphai, mattrai` vào cùng 1 dòng cho đoạn trùng khớp (`S3`, `cab_1004` `92-109`), report sẽ phát sinh cờ trùng (theo `RUBRIC.md`, cờ trùng trỏ tới cùng lỗi sẽ làm giảm precision).
