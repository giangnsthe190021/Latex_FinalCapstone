"""Bilingual (English / Vietnamese) presentation script for the 20-slide deck, as a Word file.

The English text is read from NOTES in scripts/make_slides.py (the speaker notes inside PPFedData_Slides.pptx), so the script and
the slides cannot drift apart. The Vietnamese text below mirrors it line by line: every [CLICK] segment of the English notes has
one Vietnamese segment, and each pair sits on one row of the table, so the speaker can rehearse click by click.

Usage (from the Latex_FinalCapstone folder; pip install python-docx):
    python scripts/make_script_docx.py              # writes PPFedData_Script_EN_VI.docx
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

from docx import Document
from docx.enum.section import WD_ORIENT
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from make_slides import NOTES  # noqa: E402

OUT = ROOT / "PPFedData_Script_EN_VI.docx"
FONT = "Times New Roman"
NAVY, TEAL, MUTED, AMBER = RGBColor(0x12, 0x30, 0x5A), RGBColor(0x0B, 0x7A, 0x96), RGBColor(0x3E, 0x4F, 0x69), \
    RGBColor(0xB4, 0x53, 0x09)

SECTIONS = {1: "I. Introduction", 2: "I. Introduction", 3: "I. Introduction", 4: "II. Related Work", 5: "II. Related Work",
            6: "II. Related Work", 7: "III. System Model and Methodology", 8: "III. System Model and Methodology",
            9: "III. System Model and Methodology", 10: "III. System Model and Methodology", 11: "IV. Experimental Setup",
            12: "IV. Experimental Setup", 13: "V. Results and Discussion", 14: "V. Results and Discussion",
            15: "V. Results and Discussion", 16: "V. Results and Discussion", 17: "V. Results and Discussion",
            18: "V. Results and Discussion", 19: "V. Results and Discussion", 20: "VI. Conclusion"}

TITLES = {
    1: "Privacy-Preserving Federated Synthetic Data Generation for Intrusion Detection in MQTT-Based IoT Gateways",
    2: "Rare attacks are scattered, and each protection answers a different threat",
    3: "Four research questions, no new synthesis algorithm",
    4: "Privacy protection in FL: DP, secure aggregation, and both",
    5: "Synthetic data for IDS, and the marginal alternative",
    6: "No prior study combines these on IoT-MQTT traffic",
    7: "Gateways keep raw traffic, the server sees only protected releases",
    8: "Three noisy releases build one Chow–Liu tree",
    9: "Exact accounting: sensitivity, Rényi bound, conversion",
    10: "Integer noise is split across gateways; the CVAE baseline cannot do this",
    11: "39 million packets, six classes, 60:1 training imbalance",
    12: "Every comparison uses one test set and one decision rule",
    13: "RQ1: With pooled real data, synthetic rows add almost nothing",
    14: "RQ1: The value appears where traffic must stay local",
    15: "RQ2: FedDP-Marginal leads the CVAE at every budget",
    16: "RQ3: SecAgg+ is cheap, and DP measurably reduces table leakage",
    17: "RQ3: The guarantee depends on honest gateways and on the unit",
    18: "RQ4: The choice depends on trust, privacy and bandwidth",
    19: "Discussion and limitations",
    20: "Conclusion: useful where traffic must stay local",
}

# One Vietnamese line per English line of NOTES (the first line, the timing, is shared).
VI = {
1: """[~30 s]
Em xin kính chào quý thầy cô và các bạn. Em là Nguyễn Nam Khánh, thay mặt nhóm nghiên cứu Khoa An toàn Thông tin, Trường Đại học FPT, em xin trình bày bài báo: "Privacy-Preserving Federated Synthetic Data Generation for Intrusion Detection in MQTT-Based IoT Gateways".
Kết quả chính trong một câu: dữ liệu tổng hợp liên kết không phải là cách nâng cấp miễn phí cho mọi bộ phát hiện — giá trị của nó xuất hiện ở nơi lưu lượng thô phải ở lại trên gateway, và ở đó một bộ sinh dựa trên marginal vượt rõ rệt một CVAE liên kết trong cùng ngân sách quyền riêng tư.""",
2: """[~50 s]
MQTT broker là trung tâm của nhiều hệ thống IoT, và chúng dễ bị tấn công DoS, DDoS lợi dụng chính giao thức [1]. Dữ liệu có nhãn cần để phát hiện các tấn công này lại nằm rải rác trên nhiều gateway.
[CLICK] Và hãy nhìn cách nó phân bố: các lớp tấn công hiếm bị phân tán không đều — dữ liệu non-IID — nên một gateway có thể chỉ có vài gói của một tấn công hiếm, hoặc không có gói nào.
[CLICK] Học liên kết giữ lưu lượng tại từng gateway [2], nhưng giữ dữ liệu tại chỗ là chưa đủ: gradient được chia sẻ vẫn có thể làm lộ bản ghi huấn luyện [3].
[CLICK] Hai cơ chế bảo vệ thường được nhắc cùng nhau, nhưng chúng chống hai mối đe dọa khác nhau. SecAgg+ che phần đóng góp của từng gateway trước máy chủ; máy chủ chỉ biết tổng [5], [6].
[CLICK] Differential privacy giới hạn những gì tổng đó — và mọi mô hình hay bản ghi tổng hợp sinh ra từ nó — tiết lộ về một bản ghi [7].
[CLICK] Nhận xét then chốt của thiết kế: bảng đếm là tổng theo bản ghi, đúng thứ mà secure aggregation tính được. Ngược lại, các bộ sinh sâu phải trao đổi toàn bộ mô hình qua nhiều vòng.""",
3: """[~45 s]
Từ bối cảnh đó, chúng em đặt ra bốn câu hỏi nghiên cứu.
[CLICK] RQ1: dữ liệu tổng hợp liên kết giữ được bao nhiêu độ hữu ích cho việc phát hiện khi không thể gộp lưu lượng thô — và nó có giúp gì khi gộp được không? RQ2: cùng epsilon và delta, bộ sinh marginal so với CVAE liên kết huấn luyện bằng DP-SGD ra sao? RQ3: mỗi cơ chế bảo vệ tốn gì và bảo vệ gì, tùy theo đơn vị được bảo vệ và số gateway trung thực? RQ4: một hệ thống thực tế nên chọn cấu hình nào? Bốn câu hỏi này cũng là lộ trình của phần kết quả.
[CLICK] Xin nói rõ: chúng em không đề xuất thuật toán sinh dữ liệu mới.
[CLICK] Đóng góp nằm ở việc kết hợp cho gateway IoT: một giao thức ba lần gửi với các phần nhiễu được cộng qua SecAgg+, một so sánh có kiểm soát với CVAE liên kết, và một hướng dẫn chọn cấu hình theo yêu cầu.""",
4: """[~40 s]
Về bảo vệ quyền riêng tư, một khảo sát gần đây [4] chia các kỹ thuật thành năm nhóm. Tính toán đa bên, môi trường thực thi tin cậy và blockchain đòi hỏi tính toán nặng, phần cứng đặc biệt hoặc chi phí đồng thuận trên gateway vốn hạn chế tài nguyên, nên chúng em dựa trên DP và secure aggregation.
[CLICK] Differential privacy [7]: chúng em dùng client-side DP, nghĩa là bản gửi của mỗi gateway tự nó đã thỏa DP. DP-SGD [12] thêm nhiễu ở mọi bước huấn luyện, được theo dõi bằng Rényi DP [21].
[CLICK] Secure aggregation — SecAgg [5] và biến thể mở rộng SecAgg+ [6] — chỉ cho máy chủ thấy tổng, nhưng không thêm nhiễu.
[CLICK] Distributed DP [16], [17] kết hợp cả hai: mỗi client thêm một phần nhiễu, và tổng an toàn mang đủ lượng nhiễu.
[CLICK] Một lưu ý về thuật ngữ: client-side DP không phải local DP cổ điển. Local DP làm nhiễu từng bản ghi, với nhiễu lớn hơn nhiều; client-side DP bảo vệ toàn bộ bản gửi của mỗi gateway.""",
5: """[~40 s]
Trong phát hiện xâm nhập, cách thường dùng cho lớp hiếm là oversampling hoặc mô hình sinh.
[CLICK] SMOTE [22] nội suy giữa các bản ghi lớp thiểu số, nên cần gộp các bản ghi đó — đúng điều mà học liên kết không làm được. Các nghiên cứu GAN và VAE cho IDS trong IoT [8]–[11] sinh thêm các tấn công còn thiếu, nhưng không nghiên cứu nào dùng secure aggregation cho cập nhật của bộ sinh.
[CLICK] Hướng thay thế là tổng hợp dựa trên marginal. PrivBayes [13], MST [14] và AIM [15] đo các bảng đếm bậc thấp có nhiễu rồi lấy mẫu bản ghi từ một mô hình đồ thị — hoàn toàn không cần lan truyền ngược. FLAIM [18] và CaPS [19] đưa họ phương pháp này sang dữ liệu phân tán, nhưng chủ yếu được đánh giá trên dữ liệu bảng tổng quát, không phải phát hiện tấn công hiếm trong lưu lượng IoT.""",
6: """[~40 s]
Bảng I đặt các nghiên cứu gần nhất cạnh nhau. Các bộ sinh liên kết cho IoT có FL, dữ liệu IoT và IDS, nhưng không có secure aggregation cho bộ sinh và không có distributed DP. FLAIM và CaPS có marginal và tính toán an toàn, nhưng không có lưu lượng IoT và không đánh giá khả năng phát hiện.
[CLICK] Hàng của chúng em là hàng duy nhất có đủ mọi cột.
[CLICK] Vì vậy — theo một tìm kiếm không hệ thống và trong phạm vi hiểu biết của chúng em — chưa nghiên cứu nào: một, đánh giá bộ sinh marginal liên kết trên lưu lượng IoT-MQTT cho bài toán phát hiện lớp hiếm; hai, so sánh nó với một bộ sinh sâu liên kết trong cùng cách chia dữ liệu, cùng ngân sách và cùng secure aggregation; ba, kết hợp distributed DP rời rạc với một cài đặt SecAgg chạy được thật và báo cáo mức bảo đảm theo mọi số gateway trung thực.""",
7: """[~45 s]
Đây là mô hình hệ thống.
[CLICK] Năm gateway MQTT giữ gói tin thô. Để tạo dữ liệu non-IID, chúng em chia theo phân phối Dirichlet với alpha bằng 0.5 [23], nên một số gateway có rất ít hoặc không có gói của lớp hiếm. Hai nhánh sinh dùng chung kiến trúc này: FedDP-Marginal gửi ba lần các bảng đếm có nhiễu; CVAE liên kết gửi cập nhật mô hình qua 30 vòng huấn luyện. Cả hai đều đi qua SecAgg+ tới máy chủ, nơi lấy mẫu gói tin tổng hợp cho IDS phía sau.
Lưu ý: hình chỉ vẽ mũi tên từ Gateway 2, nhưng mọi gateway đều gửi như nhau.
[CLICK] Máy chủ là honest-but-curious: tuân thủ giao thức nhưng xem xét mọi thứ nhận được. Poisoning và gateway Byzantine nằm ngoài phạm vi. Nhãn, hạn ngạch lớp và các thống kê tiền xử lý được coi là thông tin công khai, nằm ngoài epsilon.""",
8: """[~70 s]
FedDP-Marginal mô hình hóa 37 thuộc tính và chỉ cần đúng ba lần gửi.
[CLICK] Lần 1: mỗi gateway đếm từng thuộc tính theo lớp trên 64 bin mịn và thêm phần nhiễu của mình. Từ tổng có nhiễu, máy chủ đặt các điểm cắt thô và gửi lại cho các gateway.
Lần 2: các gateway đếm toàn bộ 666 cặp thuộc tính trên giá trị đã chia thô, gộp mọi lớp. Việc gộp là có chủ ý: nếu tách theo lớp, tín hiệu của mỗi ô sẽ bị chia cho khoảng số lớp trong khi độ nhạy không đổi. Từ các bảng này, máy chủ ước lượng mutual information và dựng một cây Chow–Liu duy nhất — công thức 2 [20] — rồi gửi lại.
Lần 3: các gateway đếm bảng của nút gốc và bảng của mỗi cạnh trên cây, theo từng lớp.
[CLICK] Để sinh dữ liệu, máy chủ lấy mẫu từng lớp đi từ gốc đến lá, theo công thức 3.
[CLICK] Biến thể tinh chỉnh MGr hợp nhất các ước lượng có nhiễu và khớp lại các bảng cạnh theo chúng. Vì chỉ hậu xử lý các giá trị đã công bố, nó không tốn thêm ngân sách quyền riêng tư.
Mỗi lần gửi là một phép tổng — và chính điều đó làm nên hai slide tiếp theo.""",
9: """[~50 s]
Vì mỗi lần gửi là một phép tổng, việc tính toán quyền riêng tư là chính xác.
[CLICK] Độ nhạy: một gói tin cộng một đơn vị vào một ô của mỗi bảng mà nó chạm tới, nên một lần gửi gồm M_r bảng có độ nhạy L1 và L2 đã biết. Để bảo vệ một luồng TCP hay một capture có tối đa m gói, ta nhân chúng với m — công thức 4.
[CLICK] Mỗi ô được thêm nhiễu Skellam, có trung bình bằng 0 và đóng dưới phép cộng. Cận Rényi của Agarwal và cộng sự, Hệ quả 3.6 [17], cho công thức 5 với mỗi lần gửi.
[CLICK] Ba lần gửi được cộng dồn trong RDP, và công thức 6 [24] chuyển tổng đó sang epsilon và delta.
[CLICK] Số bin thô và cách chia ngân sách chỉ được chọn trên tập validation: 16, 16 và 8 bin thô ở epsilon bằng 1, 5 và 10.""",
10: """[~50 s]
Tiếp theo là nhiễu số nguyên.
[CLICK] Mỗi gateway thêm nhiễu Skellam với phương sai mu chia t vào mọi ô, và SecAgg+ cộng các bảng số nguyên có nhiễu theo modulo 2 mũ 32 — công thức 7. Khi mọi gateway trung thực, tổng mang đủ phương sai mu. Secure aggregation không thêm sai số làm tròn, và cũng không được tính thêm điểm quyền riêng tư nào.
[CLICK] Chia nhiễu là hợp lệ vì mỗi lần gửi là một tổng. Biến thể client-side MGl thì thêm đủ mu tại mỗi gateway: không tin ai cả, đổi lại tổng mang gấp K lần nhiễu.
[CLICK] CVAE baseline không làm được như vậy. Nó được huấn luyện bằng FedAvg trong 30 vòng, mỗi vòng 2 epoch cục bộ. M1 thêm nhiễu DP-SGD ở mọi bước cục bộ, M2 dùng SecAgg+, và M3 kết hợp cả hai. Vì nhiễu nằm bên trong quá trình tối ưu của từng gateway, CVAE chỉ có client-side DP — kể cả khi dùng SecAgg+.""",
11: """[~40 s]
Chúng em dùng bộ dữ liệu DoS/DDoS-MQTT-IoT [1]: 39 triệu gói tin.
[CLICK] Sau khi gộp biến thể DoS và DDoS của mỗi họ tấn công, còn lại sáu lớp. Lưu lượng bình thường chiếm 64 phần trăm; bốn lớp hiếm cộng lại chỉ 4,5 phần trăm.
[CLICK] Lưu lượng bình thường chỉ được công bố dưới dạng PCAP, nên chúng em xuất nó theo thiết lập của tác giả; thiết lập này tái tạo chính xác các dòng tấn công của họ ở 47 trên 48 capture. Các trường định danh đã được loại bỏ, và không cột nào một mình đạt macro-F1 trên 0.9, nên không có đặc trưng "đi tắt".
[CLICK] Tập huấn luyện có 88.500 dòng với tỉ lệ mất cân bằng 60 trên 1 giữa NORMAL và WILL. Tập validation 12.000 dòng dùng cho mọi việc tinh chỉnh; tập test cân bằng 30.000 dòng chỉ dùng đúng một lần.""",
12: """[~45 s]
Mọi giao thức đều được chấm điểm trên cùng tập test thật đó.
[CLICK] TRTR huấn luyện trên dữ liệu thật đã gộp — đây là các mốc tham chiếu. TSTR chỉ huấn luyện trên 5.000 dòng tổng hợp mỗi lớp — tức là những gì hệ thống liên kết có được khi không gộp dữ liệu. TAug thêm dòng tổng hợp vào dữ liệu thật đã gộp. Local augmentation cho mỗi gateway bổ sung các lớp mà nó thiếu. IDS là random forest hoặc MLP.
[CLICK] Mọi so sánh dùng một quy tắc quyết định, công thức 9: chúng em chỉ gọi là có khác biệt khi khoảng bootstrap 95 phần trăm không chứa 0 VÀ chênh lệch lớn hơn độ lệch chuẩn theo seed. Chúng em dùng 3 seed và 1.000 lần bootstrap ghép cặp, và mọi kết luận được kiểm tra lại bằng bootstrap theo cả luồng TCP.
[CLICK] Một điều cho các slide tiếp theo — đây là cách đọc tên cấu hình: B là dữ liệu thật, M1 đến M3 là CVAE, MG là FedDP-Marginal.""",
13: """[~45 s]
RQ1 bắt đầu bằng một kết quả âm, và chúng em nói thẳng điều đó.
[CLICK] Khi gộp toàn bộ dữ liệu thật, random forest đạt macro-F1 0.448; class weights cho 0.496 và SMOTE cho 0.505. Không dùng DP, huấn luyện chỉ trên dữ liệu tổng hợp đạt 0.459 với FedDP-Marginal và 0.413 với CVAE — ngang mốc dữ liệu thật mất cân bằng, trong khi không gói tin thô nào rời khỏi gateway. Nhưng mọi mốc dữ liệu thật ở đây đều đòi hỏi gộp lưu lượng thô.
[CLICK] Và thêm dòng tổng hợp vào dữ liệu thật đã gộp gần như không giúp gì. Với random forest, chỉ 2 trên 13 cấu hình bộ sinh vượt qua quy tắc, tối đa +0.001, so với +0.057 của SMOTE. Với MLP, 9 trên 13 vượt qua nhưng tối đa chỉ +0.038, so với +0.134 của SMOTE. Recall của các lớp hiếm thay đổi tối đa 0.007 với mọi bộ sinh, so với +0.070 đến +0.096 của class weights và SMOTE. Vậy kết luận không đổi: khi gộp được dữ liệu thật, dữ liệu tổng hợp không cải thiện IDS.""",
14: """[~45 s]
Bức tranh thay đổi khi so sánh với chính gateway.
[CLICK] IDS riêng của một gateway, huấn luyện trên dữ liệu cục bộ non-IID, đạt 0.384. Bổ sung các lớp còn thiếu bằng dữ liệu FedDP-Marginal nâng con số này lên 0.423, 0.426 và 0.427 ở epsilon bằng 1, 5 và 10. Có 11, 13 và 13 trên 15 cặp gateway–seed tăng — lưu ý đây là chênh lệch thô, chưa qua công thức 9.
[CLICK] Liệu có thể bỏ dữ liệu tổng hợp và huấn luyện trực tiếp bộ phát hiện bằng FL? Với nhiễu chia sẻ, DP-FedSGD đạt 0.350, 0.369 và 0.389, so với 0.337, 0.425 và 0.433 của FedDP-Marginal dùng cùng MLP: không khác biệt ở epsilon 1, rồi hướng trực tiếp thua ở 5 và 10.
[CLICK] Và hướng trực tiếp cần 2.593 vòng, khoảng 7,7 gigabyte, so với ba lần gửi khoảng nửa megabyte.""",
15: """[~60 s]
RQ2: với cùng ngân sách, FedDP-Marginal dẫn trước CVAE ở mọi mức.
[CLICK] Trong Hình 3, FedDP-Marginal với nhiễu phân tán đạt 0.366, 0.425 và 0.433 ở epsilon bằng 1, 5 và 10. Cấu hình CVAE tốt nhất chỉ đạt 0.176, 0.254 và 0.275.
[CLICK] Nhưng đó chưa phải so sánh công bằng, vì CVAE chỉ có client-side DP. So sánh công bằng trong cùng mô hình tin cậy là MGl, cũng thêm toàn bộ nhiễu tại mỗi gateway: 0.267, 0.397 và 0.406. Nó vẫn hơn CVAE 0.092, 0.143 và 0.131, cả ba đều qua quy tắc quyết định. Chia nhiễu qua các gateway trung thực nới rộng khoảng cách lên 0.16 đến 0.19.
[CLICK] Về truyền thông: khoảng nửa megabyte mỗi lần chạy cho FedDP-Marginal — từ 0.48 đến 0.53 — so với 13.6 đến 72.4 megabyte của CVAE. Tức là ít hơn trên 96 phần trăm ở mọi ngân sách.""",
16: """[~45 s]
RQ3: mỗi cơ chế bảo vệ tốn gì và bảo vệ được gì?
[CLICK] SecAgg+ rẻ với FedDP-Marginal: gấp 1.39 lần số byte mỗi vòng và 1.06 lần thời gian. Độ hữu ích không đổi, vì tổng an toàn bằng đúng tổng thật.
[CLICK] DP làm giảm rò rỉ từ các bảng công bố một cách đo được. Tấn công membership của chúng em vượt qua kiểm chứng dương ở 0.835. AUC của nó là 0.573 khi không có DP và giảm còn 0.515, 0.525 và 0.539 ở epsilon bằng 1, 5 và 10 — mọi mức giảm đều qua quy tắc. Xét giá trị tuyệt đối, rò rỉ đều nhỏ trong cả hai trường hợp.
[CLICK] Lưu ý rằng SecAgg+ một mình không làm thay đổi các số AUC này: nó che bảng của từng gateway, chứ không che những gì tổng tiết lộ.""",
17: """[~45 s]
Mức bảo đảm còn phụ thuộc vào niềm tin và vào đơn vị được bảo vệ.
[CLICK] Epsilon bằng 5 của chúng em là theo gói tin, với delta bằng 10 mũ trừ 5, khi cả năm gateway đều thêm phần nhiễu của mình. Nếu chỉ một gateway trung thực, nó suy giảm thành 14.2. Ngưỡng t bằng 3 giữ epsilon không quá 5 bất cứ khi nào có ba gateway trung thực.
[CLICK] Như Bảng V cho thấy, ngưỡng đó gần như không tốn gì: 0.420 so với 0.425. Client-side DP giữ epsilon bằng 5 với mọi số gateway trung thực, ở mức 0.397.
[CLICK] Bảo vệ cả một luồng TCP tốn 0.03 đến 0.05 macro-F1. Bảo vệ cả một capture chỉ làm được khi giới hạn mỗi capture còn vài chục gói, và khi đó còn lại quá ít dữ liệu: chỉ 0.09 đến 0.18.""",
18: """[~45 s]
Vậy một hệ thống nên chọn cấu hình nào? Một bảng xếp hạng độ hữu ích duy nhất không đủ để quyết định.
[CLICK] Quy tắc của chúng em gồm năm bước: giữ các cấu hình hợp lệ, áp yêu cầu về niềm tin, loại các cấu hình vượt giới hạn epsilon, lưu lượng hoặc MIA, giữ lại Pareto front, và chọn theo chỉ số ưu tiên.
[CLICK] Vài kết quả từ Bảng VI: máy chủ không tin cậy và không cần DP thì chọn MGs-nodp; cloud aggregator ở epsilon 5 chọn MGd-eps5; liên minh mà các gateway có thể thông đồng chọn MGr-t2-eps5, với epsilon thực tế là 7.63; và quyền riêng tư theo luồng TCP chọn MGs-strm1-eps5.
[CLICK] Hình 4 cho thấy vì sao FedDP-Marginal áp đảo: 17 trên 18 cấu hình trên Pareto front là marginal, và mọi biến thể đều dưới 1.4 megabyte mỗi lần chạy, so với 8.4 đến 191 megabyte của các nhánh CVAE.""",
19: """[~40 s]
Vì sao nhánh marginal chịu DP tốt hơn?
[CLICK] Nó dùng ngân sách cho ba lần gửi, mỗi lần là một tổng có độ nhạy đã biết, nên nhiễu chỉ thêm một lần cho mỗi ô; lần gửi theo cặp được gộp giữ tín hiệu cao; và phép tổng chính là thứ mà nhiễu phân tán và SecAgg phù hợp. Cái giá phải trả: nó chỉ nắm được phụ thuộc theo cặp qua một cây.
[CLICK] Các hạn chế, chúng em xin nói trước: một bộ dữ liệu ở mức gói tin; 18.1 phần trăm dòng SYN huấn luyện là gói do broker gửi; hệ thống liên kết, kể cả SecAgg+, được mô phỏng trên một máy; ba seed, và tiền xử lý cùng tinh chỉnh nằm ngoài epsilon. Dòng tổng hợp vẫn dễ phân biệt với dòng thật — C2ST AUC gần bằng 1. Và chúng em chưa so sánh với FLAIM, AIM, hay CVAE dùng nhiễu phân tán.""",
20: """[~30 s]
Để kết luận.
[CLICK] FedDP-Marginal giữ macro-F1 từ 0.366 đến 0.433 ở epsilon từ 1 đến 10, so với 0.176 đến 0.275 của CVAE liên kết, với dưới một megabyte mỗi lần chạy. SecAgg+ tốn rất ít và không làm giảm độ hữu ích, còn DP làm giảm rò rỉ từ bảng một cách đo được.
[CLICK] Dữ liệu tổng hợp sẽ không cải thiện bộ phát hiện khi dữ liệu thật gộp được — nhưng nó hữu ích ở nơi lưu lượng phải ở lại tại chỗ.
[CLICK] Vì vậy: hãy chọn cơ chế bảo vệ theo yêu cầu triển khai, và biết trước cái giá của nó. Tiếp theo, chúng em sẽ thử trên các bộ dữ liệu IoT khác, so sánh với FLAIM và AIM, và đo trên gateway thật. Em xin cảm ơn quý thầy cô đã lắng nghe — em rất sẵn lòng trả lời các câu hỏi.""",
}


# ---------------------------------------------------------------- helpers
def set_font(run, size=11, bold=False, italic=False, color=None):
    run.font.name = FONT
    run._element.get_or_add_rPr().get_or_add_rFonts().set(qn("w:eastAsia"), FONT)
    run.font.size = Pt(size)
    run.bold, run.italic = bold, italic
    if color is not None:
        run.font.color.rgb = color


def para(container, text="", size=11, bold=False, italic=False, color=None, align=None, after=4, before=0, keep=False):
    p = container.add_paragraph()
    if text:
        set_font(p.add_run(text), size, bold, italic, color)
    pf = p.paragraph_format
    pf.space_after, pf.space_before = Pt(after), Pt(before)
    pf.keep_with_next = keep
    if align:
        p.alignment = align
    return p


def add_segment(cell, text, size=11):
    """Cell text with [CLICK] markers set apart in bold teal."""
    p = cell.paragraphs[0]
    p.paragraph_format.space_after = Pt(2)
    for part in re.split(r"(\[CLICK\])", text):
        if not part:
            continue
        if part == "[CLICK]":
            set_font(p.add_run("▶ CLICK  "), size - 1.5, bold=True, color=TEAL)
        else:
            set_font(p.add_run(part.strip() if part.startswith(" ") else part), size)


def shade(cell, hex_fill):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_fill)
    tcPr.append(shd)


def borders(table, color="C9D3E0"):
    tblPr = table._tbl.tblPr
    b = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        e = OxmlElement(f"w:{edge}")
        e.set(qn("w:val"), "single")
        e.set(qn("w:sz"), "4")
        e.set(qn("w:color"), color)
        b.append(e)
    tblPr.append(b)


def repeat_header(row):
    trPr = row._tr.get_or_add_trPr()
    h = OxmlElement("w:tblHeader")
    h.set(qn("w:val"), "true")
    trPr.append(h)


def no_split(row):
    trPr = row._tr.get_or_add_trPr()
    c = OxmlElement("w:cantSplit")
    c.set(qn("w:val"), "true")
    trPr.append(c)


def page_number_footer(section):
    p = section.footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    set_font(p.add_run("PP-FedData · Presentation script (EN / VI) · page "), 9, color=MUTED)
    r = p.add_run()
    set_font(r, 9, color=MUTED)
    for kind, txt in (("begin", None), (None, "PAGE"), ("end", None)):
        if kind:
            el = OxmlElement("w:fldChar")
            el.set(qn("w:fldCharType"), kind)
        else:
            el = OxmlElement("w:instrText")
            el.set(qn("xml:space"), "preserve")
            el.text = txt
        r._r.append(el)


def seconds(note: str) -> int:
    m = re.match(r"\[~(\d+) s\]", note)
    return int(m.group(1)) if m else 0


# ---------------------------------------------------------------- document
def build():
    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(29.7), Cm(21.0)        # A4 landscape: two readable columns
    sec.orientation = WD_ORIENT.LANDSCAPE
    sec.left_margin = sec.right_margin = Cm(1.8)
    sec.top_margin = sec.bottom_margin = Cm(1.6)
    st = doc.styles["Normal"]
    st.font.name = FONT
    st.element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
    st.font.size = Pt(11)
    st.paragraph_format.space_after = Pt(0)
    st.paragraph_format.line_spacing = 1.05
    page_number_footer(sec)
    width = sec.page_width - sec.left_margin - sec.right_margin

    para(doc, "PRESENTATION SCRIPT · KỊCH BẢN THUYẾT TRÌNH", 11, bold=True, color=TEAL, after=2)
    para(doc, TITLES[1], 20, bold=True, color=NAVY, after=4)
    para(doc, "IEEE NICE–TEAS ASIA 2026 · Presenter: Nam-Khanh Nguyen · 20 slides, about 15 minutes", 12, italic=True,
         color=MUTED, after=10)

    para(doc, "How to use · Cách dùng", 13, bold=True, color=NAVY, after=3)
    for en, vi in [
        ("Each row pairs one English segment with its Vietnamese meaning. ▶ CLICK means: press once to reveal the next "
         "element on the slide.",
         "Mỗi hàng ghép một đoạn tiếng Anh với nghĩa tiếng Việt. ▶ CLICK nghĩa là bấm một lần để hiện phần tiếp theo trên slide."),
        ("Present in English; the Vietnamese column is for understanding and rehearsal. Numbers match main.pdf (IEEE branch).",
         "Thuyết trình bằng tiếng Anh; cột tiếng Việt để hiểu ý và tập luyện. Mọi con số khớp với main.pdf (nhánh IEEE)."),
        ("The English text is the same as the speaker notes in PPFedData_Slides.pptx.",
         "Phần tiếng Anh giống hệt speaker notes trong PPFedData_Slides.pptx."),
    ]:
        p = para(doc, after=2)
        set_font(p.add_run("• " + en + "  "), 11)
        set_font(p.add_run(vi), 11, italic=True, color=MUTED)

    para(doc, "Timing · Thời lượng", 13, bold=True, color=NAVY, before=8, after=3)
    t = doc.add_table(rows=1, cols=4)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    borders(t)
    widths = [Cm(1.4), Cm(15.6), Cm(6.7), Cm(2.4)]
    for c, h in zip(t.rows[0].cells, ["Slide", "Title", "Section", "Time"]):
        shade(c, "E0F1F5")
        set_font(c.paragraphs[0].add_run(h), 10.5, bold=True, color=NAVY)
    total = 0
    for k in range(1, 21):
        s_ = seconds(NOTES[k])
        total += s_
        row = t.add_row().cells
        for c, v in zip(row, [str(k), "Title slide" if k == 1 else TITLES[k], SECTIONS[k], f"{s_} s"]):
            set_font(c.paragraphs[0].add_run(v), 10)
    row = t.add_row().cells
    set_font(row[1].paragraphs[0].add_run("Total · Tổng"), 10, bold=True)
    set_font(row[3].paragraphs[0].add_run(f"{total // 60} min {total % 60:02d} s"), 10, bold=True)
    for r in t.rows:
        for c, w in zip(r.cells, widths):
            c.width = w

    for k in range(1, 21):
        en_lines, vi_lines = NOTES[k].split("\n"), VI[k].split("\n")
        assert len(en_lines) == len(vi_lines), f"slide {k}: {len(en_lines)} EN lines vs {len(vi_lines)} VI lines"
        assert en_lines[0] == vi_lines[0], f"slide {k}: timing differs"
        for a, b in zip(en_lines[1:], vi_lines[1:]):
            assert a.startswith("[CLICK]") == b.startswith("[CLICK]"), f"slide {k}: click order differs"
        para(doc, f"SLIDE {k:02d} / 20 · {SECTIONS[k].upper()} · ~{seconds(NOTES[k])} s", 10, bold=True, color=TEAL,
             before=10, after=1, keep=True)
        para(doc, TITLES[k], 14, bold=True, color=NAVY, after=4, keep=True)
        tbl = doc.add_table(rows=1, cols=2)
        borders(tbl)
        for c, h in zip(tbl.rows[0].cells, ["English (spoken)", "Tiếng Việt (ý nghĩa)"]):
            shade(c, "EDF2F8")
            set_font(c.paragraphs[0].add_run(h), 10, bold=True, color=NAVY)
        repeat_header(tbl.rows[0])
        for a, b in zip(en_lines[1:], vi_lines[1:]):
            r = tbl.add_row()
            no_split(r)
            add_segment(r.cells[0], a)
            add_segment(r.cells[1], b)
            shade(r.cells[1], "F7F9FC")
        for r in tbl.rows:
            r.cells[0].width = r.cells[1].width = width // 2
    for tbl in doc.tables:                       # compact cells: no blank line under each paragraph
        for r in tbl.rows:
            for c in r.cells:
                for p in c.paragraphs:
                    p.paragraph_format.space_after = Pt(1)
                    p.paragraph_format.space_before = Pt(1)
                    p.paragraph_format.line_spacing = 1.05
    doc.save(OUT)
    print("wrote", OUT, f"(total {total} s)")


if __name__ == "__main__":
    build()
