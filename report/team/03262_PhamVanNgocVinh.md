# Báo cáo cá nhân · Day 23 Cabin Data QC

- Họ tên: Pham Van Ngoc Vinh
- MSSV: `03262`
- Lớp: L2

## Phần việc thực hiện
- Hoàn thiện đủ **TODO-1 đến TODO-7** trong `src/kiem_cabin.py` và sửa quy tắc danh tính để loại bỏ cờ nhầm `"GPS tắt"`.
- Kiểm thử trên lô luyện `luyen/CAB-L01`: đạt **precision bắt buộc 86.7%**, **recall bắt buộc 100.0% (26/26)**, **40/40 điểm script bắt buộc**.
- Chạy quét lô chấm `lo/CAB-B01` sinh `ket-qua/report_CAB-B01.csv` (57 cờ), lập `ket-qua/issue_list.csv` (22 cờ gồm đủ 11/11 cờ OMS mức `cao`), viết `ket-qua/prompt_ai.md` và Ô 4 `report/team/group_report.md`.

## Bài học rút ra
- Dùng ngưỡng EAR tương đối theo trung vị từng clip giúp tránh cờ nhầm người đeo kính.
- Luôn kiểm thử quy tắc bằng cả ca sai cố ý và ca đúng (như synthetic không cần phiếu đồng ý, `can_review` của trẻ không phải lỗi) trước khi tin vào report tự động.
