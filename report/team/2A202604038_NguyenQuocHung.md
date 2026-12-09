# Báo cáo cá nhân · Day 23

- **MSSV:** 2A202604038
- **Họ và tên:** Nguyễn Quốc Hưng
- **Tên nhóm:** Nhóm 36 (L2)

## Phần việc và bằng chứng

Tôi phụ trách **Vai trò D — Soát hồ sơ nộp**, kiểm chéo phần setup/tích hợp script của Đàm Trần Minh Quang (`2A202603336`) và hoàn thiện phần quy tắc kiểm nhờ AI (`ket-qua/prompt_ai.md`). Các đầu việc và bằng chứng đã thực hiện:

1. **Kiểm `TEAM.md` và cấu trúc fork theo [`SUBMISSION.md`](../../SUBMISSION.md):**
   - Kiểm tra [`TEAM.md`](../../TEAM.md) có đủ tên nhóm (`Nhóm 36`), lớp (`L2`), MSSV 4 thành viên, bảng phân công từng người và cột người kiểm chéo tương ứng.
2. **Kiểm chéo & chạy lại toàn bộ script của nhóm ([`src/kiem_cabin.py`](../../src/kiem_cabin.py), [`src/cabin_chuan.py`](../../src/cabin_chuan.py)):**
   - Chạy kiểm thử đơn vị [`tests/test_qc.py`](../../tests/test_qc.py): **13/13 test đạt**.
   - Chạy lại trên lô luyện `luyen/CAB-L01` và đối chiếu bằng [`src/cham_report.py`](../../src/cham_report.py): `52` cờ, phần bắt buộc đạt **recall `100.0%` (`26/26`)** và **precision `86.7%` (`40/40` điểm)**; phần điểm cộng đạt `5/5` recall.
   - Chạy lại trên `lo/CAB-B01`: sinh đúng **`78` cờ** (`29 hoso`, `24 dms`, `25 oms` với `10` OMS mức cao), đối chiếu từng dòng **trùng khớp 100% (0 dòng lệch)** với [`ket-qua/report_CAB-B01.csv`](../../ket-qua/report_CAB-B01.csv).
3. **Soát chéo [`ket-qua/issue_list.csv`](../../ket-qua/issue_list.csv) và [`report/team/group_report.md`](group_report.md):**
   - Kiểm tra đủ **`36` issue (`I-001`–`I-036`)** (> mức tối thiểu 20 cờ): `31` lỗi thật, `5` ca hợp lệ (`I-015`–`I-019`); bao phủ đủ **`10/10` cờ OMS mức cao** (`trung_ghe`, `tre_ghe_lai`, `thieu_thuoc_tinh`, `3 × thieu_mat_na`, `mat_na_phu_tay`, `pose_occ_out`, `pose_thieu_scope`, `thieu_pose`); toàn bộ `27` đường dẫn ảnh PNG minh chứng trong `ket-qua/issue/` đều tồn tại hợp lệ.
   - Đối chiếu số liệu Ô 4 tại `report/team/group_report.md` (`78` cờ, `39` mức cao, `31/36` lỗi thật, `0` mẫu ngoài cờ, quyết định **`Hold`** dẫn cụ thể `I-001`–`I-035`) khớp hoàn toàn với report và issue list.
4. **Hoàn thiện quy tắc nhờ AI tại [`ket-qua/prompt_ai.md`](../../ket-qua/prompt_ai.md):**
   - Viết đủ prompt 4 phần bám chuẩn `src/cabin_chuan.py` (không dán ảnh mặt/video), chạy kiểm thử thật trên **5 ca sai cố ý (`S1–S5` → `5/5` cờ)** và **5 ca đúng (`D1–D5` → `0/5` cờ)** cho quy tắc `ear_vs_nhan`, kèm 3 điểm chỉnh sửa code AI (ngưỡng theo clip `45%` median EAR, lọc `occluded`/`outside`, gộp cờ trùng 2 mắt) và đối chiếu thực tế với `I-023`, `I-024`.
5. **Checklist các điểm thiếu đã phát hiện để nhắc nhóm xử lý trước giờ nộp:**
   - Nhắc **Nguyễn Thế Anh (`2A202603242`)** và **Nguyễn Hoàng Nhân (`2A202603246`)** bổ sung báo cáo cá nhân vào `report/team/` theo `mau/bao_cao_ca_nhan.md`.
   - Phát hiện tệp nháp `r.csv` nằm thừa ở thư mục gốc repo (từ commit `e42c91f`) không nằm trong danh sách `SUBMISSION.md`, đề xuất nhóm trưởng rà xóa cho sạch repo.
   - Hoàn thiện bản Ô 5 cá nhân (`local/tu_cham_2A202604038.csv`, không push Git) để nộp riêng trên LMS và nhắc 3 thành viên còn lại hoàn tất Ô 5 đúng hạn.

## Điều rút ra

1. **Một cờ đúng chưa chắc sửa cùng một chỗ (so sánh `I-023` và `I-024` của quy tắc `ear_vs_nhan`):**
   - Trong `CAB-B01`, cùng một quy tắc `ear_vs_nhan` bắt cả `cab_1003` (`154–171`, `I-023`) và `cab_1004` (`92–109`, `I-024`), nhưng khi đối chiếu khung hình thực tế kết quả lại khác hẳn nhau: ở `cab_1004` (frame 100) tài xế nhắm mắt thật nên phải sửa nhãn `eye=closed`, còn ở `cab_1003` (frame 160) mắt tài xế vẫn mở bình thường nhưng tròng kính bị lóa làm điểm landmark `mattrai` sập xuống nên phải giữ `eye=open` và sửa tọa độ Bài 3. Vì vậy, cờ tự động chỉ là câu hỏi định hướng, tuyệt đối không sửa hàng loạt nhãn theo script mà phải mở frame xác nhận bằng mắt.
2. **Giới hạn khi chưa lấy mẫu âm tính ngoài cờ:**
   - Khi rà soát Ô 4, nhóm ghi nhận mới kiểm tra `36` ca bị script gắn cờ (`precision = 86,1%`) và **`0` mẫu ngoài cờ** (ảnh/clip không bị cờ). Điều này khiến lỗi bỏ sót nhãn hoàn toàn hoặc box/mask lỏng nhưng hợp lệ về hình học vẫn có nguy cơ lọt. Cách xử lý tiếp theo: ở vòng QC lại sau Rework, cần bốc ngẫu nhiên thêm tối thiểu 5–10 ảnh/clip không bị cờ để đo tỷ lệ lỗi lọt thực tế trước khi chuyển quyết định sang `Release`.
