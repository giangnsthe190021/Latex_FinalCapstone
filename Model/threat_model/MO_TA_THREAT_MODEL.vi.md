# Mô hình đe dọa của FedDP-Marginal

FedDP-Marginal cho phép năm Gateway MQTT cùng xây dựng bộ sinh dữ liệu để huấn luyện hệ thống phát hiện xâm nhập (IDS). Mỗi Gateway đếm các bản ghi cục bộ, thêm phần nhiễu Skellam của mình rồi gửi vector đã che mặt nạ. Qua ba vòng tổng hợp bảo mật (SecAgg+), Server thu các bảng đếm toàn cục đã nhiễu, dùng chúng để dựng cây phụ thuộc Chow–Liu và sinh các bản ghi có nhãn.

Sơ đồ trả lời hai câu hỏi riêng tư. **Server có thể thấy đóng góp của từng Gateway qua đường nào?** Trên kênh SecAgg+ (EP2), Server chỉ khôi phục tổng. Trong mô phỏng, một kênh chẩn đoán riêng (EP8) lại cho Server đọc vector đã nhiễu của từng Gateway. **Người nhận có thể suy ra điều gì về một gói tin huấn luyện?** Bảo đảm riêng tư vi sai (DP) giới hạn ảnh hưởng của gói tin lên các bảng công bố khi các giả định về nhiễu được đáp ứng. Việc sinh mẫu từ các bảng này là bước hậu xử lý. [Mở sơ đồ để đọc song song](./preview.pdf).

## 1. Cách đọc hình và ranh giới bảo vệ

Hình tròn là bước xử lý (P), vòng tròn kép là bước chạy riêng ở từng Gateway. Hai vạch xanh biểu thị kho dữ liệu (D), còn hình chữ nhật xám biểu thị tác nhân bên ngoài (E). Mũi tên cho biết chiều truyền. Mã EP đánh dấu luồng qua một ranh giới. Mũi tên nét đứt được dùng cho cả thông điệp điều khiển của giao thức và phép đối chiếu ngoài giao thức. Nhãn trên mũi tên phân biệt hai trường hợp này.

| Ký hiệu trên hình | Phạm vi và ý nghĩa |
|---|---|
| **TB1 · Gateway** | Mỗi Gateway được tin cậy để giữ lưu lượng của chính nó. P1 thu lưu lượng, D1 giữ bản ghi và P2 tạo vector gửi đi. |
| **TB2 · Aggregation server** | Server tuân thủ giao thức nhưng tò mò (*honest-but-curious*). Nó có thể phân tích mọi thông tin nó nhận hoặc đọc được, kể cả tệp D4 trong mô phỏng. |
| **TB3 · Readers of the released output** | Miền sử dụng kết quả, gồm kho dữ liệu sinh D3, bước huấn luyện và đánh giá P5, người nhận bảng E3 và người vận hành IDS E2. EP7 và EP9 cấp dữ liệu thật riêng cho P5 trong thí nghiệm. |
| **PB · Privacy boundary** | Viền tím đánh dấu nơi mô hình đặt bản ghi gốc. Hai đường bao trên hình biểu diễn cùng một ranh giới logic quanh nguồn MQTT/Gateway và khu chuẩn bị dữ liệu mô phỏng. Mỗi luồng đi ra phải có nhiễu hoặc được ghi nhận là rủi ro tiềm ẩn. |
| **Simulation only** | Khung này bao D0 và P0. Các luồng EP5, EP6, EP7 và EP9 cũng chỉ có trong mô phỏng và đi ra từ khung này. Ngoài khung còn có những thành phần chỉ có trong mô phỏng: kho chẩn đoán D4 ở Server, luồng EP8 từ P2 đến D4 và bước đối chiếu D4 → P3. |
| **Khung chấm trong TB2** | SecAgg+ tại P3 che đóng góp riêng trong lúc tính tổng. Khung DP quanh D2 và P4 biểu diễn hậu xử lý các tổng đã nhiễu. Gateway đã thêm nhiễu tại P2 trước khi gửi. |

Nhãn đỏ **AV** chỉ kịch bản đe dọa, nhãn cam **L** chỉ rủi ro có sẵn từ thiết kế hoặc cách chạy thí nghiệm, nhãn xám **O** chỉ thông tin có thể quan sát trực tiếp. pytm gắn các nhãn khi thuộc tính của thành phần thỏa điều kiện trong thư viện mối đe dọa. Một nhãn cho biết kịch bản áp dụng ở đâu. Mức nghiêm trọng và khả năng xảy ra trong báo cáo là đánh giá định tính.

## 2. Các thành phần và dữ liệu

