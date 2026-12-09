# Hồ sơ gói dữ liệu cabin GĐ2 — Ô 4: QC tự động (lô CAB-B01)

Người lập: Nguyễn Hoàng Nhân-2A202603246  Ngày: 2026-12-09   Guideline: Day21-DMS Gán nhãn và kiểm tra · Day22-OMS và kiểm tra

## 1. Máy quét gì
| Phần | Số mục quét | Số cờ | Cờ mức cao |
|---|---|---|---|
| Hồ sơ (manifest, phiếu, chia tập, ma trận) | 354 dòng manifest + 110 người tham gia + 56 phiếu + 354 dòng chia tập | 29 | 26 |
| DMS (frame, sự kiện, Bài 3) | 8 clip / 2.880 frame / 11 sự kiện / 143.695 điểm mặt | 24 | 3 |
| OMS (Bài 1, 2, 4) | 40 ảnh / 264 nhãn / 1.632 điểm pose | 25 | 10 |

Tổng: 78 cờ, trong đó 39 cờ mức cao (31 mức trung bình, 8 mức thấp).

## 2. Người xem gì
- Đã mở ảnh/video: 36 cờ (tất cả 10 cờ OMS mức cao và các cờ hồ sơ/DMS/OMS còn lại trong `ket-qua/issue_list.csv`, có bằng chứng ảnh/toạ độ; vượt mức tối thiểu 20 cờ).
- Trong số đã mở: 31 lỗi thật, 5 hợp lệ (I-015–I-019) -> precision ước lượng = 31/36 = 86,1%.
- Mẫu kiểm tay ngoài cờ (ảnh/clip KHÔNG bị cờ): 0 mục được ghi trong kết quả của B; vì vậy chưa đủ dữ liệu để ước lượng lỗi lọt. Đây là giới hạn của lần QC này, không coi là tỷ lệ lỗi lọt bằng 0.

## 3. Rủi ro đã biết (nói thật phần còn lọt)
- Loại lỗi script có thể không thấy được: box/mask lỏng nhưng vẫn hợp lệ về hình học; nhãn bị bỏ sót hoàn toàn ngoài quan hệ mà script kiểm tra; và lỗi ngữ nghĩa cần xem ảnh (ví dụ người thật, dây bị vật che, hoặc điểm/nhãn nhìn hợp lý nhưng sai). Việc không có mẫu ngoài cờ khiến nhóm chưa đo được phần lọt; cần bổ sung mẫu âm tính ngẫu nhiên ở lần QC sau.
- Quy tắc còn báo nhầm: `ghe_tre_khong_tre` có thể cờ đúng các ghế trẻ em trống (I-015–I-018), và một số cờ `belt_khong_can_cu`/`thieu_mat_na` phụ thuộc khả năng nhìn thấy dây (I-019). Giữ cờ để người xem xác nhận, nhưng đóng các ca hợp lệ sau khi mở ảnh; không tự sửa nhãn theo cờ.

## 4. Quyết định lô: Release / Hold / Rework
- Quyết định: **Hold** (không Release; cần Rework rồi QC lại).
- Lý do (dẫn mã issue): Có 39 cờ mức cao và 31 lỗi thật trong 36 cờ được mở. Đặc biệt, lỗi dữ liệu/tuân thủ chặn phát hành gồm thiếu hoặc sai phiếu (I-030–I-033), dữ liệu synthetic ở test và rò rỉ person giữa train/test (I-034–I-035), và ô ma trận thiếu dữ liệu thật (I-036). Phần OMS cũng còn lỗi thật ảnh hưởng chất lượng nhãn: thiếu mặt nạ dây (I-004, I-009, I-010), pose thiếu/không hợp lệ (I-006–I-008) và nhãn người/ghế sai (I-001–I-003, I-013–I-014). Các cảnh báo hợp lệ I-015–I-019 không đủ để chuyển sang Release.
- Việc phải xong trước khi gửi khách: xử lý toàn bộ lỗi thật trong issue list, ưu tiên quarantine/xoá hoặc bổ sung consent hợp lệ cho I-030–I-033; sửa split và loại rò rỉ người ở I-034–I-035; bổ sung dữ liệu cho ô thiếu ở I-036; sửa các nhãn OMS/DMS theo I-001–I-014 và I-020–I-027. Sau đó chạy lại checker để report mới khớp report nộp, mở lại toàn bộ cờ mức cao và lấy thêm mẫu ngoài cờ; chỉ Release khi các lỗi chặn pháp lý/dữ liệu đã đóng và kết quả QC xác nhận lại.
