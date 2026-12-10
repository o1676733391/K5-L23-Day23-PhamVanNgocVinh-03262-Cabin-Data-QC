# Báo cáo nhóm Day 23 · Ô 4 — Kiểm chéo lô cabin CAB-B01

## 1. Phạm vi máy quét tự động (`src/kiem_cabin.py`)
- Đã hoàn thiện đủ **TODO-1 → TODO-7** (bỏ `hoso_thieu_phieu_co_ban` và sửa regex danh tính tránh cờ nhầm `"GPS tắt"`).
- Kết quả trên lô luyện `luyen/CAB-L01`: **Precision bắt buộc 86.7%**, **Recall bắt buộc 100.0% (26/26)** — đạt **40/40 điểm script bắt buộc**.
- Kết quả quét lô chấm `lo/CAB-B01` ([ket-qua/report_CAB-B01.csv](../../ket-qua/report_CAB-B01.csv)): **57 cờ**, gồm:
  - **Hồ sơ (27 cờ)**: lộ tên thật (`Nguyen_Van_An_ngap.mp4`), lộ GPS (`cab_2078.mp4`, `cab_2252.mp4`), thiếu phiếu (`cab_2033`, `cab_2275`), phiếu sai người (`cab_2094`), phiếu không hợp lệ (`C021` đã rút, `C045` nhân viên tick thay, `C026` thiếu tick `rut_lai`), 3 ảnh synthetic lọt vào `test` (`syn_0001..0003.png`), rò rỉ người `P002` giữa `train`/`test`, và 3 ô ma trận `khau_trang × {dem_ir, ham, nang_gat}` thiếu clip thật so với mục tiêu 10.
  - **DMS (18 cờ)**: `end < start` (`cab_1002`), sự kiện quá ngắn (`cab_1005`), sự kiện chồng lấn (`cab_1007`), nhãn `gaze` ngoài `GIA_TRI` (`cab_1004`), lệch/thiếu sự kiện so với frame (`cab_1001..1007`), EAR lệch nhãn (`cab_1003`, `cab_1004`), và lỗi Bài 3 (đảo trái/phải `cab_1002`, trùng point ID `cab_1005`, thiếu skeleton & `occ+out` `cab_1006`).
  - **OMS (12 cờ)**: 11 cờ mức `cao` (trùng ghế `img 3`, trẻ ghế lái `img 9`, thiếu `belt` `img 12`, thiếu mặt nạ `diagonal` `img 17, 33, 38`, mặt nạ phủ tay `img 21`, đảo L/R pose `img 23`, `occ+out` pose `img 26`, thiếu `UNCERTAIN_SCOPE` `img 28`, thiếu pose `img 31`) và 1 cờ mức `tb` (`mat_na_trung` 92% ở `img 19`).

## 2. Xác nhận thủ công (`ket-qua/issue_list.csv`)
- Đã đối chiếu và ghi **22 cờ xác nhận** vào [ket-qua/issue_list.csv](../../ket-qua/issue_list.csv), bao phủ **100% (11/11) cờ OMS mức `cao`** cùng đại diện các lỗi nghiêm trọng ở DMS (`I-012`–`I-017`) và Hồ sơ (`I-018`–`I-022`).

## 3. Phần còn lọt & rủi ro
- Các quy tắc nâng cao (điểm nhảy >10% bề rộng mặt, điểm ngoài hộp mặt, `seat` tính theo hông khi người nghiêng đầu, `belt=fastened` khi ngực bị che, và trẻ bị bỏ sót trong ghế trẻ em) chưa bật trong bản bắt buộc nên vẫn cần reviewer rà soát mẫu ảnh/video trước khi phát hành.
- Ma trận phủ thiếu dữ liệu thật ở 3 ô đeo khẩu trang (`khau_trang|nang_gat` = 0/10, `khau_trang|dem_ir` = 7/10, `khau_trang|ham` = 8/10).

## 4. Quyết định lô: **REWORK**
- **Không thể Release** lô `CAB-B01` vì còn nhiều lỗi mức `cao` vi phạm pháp lý/bảo mật và tính toàn vẹn dữ liệu:
  - Vi phạm quyền riêng tư & đồng ý: `I-018` (lộ tên thật), `I-019` (lộ GPS), `I-020` (dùng clip của phiếu `C021` đã rút đồng ý).
  - Rò rỉ tập đánh giá: `I-021` (`P002` ở cả train và test), `I-022` (3 ảnh synthetic trong tập test).
  - Lỗi nhãn nghiêm trọng trên cả DMS (`I-012`–`I-017`) và OMS (`I-001`–`I-011`).
- Yêu cầu xử lý toàn bộ các issue mức `cao` trong `ket-qua/issue_list.csv`, chạy lại `src/kiem_cabin.py` tới khi hết lỗi `cao` rồi mới đánh giá lại để Release.