| Bước | Vai trò trong mô hình |
|---|---|
| **P0 · Chuẩn bị dữ liệu** | Đọc D0 trong mô phỏng, tạo các phân vùng train và thông tin mã hóa, cung cấp các tập validation và test cho những mục đích riêng. |
| **P1 · Thu lưu lượng** | Trong kịch bản triển khai mà nghiên cứu mô phỏng, mỗi Gateway tiếp nhận gói MQTT từ thiết bị và broker (E1), rồi lưu vào D1. |
| **P2 · Tạo đóng góp cục bộ** | Đọc bản ghi ở D1, đếm theo yêu cầu của vòng hiện tại, cộng phần nhiễu Skellam và che vector cho SecAgg+. |
| **P3 · Tổng hợp bảo mật** | Khôi phục tổng các vector đã có nhiễu rồi ghi kết quả vào D2. Trong mô phỏng, Server còn đọc D4 để kiểm tra tổng qua đường chẩn đoán. |
| **P4 · Hậu xử lý và sinh mẫu** | Đọc các bảng D2 để xác định bin thô, dựng cây Chow–Liu, lập phân phối theo lớp và sinh D3. P4 cũng gửi thông tin cần thiết cho Gateway ở vòng kế tiếp. |
| **P5 · Huấn luyện và đánh giá IDS** | Huấn luyện IDS bằng D3. Validation thật dùng cho lựa chọn cấu hình hoặc bộ phân loại, còn test thật dùng cho đánh giá cuối. E2 nhận mô hình IDS và điểm đánh giá. |

| Kho | Nội dung | Ý nghĩa bảo mật |
|---|---|---|
| **D0 · Raw dataset** | CSV/PCAP gốc của nghiên cứu, dùng làm đầu vào cho P0. | Tập dữ liệu gốc tập trung, có thể bị đọc trước khi áp dụng DP. |
| **D1 · Local traffic** | Các bản ghi lưu lượng của một Gateway. Khi mô phỏng, P0 cấp phân vùng train tương ứng. | D1 chứa gói tin thật. Bảng đếm được tạo ở P2. |
| **D2 · Noisy tables** | Các bảng đếm toàn cục đã nhiễu qua ba vòng. | Đây là đầu ra thống kê có thể cấp trực tiếp cho E3 qua EP10, đồng thời là đầu vào của bộ sinh. |
| **D3 · Synthetic data** | Bản ghi tổng hợp có nhãn do P4 sinh ra, dùng để huấn luyện IDS. | Người đọc có thể thử suy luận thành viên từ dữ liệu sinh. Bước lấy mẫu là hậu xử lý nên kế thừa bảo đảm DP của các bảng, trừ hai đầu vào không có nhiễu: lược đồ và thống kê chuẩn hóa từ train gộp qua EP6 (L3), và cấu hình chọn trên validation thật (L4). |
| **D4 · Diagnostic files** | Tệp chứa vector của từng Gateway sau khi đã cộng phần nhiễu riêng, trước khi che mặt nạ. Chỉ xuất hiện trong mô phỏng. | Server đọc các tệp để so sánh với tổng bảo mật. Vì thế, khả năng quan sát của Server trong thí nghiệm rộng hơn khả năng quan sát qua riêng EP2. |

## 3. Ba vòng tạo bộ sinh

Cả ba vòng đều dùng EP2 theo chiều Gateway → Server. Loại bảng thay đổi qua từng vòng. *Bin* là khoảng hoặc nhóm giá trị dùng để đếm một thuộc tính.

| Vòng | P2 đếm gì tại mỗi Gateway? | Server dùng tổng đã nhiễu như thế nào? |
|---|---|---|
| **R1 · Một chiều** | Đếm từng thuộc tính trên các bin mịn, tách theo lớp. | P4 suy ra ánh xạ từ bin mịn sang bin thô và gửi lại qua EP3 để chuẩn bị R2. Histogram bin mịn của từng lớp còn được giữ lại để dùng khi sinh mẫu. |
| **R2 · Theo cặp** | Đếm mọi cặp thuộc tính trên bin thô, gộp tất cả các lớp. | P4 tính thông tin tương hỗ giữa các thuộc tính, dựng cây Chow–Liu T★ rồi gửi ánh xạ bin và các cạnh cây qua EP3 cho R3. |
| **R3 · Theo cây** | Đếm bảng (gốc, lớp) và bảng (cha, con, lớp) cho từng cạnh đã chọn. | P4 lập phân phối của gốc theo lớp và của nút con theo nút cha và lớp. Khi sinh, nhãn lớp được cố định trước theo số mẫu mỗi lớp trong cấu hình. P4 lấy gốc theo P(gốc | lớp), rồi đi dọc các cạnh đến lá theo P(con | cha, lớp). Mỗi giá trị số ở bin thô được chia lại về bin mịn bằng histogram R1 của lớp đó, rồi lấy đều trong bin. |

