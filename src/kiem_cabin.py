"""kiem_cabin.py — script QC lô cabin, Day 23 · GĐ2 (bản học viên).

Chạy:   python src/kiem_cabin.py lo/CAB-B01 --out report.csv
Chấm thử trên lô luyện:  python src/kiem_cabin.py luyen/CAB-L01 --out r.csv
                         python src/cham_report.py r.csv luyen/dap_an_CAB-L01.csv

Mỗi dòng report là MỘT CÂU HỎI cho người kiểm, chưa phải kết luận (Day 21).
Cột report: phan, doi_tuong, vi_tri, quy_tac, muc, bai, chi_tiet
  phan      : hoso | dms | oms
  doi_tuong : hoso -> tên file / consent_id / person_id / "ma_tran"
              dms  -> mã clip        oms -> image_id
  vi_tri    : dms  -> "start-end" (frame, tính cả hai đầu), để trống nếu cấp clip
              oms  -> "ann=<id>[;<id>...]"
              hoso -> tên cột liên quan: file | ghi_chu | consent_id | split; ô ma trận: "<phu_kien>|<light>"
  muc       : cao | tb | thap

Đã có sẵn (lấy từ script trong video Day 21, 22, 23):
  hoso_danh_tinh_co_ban, hoso_thieu_phieu_co_ban, dms_bang_su_kien, oms_bai1_co_ban
Phần TODO-1 … TODO-7 là phần bắt buộc của Lab. Phần TUỲ CHỌN (+) có điểm cộng.
Được nhờ trợ lý AI viết code, nhưng: quy tắc lấy từ guideline, không để AI đoán;
chạy thử trên dòng sai cố ý và dòng đúng trước khi tin; không dán ảnh mặt vào AI.
"""
import argparse, csv, json, math, os, re, statistics
from collections import Counter, defaultdict

from cabin_chuan import (GIA_TRI, SU_KIEN, SO_FRAME_TOI_THIEU, SKELETON, EAR_DIEM, GHE,
                         THUOC_TINH_PERSON, CAP_POSE, MOC_DAU, NGUONG_POSE_VISIBLE,
                         doc_csv, ear_mat, mar, runs, doc_coco)

FLAGS = []
def flag(phan, doi_tuong, vi_tri, quy_tac, muc, bai, chi_tiet):
    FLAGS.append(dict(phan=phan, doi_tuong=str(doi_tuong), vi_tri=vi_tri, quy_tac=quy_tac,
                      muc=muc, bai=bai, chi_tiet=chi_tiet))

def gop_frame(frames, gap=1):
    """[3,4,5,9,10] -> [[3,5],[9,10]]: gộp frame liền nhau để báo theo đoạn."""
    out = []
    for f in sorted(set(frames)):
        if out and f - out[-1][1] <= gap: out[-1][1] = f
        else: out.append([f, f])
    return out

