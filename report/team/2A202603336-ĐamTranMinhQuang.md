# Báo cáo cá nhân · Day 23

- **MSSV:** 2A202603336
- **Họ và tên:** Đàm Trần Minh Quang
- **Tên nhóm:** Nhóm 36

## Phần việc và bằng chứng

Tôi phụ trách setup và tích hợp script QC cho nhóm. Tôi tích hợp checker tại [`src/kiem_cabin.py`](../../src/kiem_cabin.py) với các quy ước và hàm dùng chung trong [`src/cabin_chuan.py`](../../src/cabin_chuan.py).

- Bộ kiểm thử có **13 test đạt**: [`tests/test_qc.py`](../../tests/test_qc.py).
- Trên lô luyện CAB-L01, checker đạt **recall bắt buộc 100%** và **precision bắt buộc 86.7%**, vượt mục tiêu 80% và 70%.
- Report máy quét CAB-B01 tại [`ket-qua/report_CAB-B01.csv`](../../ket-qua/report_CAB-B01.csv) có **78 cờ**: 29 hồ sơ, 24 DMS và 25 OMS; trong đó có 10 cờ OMS mức cao. Đây là cảnh báo cần kiểm tra, không phải số lỗi đã xác nhận.

## Điều rút ra

Một cờ `ghe_tre_khong_tre` mức thấp có thể là ghế trẻ em đang trống hợp lệ hoặc có thể thiếu nhãn trẻ. Vì vậy không kết luận từ report một mình: cần mở ảnh OMS tương ứng bằng `src/xem.py`, đối chiếu vùng ghế và annotation `person`, rồi mới ghi lỗi hay xác nhận hợp lệ trong issue list.
