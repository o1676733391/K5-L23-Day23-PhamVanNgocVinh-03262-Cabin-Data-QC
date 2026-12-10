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
    """Video Day 23 · chặng 2: check_danh_tinh.py. Bắt Ho_Ten và toạ độ GPS thật (tránh cờ nhầm 'GPS tắt')."""
    bt_ten = re.compile(r"[A-Z][a-z]+_[A-Z][a-z]+")
    bt_gps = re.compile(r"\d{1,3}\.\d{3,}\s*[,; ]\s*\d{1,3}\.\d{3,}")
    for r in L["manifest"]:
        txt = r["file"] + " " + r["ghi_chu"]
        if bt_ten.search(txt):
            flag("hoso", r["file"], "file+ghi_chu", "danh_tinh_ten", "cao", "Ô 2", "DANH TINH TEN")
        if bt_gps.search(txt):
            flag("hoso", r["file"], "ghi_chu", "danh_tinh_gps", "cao", "Ô 2", "DANH TINH GPS")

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
    """TODO-1 (Ô 2). Kiểm phiếu đồng ý cho clip source=real."""
    o_tick = ("muc_dich", "du_lieu", "thoi_han", "rut_lai", "lien_he", "don_vi")
    for r in L["manifest"]:
        if r.get("source") != "real":
            continue
        cid = (r.get("consent_id") or "").strip()
        f = r["file"]
        if not cid:
            flag("hoso", f, "consent_id", "thieu_phieu", "cao", "Ô 2", "THIEU PHIEU")
            continue
        p = L["phieu"].get(cid)
        if not p:
            flag("hoso", f, "consent_id", "phieu_khong_ton_tai", "cao", "Ô 2", f"{cid} không có trong phieu_dong_y")
            continue
        if p.get("person_id") != r.get("person_id"):
            flag("hoso", f, "consent_id", "phieu_sai_nguoi", "cao", "Ô 2", f"{cid} thuộc {p.get('person_id')} != {r.get('person_id')}")
        ly_do = []
        if p.get("trang_thai") == "da_rut":
            ly_do.append("trang_thai=da_rut")
        if p.get("nguoi_tick") != "nguoi_tham_gia":
            ly_do.append(f"nguoi_tick={p.get('nguoi_tick')}")
        thieu = [k for k in o_tick if str(p.get(k, "")).strip() not in ("1", "true", "True", "yes", "co")]
        if thieu:
            ly_do.append("thieu_tick:" + ",".join(thieu))
        if ly_do:
            flag("hoso", f, "consent_id", "phieu_khong_hop_le", "cao", "Ô 2", f"{cid}: " + "; ".join(ly_do))

def todo2_hoso_chia_tap_ma_tran(L):
    """TODO-2 (Ô 1, Ô 3). Chia tập (synthetic ở test, rò rỉ người) + ma trận phủ (phu_kien x light)."""
    person_splits = defaultdict(set)
    dem_o = Counter()
    for r in L["manifest"]:
        f = r["file"]
        sp = L["chia_tap"].get(f, "")
        src = r.get("source", "")
        pid = r.get("person_id", "")
        if src != "real" and sp == "test":
            flag("hoso", f, "split", "synth_trong_test", "cao", "Ô 3", "ảnh synthetic nằm trong tập test")
        if src == "real" and pid:
            if sp in ("train", "test"):
                person_splits[pid].add(sp)
            pk = (L["nguoi"].get(pid, {}).get("phu_kien") or "").strip()
            lg = (r.get("light") or "").strip()
            if pk and lg:
                dem_o[(pk, lg)] += 1
    for pid, sps in sorted(person_splits.items()):
        if "train" in sps and "test" in sps:
            flag("hoso", pid, "split", "ro_ri_nguoi", "cao", "Ô 3", f"{pid} có clip ở cả train và test")
    mt = L["muc_tieu"]
    muc_tieu_moi_o = int(mt.get("muc_tieu_moi_o", 0))
    ds_pk = mt.get("phu_kien") or sorted({k[0] for k in dem_o})
    ds_lg = mt.get("light") or sorted({k[1] for k in dem_o})
    for pk in ds_pk:
        for lg in ds_lg:
            n = dem_o[(pk, lg)]
            if n < muc_tieu_moi_o:
                flag("hoso", "ma_tran", f"{pk}|{lg}", "o_thieu", "tb", "Ô 1", f"{n} clip thật < mục tiêu {muc_tieu_moi_o}")