## 4. Tra cứu các luồng EP

| Mã | Nguồn → đích | Thông tin đi qua và mục đích |
|---|---|---|
| **EP1** | E1 → P1 | Thiết bị MQTT và broker cung cấp các gói tin cho bước thu lưu lượng ở Gateway. |
| **EP2** | P2 → P3 | Vector đếm của từng vòng, đã thêm phần nhiễu của Gateway và che mặt nạ. Đây là đường tạo tổng bảo mật. |
| **EP3** | P4 → P2 | Phản hồi phục vụ vòng tiếp theo, gồm ánh xạ bin và, khi đã có, cây T★. Cấu hình vòng còn mang mức nhiễu. |
| **EP4** | P4 → D3 | Bản ghi tổng hợp có nhãn được chuyển sang miền sử dụng kết quả. |
| **EP5** | P0 → D1 | Phân vùng train và thông tin mã hóa dành cho Gateway trong mô phỏng. |
| **EP6** | P0 → P4 | Lược đồ đặc trưng và tham số chuẩn hóa phục vụ hậu xử lý, sinh mẫu. Một số tham số được tính từ train gộp. |
| **EP7** | P0 → P5 | Tập test thật giữ riêng để đánh giá IDS sau khi đã chọn cấu hình. |
| **EP8** | P2 → D4 | Bản sao vector đã nhiễu của từng Gateway để đối chiếu ngoài giao thức. D4 → P3 là bước đọc lại để kiểm tra. |
| **EP9** | P0 → P5 | Tập validation thật phục vụ lựa chọn thiết lập và bộ phân loại trong thí nghiệm. |
| **EP10** | D2 → E3 | Người nhận dữ liệu được cấp các bảng thống kê đã nhiễu. |
| **EP11** | P5 → E2 | Người vận hành nhận mô hình IDS và điểm đánh giá trên test thật. Hai đầu ra có nguồn dữ liệu khác nhau. |
| **EP12** | P3 → P2 | Thông điệp điều khiển SecAgg+, gồm thông tin khóa, phần chia và yêu cầu gỡ mặt nạ để khôi phục tổng. |

**Các luồng đi ra khỏi PB cần chú ý.** EP2 và EP8 đều mang phần nhiễu của *một* Gateway, nhưng chỉ EP2 có mặt nạ SecAgg+. EP6, EP7 và EP9 đưa tham số hoặc dữ liệu thật ra ngoài PB mà không thêm nhiễu. Báo cáo lần lượt ghi nhận các ngoại lệ này dưới mã L3, L6 và L4. EP3 và EP12 đi theo chiều ngược lại, từ Server vào Gateway.

## 5. Mối đe dọa, rủi ro và thông tin quan sát được

### Các kịch bản đe dọa (AV)

| Mã | Vị trí trên hình | Kịch bản, tác động và biện pháp trong mô hình |
|---|---|---|
| **AV1** | EP2, EP8 | Server tò mò muốn xem đóng góp riêng của một Gateway. SecAgg+ che vector trên EP2. Với EP8, Server có thể đọc bản sao trong D4 chỉ chứa phần nhiễu của Gateway đó. |
| **AV2** | EP2, EP3, EP12 | Bên nghe lén có thể quan sát trao đổi giữa Gateway và Server. Các vector được che, nhưng kích thước, thời gian và một số thông tin điều phối vẫn quan sát được. TLS là biện pháp cho triển khai qua mạng, ngoài phạm vi kiểm thử của mô phỏng. |
| **AV3** | P2, P3 | Mô hình xét trường hợp Gateway bỏ phần nhiễu hoặc thông đồng với Server. Khi số Gateway trung thực thấp hơn giả định, lượng nhiễu bí mật có thể thiếu và ε thực tế có thể tăng. Biến thể `-t` hiệu chuẩn nhiễu cho ngưỡng trung thực đã chọn và điều chỉnh ngưỡng khôi phục SecAgg+ tương ứng. |
| **AV4** | D2, D3, EP3, EP10, EP11 | Người nhận thử suy ra liệu một gói tin cụ thể có thuộc tập train từ bảng, cấu trúc cây, dữ liệu sinh hoặc mô hình IDS. DP giới hạn ảnh hưởng của một gói tin lên các bảng công bố. Điểm tính trên test thật ở EP11 có giới hạn riêng L6. |
| **AV5** | D0, D1 | Người có quyền nội bộ hoặc chiếm được Gateway có thể đọc bản ghi gốc trước khi thêm nhiễu. Việc bảo vệ các kho này phụ thuộc vào quyền truy cập và an toàn của máy lưu dữ liệu. |

