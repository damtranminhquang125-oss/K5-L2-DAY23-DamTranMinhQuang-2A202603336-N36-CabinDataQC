"""Tests for the Day 23 grading and viewer regressions."""

import csv
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import cham_report as grade
import kiem_cabin as qc
import xem


class GradingTest(unittest.TestCase):
    def setUp(self):
        self.truth = [
            {"ma": "a", "phan": "dms", "doi_tuong": "test", "vi_tri": "12-16",
             "loai": "nhan_mat_sai", "la_loi": "1", "mo_ta": "test"},
            {"ma": "b", "phan": "dms", "doi_tuong": "test", "vi_tri": "13-18",
             "loai": "trung_point_id", "la_loi": "1", "mo_ta": "test"},
        ]

    def flag(self, rule, position="14"):
        return {"phan": "dms", "doi_tuong": "test", "vi_tri": position, "quy_tac": rule}

    def test_overlapping_location_does_not_match_other_type(self):
        result = grade.cham([self.flag("unknown")], self.truth)
        self.assertFalse(result[2])
        self.assertEqual(result[5][grade.BAT_BUOC], 1)
        result = grade.cham([self.flag("ear_vs_nhan")], self.truth)
        self.assertEqual(result[4][grade.BAT_BUOC], 1)

    def test_duplicate_and_clip_warning_do_not_increase_recall(self):
        result = grade.cham([self.flag("ear_vs_nhan"), self.flag("ear_vs_nhan"), self.flag("ear_vs_nhan", "")],
                            self.truth)
        self.assertEqual(result[4][grade.BAT_BUOC], 1)
        self.assertEqual(result[5][grade.BAT_BUOC], 1)
        self.assertEqual(result[-1], 1)

    def test_optional_false_positive_does_not_lower_required_precision(self):
        result = grade.cham([self.flag("ear_vs_nhan"), {"phan": "oms", "doi_tuong": "99", "vi_tri": "ann=99", "quy_tac": "ghe_tre_khong_tre"},
                             self.flag("mar_vs_nhan", "99")], self.truth)
        self.assertEqual(result[5][grade.BAT_BUOC], 0)
        self.assertEqual(result[5][grade.DIEM_CONG], 2)

    def test_csv_bom_and_invalid_position(self):
        with tempfile.TemporaryDirectory() as directory:
            file = Path(directory) / "report.csv"
            with file.open("w", encoding="utf-8-sig", newline="") as stream:
                writer = csv.DictWriter(stream, fieldnames=sorted(grade.COT_REPORT))
                writer.writeheader()
                writer.writerow(self.flag("ear_vs_nhan"))
            self.assertEqual(grade.doc_bang(file, grade.COT_REPORT), [self.flag("ear_vs_nhan")])
            file.write_text("phan,doi_tuong,vi_tri,quy_tac\ndms,test,bad,ear_vs_nhan\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "khoảng a-b"):
                grade.doc_bang(file, grade.COT_REPORT)

    def test_report_comparison_ignores_order_and_preserves_counts_and_evidence(self):
        a = {**self.flag("ear_vs_nhan"), "muc": "cao", "bai": "Day 23", "chi_tiet": "a"}
        b = {**a, "vi_tri": "16"}
        self.assertEqual(grade.doi_chieu_report([a, b], [b, a]), (0, 0))
        self.assertEqual(grade.doi_chieu_report([a, b], [a, a]), (1, 1))
        self.assertEqual(grade.doi_chieu_report([a], [{**a, "muc": "tb"}]), (1, 1))

    def test_thresholds_are_closed_at_lower_bound(self):
        for recall, precision, points in ((.85, .75, 40), (.7, .6, 28), (.5, .4, 15), (.499, .399, 0)):
            self.assertEqual(grade.diem_script(recall, precision), points)


class StudentToolsTest(unittest.TestCase):
    def test_missing_age_can_be_reported_alongside_duplicate_seat(self):
        with patch.object(qc, "FLAGS", []):
            qc.oms_bai1_co_ban({"ten_lop": {1: "person"}, "anh": {1: [
                {"id": 1, "category_id": 1, "attributes": {"seat": "S1", "belt": "fastened"}},
                {"id": 2, "category_id": 1, "attributes": {"seat": "S1", "age": "adult", "belt": "fastened"}},
            ]}})
            self.assertEqual({flag["quy_tac"] for flag in qc.FLAGS}, {"thieu_thuoc_tinh", "trung_ghe"})

    def test_ffmpeg_no_output_is_an_error(self):
        with patch.dict(sys.modules, {"cv2": None}), patch.object(
            xem.subprocess, "run", return_value=SimpleNamespace(returncode=0, stdout=b"", stderr=b"")
        ):
            with self.assertRaisesRegex(ValueError, "Không đọc được frame 9999"):
                xem.doc_frame("test.mp4", 9999)


class RequiredQcRulesTest(unittest.TestCase):
    def setUp(self):
        self.flags = patch.object(qc, "FLAGS", [])
        self.flags.start()
        self.addCleanup(self.flags.stop)

    def test_consent_checks_only_real_clips_and_reports_invalid_references(self):
        valid = {
            "consent_id": "C_PARTIAL", "person_id": "P4",
            "muc_dich": "1", "du_lieu": "1", "thoi_han": "1",
            "rut_lai": "1", "lien_he": "", "don_vi": "1",
            "nguoi_tick": "nguoi_tham_gia", "trang_thai": "hieu_luc",
        }
        qc.todo1_hoso_phieu({
            "manifest": [
                {"file": "missing.mp4", "source": "real", "person_id": "P1", "consent_id": ""},
                {"file": "synthetic.png", "source": "synth", "person_id": "", "consent_id": ""},
                {"file": "unknown.mp4", "source": "real", "person_id": "P2", "consent_id": "C_UNKNOWN"},
                {"file": "wrong-person.mp4", "source": "real", "person_id": "P3", "consent_id": "C_WRONG"},
                {"file": "partial.mp4", "source": "real", "person_id": "P4", "consent_id": "C_PARTIAL"},
            ],
            "phieu": {
                "C_WRONG": {"person_id": "P_OTHER", "muc_dich": "1", "du_lieu": "1",
                            "thoi_han": "1", "rut_lai": "1", "lien_he": "1", "don_vi": "1",
                            "nguoi_tick": "nguoi_tham_gia", "trang_thai": "hieu_luc"},
                "C_PARTIAL": valid,
            },
        })
        self.assertEqual(
            {(row["doi_tuong"], row["quy_tac"]) for row in qc.FLAGS},
            {
                ("missing.mp4", "thieu_phieu"),
                ("unknown.mp4", "phieu_khong_ton_tai"),
                ("wrong-person.mp4", "phieu_sai_nguoi"),
                ("partial.mp4", "phieu_khong_hop_le"),
            },
        )

    def test_synthetic_test_split_and_person_leakage_are_reported(self):
        qc.todo2_hoso_chia_tap_ma_tran({
            "manifest": [
                {"file": "real-train.mp4", "source": "real", "person_id": "P1", "light": "ngay"},
                {"file": "real-test.mp4", "source": "real", "person_id": "P1", "light": "ngay"},
                {"file": "synthetic.png", "source": "synth", "person_id": "", "light": "ngay"},
            ],
            "chia_tap": {
                "real-train.mp4": "train", "real-test.mp4": "test", "synthetic.png": "test",
            },
            "nguoi": {"P1": {"phu_kien": "kinh"}},
            "muc_tieu": {"muc_tieu_moi_o": 1, "hang": ["kinh"], "cot": ["ngay"]},
        })
        self.assertEqual(
            {(row["doi_tuong"], row["quy_tac"]) for row in qc.FLAGS},
            {("P1", "ro_ri_nguoi"), ("synthetic.png", "synth_trong_test")},
        )

    def test_dms_flags_misaligned_event_and_missing_event_segments(self):
        frames = []
        for frame in range(40):
            frames.append({
                "frame": str(frame),
                "eye": "closed" if 5 <= frame <= 24 else "open",
                "mouth": "yawn" if frame < 30 else "closed",
                "head": "front",
                "gaze": "road",
            })
        qc.todo3_dms_su_kien_vs_frame({
            "frames": {"clip": frames},
            "events": {"clip": [{"row": "1", "event": "eyes_closed", "start": "0", "end": "20"}]},
        })
        self.assertIn("su_kien_vs_frame", {row["quy_tac"] for row in qc.FLAGS})
        self.assertIn("frame_thieu_su_kien", {row["quy_tac"] for row in qc.FLAGS})

    def test_optional_identity_rules_ignore_gps_disabled_and_find_metadata(self):
        manifest = [
            {"file": "gps-off.mp4", "ghi_chu": "GPS tắt"},
            {"file": "coordinates.mp4", "ghi_chu": "21.0131, 105.7768"},
            {"file": "tran.thi.binh_dms03.mp4", "ghi_chu": ""},
            {"file": "plate.mp4", "ghi_chu": "xe 30A-512.34"},
        ]
        data = {"manifest": manifest}
        qc.hoso_danh_tinh_co_ban(data)
        qc.tuychon_danh_tinh_nang_cao(data)
        self.assertNotIn("gps-off.mp4", {row["doi_tuong"] for row in qc.FLAGS})
        self.assertEqual(
            {(row["doi_tuong"], row["quy_tac"]) for row in qc.FLAGS},
            {
                ("coordinates.mp4", "danh_tinh_gps_nang_cao"),
                ("tran.thi.binh_dms03.mp4", "danh_tinh_ten_nang_cao"),
                ("plate.mp4", "danh_tinh_bien_so"),
            },
        )

    def test_optional_scenario_counts_only_indexed_dms_clips(self):
        qc.tuychon_dms_mar_kich_ban({
            "manifest": [
                {"file": "clip.mp4", "scenario": "DMS-01"},
                {"file": "metadata-only.mp4", "scenario": "DMS-01"},
            ],
            "frames": {"clip": [{"frame": "0", "mouth": "closed"}]},
            "events": {"clip": []},
            "kich_ban": {"DMS-01": {"su_kien_ky_vong": "yawn=1"}},
            "diem": {("clip", 0): []},
        })
        self.assertEqual(
            [(row["doi_tuong"], row["vi_tri"], row["quy_tac"]) for row in qc.FLAGS],
            [("clip", "", "lech_kich_ban")],
        )


if __name__ == "__main__":
    unittest.main()
