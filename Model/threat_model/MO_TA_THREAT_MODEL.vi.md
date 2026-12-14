# Mô hình đe dọa của FedDP-Marginal

FedDP-Marginal cho phép năm Gateway MQTT cùng xây dựng bộ sinh dữ liệu để huấn luyện hệ thống phát hiện xâm nhập (IDS). Mỗi Gateway thu gói tin của mạng IoT của mình, đếm các bảng mà vòng hiện tại yêu cầu, thêm phần nhiễu Skellam của mình rồi gửi vector đã che mặt nạ. Qua ba vòng tổng hợp bảo mật (SecAgg+), Server thu các bảng đếm toàn cục đã nhiễu, dùng chúng để dựng cây phụ thuộc Chow–Liu và sinh các bản ghi có nhãn cho bên dùng dữ liệu.

Mô hình được viết bằng OWASP pytm (`feddp_marginal_tm.py`). Mỗi phần tử mang các thuộc tính có/không đọc từ mã nguồn; mỗi mối đe dọa trong thư viện `threats_feddp.json` có một điều kiện trên các thuộc tính đó, và pytm gắn mối đe dọa vào mọi phần tử thỏa điều kiện. Vì vậy các nhãn AV trên hình do mô hình suy ra, không đặt tay. [Mở sơ đồ để đọc song song](./preview.pdf).

## 1. Cách đọc hình

| Ký hiệu | Ý nghĩa |
|---|---|
| Hình tròn (P1–P4) | Bước xử lý, đánh số theo đường đi của dữ liệu. |
| Hai vạch xanh | Kho dữ liệu: Data, Global Noisy Count Table, Synthetic Data. |
| Chữ nhật xám | Tác nhân bên ngoài: thiết bị IoT và MQTT broker (nguồn lưu lượng), người vận hành IDS (nhận kết quả). |
| Mũi tên, nhãn DF0–DF8 | Luồng dữ liệu, đánh số theo thứ tự giao thức; hộp trắng ghi nội dung luồng. |
| Khung đỏ nét đứt (TB1–TB3) | Ranh giới tin cậy: TB1 một Gateway (vẽ một lần cho cả năm), TB2 Server tổng hợp, TB3 bên dùng dữ liệu. |
| Khung tím | Ranh giới riêng tư (vành đai DP) trong TB1, bao Data và P1: chỉ ở đây có bản ghi gốc và số đếm chính xác. Mọi luồng đi ra phải mang nhiễu DP. |
| Vùng xám chấm | Mạng không tin cậy (kênh liên kết) giữa Gateway và Server; kẻ nghe lén nằm ở đây. |
| Thanh xanh ngọc (EP1–EP4) | Điểm vào: nơi dữ liệu đi vào một ranh giới tin cậy, vẽ trên khung tại chỗ luồng cắt qua. |
| Nhãn A, C, AV, O | Tài sản (cam), biện pháp bảo vệ (xanh lá), hướng tấn công (đỏ), mối đe dọa ngoài phạm vi (xám nét đứt). |
| Hộp đỏ bo góc, mũi tên đỏ nét đứt | Tác nhân đe dọa (Server tò mò, kẻ nghe lén) và thứ chúng quan sát. |

## 2. Thành phần và luồng

| Phần tử hoặc luồng | Vai trò |
|---|---|
| IoT devices, MQTT broker → Data | Gateway thu gói tin qua giao diện bắt gói (EP1) và giữ làm lưu lượng gốc (A01). |
| Data → P1 | P1 đọc bản ghi gốc, đếm bảng, cộng phần nhiễu của Gateway (A07) và che mặt nạ SecAgg+ bằng khóa và phần chia của Gateway (A08). |
| DF0 (P3 → P1), trước R1 | Giai đoạn công bố và mức nhiễu: tham số công khai, không phụ thuộc dữ liệu. |
| DF1, DF3, DF5 (P1 → P2) | Ba lần gửi lên: bảng một chiều trên bin mịn theo lớp (A02), bảng cặp trên bin thô (A03), bảng của cây Chow–Liu (A04). Đều có C01. |
| DF2, DF4 (P3 → P1) | Trước R2: mức nhiễu và ánh xạ bin thô; trước R3: mức nhiễu, ánh xạ và cây T★. Đều là hậu xử lý của tổng đã nhiễu. |
| P2 → Global Noisy Count Table (DF6) | Mặt nạ triệt tiêu trong tổng; Server chỉ khôi phục tổng có nhiễu (A05). |
| P3 | Hậu xử lý: sau R1 đặt bin thô, sau R2 dựng cây T★, sau R3 dựng bộ sinh. |
| DF7 (P3 → Synthetic Data) | Server công bố dữ liệu sinh (A06) cho bên dùng dữ liệu qua EP4. |
| P4, DF8 | Huấn luyện và đánh giá IDS trên dữ liệu sinh; người vận hành nhận kết quả. |