# =====================================================================
# Nạp lô — đã viết sẵn, không cần sửa
# =====================================================================
def nap_lo(lo):
    L = {}
    hd, dd, od = (os.path.join(lo, x) for x in ("hoso", "dms", "oms"))
    L["manifest"] = doc_csv(os.path.join(hd, "manifest.csv"))
    L["nguoi"] = {r["person_id"]: r for r in doc_csv(os.path.join(hd, "nguoi_tham_gia.csv"))}
    L["phieu"] = {r["consent_id"]: r for r in doc_csv(os.path.join(hd, "phieu_dong_y.csv"))}
    L["chia_tap"] = {r["file"]: r["split"] for r in doc_csv(os.path.join(hd, "chia_tap.csv"))}
    L["kich_ban"] = {r["scenario"]: r for r in doc_csv(os.path.join(hd, "kich_ban.csv"))}
    L["muc_tieu"] = json.load(open(os.path.join(hd, "muc_tieu.json"), encoding="utf-8"))
    # DMS
    L["frames"] = defaultdict(list)                    # clip -> list dòng frames.csv (đã sắp theo frame)
    for r in doc_csv(os.path.join(dd, "frames.csv")):
        L["frames"][r["clip"]].append(r)
    for c in L["frames"]:
        L["frames"][c].sort(key=lambda r: int(r["frame"]))
    L["events"] = defaultdict(list)                    # clip -> list dòng events.csv
    for r in doc_csv(os.path.join(dd, "events.csv")):
        L["events"][r["clip"]].append(r)
    L["diem"] = defaultdict(list)                      # (clip, frame) -> list dòng face_points.csv
    with open(os.path.join(dd, "face_points.csv"), newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            L["diem"][(r["clip"], int(r["frame"]))].append(r)
    # OMS
    L["coco"], L["ten_lop"] = doc_coco(os.path.join(od, "instances_default.json"))
    L["anh"] = defaultdict(list)                       # image_id -> list annotation
    for a in L["coco"]["annotations"]:
        L["anh"][a["image_id"]].append(a)
    L["pose"] = defaultdict(dict)                      # person_ann_id -> {point: dòng pose_points.csv}
    for r in doc_csv(os.path.join(od, "pose_points.csv")):
        L["pose"][int(r["person_ann_id"])][int(r["point"])] = r
    L["vung_ghe"] = json.load(open(os.path.join(od, "so_do_ghe.json"), encoding="utf-8"))["vung"]
    return L

def diem_dung_duoc(L, clip, frame):
    """dict point_id -> (x, y) cho các điểm có toạ độ và không Outside."""
    return {int(p["point_id"]): (float(p["x"]), float(p["y"]))
            for p in L["diem"][(clip, frame)] if p["x"] != "" and p["outside"] == "0"}

# =====================================================================
# ĐÃ CÓ SẴN — bản cơ bản theo video
# =====================================================================
def hoso_danh_tinh_co_ban(L):
    """Video Day 23 · chặng 2: check_danh_tinh.py. Chỉ bắt dạng Ho_Ten và chữ GPS."""
    bt = re.compile(r"[A-Z][a-z]+_[A-Z][a-z]+")
    gps = re.compile(r"\bGPS\b", re.IGNORECASE)
    gps_tat = re.compile(r"\bGPS\b\s*(?:đã\s*)?(?:tắt|off|disabled|không\s+(?:bật|hoạt\s+động))",
                         re.IGNORECASE)
    for r in L["manifest"]:
        text = r["file"] + " " + r["ghi_chu"]
        if bt.search(text) or (gps.search(text) and not gps_tat.search(text)):
            flag("hoso", r["file"], "file+ghi_chu", "danh_tinh", "cao", "Ô 2", "DANH TINH")

def hoso_thieu_phieu_co_ban(L):
    """Video: ai chưa có mã phiếu thì in THIEU PHIEU. (Bản này còn ngây thơ — xem TODO-1.)"""
    for r in L["manifest"]:
        if not r["consent_id"]:
            flag("hoso", r["file"], "consent_id", "thieu_phieu", "cao", "Ô 2", "THIEU PHIEU")

def dms_bang_su_kien(L):
    """Video Day 21 · chặng 5: check_events.py (đã sửa: nhắm mắt <= 15 frame là quá ngắn)."""
    for clip, evs in L["events"].items():
        for e in evs:
            s, t, ten = int(e["start"]), int(e["end"]), e["event"]
            if t < s:
                flag("dms", clip, f"{t}-{s}", "end_nho_hon_start", "cao", "DMS", f"dòng {e['row']}: end < start")
                continue
            if t - s + 1 < SO_FRAME_TOI_THIEU.get(ten, 1):
                flag("dms", clip, f"{s}-{t}", "su_kien_qua_ngan", "cao", "DMS", f"dòng {e['row']}: {ten} {t-s+1} frame")

def oms_bai1_co_ban(L):
    """Video Day 22 (kiem_oms.py) + Day 23 (check_oms.py đã sửa: chỉ đếm person, trừ 1 người lớn + 1 trẻ)."""
    ten = L["ten_lop"]
    for img, anns in L["anh"].items():
        ghe = defaultdict(list)
        for a in anns:
            if ten[a["category_id"]] != "person":
                continue
            at = a.get("attributes", {})
            thieu = [k for k in ("seat", "age", "belt") if not at.get(k)]
            if thieu:
                flag("oms", img, f"ann={a['id']}", "thieu_thuoc_tinh", "cao", "Bài 1", "THIEU " + ",".join(thieu))
            if at.get("age") == "child" and at.get("seat") == "S1":
                flag("oms", img, f"ann={a['id']}", "tre_ghe_lai", "cao", "Bài 1", "TRE O GHE LAI")
            if at.get("seat"):
                ghe[at["seat"]].append(a)
        for s, ps in ghe.items():
            tuoi = [p.get("attributes", {}).get("age") or "chua_gan" for p in ps]
            if len(ps) > 1 and not (len(ps) == 2 and {"adult", "child"} == set(tuoi)):
                flag("oms", img, "ann=" + ";".join(str(p["id"]) for p in ps), "trung_ghe", "cao", "Bài 1", f"ghế {s}: {tuoi}")

# =====================================================================
# TODO — BẮT BUỘC
# =====================================================================
def todo1_hoso_phieu(L):
    """TODO-1 (Ô 2). Thay hoso_thieu_phieu_co_ban bằng kiểm phiếu thật sự:
    - chỉ clip source=real mới cần phiếu (synthetic không có người thật);
    - consent_id phải có trong phieu_dong_y.csv và đúng person_id của clip;
    - phiếu hợp lệ: đủ 6 ô tick (muc_dich, du_lieu, thoi_han, rut_lai, lien_he, don_vi),
      nguoi_tick = nguoi_tham_gia (tự nguyện), trang_thai khác da_rut.
    Gợi ý: báo theo từng file của manifest, doi_tuong = tên file.
    """
    cac_o_tick = ("muc_dich", "du_lieu", "thoi_han", "rut_lai", "lien_he", "don_vi")
    for r in L["manifest"]:
        if r.get("source") != "real":
            continue
        consent_id = r.get("consent_id", "").strip()
        if not consent_id:
            flag("hoso", r["file"], "consent_id", "thieu_phieu", "cao", "Ô 2",
                 "clip thật không có consent_id")
            continue
        phieu = L["phieu"].get(consent_id)
        if phieu is None:
            flag("hoso", r["file"], "consent_id", "phieu_khong_ton_tai", "cao", "Ô 2",
                 f"không tìm thấy phiếu {consent_id}")
            continue
        if phieu.get("person_id") != r.get("person_id"):
            flag("hoso", r["file"], "consent_id", "phieu_sai_nguoi", "cao", "Ô 2",
                 f"phiếu {consent_id} thuộc {phieu.get('person_id', '')}, không phải {r.get('person_id', '')}")
        ly_do = []
        if phieu.get("trang_thai", "").strip().casefold() == "da_rut":
            ly_do.append("đã rút")
        thieu = [cot for cot in cac_o_tick if phieu.get(cot, "").strip() not in {"1", "true", "True"}]
        if thieu:
            ly_do.append("thiếu tick " + ",".join(thieu))
        if phieu.get("nguoi_tick", "").strip() != "nguoi_tham_gia":
            ly_do.append("người tick không phải người tham gia")
        if ly_do:
            flag("hoso", r["file"], "consent_id", "phieu_khong_hop_le", "cao", "Ô 2",
                 f"phiếu {consent_id}: " + "; ".join(ly_do))

def todo2_hoso_chia_tap_ma_tran(L):
    """TODO-2 (Ô 1, Ô 3).
    a) chia_tap.csv: synthetic không được nằm ở test; một person_id không được có clip ở cả train và test
       (báo doi_tuong = person_id).
    b) Ma trận phủ: đếm clip THẬT theo (phu_kien của người, light). Phụ kiện lấy từ nguoi_tham_gia.csv
       qua person_id. Ô nào < muc_tieu.json["muc_tieu_moi_o"] -> flag("hoso", "ma_tran", "kinh|ham", "o_thieu", ...).
    """
    tap_theo_nguoi = defaultdict(set)
    for r in L["manifest"]:
        split = L["chia_tap"].get(r["file"], "")
        if split == "test" and r.get("source") in {"synth", "synthetic"}:
            flag("hoso", r["file"], "split", "synth_trong_test", "cao", "Ô 3",
                 "dữ liệu synthetic nằm trong tập test")
        if split in {"train", "test"} and r.get("person_id"):
            tap_theo_nguoi[r["person_id"]].add(split)
    for person_id, splits in sorted(tap_theo_nguoi.items()):
        if {"train", "test"} <= splits:
            flag("hoso", person_id, "split", "ro_ri_nguoi", "cao", "Ô 3",
                 "person_id xuất hiện ở cả train và test")

    phu_kien = {pid: person.get("phu_kien", "").strip()
                for pid, person in L["nguoi"].items()}
    dem = Counter()
    for r in L["manifest"]:
        if r.get("source") != "real":
            continue
        hang = phu_kien.get(r.get("person_id", ""))
        light = r.get("light", "").strip()
        if hang and light:
            dem[hang, light] += 1
    muc_tieu = int(L["muc_tieu"]["muc_tieu_moi_o"])
    for hang in L["muc_tieu"].get("hang", []):
        for light in L["muc_tieu"].get("cot", []):
            so_clip = dem[hang, light]
            if so_clip < muc_tieu:
                flag("hoso", "ma_tran", f"{hang}|{light}", "o_thieu", "tb", "Ô 1",
                     f"ô {hang} × {light}: {so_clip} clip thật < mục tiêu {muc_tieu}")

def todo3_dms_su_kien_vs_frame(L):
    """TODO-3 (DMS). Đối chiếu hai chiều giữa events.csv và nhãn từng frame:
    a) trong một sự kiện eyes_closed không được có frame eye=open; sự kiện yawn/phone phải có
       ít nhất một nửa số frame mouth=yawn / gaze=phone;
    b) đoạn eye=closed liên tục >= 16 frame, mouth=yawn >= 30, gaze=phone >= 30 mà không có
       sự kiện cùng loại phủ ít nhất một nửa -> thiếu sự kiện.
    Hàm runs() trong cabin_chuan trả về các đoạn liên tiếp.
    Sau giờ thực hành, bổ sung nhãn frame ngoài GIA_TRI và hai sự kiện cùng loại chồng nhau.
    Dùng các mã quy tắc trong bảng mã QC để report được chấm đúng loại lỗi.
    """
    nhan_su_kien = {
        "eyes_closed": ("eye", "closed"),
        "yawn": ("mouth", "yawn"),
        "phone": ("gaze", "phone"),
    }
    nguong_doan = {"eyes_closed": 16, "yawn": 30, "phone": 30}
    for clip, frames in L["frames"].items():
        frame_ids = [int(r["frame"]) for r in frames]
        if not frame_ids:
            continue

        # Nhãn từng frame phải thuộc đúng tập giá trị của guideline.
        nhan_sai = defaultdict(list)
        for row in frames:
            frame = int(row["frame"])
            for cot, gia_tri in GIA_TRI.items():
                if row.get(cot, "") not in gia_tri:
                    nhan_sai[cot].append(frame)
        for cot, invalid_frames in nhan_sai.items():
            for start, end in gop_frame(invalid_frames):
                flag("dms", clip, f"{start}-{end}", "gia_tri_khong_hop_le", "cao", "DMS",
                     f"nhãn {cot} ngoài tập giá trị cho phép")

        events = L["events"].get(clip, [])
        valid_events = []
        for event in events:
            ten = event.get("event", "")
            if ten not in nhan_su_kien:
                continue
            start, end = int(event["start"]), int(event["end"])
            if end < start:
                continue
            valid_events.append((event, start, end))
            cot, gia_tri = nhan_su_kien[ten]
            inside = [row for row in frames if start <= int(row["frame"]) <= end]
            if not inside:
                flag("dms", clip, f"{start}-{end}", "su_kien_vs_frame", "tb", "DMS",
                     f"{ten}: sự kiện không phủ frame có nhãn")
                continue
            if ten == "eyes_closed":
                mismatch = [int(row["frame"]) for row in inside if row.get(cot) == "open"]
                if mismatch:
                    for a, b in gop_frame(mismatch):
                        flag("dms", clip, f"{a}-{b}", "su_kien_vs_frame", "tb", "DMS",
                             f"dòng {event.get('row', '')}: eyes_closed có frame eye=open")
            else:
                matched = sum(row.get(cot) == gia_tri for row in inside)
                if matched * 2 < len(inside):
                    flag("dms", clip, f"{start}-{end}", "su_kien_vs_frame", "tb", "DMS",
                         f"dòng {event.get('row', '')}: {ten} chỉ khớp {matched}/{len(inside)} frame")

        # Hai sự kiện cùng loại không được chồng khoảng frame.
        for index, (first, start1, end1) in enumerate(valid_events):
            for second, start2, end2 in valid_events[index + 1:]:
                if first.get("event") == second.get("event") and max(start1, start2) <= min(end1, end2):
                    a, b = max(start1, start2), min(end1, end2)
                    flag("dms", clip, f"{a}-{b}", "chong_lan", "tb", "DMS",
                         f"hai dòng {first.get('row', '')} và {second.get('row', '')} cùng loại chồng nhau")

        # Phát hiện đoạn nhãn có sự kiện nhưng không có sự kiện tương ứng.
        for ten, (cot, gia_tri) in nhan_su_kien.items():
            truth_frames = [int(row["frame"]) for row in frames if row.get(cot) == gia_tri]
            if not truth_frames:
                continue
            first_frame, last_frame = min(frame_ids), max(frame_ids)
            active = set(truth_frames)
            mask = [frame in active for frame in range(first_frame, last_frame + 1)]
            for start_index, end_index in runs(mask):
                start = first_frame + start_index
                end = first_frame + end_index
                if end - start + 1 < nguong_doan[ten]:
                    continue
                length = end - start + 1
                covered = max(
                    (max(0, min(end, ev_end) - max(start, ev_start) + 1)
                     for event, ev_start, ev_end in valid_events if event.get("event") == ten),
                    default=0,
                )
                if covered * 2 < length:
                    flag("dms", clip, f"{start}-{end}", "frame_thieu_su_kien", "tb", "DMS",
                         f"đoạn {cot}={gia_tri} dài {length} frame, không có sự kiện {ten} phủ đủ một nửa")

def todo4_dms_ear(L):
    """TODO-4 (DMS × Bài 3). EAR đối chiếu nhãn eye — NGƯỠNG THEO TỪNG CLIP.
    - EAR mỗi mắt: ear_mat(diem, "mattrai") / ear_mat(diem, "matphai") (6 trên 8 điểm, xem cabin_chuan).
    - Mức "mắt mở" của clip = trung vị EAR ở các frame eye=open của chính clip đó.
    - Cờ đoạn >= 5 frame: eye=open mà EAR < 45% mức mở (mỗi mắt xét riêng).
    Đừng dùng một ngưỡng chung 0,2 cho mọi người: thử rồi xem clip đeo kính trong lô luyện.
    Mỗi cờ là câu hỏi: nhãn sai (mắt nhắm thật) hay điểm Bài 3 sai (lóa kính)? -> mở video.
    """
    for clip, frames in L["frames"].items():
        ears = {"mattrai": {}, "matphai": {}}
        for row in frames:
            frame = int(row["frame"])
            points = diem_dung_duoc(L, clip, frame)
            for eye in ears:
                value = ear_mat(points, eye)
                if value is not None:
                    ears[eye][frame] = value
        baselines = {
            eye: statistics.median(
                ears[eye][int(row["frame"])] for row in frames
                if row.get("eye") == "open" and int(row["frame"]) in ears[eye]
            )
            for eye in ears
            if any(row.get("eye") == "open" and int(row["frame"]) in ears[eye] for row in frames)
        }
        frame_ids = [int(row["frame"]) for row in frames]
        if not frame_ids:
            continue
        first_frame, last_frame = min(frame_ids), max(frame_ids)
        frame_by_id = {int(row["frame"]): row for row in frames}
        flagged_ranges = set()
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
        # Combine eyes with identical intervals into one review question.
        by_interval = defaultdict(list)
        for start, end, eye in flagged_ranges:
            by_interval[start, end].append(eye)
        for (start, end), eyes in sorted(by_interval.items()):
            flag("dms", clip, f"{start}-{end}", "ear_vs_nhan", "tb", "DMS × Bài 3",
                 "EAR thấp khi eye=open ở " + ", ".join(sorted(eyes)))

def todo5_bai3_cau_truc(L):
    """TODO-5 (Bài 3, Facial Landmark 50). Với mỗi (clip, frame):
    - Point ID lặp trong group; skeleton thiếu hẳn (mọi điểm của skeleton không có dòng nào);
    - điểm vừa occluded=1 vừa outside=1;
    - trái/phải THEO ẢNH: trung bình x của mattrai (14–21) phải nhỏ hơn matphai (22–29);
      longmaytrai (0–4) nhỏ hơn longmayphai (5–9).
    Gộp các frame liền nhau bằng gop_frame() để báo theo đoạn.
    """
    groups = defaultdict(list)
    for row in L["diem"].items():
        (clip, frame), points = row
        groups[clip, frame].extend(points)

    # Thu thập từng loại vi phạm theo clip để gộp các frame liên tiếp.
    vi_pham = defaultdict(lambda: defaultdict(list))
    for (clip, frame), points in groups.items():
        face_groups = defaultdict(list)
        for point in points:
            face_groups[point.get("group", "")].append(point)
        for face, face_points in face_groups.items():
            ids = [int(point["point_id"]) for point in face_points]
            for point_id, count in Counter(ids).items():
                if count > 1:
                    vi_pham[clip, "trung_point_id"][f"point {point_id} ({face})"].append(frame)
            ids_set = set(ids)
            for skeleton, expected_ids in SKELETON.items():
                if not ids_set.intersection(expected_ids):
                    vi_pham[clip, "thieu_skeleton"][skeleton].append(frame)

            for point in face_points:
                if point.get("occluded") == "1" and point.get("outside") == "1":
                    vi_pham[clip, "occ_va_out"]["điểm vừa Occluded vừa Outside"].append(frame)

            by_id = {}
            for point in face_points:
                try:
                    point_id = int(point["point_id"])
                    if point.get("x", "") != "" and point.get("outside") != "1":
                        by_id.setdefault(point_id, []).append(float(point["x"]))
                except (TypeError, ValueError):
                    continue
            for left, right, name in ((range(14, 22), range(22, 30), "mắt"),
                                      (range(0, 5), range(5, 10), "lông mày")):
                left_x = [x for point_id in left for x in by_id.get(point_id, [])]
                right_x = [x for point_id in right for x in by_id.get(point_id, [])]
                if left_x and right_x and statistics.mean(left_x) >= statistics.mean(right_x):
                    vi_pham[clip, "dao_trai_phai"][name].append(frame)

    quy_tac = {
        "trung_point_id": ("Bài 3", "trùng Point ID"),
        "thieu_skeleton": ("Bài 3", "skeleton không có điểm nào"),
        "occ_va_out": ("Bài 3", "điểm vừa Occluded vừa Outside"),
        "dao_trai_phai": ("Bài 3", "trái/phải theo ảnh bị đảo"),
    }
    for (clip, code), details in vi_pham.items():
        bai, mo_ta = quy_tac[code]
        for detail, frames in details.items():
            for start, end in gop_frame(frames):
                flag("dms", clip, f"{start}-{end}", code, "tb", bai, f"{mo_ta}: {detail}")

def todo6_bai2_mat_na(L):
    """TODO-6 (Bài 2, mặt nạ dây an toàn; category 'seatbelt', attributes part/seat).
    - person belt=fastened mà ghế đó không có mặt nạ part=diagonal;
    - cổ tay (pose 10, 11) Visible nằm trong mặt nạ dây chéo -> mặt nạ phủ tay (chỉ tô pixel nhìn thấy);
    - hai mặt nạ trùng nhau > 30% diện tích mặt nạ nhỏ hơn.
    Gợi ý: vẽ polygon ra ảnh nhị phân bằng PIL.ImageDraw.polygon rồi so pixel (numpy).
    """
    from PIL import Image, ImageDraw
    import numpy as np

    ten_lop = L["ten_lop"]
    ten_id = {name: category_id for category_id, name in ten_lop.items()}
    seatbelt_id = ten_id.get("seatbelt")
    person_id = ten_id.get("person")
    if seatbelt_id is None or person_id is None:
        raise ValueError("COCO annotations must define person and seatbelt categories")
    image_sizes = {image["id"]: (int(image["width"]), int(image["height"]))
                   for image in L["coco"].get("images", [])}

    def rasterize(annotation, size):
        mask = Image.new("1", size, 0)
        draw = ImageDraw.Draw(mask)
        for polygon in annotation.get("segmentation", []):
            if len(polygon) >= 6 and len(polygon) % 2 == 0:
                coords = [(float(polygon[i]), float(polygon[i + 1]))
                          for i in range(0, len(polygon), 2)]
                draw.polygon(coords, fill=1)
        return np.asarray(mask, dtype=bool)

    for image_id, annotations in L["anh"].items():
        belts = [a for a in annotations if a.get("category_id") == seatbelt_id]
        persons = [a for a in annotations if a.get("category_id") == person_id]
        diagonal_by_seat = defaultdict(list)
        masks = {}
        size = image_sizes.get(image_id)
        if size:
            masks = {a["id"]: rasterize(a, size) for a in belts if a.get("segmentation")}
        for belt in belts:
            attrs = belt.get("attributes", {})
            if attrs.get("part") == "diagonal":
                diagonal_by_seat[attrs.get("seat", "")].append(belt)

        for person in persons:
            attrs = person.get("attributes", {})
            seat = attrs.get("seat", "")
            if attrs.get("belt") == "fastened" and not diagonal_by_seat.get(seat):
                flag("oms", image_id, f"ann={person['id']}", "thieu_mat_na", "cao", "Bài 2",
                     f"ann={person['id']} belt=fastened nhưng ghế {seat} không có mặt nạ diagonal")
            for belt in diagonal_by_seat.get(seat, []):
                for point_id in (10, 11):
                    point = L["pose"].get(person["id"], {}).get(point_id)
                    if not point or point.get("image_id") != str(image_id):
                        continue
                    if (point.get("x", "") == "" or point.get("y", "") == ""
                            or point.get("occluded") != "0" or point.get("outside") != "0"):
                        continue
                    mask = masks.get(belt["id"])
                    if mask is None:
                        continue
                    x, y = int(round(float(point["x"]))), int(round(float(point["y"])))
                    if 0 <= y < mask.shape[0] and 0 <= x < mask.shape[1] and mask[y, x]:
                        flag("oms", image_id, f"ann={person['id']};{belt['id']}",
                             "mat_na_phu_tay", "cao", "Bài 2",
                             f"cổ tay Visible (pose {point_id}) nằm trong mặt nạ diagonal ann={belt['id']}")

        if size:
            for index, first in enumerate(belts):
                first_mask = masks.get(first["id"])
                if first_mask is None:
                    continue
                first_area = int(first_mask.sum())
                if not first_area:
                    continue
                for second in belts[index + 1:]:
                    second_mask = masks.get(second["id"])
                    if second_mask is None:
                        continue
                    second_area = int(second_mask.sum())
                    if not second_area:
                        continue
                    overlap = int(np.logical_and(first_mask, second_mask).sum())
                    if overlap / min(first_area, second_area) > 0.30:
                        flag("oms", image_id, f"ann={first['id']};{second['id']}",
                             "mat_na_trung", "tb", "Bài 2",
                             f"hai mặt nạ chồng {overlap}/{min(first_area, second_area)} pixel")

def todo7_bai4_pose(L):
    """TODO-7 (Bài 4, pose 17 điểm, L = trái ảnh = số lẻ).
    - person không có skeleton nào;
    - điểm vừa occluded=1 vừa outside=1;
    - dưới 6 điểm Visible mà scope khác UNCERTAIN_SCOPE (khi còn mốc đầu 1–5);
    - L/R theo ảnh: x(7) < x(6) và x(13) < x(12). KHÔNG kiểm cổ tay: khoanh tay là hợp lệ.
    """
    ten_person = next((category_id for category_id, name in L["ten_lop"].items()
                       if name == "person"), None)
    if ten_person is None:
        raise ValueError("COCO annotations must define the person category")
    for image_id, annotations in L["anh"].items():
        for person in annotations:
            if person.get("category_id") != ten_person:
                continue
            ann_id = person["id"]
            points = L["pose"].get(ann_id, {})
            if not points or any(row.get("image_id") != str(image_id) for row in points.values()):
                flag("oms", image_id, f"ann={ann_id}", "thieu_pose", "cao", "Bài 4",
                     f"person ann={ann_id} không có skeleton pose")
                continue

            visible = {}
            for point_id, point in points.items():
                if point.get("occluded") == "1" and point.get("outside") == "1":
                    flag("oms", image_id, f"ann={ann_id}", "pose_occ_out", "cao", "Bài 4",
                         f"điểm pose {point_id} vừa Occluded vừa Outside")
                if (point.get("x", "") != "" and point.get("y", "") != ""
                        and point.get("occluded") == "0" and point.get("outside") == "0"):
                    visible[point_id] = (float(point["x"]), float(point["y"]))

            scope_values = {point.get("scope", "").strip() for point in points.values()}
            has_visible_head = any(point_id in visible for point_id in MOC_DAU)
            if (has_visible_head and len(visible) < NGUONG_POSE_VISIBLE
                    and "UNCERTAIN_SCOPE" not in scope_values):
                flag("oms", image_id, f"ann={ann_id}", "pose_thieu_scope", "cao", "Bài 4",
                     f"chỉ có {len(visible)}/17 điểm Visible nhưng scope không phải UNCERTAIN_SCOPE")

            for left_id, right_id in ((7, 6), (13, 12)):
                if left_id in visible and right_id in visible and visible[left_id][0] >= visible[right_id][0]:
                    flag("oms", image_id, f"ann={ann_id}", "pose_dao_lr", "tb", "Bài 4",
                         f"x({left_id}) phải nhỏ hơn x({right_id}) theo trái/phải trên ảnh")

# =====================================================================
# TUỲ CHỌN (+)
# =====================================================================
def tuychon_danh_tinh_nang_cao(L):
    """(+) Bắt cả 'tran.thi.binh_...' (họ phổ biến, chữ thường), toạ độ không có chữ GPS,
    biển số kiểu 30A-512.34. Và đừng cờ 'GPS tắt' — không có toạ độ thì không lộ vị trí."""
    ten_that = re.compile(r"\b[a-z]+\.[a-z]+\.[a-z]+_", re.IGNORECASE)
    toa_do = re.compile(
        r"(?<![\d.])([-+]?\d{1,2}\.\d{3,})\s*[,;]\s*([-+]?\d{1,3}\.\d{3,})(?![\d.])"
    )
    bien_so = re.compile(r"\b\d{2}[A-Z]-\d{3}\.\d{2}\b", re.IGNORECASE)
    for r in L["manifest"]:
        file_name = r.get("file", "")
        ghi_chu = r.get("ghi_chu", "")
        if ten_that.search(file_name) or ten_that.search(ghi_chu):
            cot = "file" if ten_that.search(file_name) else "ghi_chu"
            flag("hoso", file_name, cot, "danh_tinh_ten_nang_cao", "cao", "Ô 2",
                 "mẫu tên có thể định danh trong metadata")
        if bien_so.search(file_name) or bien_so.search(ghi_chu):
            cot = "file" if bien_so.search(file_name) else "ghi_chu"
            flag("hoso", file_name, cot, "danh_tinh_bien_so", "cao", "Ô 2",
                 "mẫu biển số có thể định danh trong metadata")
        text = file_name + " " + ghi_chu
        if re.search(r"\bGPS\b", text, re.IGNORECASE):
            continue
        for match in toa_do.finditer(text):
            latitude, longitude = float(match[1]), float(match[2])
            if -90 <= latitude <= 90 and -180 <= longitude <= 180:
                cot = "file" if match.start() < len(file_name) else "ghi_chu"
                flag("hoso", file_name, cot, "danh_tinh_gps_nang_cao", "cao", "Ô 2",
                     "phát hiện cặp tọa độ trong metadata")
                break

def tuychon_dms_mar_kich_ban(L):
    """(+) MAR (môi trong 42/46, 44/48) cao >= 10 frame mà mouth không phải yawn; số sự kiện
    theo kich_ban.csv (cột su_kien_ky_vong) khác số sự kiện đã gán -> cờ cấp clip (vi_tri trống)."""
    manifest_by_clip = {}
    for row in L["manifest"]:
        clip = os.path.splitext(os.path.basename(row.get("file", "")))[0]
        if clip in L["frames"]:
            manifest_by_clip[clip] = row

    for clip, frames in L["frames"].items():
        frame_by_id = {int(row["frame"]): row for row in frames}
        frame_ids = sorted(frame_by_id)
        if not frame_ids:
            continue
        first_frame, last_frame = frame_ids[0], frame_ids[-1]
        high_non_yawn = set()
        for frame, row in frame_by_id.items():
            value = mar(diem_dung_duoc(L, clip, frame))
            if value is not None and value >= 0.5 and row.get("mouth") != "yawn":
                high_non_yawn.add(frame)
        mask = [frame in high_non_yawn for frame in range(first_frame, last_frame + 1)]
        for start_index, end_index in runs(mask):
            if end_index - start_index + 1 >= 10:
                start, end = first_frame + start_index, first_frame + end_index
                flag("dms", clip, f"{start}-{end}", "mar_vs_nhan", "tb", "DMS × Bài 3",
                     "MAR môi trong >= 0.5 liên tục nhưng mouth không phải yawn")

    for clip, manifest in manifest_by_clip.items():
        scenario = L["kich_ban"].get(manifest.get("scenario", ""))
        if not scenario:
            continue
        expected = {}
        text = scenario.get("su_kien_ky_vong", "").strip()
        if text and text != "-":
            for item in text.split(";"):
                name, count = item.split("=", 1)
                expected[name.strip()] = int(count.strip())
        actual = Counter(event.get("event", "") for event in L["events"].get(clip, []))
        names = set(expected) | set(actual)
        if any(expected.get(name, 0) != actual.get(name, 0) for name in names):
            flag("dms", clip, "", "lech_kich_ban", "tb", "DMS × kịch bản",
                 f"kỳ vọng {expected or '-'}; đã gán {dict(actual) or '-'}")

def tuychon_oms_nang_cao(L):
    """(+) seat theo hông (trung điểm pose 12–13 nằm trong vùng ghế nào, so_do_ghe.json);
    belt=fastened mà hai vai không Visible; person nằm trong box child_seat nhưng khác seat;
    child_seat không có trẻ -> ứng viên 'ghế trống hay thiếu nhãn trẻ' (mức thấp, phải mở ảnh)."""
    ten_id = {name: category_id for category_id, name in L["ten_lop"].items()}
    person_id = ten_id.get("person")
    child_seat_id = ten_id.get("child_seat")
    if person_id is None or child_seat_id is None:
        raise ValueError("COCO annotations must define person and child_seat categories")

    def visible(point):
        return (point is not None and point.get("x", "") != "" and point.get("y", "") != ""
                and point.get("occluded") == "0" and point.get("outside") == "0")

    for image_id, annotations in L["anh"].items():
        persons = [ann for ann in annotations if ann.get("category_id") == person_id]
        child_seats = [ann for ann in annotations if ann.get("category_id") == child_seat_id]
        children_by_seat = {
            ann.get("attributes", {}).get("seat")
            for ann in persons
            if ann.get("attributes", {}).get("age") == "child"
        }

        for person in persons:
            ann_id = person["id"]
            attrs = person.get("attributes", {})
            points = L["pose"].get(ann_id, {})
            if any(row.get("image_id") != str(image_id) for row in points.values()):
                points = {}
            left_hip, right_hip = points.get(12), points.get(13)
            if visible(left_hip) and visible(right_hip):
                x = (float(left_hip["x"]) + float(right_hip["x"])) / 2
                y = (float(left_hip["y"]) + float(right_hip["y"])) / 2
                seats = [seat for seat, box in L["vung_ghe"].items()
                         if box[0] <= x <= box[2] and box[1] <= y <= box[3]]
                if len(seats) == 1 and attrs.get("seat") and attrs["seat"] != seats[0]:
                    flag("oms", image_id, f"ann={ann_id}", "seat_theo_hong", "tb", "Bài 1 × Bài 4",
                         f"seat={attrs['seat']} nhưng trung điểm hông thuộc {seats[0]}")

            if attrs.get("belt") == "fastened":
                shoulders = (points.get(6), points.get(7))
                if not any(visible(point) for point in shoulders):
                    flag("oms", image_id, f"ann={ann_id}", "belt_khong_can_cu", "thap", "Bài 1",
                         "belt=fastened nhưng không có vai nào Visible")

            x, y, width, height = person.get("bbox", (0, 0, 0, 0))
            center = (x + width / 2, y + height / 2)
            for child_seat in child_seats:
                seat_attrs = child_seat.get("attributes", {})
                child_seat_name = seat_attrs.get("seat")
                if not child_seat_name:
                    continue
                sx, sy, sw, sh = child_seat.get("bbox", (0, 0, 0, 0))
                if (sx <= center[0] <= sx + sw and sy <= center[1] <= sy + sh
                        and attrs.get("seat") and attrs["seat"] != child_seat_name):
                    flag("oms", image_id, f"ann={ann_id};{child_seat['id']}",
                         "ghe_tre_lech", "tb", "Bài 1",
                         f"person nằm trong child_seat ann={child_seat['id']} nhưng seat khác")

        for child_seat in child_seats:
            seat = child_seat.get("attributes", {}).get("seat")
            if seat and seat not in children_by_seat:
                flag("oms", image_id, f"ann={child_seat['id']}", "ghe_tre_khong_tre", "thap", "Bài 1",
                     f"child_seat ann={child_seat['id']} seat={seat} không có person age=child cùng ghế")

def tuychon_bai3_vi_tri(L):
    """(+) điểm ngoài hộp mặt; skeleton nhảy > 10% bề rộng mặt giữa hai frame;
    thứ tự dọc mắt < mũi < miệng (mức thấp: mặt ngửa với camera táp-lô là hợp lệ)."""
    manifest_by_clip = {}
    for row in L["manifest"]:
        clip = os.path.splitext(os.path.basename(row.get("file", "")))[0]
        if clip in L["frames"]:
            manifest_by_clip[clip] = row
    frame_rows = {
        clip: {int(row["frame"]): row for row in rows}
        for clip, rows in L["frames"].items()
    }
    outside_box = defaultdict(lambda: defaultdict(set))
    jumps = defaultdict(list)
    vertical_order = defaultdict(list)
    positions = defaultdict(dict)

    for (clip, frame), points in L["diem"].items():
        frame_row = frame_rows.get(clip, {}).get(frame)
        if not frame_row:
            continue
        try:
            x1, y1 = float(frame_row["face_x1"]), float(frame_row["face_y1"])
            x2, y2 = float(frame_row["face_x2"]), float(frame_row["face_y2"])
        except (TypeError, ValueError):
            continue
        width = x2 - x1
        if width <= 0:
            continue

        by_face = defaultdict(list)
        for point in points:
            by_face[point.get("group", "")].append(point)
            if point.get("outside") == "1" or point.get("x", "") == "" or point.get("y", "") == "":
                continue
            px, py = float(point["x"]), float(point["y"])
            if not (x1 <= px <= x2 and y1 <= py <= y2):
                outside_box[clip][frame].add(point["point_id"])
            if x1 <= px <= x2 and y1 <= py <= y2:
                positions[clip, point.get("group", ""), point.get("skeleton", ""), point["point_id"]][frame] = (px, py)

        for face_points in by_face.values():
            visible_y = defaultdict(list)
            for point in face_points:
                if point.get("outside") == "1" or point.get("x", "") == "" or point.get("y", "") == "":
                    continue
                try:
                    point_id = int(point["point_id"])
                    visible_y[point_id].append(float(point["y"]))
                except (TypeError, ValueError):
                    continue
            eye_y = [y for point_id in range(14, 30) for y in visible_y.get(point_id, [])]
            nose_y = [y for point_id in range(10, 14) for y in visible_y.get(point_id, [])]
            mouth_y = [y for point_id in range(30, 42) for y in visible_y.get(point_id, [])]
            manifest = manifest_by_clip.get(clip, {})
            if (eye_y and nose_y and mouth_y
                    and not (statistics.mean(eye_y) < statistics.mean(nose_y) < statistics.mean(mouth_y))
                    and not (manifest.get("camera") == "taplo" and frame_row.get("head") == "up")):
                vertical_order[clip].append(frame)

    for clip, frames in outside_box.items():
        for start, end in gop_frame(frames):
            point_ids = sorted({point_id for frame in range(start, end + 1)
                                for point_id in frames.get(frame, set())}, key=int)
            flag("dms", clip, f"{start}-{end}", "diem_ngoai_hop", "tb", "Bài 3",
                 "điểm ngoài hộp mặt: " + ",".join(point_ids))

    jump_skeletons_by_frame = defaultdict(set)
    for (clip, face, skeleton, point_id), frame_positions in positions.items():
        ordered = sorted(frame_positions)
        for previous, current in zip(ordered, ordered[1:]):
            if current != previous + 1:
                continue
            frame_row = frame_rows[clip][current]
            width = float(frame_row["face_x2"]) - float(frame_row["face_x1"])
            if width > 0 and math.dist(frame_positions[previous], frame_positions[current]) > width * 0.10:
                jump_skeletons_by_frame[clip, current].add((face, skeleton))
                jumps[clip, face, skeleton].append(current)
    for (clip, face, skeleton), frames in jumps.items():
        isolated_frames = [frame for frame in frames
                           if len(jump_skeletons_by_frame[clip, frame]) == 1]
        for start, end in gop_frame(isolated_frames):
            flag("dms", clip, f"{start}-{end}", "nhay_diem", "tb", "Bài 3",
                 f"skeleton {skeleton} có điểm dịch chuyển >10% bề rộng mặt")

    for clip, frames in vertical_order.items():
        for start, end in gop_frame(frames):
            flag("dms", clip, f"{start}-{end}", "thu_tu_doc", "thap", "Bài 3",
                 "thứ tự dọc mắt < mũi < miệng cần xem lại; có thể hợp lệ khi mặt ngửa")

# =====================================================================
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("lo"); ap.add_argument("--out", default="report.csv")
    a = ap.parse_args()
    L = nap_lo(a.lo)
    for fn in (hoso_danh_tinh_co_ban, dms_bang_su_kien, oms_bai1_co_ban,
               todo1_hoso_phieu, todo2_hoso_chia_tap_ma_tran, todo3_dms_su_kien_vs_frame, todo4_dms_ear,
               todo5_bai3_cau_truc, todo6_bai2_mat_na, todo7_bai4_pose,
               tuychon_danh_tinh_nang_cao, tuychon_dms_mar_kich_ban, tuychon_oms_nang_cao, tuychon_bai3_vi_tri):
        fn(L)
    with open(a.out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["phan", "doi_tuong", "vi_tri", "quy_tac", "muc", "bai", "chi_tiet"])
        w.writeheader(); w.writerows(FLAGS)
    c = Counter((x["phan"], x["quy_tac"]) for x in FLAGS)
    print(f"{len(FLAGS)} flags -> {a.out}")
    for (p, q), n in sorted(c.items()):
        print(f"  {p:5s} {q:22s} {n}")

if __name__ == "__main__":
    main()