def todo3_dms_su_kien_vs_frame(L):
    """TODO-3 (DMS). Đối chiếu hai chiều giữa events.csv và frames.csv + kiểm giá trị & chồng lấn."""
    ev_col = {"eyes_closed": ("eye", "closed"), "yawn": ("mouth", "yawn"), "phone": ("gaze", "phone")}
    for clip, frs in L["frames"].items():
        # Kiểm nhãn ngoài GIA_TRI
        for col, valid in GIA_TRI.items():
            bad = [int(r["frame"]) for r in frs if r.get(col) not in valid]
            for a, b in gop_frame(bad):
                flag("dms", clip, f"{a}-{b}", "gia_tri_khong_hop_le", "cao", "DMS", f"{col} ngoài GIA_TRI")
        by_f = {int(r["frame"]): r for r in frs}
        evs = L["events"].get(clip, [])
        # Kiểm sự kiện cùng loại chồng nhau
        by_type = defaultdict(list)
        for e in evs:
            s, t, ten = int(e["start"]), int(e["end"]), e["event"]
            if t < s:
                continue
            by_type[ten].append((s, t))
            if ten in ev_col:
                col, val = ev_col[ten]
                seg = [by_f[f] for f in range(s, t + 1) if f in by_f]
                if not seg:
                    continue
                if ten == "eyes_closed":
                    if any(r.get("eye") == "open" for r in seg):
                        flag("dms", clip, f"{s}-{t}", "su_kien_vs_frame", "cao", "DMS", "eyes_closed chứa frame eye=open")
                else:
                    match = sum(1 for r in seg if r.get(col) == val)
                    if match < len(seg) / 2:
                        flag("dms", clip, f"{s}-{t}", "su_kien_vs_frame", "cao", "DMS", f"{ten}: chỉ {match}/{len(seg)} frame khớp {col}={val}")
        for ten, ivs in by_type.items():
            ivs.sort()
            for i in range(1, len(ivs)):
                if ivs[i][0] <= ivs[i - 1][1]:
                    flag("dms", clip, f"{ivs[i][0]}-{ivs[i-1][1]}", "chong_lan", "cao", "DMS", f"2 sự kiện {ten} chồng nhau")
        # Chiều ngược: đoạn frame liên tiếp đủ dài mà không có sự kiện phủ >= 1/2
        if not frs:
            continue
        f_nums = [int(r["frame"]) for r in frs]
        for ten, (col, val) in ev_col.items():
            min_len = SO_FRAME_TOI_THIEU[ten]
            bools = [r.get(col) == val for r in frs]
            for i0, i1 in runs(bools):
                s, t = f_nums[i0], f_nums[i1]
                length = t - s + 1
                if length < min_len:
                    continue
                covered = False
                for es, et in by_type.get(ten, []):
                    ov = max(0, min(t, et) - max(s, es) + 1)
                    if ov >= length / 2:
                        covered = True
                        break
                if not covered:
                    flag("dms", clip, f"{s}-{t}", "frame_thieu_su_kien", "cao", "DMS", f"{col}={val} {length} frame thiếu sự kiện {ten}")

def todo4_dms_ear(L):
    """TODO-4 (DMS × Bài 3). EAR đối chiếu nhãn eye theo ngưỡng riêng của từng clip."""
    for clip, frs in L["frames"].items():
        for mat in ("mattrai", "matphai"):
            open_ears = []
            frame_ears = []
            for r in frs:
                f = int(r["frame"])
                d = diem_dung_duoc(L, clip, f)
                e = ear_mat(d, mat)
                frame_ears.append((f, r.get("eye"), e))
                if r.get("eye") == "open" and e is not None:
                    open_ears.append(e)
            if not open_ears:
                continue
            med = statistics.median(open_ears)
            low_frames = [f for f, eye, e in frame_ears if eye == "open" and e is not None and e < 0.45 * med]
            for a, b in gop_frame(low_frames):
                if b - a + 1 >= 5:
                    flag("dms", clip, f"{a}-{b}", "ear_vs_nhan", "cao", "DMS×Bài 3", f"{mat}: eye=open nhưng EAR < 45% trung vị ({med:.3f})")