Thông điệp điều khiển của SecAgg+ (trao đổi khóa, phần chia, yêu cầu gỡ mặt nạ) không vẽ thành luồng vì chỉ mang vật liệu khóa; bản thân khóa và phần chia được ghi là tài sản A08.

## 3. Tài sản theo nhóm và biện pháp bảo vệ

| Nhóm (mức) | Tài sản | Bảo vệ |
|---|---|---|
| Dữ liệu gốc (nhạy cảm) | A01 lưu lượng gốc của Gateway | Không rời ranh giới riêng tư; chỉ số đếm có nhiễu đi ra. |
| Đóng góp của Gateway (nhạy cảm, mỗi bảng chỉ mang một phần nhiễu) | A02 bảng một chiều, A03 bảng cặp, A04 bảng cây | C01: phần nhiễu của Gateway + mặt nạ SecAgg+, mặt nạ chỉ triệt tiêu trong tổng. |
| Đầu ra DP (công bố dưới DP) | A05 bảng đếm toàn cục có nhiễu, A06 dữ liệu sinh | DP; dữ liệu sinh là hậu xử lý. |
| Bí mật giao thức (bí mật) | A07 phần nhiễu và nguồn ngẫu nhiên của nó, A08 khóa SecAgg+ và phần chia của hạt giống mặt nạ | Không bao giờ gửi đi. Server chỉ gỡ được mặt nạ của một Gateway khi có từ T_recon phần chia trở lên. |

## 4. Điểm vào

| Mã | Ranh giới | Điểm vào | Luồng đi vào | Nhận gì |
|---|---|---|---|---|
| EP1 | TB1 | Giao diện bắt gói của Gateway | IoT devices → Data | Lưu lượng của chính Gateway. |
| EP2 | TB2 | Điểm nhận liên kết của Server | DF1, DF3, DF5 | Chỉ vector có nhiễu đã che (C01). |
| EP3 | TB1 | Phía client liên kết của Gateway | DF0, DF2, DF4 | Tham số công khai và hậu xử lý của tổng đã nhiễu. |
| EP4 | TB3 | Giao diện công bố cho bên dùng dữ liệu | DF7 | Chỉ bản công bố DP. |

Script dừng nếu một luồng đi vào ranh giới tin cậy mà không qua điểm vào nào đã khai báo của ranh giới đó.

## 5. Hướng tấn công (AV) và mối đe dọa ngoài phạm vi (O)

Mức nghiêm trọng và khả năng xảy ra là đánh giá định tính trong thư viện, dùng để sắp thứ tự đọc, không phải số đo.

