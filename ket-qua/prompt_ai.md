# Nhờ trợ lý AI viết quy tắc kiểm — Day 23 (TODO-4 EAR theo từng clip)

## 1. Prompt (đủ 4 phần)

1. **Dữ liệu vào**:
   - `dms/frames.csv`: cột `clip`, `frame`, `eye`, `mouth`, `head`, `gaze`, `can_review` (30 fps).
   - `dms/face_points.csv`: cột `clip`, `frame`, `point_id` (0–49), `x`, `y`, `occluded`, `outside`.
   - Hàm có sẵn `ear_mat(diem, mat)` trong `cabin_chuan.py` và `gop_frame(frames)` trong `kiem_cabin.py`.
2. **Quy tắc (từ guideline Day 21 & Bài 3)**:
   - Tính EAR riêng cho `mattrai` (khoé 14, 18; cặp đứng 15–21, 17–19) và `matphai` (khoé 22, 26; cặp đứng 23–29, 25–27) ở các điểm `outside=0`.
   - Ngưỡng "mắt mở" tính theo **trung vị EAR của các frame `eye=open` trong chính clip đó** (không dùng ngưỡng cứng 0.2 để tránh cờ nhầm người đeo kính).
   - Gắn cờ mọi đoạn liên tiếp ≥ 5 frame có `eye=open` nhưng `EAR < 0.45 * trung_vi` (xét riêng từng mắt).
3. **Kết quả ra**: gọi `flag("dms", clip, f"{a}-{b}", "ear_vs_nhan", "cao", "DMS×Bài 3", chi_tiet)`.
4. **Ràng buộc**: chỉ dùng thư viện chuẩn (`statistics`), dưới 20 dòng, không đọc ảnh/video.

## 2. Bộ thử 5 ca SAI cố ý & 5 ca ĐÚNG

### 5 ca SAI cố ý (kỳ vọng: 5/5 cờ)
1. `cab_9004` (frame 142–159): `eye=open` nhưng EAR ~0.05 (< 45% trung vị ~0.29) → **ra cờ** `ear_vs_nhan`.
2. Đoạn giả lập 5 frame liên tiếp `eye=open`, EAR = 0.08, trung vị mở = 0.30 → **ra cờ** `ear_vs_nhan`.
3. Đoạn giả lập 10 frame chỉ 1 mắt (`mattrai`) có EAR = 0.10 (< 0.45 × 0.28) → **ra cờ** `ear_vs_nhan`.
4. `cab_1004` (`CAB-B01`, frame 92–109): cả 2 mắt `eye=open` nhưng EAR < 45% trung vị → **ra cờ** `ear_vs_nhan`.
5. `cab_1003` (`CAB-B01`, frame 154–171): `mattrai` `eye=open` nhưng EAR < 45% trung vị (0.210) → **ra cờ** `ear_vs_nhan`.

### 5 ca ĐÚNG (kỳ vọng: 0/5 cờ)
1. Người đeo kính có EAR mở thấp đều (~0.18) suốt clip → trung vị = 0.18, ngưỡng 45% = 0.081 → **0 cờ** (không cờ nhầm như ngưỡng cứng 0.20).
2. Chớp mắt nhanh 3 frame (`< 5` frame) có EAR thấp → **0 cờ**.
3. Đoạn mắt nhắm thật 20 frame đã gán đúng `eye=closed` → **0 cờ**.
4. Đoạn kính lóa / tay che có điểm `outside=1` (EAR trả `None`) → **0 cờ**.
5. Clip mở mắt bình thường với EAR dao động 0.26–0.32 (trung vị 0.29) → **0 cờ**.

## 3. Kết quả thử & điểm đã chỉnh sửa
- Bộ thử: **5/5 ca sai ra cờ**, **5/5 ca đúng ra 0 cờ**.
- Trên lô luyện `CAB-L01`: bắt đúng `CAB-L01-009` (`nhan_mat_sai`: 1/1) và không cờ nhầm clip đeo kính.
- Điểm đã chỉnh sửa: tách vòng lặp theo từng mắt (`mattrai`, `matphai`) riêng biệt thay vì lấy trung bình hai mắt để không bỏ lọt trường hợp chỉ một mắt bị sụp/sai nhãn.
