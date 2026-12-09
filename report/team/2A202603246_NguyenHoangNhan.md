# Báo cáo cá nhân · Day 23

- **MSSV:** 2A202603246
- **Họ và tên:** Nguyễn Hoàng Nhân
- **Tên nhóm:** Nhóm 36 (L2)

## Phần việc và bằng chứng

Tôi phụ trách tổng hợp Ô 4 và quyết định lô. Tôi đối chiếu report tái tạo với danh sách issue, tổng hợp kết quả kiểm tay và ghi quyết định Hold trong [`report/team/group_report.md`](group_report.md).

- Report CAB-B01 có **78 cờ**: 29 hồ sơ, 24 DMS và 25 OMS; gồm **39 cờ mức cao** (26 hồ sơ, 3 DMS, 10 OMS), đối chiếu khớp report tái tạo tại [`ket-qua/report_CAB-B01.csv`](../../ket-qua/report_CAB-B01.csv).
- Issue list có **36 issue** tại [`ket-qua/issue_list.csv`](../../ket-qua/issue_list.csv): 31 lỗi thật và 5 ca hợp lệ (I-015–I-019); đủ 10/10 cờ OMS mức cao và 27/27 ảnh minh chứng tồn tại.
- Kết quả kiểm tay: đã mở 36 cờ, precision ước lượng **31/36 = 86,1%**. Chưa có mẫu âm tính ngoài cờ nên chưa thể ước lượng recall kiểm tay.

## Quyết định và điều rút ra

Quyết định lô là **Hold**. Các lỗi cần xử lý gồm thiếu/sai consent (I-030–I-033), synthetic hoặc rò rỉ người trong test (I-034–I-035), ô ma trận thiếu dữ liệu thật (I-036), cùng các lỗi OMS/DMS được liệt kê trong group report. Sau khi Rework, cần chạy lại checker, mở lại cờ mức cao và lấy thêm mẫu ngoài cờ trước khi cân nhắc Release.

Một cờ tự động chỉ là câu hỏi cho người kiểm: cùng quy tắc `ear_vs_nhan`, I-023 cần sửa landmark do lóa kính còn I-024 cần sửa nhãn `eye=closed`. Vì vậy không được sửa hàng loạt theo cờ mà phải mở frame/ảnh và ghi bằng chứng.