| Mã | Vị trí | STRIDE | Nghiêm trọng / khả năng | Kịch bản và cách nghiên cứu xử lý |
|---|---|---|---|---|
| AV1 | P1 | T, dẫn tới I | Cao / Trung bình | Gateway thông đồng hoặc bị chiếm bỏ phần nhiễu của mình. Nhiễu hiệu chuẩn cho ngưỡng t Gateway trung thực; ε(h) được báo cáo cho mọi số h Gateway trung thực. |
| AV2 | DF1, DF3, DF5 | I | Cao / Cao | Server tò mò xem vector của một Gateway, vốn chỉ mang một phần nhiễu. C01: Server chỉ gỡ được tổng, trừ khi từ T_recon Gateway trở lên thông đồng. |
| AV3 | DF0–DF5 | I | Trung bình / Trung bình | Kẻ nghe lén trên mạng không tin cậy ghi lại vector đã che hoặc cấu hình vòng. Vector đã che tự nó không lộ gì; chiều xuống chỉ mang tham số công khai và hậu xử lý. Triển khai thật cần TLS, mô phỏng không kiểm tra. |
| AV4 | DF7 | I | Trung bình / Trung bình | Người đọc dữ liệu sinh thử suy luận thành viên hoặc dựng lại bản ghi. DP qua hậu xử lý giới hạn những gì bản công bố tiết lộ về một bản ghi; các tấn công suy luận thành viên của nghiên cứu kiểm tra đầu ra này nhưng một tấn công thất bại không chứng minh được tính riêng tư. |
| O1 | P1 (TB1) | T | Không đánh giá | Gateway độc hại: đầu độc dữ liệu hoặc mô hình, hành vi Byzantine. |
| O2 | P3 (TB2) | T, S | Không đánh giá | Server độc hại: làm sai giao thức (gửi cut-point khác nhau cho từng Gateway, loại Gateway trung thực) hoặc giả mạo thông điệp. |
| O3 | Mạng không tin cậy | I | Không đánh giá | Kênh phụ: thời gian và kích thước thông điệp. |
| O4 | Mạng không tin cậy | D | Không đánh giá | Tính sẵn sàng: rớt kết nối, từ chối dịch vụ; không kiểm thử. |

Thông đồng giữa Server và một số Gateway nằm trong mô hình (giả định Collusion): hai hệ quả của nó, thiếu nhiễu và gỡ mặt nạ, chính là AV1 và AV2.

## 6. Những gì được xử lý ngoài mô hình

- **Lối tắt của mô phỏng:** mỗi Gateway ghi vector đã nhiễu ra tệp chẩn đoán để Server đối chiếu tổng bảo mật; mọi Gateway sinh nhiễu từ seed của lần chạy; mỗi Gateway mô phỏng đọc cả tệp train chung rồi giữ phần của mình. Cả ba không thuộc giao thức và phải bỏ khi triển khai.
- **Giới hạn của nghiên cứu không phải mối đe dọa của giao thức:** thống kê mã hóa tính trên train gộp, thiết lập chọn trên validation thật, điểm trên test thật, ε của bước chọn thiết lập trong giao thức. Luận văn nêu chúng trong phần giới hạn của phương pháp.
- **Đơn vị bảo vệ:** mặc định một gói tin, δ = 10⁻⁵; bảo vệ cả luồng TCP hoặc cả phiên bắt gói cần biến thể `-strm` hoặc `-cap`.
- **Hiện thực mật mã:** nghiên cứu dùng SecAgg+ của Flower ở chế độ bán trung thực; việc kiểm toán hiện thực nằm ngoài phạm vi.

## 7. Chạy lại

Cần một môi trường Python có pytm 1.4.1, tách khỏi môi trường của nghiên cứu. Trong thư mục này:

- `python to_tikz.py`: dựng mô hình, gắn các mối đe dọa, kiểm tra ranh giới riêng tư và điểm vào, rồi ghi `feddp_marginal_dfd.tex` (xem bằng `preview.tex`), `feddp_marginal_findings.md` và `feddp_marginal_dfd.dot`. Lần chạy báo 11 phát hiện từ 4 mối đe dọa, 8 luồng cắt qua ranh giới tin cậy và 7 luồng cắt qua ranh giới riêng tư.
- `python to_tikz.py --out ../../graphics/chapter3/threat_model_dfd.tex`: ghi cùng sơ đồ vào luận văn.

**Nguồn đối chiếu:** [Hình đã biên dịch](./preview.pdf) · [Sơ đồ TikZ](./feddp_marginal_dfd.tex) · [Khai báo phần tử và luồng trong pytm](./feddp_marginal_tm.py) · [Thư viện mối đe dọa](./threats_feddp.json) · [Các phát hiện, điểm vào và luồng qua ranh giới](./feddp_marginal_findings.md).
