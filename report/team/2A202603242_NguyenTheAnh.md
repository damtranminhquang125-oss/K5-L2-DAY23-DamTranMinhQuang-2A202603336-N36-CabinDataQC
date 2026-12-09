# Báo cáo cá nhân · Day 23

- **MSSV:** 2A202603242
- **Họ và tên:** Nguyễn Thế Anh
- **Tên nhóm:** Nhóm 36 (L2)

## Phần việc và bằng chứng

Tôi phụ trách **Vai trò B — Đối chiếu cảnh báo** trên lô `lo/CAB-B01` và kiểm chéo phần tổng hợp Ô 4 của Nguyễn Hoàng Nhân (`2A202603246`). Các đầu việc và bằng chứng đã thực hiện:

1. **Đối chiếu cờ tự động và mở ảnh/clip xác nhận (`ket-qua/issue_list.csv`, `ket-qua/issue/`):**
   - Đọc toàn bộ **78 cờ** trong [`ket-qua/report_CAB-B01.csv`](../../ket-qua/report_CAB-B01.csv) (`29` hồ sơ, `24` DMS, `25` OMS; gồm `39` cờ mức cao), tra cứu tiêu chí theo [`docs/ma-quy-tac.md`](../../docs/ma-quy-tac.md).
   - Dùng [`src/xem.py`](../../src/xem.py) (`oms`, `dms`, `ear`) mở trực tiếp ảnh OMS, khung hình video DMS và biểu đồ EAR/MAR, cắt vùng lỗi lưu thành **26 tệp ảnh minh chứng** tại `ket-qua/issue/` (tương ứng 27 dòng tham chiếu ảnh `I-001`–`I-027`, trong đó `I-008` và `I-019` cùng dùng `oms_31_ann206.png`). Với cờ hồ sơ (`I-028`–`I-036`), đối chiếu trực tiếp các bảng `manifest.csv`, `phieu_dong_y.csv`, `chia_tap.csv`, `nguoi_tham_gia.csv`, `muc_tieu.json` và ghi rõ tên bảng, khóa dòng và cột.
   - Ghi hoàn chỉnh **36 cảnh báo đã xác nhận** (vượt mức tối thiểu 20 cờ) vào [`ket-qua/issue_list.csv`](../../ket-qua/issue_list.csv), phân loại **31 `loi_that`** và **5 `hop_le`** (`precision` ước lượng = `31/36 = 86,1%`), gồm:
     - **OMS (`19` cờ, `I-001`–`I-019`):** bao phủ đủ **10/10 cờ OMS mức `cao`** (`trung_ghe`, `tre_ghe_lai`, `thieu_thuoc_tinh`, 3 ca `thieu_mat_na`, `mat_na_phu_tay`, `pose_occ_out`, `pose_thieu_scope`, `thieu_pose`) và 9 cờ mức `tb`/`thap` (`mat_na_trung`, `pose_dao_lr`, `ghe_tre_lech`, 5 ca `ghe_tre_khong_tre`, `belt_khong_can_cu`).
     - **DMS (`8` cờ, `I-020`–`I-027`):** đủ **3/3 cờ DMS mức `cao`** (`end_nho_hon_start`, `su_kien_qua_ngan`, `gia_tri_khong_hop_le`) cùng 5 cờ mức `tb` (`ear_vs_nhan`, `dao_trai_phai`, `chong_lan`, `mar_vs_nhan`).
     - **Hồ sơ (`9` cờ, `I-028`–`I-036`):** lộ danh tính tên thật/GPS (`Nguyen_Van_An_ngap.mp4`, `cab_2252.mp4`), thiếu phiếu (`cab_2033.mp4`), phiếu đã rút (`C021`), phiếu nhân viên tick hộ (`C045`), phiếu sai người (`cab_2094.mp4` gắn `C001` thay vì `C002`), dữ liệu synthetic ở `test` (`syn_0001.png`), rò rỉ người ở cả `train`/`test` (`P002`), và ô ma trận thiếu dữ liệu thật (`khau_trang|nang_gat`).
2. **Bàn giao số liệu và kiểm chéo Ô 4 ([`report/team/group_report.md`](group_report.md)):**
   - Tổng hợp số cờ đã kiểm, tỷ lệ lỗi thật/hợp lệ và nhóm các mã issue chặn phát hành (`I-028`–`I-036`, `I-001`–`I-014`, `I-020`–`I-027`) để thống nhất quyết định lô **Hold** (cần Rework trước khi QC lại).
   - Kiểm chéo số liệu trong `report/team/group_report.md` khớp với `ket-qua/report_CAB-B01.csv` và `ket-qua/issue_list.csv`.

## Điều rút ra

1. **Cờ cần kiểm tay vì "cờ đúng nhưng sửa khác chỗ" (`I-009`, `I-010`, `I-023`):**
   - Cùng gắn cờ `thieu_mat_na` mức cao nhưng cách xử lý rất khác nhau sau khi mở ảnh: ở `oms_0033.jpg` (`I-009`, `ann=219`), vật đen che kín ngực và hai vai nên không thể vẽ mặt nạ dây mà phải sửa `belt` từ `fastened` về `unknown`; ở `oms_0038.jpg` (`I-010`, `ann=246`), hành khách ngồi ở ghế `S3` (dây chéo và dây ngang đã gán đúng ở `S3`) nhưng nghiêng đầu sang `S4`, nên phải sửa `seat` của người từ `S4` sang `S3`. Tương tự ở DMS (`I-023`, `cab_1003` frame `154–171`), cờ `ear_vs_nhan` cảnh báo EAR mắt trái thấp khi `eye=open`; mở frame `160` thấy mắt mở rõ nhưng tròng kính bị lóa sáng làm điểm landmark `mattrai` sập xuống, nên giữ nguyên `eye=open` và sửa tọa độ Bài 3 thay vì sửa nhãn `eye`.
2. **Phân biệt hợp lệ vs lỗi bỏ lọt và giới hạn của script (`ghe_tre_khong_tre`):**
   - Khi mở ảnh kiểm các cờ mức thấp `ghe_tre_khong_tre`, 4 ca (`I-015`–`I-018`) là ghế trẻ em trống hợp lệ (`hop_le`), nhưng riêng `I-014` (`oms_0036.jpg`, `ann=237`) lại là lỗi nghiêm trọng: có trẻ ngồi rõ trong ghế trẻ em ở `S3` nhưng bị bỏ sót hoàn toàn box `person` và skeleton pose.
   - Điều này cho thấy các lỗi "thiếu nhãn hoàn toàn" hoặc box/mask lỏng nhưng hợp lệ hình học rất dễ lọt nếu chỉ dựa vào rule tự động và chưa lấy mẫu âm tính ngoài cờ (`0` mục ngoài cờ ở vòng QC này). Ở vòng QC lại sau Rework, cần giữ kiểm tra thủ công các cờ mức thấp quan trọng và bốc ngẫu nhiên thêm mẫu ảnh/clip không bị cờ để ước lượng tỷ lệ lỗi lọt trước khi quyết định `Release`.