def todo5_bai3_cau_truc(L):
    """TODO-5 (Bài 3, Facial Landmark 50). Trùng ID, thiếu skeleton, occ+out, đảo trái/phải."""
    clips = sorted({c for c, _ in L["diem"].keys()})
    for clip in clips:
        f_list = sorted({f for c, f in L["diem"].keys() if c == clip})
        dup_f, miss_f, occout_f, swap_f = [], [], [], []
        for f in f_list:
            rows = L["diem"][(clip, f)]
            pids = [int(p["point_id"]) for p in rows]
            if len(pids) != len(set(pids)):
                dup_f.append(f)
            pid_set = set(pids)
            for sk, sk_ids in SKELETON.items():
                if not any(pid in pid_set for pid in sk_ids):
                    miss_f.append(f)
                    break
            if any(p.get("occluded") == "1" and p.get("outside") == "1" for p in rows):
                occout_f.append(f)
            d = diem_dung_duoc(L, clip, f)
            ml = [d[p][0] for p in SKELETON["mattrai"] if p in d]
            mr = [d[p][0] for p in SKELETON["matphai"] if p in d]
            ll = [d[p][0] for p in SKELETON["longmaytrai"] if p in d]
            lr = [d[p][0] for p in SKELETON["longmayphai"] if p in d]
            if (ml and mr and sum(ml) / len(ml) > sum(mr) / len(mr)) or (ll and lr and sum(ll) / len(ll) > sum(lr) / len(lr)):
                swap_f.append(f)
        for a, b in gop_frame(dup_f):
            flag("dms", clip, f"{a}-{b}", "trung_point_id", "cao", "Bài 3", "Point ID bị lặp trong group")
        for a, b in gop_frame(miss_f):
            flag("dms", clip, f"{a}-{b}", "thieu_skeleton", "cao", "Bài 3", "Thiếu hoàn toàn ít nhất 1 skeleton")
        for a, b in gop_frame(occout_f):
            flag("dms", clip, f"{a}-{b}", "occ_va_out", "cao", "Bài 3", "Điểm vừa occluded=1 vừa outside=1")
        for a, b in gop_frame(swap_f):
            flag("dms", clip, f"{a}-{b}", "dao_trai_phai", "cao", "Bài 3", "Đảo trái/phải theo ảnh (mattrai/longmaytrai)")

def todo6_bai2_mat_na(L):
    """TODO-6 (Bài 2, mặt nạ dây an toàn)."""
    from PIL import Image, ImageDraw
    import numpy as np

    ten = L["ten_lop"]
    img_wh = {im["id"]: (int(im["width"]), int(im["height"])) for im in L["coco"]["images"]}

    def poly_mask(ann, w, h):
        im = Image.new("L", (w, h), 0)
        dr = ImageDraw.Draw(im)
        for seg in ann.get("segmentation") or []:
            if isinstance(seg, list) and len(seg) >= 6:
                pts = [(seg[i], seg[i + 1]) for i in range(0, len(seg), 2)]
                dr.polygon(pts, fill=1)
        return np.array(im, dtype=np.uint8)

    for img, anns in L["anh"].items():
        w, h = img_wh.get(img, (960, 640))
        persons = [a for a in anns if ten[a["category_id"]] == "person"]
        belts = [a for a in anns if ten[a["category_id"]] == "seatbelt"]
        diag_by_seat = defaultdict(list)
        belt_masks = []
        for b in belts:
            at = b.get("attributes", {})
            m = poly_mask(b, w, h)
            area = int(m.sum())
            belt_masks.append((b, m, area))
            if at.get("part") == "diagonal" and at.get("seat"):
                diag_by_seat[at["seat"]].append((b, m))
        # 1) person belt=fastened mà thiếu mặt nạ diagonal cùng ghế
        for p in persons:
            at = p.get("attributes", {})
            seat = at.get("seat")
            if at.get("belt") == "fastened" and seat and not diag_by_seat.get(seat):
                flag("oms", img, f"ann={p['id']}", "thieu_mat_na", "cao", "Bài 2", f"ghế {seat} belt=fastened nhưng thiếu mặt nạ diagonal")
            # 2) cổ tay (pose 10, 11) Visible nằm trong mặt nạ diagonal cùng ghế
            pose = L["pose"].get(p["id"], {})
            for kp_id in (10, 11):
                kp = pose.get(kp_id)
                if not kp or kp.get("x", "") == "" or kp.get("occluded") == "1" or kp.get("outside") == "1":
                    continue
                kx, ky = int(round(float(kp["x"]))), int(round(float(kp["y"])))
                if 0 <= kx < w and 0 <= ky < h:
                    for b, m in diag_by_seat.get(seat, []):
                        if m[ky, kx] > 0:
                            flag("oms", img, f"ann={b['id']};{p['id']}", "mat_na_phu_tay", "cao", "Bài 2", f"mặt nạ {b['id']} phủ cổ tay {kp_id} của person {p['id']}")
                            break
        # 3) hai mặt nạ trùng nhau > 30% diện tích mặt nạ nhỏ hơn
        for i in range(len(belt_masks)):
            for j in range(i + 1, len(belt_masks)):
                b1, m1, a1 = belt_masks[i]
                b2, m2, a2 = belt_masks[j]
                mn = min(a1, a2)
                if mn > 0:
                    inter = int((m1 & m2).sum())
                    if inter / mn > 0.30:
                        flag("oms", img, f"ann={b1['id']};{b2['id']}", "mat_na_trung", "tb", "Bài 2", f"trùng {inter/mn:.0%} diện tích mặt nạ nhỏ hơn")