### Rủi ro tiềm ẩn (L)

| Mã | Vị trí | Điều kiện và hệ quả |
|---|---|---|
| **L1** | D4, EP8 | Tệp chẩn đoán cho Server thấy vector riêng đã nhiễu. Mô hình dành kênh này cho đối chiếu trong thí nghiệm và yêu cầu bỏ kênh khi triển khai thực. |
| **L2** | P2 | Để tái lập thí nghiệm, Gateway sinh nhiễu từ seed của lần chạy mà Server cũng biết. Giả định nhiễu bí mật khi triển khai đòi hỏi nguồn ngẫu nhiên riêng tại Gateway. |
| **L3** | EP5, EP6 | Lược đồ và thống kê chuẩn hóa dựa trên train gộp, nằm ngoài ngân sách ε của các bảng. |
| **L4** | EP9 | Số bin, cách chia ngân sách giữa các vòng và lựa chọn bộ phân loại dựa trên validation thật. Bước lựa chọn này nằm ngoài ε được báo cáo. |
| **L5** | EP5 | Mỗi Gateway mô phỏng đọc tệp train chung rồi chọn các dòng được cấp. Chia chỉ mục tạo phân vùng logic nhưng chưa cách ly quyền đọc tệp. |
| **L6** | EP7, EP11 | Macro-F1 và recall theo lớp được tính trên test thật rồi công bố ở dạng tổng hợp, không thêm nhiễu DP. |
| **L7** | D1 | Đơn vị bảo vệ mặc định là một gói tin. Bảo đảm cho cả luồng TCP hoặc cả phiên ghi lưu lượng (*capture*) cần biến thể theo nhóm tương ứng, `-strm` hoặc `-cap`. |
| **L8** | P3 | Nghiên cứu sử dụng hiện thực SecAgg+ của Flower. Phép đối chiếu ở D4 kiểm tra tính đúng của tổng số học. Việc kiểm toán hiện thực mật mã nằm ngoài phạm vi nghiên cứu. |

### Thông tin có thể quan sát trực tiếp (O)

| Mã | Vị trí | Nội dung quan sát được |
|---|---|---|
| **O1** | EP2, EP3, EP12 | Kích thước thông điệp và thời gian trao đổi. Kích thước bảng của mỗi vòng phụ thuộc các bin và cấu trúc cây được dùng. |
| **O2** | EP3 | Gateway nhận ánh xạ bin, cây và mức nhiễu. Ánh xạ và cây là hậu xử lý của tổng đã nhiễu. Mức nhiễu là tham số cấu hình. |
| **O3** | EP2 | Server thấy mã phân vùng của Gateway và metadata như thời gian xử lý. Trường `num_examples` là hằng số ở cả nhánh có và không có SecAgg+, nên không lộ số dòng của Gateway. |

## 6. Phạm vi của kết luận riêng tư

Bảo đảm mặc định của nghiên cứu áp dụng ở mức **một gói tin**, với δ = 10⁻⁵ và ngân sách ε được tính cho ba lần công bố. Hai ngưỡng trong AV3 có vai trò khác nhau: số Gateway trung thực quyết định lượng nhiễu bí mật đóng góp vào tổng, còn ngưỡng khôi phục SecAgg+ liên quan đến khả năng khôi phục mặt nạ. Mô hình ghi nhận kịch bản thông đồng. Nghiên cứu không kiểm thử thông đồng vượt ngưỡng khôi phục, các bên chủ động làm sai giao thức, đầu độc dữ liệu hoặc giả mạo việc rời vòng. Độ trễ mạng, sự cố và khả năng chống từ chối dịch vụ cũng nằm ngoài phạm vi kiểm thử.

Khi diễn giải kết quả, cần nêu rõ người quan sát và đầu ra: Server qua EP2 thấy tổng được bảo vệ; Server trong mô phỏng còn có D4 và seed của lần chạy; người nhận qua EP10 thấy bảng đã nhiễu; người vận hành qua EP11 nhận cả điểm trên test thật. Vì các đường quan sát khác nhau, ε của các bảng công bố không bao phủ toàn bộ những gì mô phỏng cho phép đọc.

**Nguồn đối chiếu:** [Hình đã biên dịch](./preview.pdf) · [Sơ đồ TikZ](./feddp_marginal_dfd.tex) · [Khai báo thành phần và luồng trong pytm](./feddp_marginal_tm.py) · [Thư viện AV/L/O](./threats_feddp.json) · [Các phát hiện và luồng qua PB](./feddp_marginal_findings.md).