def todo7_bai4_pose(L):
    """TODO-7 (Bài 4, pose 17 điểm, L = trái ảnh = số lẻ)."""
    ten = L["ten_lop"]
    for img, anns in L["anh"].items():
        for a in anns:
            if ten[a["category_id"]] != "person":
                continue
            pid = a["id"]
            pose = L["pose"].get(pid)
            if not pose:
                flag("oms", img, f"ann={pid}", "thieu_pose", "cao", "Bài 4", "person không có skeleton pose")
                continue
            rows = list(pose.values())
            if any(r.get("occluded") == "1" and r.get("outside") == "1" for r in rows):
                flag("oms", img, f"ann={pid}", "pose_occ_out", "cao", "Bài 4", "điểm pose vừa occluded=1 vừa outside=1")
            vis = [p for p, r in pose.items() if r.get("x", "") != "" and r.get("occluded") == "0" and r.get("outside") == "0"]
            has_head = any(p in vis for p in MOC_DAU)
            scopes = {r.get("scope", "") for r in rows}
            if has_head and len(vis) < NGUONG_POSE_VISIBLE and "UNCERTAIN_SCOPE" not in scopes:
                flag("oms", img, f"ann={pid}", "pose_thieu_scope", "cao", "Bài 4", f"chỉ {len(vis)}/17 điểm Visible nhưng không ghi UNCERTAIN_SCOPE")
            # L/R theo ảnh: x(7) < x(6) (vai) và x(13) < x(12) (hông)
            def pt_x(k):
                r = pose.get(k)
                if r and r.get("x", "") != "" and r.get("outside") == "0":
                    return float(r["x"])
                return None
            x6, x7, x12, x13 = pt_x(6), pt_x(7), pt_x(12), pt_x(13)
            if (x6 is not None and x7 is not None and x7 > x6) or (x12 is not None and x13 is not None and x13 > x12):
                flag("oms", img, f"ann={pid}", "pose_dao_lr", "cao", "Bài 4", "đảo L/R vai (6/7) hoặc hông (12/13)")

# =====================================================================
# TUỲ CHỌN (+)
# =====================================================================
def tuychon_danh_tinh_nang_cao(L):
    """(+) Bắt cả 'tran.thi.binh_...' (họ phổ biến, chữ thường), toạ độ không có chữ GPS,
    biển số kiểu 30A-512.34. Và đừng cờ 'GPS tắt' — không có toạ độ thì không lộ vị trí."""
    pass

def tuychon_dms_mar_kich_ban(L):
    """(+) MAR (môi trong 42/46, 44/48) cao >= 10 frame mà mouth không phải yawn; số sự kiện
    theo kich_ban.csv (cột su_kien_ky_vong) khác số sự kiện đã gán -> cờ cấp clip (vi_tri trống)."""
    pass

def tuychon_oms_nang_cao(L):
    """(+) seat theo hông (trung điểm pose 12–13 nằm trong vùng ghế nào, so_do_ghe.json);
    belt=fastened mà hai vai không Visible; person nằm trong box child_seat nhưng khác seat;
    child_seat không có trẻ -> ứng viên 'ghế trống hay thiếu nhãn trẻ' (mức thấp, phải mở ảnh)."""
    pass

def tuychon_bai3_vi_tri(L):
    """(+) điểm ngoài hộp mặt; skeleton nhảy > 10% bề rộng mặt giữa hai frame;
    thứ tự dọc mắt < mũi < miệng (mức thấp: mặt ngửa với camera táp-lô là hợp lệ)."""
    pass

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
    print(f"{len(FLAGS)} cờ -> {a.out}")
    for (p, q), n in sorted(c.items()):
        print(f"  {p:5s} {q:22s} {n}")

if __name__ == "__main__":
    main()
