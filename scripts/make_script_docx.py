"""Bilingual (English / Vietnamese) presentation script for the 21-slide IEEE NICE-TEAS ASIA 2026 deck, as a Word file.

The English text is read from NOTES in scripts/make_slides.py (the speaker notes inside PPFedData_Slides.pptx), so the script and
the slides cannot drift apart. The Vietnamese text below mirrors it line by line: every [CLICK] segment of the English notes has
one Vietnamese segment, and each pair sits on one row of the table, so the speaker can rehearse click by click. Keywords are marked
**...** in both languages and set in bold. The talk is about 17 minutes.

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
NAVY, BLUE, MAROON, MUTED = RGBColor(0x0E, 0x28, 0x41), RGBColor(0x21, 0x5F, 0x9A), RGBColor(0x79, 0x16, 0x17), \
    RGBColor(0x3E, 0x4F, 0x69)

SECTIONS = {1: "Title", 2: "Outline", 3: "I. Introduction", 4: "I. Introduction", 5: "II. Related Work",
            6: "II. Related Work", 7: "III. System Model and Methodology", 8: "III. System Model and Methodology",
            9: "III. System Model and Methodology", 10: "III. System Model and Methodology", 11: "IV. Experimental Setup",
            12: "IV. Experimental Setup", 13: "V. Results and Discussion", 14: "V. Results and Discussion",
            15: "V. Results and Discussion", 16: "V. Results and Discussion", 17: "V. Results and Discussion",
            18: "V. Results and Discussion", 19: "V. Results and Discussion", 20: "VI. Conclusion", 21: "References"}

TITLES = {
    1: "Privacy-Preserving Federated Synthetic Data Generation for Intrusion Detection in MQTT-Based IoT Gateways",
    2: "Table of contents",
    3: "Rare attacks are scattered, and each protection answers a different threat",
    4: "Four research questions, no new synthesis algorithm",
    5: "Privacy tools for FL, and synthetic data for intrusion detection",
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
    21: "References",
}

# One Vietnamese line per English line of NOTES (the first line, the timing, is shared). **...** = keyword.
VI = {
1: """[~35 s]
Xin chào quý thầy cô và các bạn. Em là **Nguyễn Nam Khánh**, **Khoa An toàn Thông tin, Trường Đại học FPT**. Hôm nay em trình bày bài báo về **dữ liệu tổng hợp liên kết bảo vệ quyền riêng tư** cho **phát hiện xâm nhập** trên **gateway IoT dùng MQTT**.
Thông điệp trong một câu: dữ liệu tổng hợp **không phải nâng cấp miễn phí**. Nó có giá trị **ở nơi lưu lượng thô phải ở lại trên gateway** — và ở đó, một **bộ sinh dựa trên marginal** đơn giản thắng **CVAE liên kết** trong **cùng ngân sách quyền riêng tư**.""",
2: """[~30 s]
Bài trình bày đi theo **sáu mục** của bài báo. Thứ nhất, **bài toán** và **bốn câu hỏi nghiên cứu**. Thứ hai, **nghiên cứu liên quan** và **khoảng trống**. Thứ ba, **hệ thống**: **ba lần gửi có nhiễu** dựng nên bộ dữ liệu tổng hợp như thế nào. Thứ tư, **bộ dữ liệu** và **quy tắc quyết định**. Thứ năm, **kết quả**, lần lượt từng câu hỏi. Cuối cùng là **kết luận**. **Tài liệu tham khảo** ở slide cuối.""",
3: """[~60 s]
Bắt đầu với **bài toán**. **MQTT broker** là trung tâm của nhiều hệ thống IoT, và chúng bị **tấn công DoS, DDoS** lợi dụng chính giao thức [1].
[CLICK] Nhìn **Hình 1** — đây là **hình minh họa**, không phải số liệu đo. Dữ liệu có nhãn nằm trên **nhiều gateway**, và các **tấn công hiếm** phân bố không đều: dữ liệu **non-IID**. Một gateway có thể có vài gói hiếm, hoặc **không có gói nào**.
[CLICK] **Học liên kết** giữ lưu lượng tại chỗ [2]. Nhưng như vậy **chưa đủ**: gradient chia sẻ vẫn có thể **làm lộ bản ghi huấn luyện** [3].
[CLICK] Vì vậy cần bảo vệ, trước **hai mối đe dọa khác nhau**. Thứ nhất: **máy chủ** xem từng bản cập nhật. **SecAgg+** che từng bản cập nhật; máy chủ **chỉ thấy tổng** [5], [6].
[CLICK] Thứ hai: **chính tổng đó** làm lộ một bản ghi. **Differential privacy** giới hạn những gì tổng — và mọi thứ sinh ra từ nó — tiết lộ về **một bản ghi** [7].
[CLICK] Ý tưởng then chốt của nhóm: **bảng đếm là phép tổng**, và phép tổng **đúng là thứ secure aggregation tính được**.""",
4: """[~50 s]
Từ bài toán đó, nhóm đặt ra **bốn câu hỏi**.
[CLICK] **RQ1, độ hữu ích**: dữ liệu tổng hợp có giúp khi **không gộp được** lưu lượng — và khi gộp được thì sao? **RQ2, bộ sinh**: marginal hay mô hình sâu, ở **cùng epsilon và delta**? **RQ3, bảo vệ**: mỗi cơ chế **tốn gì** và **bảo vệ gì**? **RQ4, lựa chọn**: một **hệ thống triển khai** nên chọn cấu hình nào? Bốn câu này là **lộ trình phần kết quả**.
[CLICK] Xin nói rõ: nhóm **không** đề xuất **thuật toán sinh mới**.
[CLICK] Đóng góp gồm **ba phần**: **giao thức ba lần gửi**, **so sánh có kiểm soát** với CVAE liên kết, và **hướng dẫn chọn cấu hình**.""",
5: """[~60 s]
Tiếp theo là **nghiên cứu liên quan**, gồm hai phần.
[CLICK] Thứ nhất, **quyền riêng tư trong FL**, ở **Hình 2**. Một khảo sát liệt kê **năm nhóm** [4]. **MPC, TEE và blockchain** **quá nặng** cho gateway nhỏ, nên nhóm dùng hai nhóm còn lại. **Differential privacy** [7] thêm nhiễu. **Secure aggregation** [5], [6] chỉ tiết lộ tổng, **không thêm nhiễu**. Kết hợp lại là **distributed DP** [16], [17]: mỗi client thêm **một phần nhiễu**. Một thuật ngữ cần nhớ: **client-side DP** nghĩa là bản gửi của mỗi gateway **tự nó** đã thỏa DP — **không phải** local DP cổ điển.
[CLICK] Thứ hai, **dữ liệu tổng hợp cho IDS**. **SMOTE** [22] cần **gộp** các bản ghi lớp thiểu số. Các nghiên cứu **GAN và VAE** [8]–[11] sinh thêm tấn công còn thiếu, nhưng **không ai** bảo vệ **cập nhật của bộ sinh**.
[CLICK] Hướng thay thế là **tổng hợp dựa trên marginal**. **PrivBayes, MST và AIM** [13]–[15] đo **bảng đếm có nhiễu** — **không cần lan truyền ngược**. **FLAIM và CaPS** [18], [19] đưa nó sang dữ liệu phân tán, nhưng chủ yếu thử trên **dữ liệu bảng tổng quát**.""",
6: """[~45 s]
**Bảng I** đặt các nghiên cứu gần nhất cạnh nhau. **Các bộ sinh cho IoT** có FL và IDS, nhưng **không có secure aggregation** cho bộ sinh và **không có distributed DP**. **FLAIM và CaPS** có marginal, nhưng **không có lưu lượng IoT** và **không làm bài toán phát hiện**.
[CLICK] Hàng của nhóm là **hàng duy nhất đủ mọi cột**.
[CLICK] Vì vậy — theo một **tìm kiếm không hệ thống** và trong hiểu biết của nhóm — **chưa nghiên cứu nào**: một, có **bộ sinh marginal trên lưu lượng IoT-MQTT** cho tấn công hiếm; hai, có **so sánh công bằng** với bộ sinh sâu; ba, có **distributed DP rời rạc** với **SecAgg+ chạy thật**, báo cáo cho **mọi số gateway trung thực**.""",
7: """[~55 s]
Đây là **hệ thống**.
[CLICK] **Hình 3** có **năm gateway MQTT**. Mỗi gateway giữ **gói tin thô** của mình. Nhóm tạo dữ liệu **non-IID** bằng **phân chia Dirichlet**, alpha **0,5** [23]. Có **hai nhánh**. Nhánh một, **FedDP-Marginal**, gửi **ba lần** các bảng đếm có nhiễu. Nhánh hai, **CVAE liên kết**, gửi **cập nhật mô hình** trong **30 vòng**. Cả hai đi qua **SecAgg+**. Hình chỉ vẽ mũi tên từ **Gateway 2**, nhưng **mọi gateway đều gửi** như nhau.
[CLICK] Máy chủ **honest-but-curious**: tuân thủ giao thức, nhưng **xem xét mọi thứ**. **Poisoning** và gateway **Byzantine** nằm **ngoài phạm vi**. **Nhãn, hạn ngạch và thống kê tiền xử lý** được coi là **công khai**, nằm ngoài epsilon.""",
8: """[~75 s]
**FedDP-Marginal** hoạt động thế nào? **37 thuộc tính**, **ba lần gửi**. Hãy nhớ ba từ: **bin, cặp, cây**.
[CLICK] **Lần 1, bin.** Trong **Hình 4**, mỗi gateway đếm từng thuộc tính **theo lớp** trên **64 bin mịn**, cộng **phần nhiễu** của mình. Máy chủ đọc tổng có nhiễu và đặt **điểm cắt thô**.
**Lần 2, cặp.** Các gateway đếm toàn bộ **666 cặp thuộc tính**, **gộp mọi lớp**. Vì sao gộp? Tách theo lớp sẽ **chia nhỏ tín hiệu** của mỗi ô, trong khi **nhiễu vẫn giữ nguyên**. Từ các bảng này, máy chủ dựng **một cây Chow–Liu** — **công thức 2** [20].
**Lần 3, cây.** Các gateway đếm **bảng gốc** và mọi **bảng cạnh của cây**, theo từng lớp.
[CLICK] Để sinh dữ liệu, máy chủ lấy mẫu từng lớp **từ gốc đến lá** — **công thức 3**.
[CLICK] Biến thể tinh chỉnh **MGr** hợp nhất các bảng có nhiễu. Đây chỉ là **hậu xử lý**, nên **không tốn thêm epsilon**.
Hãy nhớ: **mỗi lần gửi là một phép tổng**. Đó là chìa khóa cho hai slide tiếp theo.""",
9: """[~55 s]
Vì mỗi lần gửi là một tổng, việc tính quyền riêng tư là **chính xác**, theo **ba bước**.
[CLICK] Bước một, **độ nhạy**. Một gói tin cộng **một đơn vị** vào một ô của mỗi bảng, nên độ nhạy **đã biết** — **công thức 4**. Với một luồng TCP hay một capture có **m gói**, ta **nhân với m**.
[CLICK] Bước hai, **nhiễu**. Mỗi ô nhận **nhiễu Skellam**: số nguyên, trung bình bằng không, và **đóng dưới phép cộng**. **Công thức 5** là **cận Rényi DP** của nó [17].
[CLICK] Bước ba, **chuyển đổi**. Ba lần gửi **cộng dồn trong RDP**, và **công thức 6** chuyển tổng đó sang **epsilon và delta** [24].
[CLICK] Mọi thiết lập chỉ được chọn trên **tập validation**: **16, 16 và 8** bin thô ở epsilon **1, 5 và 10**.""",
10: """[~55 s]
Câu hỏi bây giờ: **ai thêm nhiễu**?
[CLICK] Trong **Hình 5**, mỗi gateway thêm **một phần nhiễu**: nhiễu Skellam với phương sai **mu chia t**. **SecAgg+** cộng các bảng **theo modulo 2 mũ 32** — **công thức 7**. Khi mọi gateway trung thực, tổng mang **đủ nhiễu**. Và tổng an toàn là **chính xác**: **không có sai số làm tròn**.
[CLICK] Chia nhiễu như vậy hợp lệ **vì mỗi lần gửi là một tổng**. Biến thể **client-side MGl** thêm **đủ nhiễu tại mỗi gateway**. Nó **không tin ai**, nhưng tổng mang **gấp K lần** nhiễu.
[CLICK] **CVAE không làm được điều này**. Nó huấn luyện bằng **FedAvg** trong **30 vòng**. M1 thêm **nhiễu DP-SGD** ở **mọi bước cục bộ**, M2 dùng **SecAgg+**, M3 dùng **cả hai**. Nhiễu nằm **bên trong quá trình huấn luyện của mỗi gateway**, nên CVAE **chỉ có client-side DP** — kể cả khi dùng SecAgg+.""",
11: """[~45 s]
Dữ liệu: bộ **DoS/DDoS-MQTT-IoT** [1] — **39 triệu gói tin**.
[CLICK] **Hình 6**: sau khi gộp DoS và DDoS của mỗi họ tấn công, còn **sáu lớp**. Lưu lượng **bình thường** chiếm **64 phần trăm**. **Bốn lớp hiếm** cộng lại chỉ **4,5 phần trăm**.
[CLICK] Ba bước kiểm tra. Lưu lượng bình thường được **xuất từ PCAP** theo thiết lập của tác giả; thiết lập này **tái tạo đúng các dòng của họ** ở **47 trên 48** capture. **Đã loại bỏ định danh.** Và **không cột nào** một mình đạt macro-F1 **0,9**, nên **không có đường tắt**.
[CLICK] **Hình 7**: tập huấn luyện có **88.500 dòng**, **mất cân bằng 60 trên 1**. Tập **validation** 12.000 dòng dùng cho **mọi việc tinh chỉnh**. **Tập test** cân bằng, 30.000 dòng, **chỉ dùng một lần**.""",
12: """[~50 s]
So sánh thế nào? **Một tập test** và **một quy tắc quyết định**.
[CLICK] **Hình 8** có **bốn giao thức**. **TRTR**: huấn luyện trên **dữ liệu thật đã gộp** — đây là **mốc tham chiếu**. **TSTR**: **chỉ huấn luyện trên dữ liệu tổng hợp** — thứ hệ thống liên kết có được **khi không gộp**. **TAug**: thật **cộng** tổng hợp. **Local augmentation**: một gateway **bổ sung** các lớp nó thiếu.
[CLICK] **Công thức 9** là **quy tắc quyết định**. Một khác biệt chỉ được tính khi **khoảng tin cậy 95 phần trăm không chứa 0**, VÀ nó **lớn hơn độ dao động theo seed**. Nhóm dùng **3 seed** và **1.000 lần bootstrap**, kiểm tra lại theo **cả luồng TCP**. Nếu không: **không có khác biệt**.
[CLICK] Cho các slide sau: **B** là dữ liệu thật, **M1 đến M3** là CVAE, **MG** là FedDP-Marginal.""",
13: """[~50 s]
**RQ1** bắt đầu bằng một **kết quả âm, nói thẳng**.
[CLICK] **Hình 9**. Với dữ liệu thật đã gộp, random forest đạt **0,448**; **class weights 0,496**; **SMOTE 0,505**. **Chỉ huấn luyện trên dữ liệu tổng hợp** cho **0,459** với FedDP-Marginal và **0,413** với CVAE — ngang **mức dữ liệu thật mất cân bằng**, mà **không gói thô nào** rời gateway. Nhưng mọi mốc dữ liệu thật đều **cần gộp**.
[CLICK] **Hình 10**: thêm dữ liệu tổng hợp vào dữ liệu đã gộp **gần như không giúp gì**. Random forest: **2 trên 13** cấu hình vượt quy tắc, tối đa **cộng 0,001** — SMOTE cho **cộng 0,057**. MLP: **9 trên 13**, tối đa **cộng 0,038** — SMOTE cho **cộng 0,134**. Vậy: nếu **gộp được**, dữ liệu tổng hợp **không phải câu trả lời**.""",
14: """[~50 s]
Nhưng bức tranh **thay đổi tại gateway**.
[CLICK] **Hình 11**. **IDS riêng** của một gateway đạt **0,384**. Bổ sung các lớp còn thiếu bằng dữ liệu FedDP-Marginal cho **0,423 đến 0,427**. **11, 13 và 13 trên 15** cặp gateway–seed có tăng — đây là **chênh lệch thô**, chưa qua quy tắc 9.
[CLICK] Có thể **bỏ dữ liệu tổng hợp** và huấn luyện bộ phát hiện **trực tiếp bằng FL** không? **Hình 12**. Với nhiễu chia sẻ, DP-FedSGD đạt **0,350, 0,369, 0,389**. FedDP-Marginal với cùng MLP đạt **0,337, 0,425, 0,433**: **không khác biệt ở epsilon 1**, sau đó hướng trực tiếp **thua**.
[CLICK] Và chi phí: **2.593 vòng và 7,7 gigabyte**, so với **ba lần gửi và nửa megabyte**.""",
15: """[~60 s]
**RQ2**: với **cùng ngân sách**, FedDP-Marginal **dẫn trước ở mọi epsilon**.
[CLICK] **Hình 13** và **Bảng II**. Với nhiễu chia sẻ, MG đạt **0,366, 0,425 và 0,433** ở epsilon **1, 5 và 10**. CVAE tốt nhất chỉ đạt **0,176, 0,254 và 0,275**.
[CLICK] Nhưng như vậy **chưa công bằng**: CVAE **chỉ có client-side DP**. **So sánh công bằng** là **MGl**, với **cùng mô hình tin cậy**: **0,267, 0,397, 0,406**. Nó vẫn hơn **0,092, 0,143 và 0,131** — **cả ba đều qua quy tắc 9**. Chia sẻ nhiễu nới khoảng cách lên **0,16 đến 0,19**.
[CLICK] Và lưu lượng: **khoảng nửa megabyte** mỗi lần chạy, so với **13,6 đến 72,4 megabyte** — **ít hơn trên 96 phần trăm**.""",
16: """[~50 s]
**RQ3**: mỗi cơ chế **tốn gì**, và **bảo vệ gì**?
[CLICK] **SecAgg+ rẻ**: **gấp 1,39 lần** số byte và **1,06 lần** thời gian. Độ hữu ích **không đổi**, vì tổng an toàn **bằng đúng** tổng thật.
[CLICK] **Hình 14**: **DP làm giảm rò rỉ một cách đo được**. Tấn công membership của nhóm **hoạt động** — **0,835** trên đối chứng dương. Trên các bảng công bố, AUC là **0,573 khi không có DP**, và **0,515, 0,525, 0,539** khi có DP. Mọi mức giảm **đều qua quy tắc 9**. Xét tuyệt đối, rò rỉ đều **nhỏ**.
[CLICK] Lưu ý: **riêng SecAgg+** **không** làm đổi các con số này. Nó che **bảng của từng gateway**, chứ không che **những gì tổng tiết lộ**.""",
17: """[~50 s]
Mức bảo đảm còn phụ thuộc **niềm tin** và **đơn vị bảo vệ**.
[CLICK] **Hình 15**. **Epsilon 5** của nhóm là **theo gói tin**, delta **10 mũ trừ 5**, khi **cả năm gateway trung thực**. Nếu **chỉ một gateway trung thực**, nó tăng lên **14,2**. **Ngưỡng t bằng 3** giữ epsilon **không quá 5** khi có **bất kỳ ba gateway trung thực** nào.
[CLICK] **Bảng III**: ngưỡng đó **gần như không tốn gì** — **0,420 so với 0,425**. **Client-side DP** giữ epsilon 5 với **mọi số** gateway trung thực, ở mức **0,397**.
[CLICK] **Đơn vị** cũng quan trọng. Bảo vệ một **luồng TCP** tốn **0,03 đến 0,05**. Bảo vệ **cả một capture** chỉ còn **0,09 đến 0,18**. Vì vậy luôn hỏi: **epsilon cho cái gì?**""",
18: """[~55 s]
**RQ4**: hệ thống nên **chọn** cấu hình nào? Một bảng xếp hạng là **chưa đủ**.
[CLICK] Quy tắc có **năm bước**: giữ cấu hình **hợp lệ**; áp yêu cầu **tin cậy**; loại cấu hình vượt **giới hạn**; giữ **biên Pareto**; chọn theo **chỉ số ưu tiên**.
[CLICK] **Bảng IV** cho vài kết quả. **Máy chủ không tin cậy, không DP**: **MGs-nodp**. **Cloud aggregator** ở epsilon 5: **MGd-eps5** — tổng an toàn của nó chỉ được mô phỏng, và nó **hòa** với MGs-t3-eps5 ở **0,420**. **Gateway có thể thông đồng**: **MGr-t2-eps5**, với epsilon thực tế **7,63**. **Bảo vệ theo luồng**: **MGs-strm1-eps5**.
[CLICK] **Hình 16** cho thấy lý do: **17 trên 18** cấu hình trên biên Pareto là **FedDP-Marginal**, và mọi lần chạy MG đều **dưới 1,4 megabyte**, so với **8,4 đến 191** của CVAE.""",
19: """[~45 s]
Vì sao nhánh marginal **chịu DP tốt hơn**?
[CLICK] **Ba lý do**: mỗi lần gửi là **một tổng**, nên nhiễu chỉ thêm **một lần mỗi ô**; **các cặp được gộp** giữ tín hiệu cao; và phép tổng **khớp hoàn toàn với SecAgg+**. Cái giá: chỉ nắm **phụ thuộc theo cặp**, qua **một cây**.
[CLICK] **Hạn chế**, nhóm xin nói trước: **một bộ dữ liệu**, ở **mức gói tin**; **18,1 phần trăm** dòng SYN huấn luyện là gói **do broker gửi**; mọi thứ **mô phỏng trên một máy**; **3 seed**, và **tinh chỉnh nằm ngoài epsilon**; dòng tổng hợp vẫn **dễ phân biệt với dòng thật**; và **FLAIM, AIM** cùng CVAE dùng **nhiễu chia sẻ** **chưa được so sánh**.""",
20: """[~35 s]
Để **kết luận**.
[CLICK] FedDP-Marginal giữ macro-F1 từ **0,366 đến 0,433**, so với **0,176 đến 0,275** của CVAE, với **dưới một megabyte** mỗi lần chạy. **SecAgg+ rẻ**, và **DP làm giảm rò rỉ**.
[CLICK] Dữ liệu tổng hợp **không giúp** khi dữ liệu thật **gộp được** — nhưng nó **hữu ích ở nơi lưu lượng phải ở lại tại chỗ**.
[CLICK] Vì vậy: **chọn cơ chế bảo vệ theo yêu cầu**, và **biết trước cái giá**. Tiếp theo, nhóm sẽ thử **thêm bộ dữ liệu**, so sánh với **FLAIM và AIM**, và chạy trên **gateway thật**.""",
21: """[~10 s]
Toàn bộ **tài liệu tham khảo** ở đây. **Em xin cảm ơn** quý thầy cô đã lắng nghe — em rất sẵn lòng trả lời **câu hỏi**.""",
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


def add_marked(p, text, size, base_color=None, key_color=NAVY):
    """Write text with **keyword** spans in bold."""
    for j, part in enumerate(re.split(r"\*\*", text)):
        if part:
            set_font(p.add_run(part), size, bold=j % 2 == 1, color=key_color if j % 2 == 1 else base_color)


def add_segment(cell, text, size=11):
    """Cell text: [CLICK] marker in bold blue, keywords in bold."""
    p = cell.paragraphs[0]
    if text.startswith("[CLICK]"):
        set_font(p.add_run("▶ CLICK  "), size - 1.5, bold=True, color=BLUE)
        text = text[len("[CLICK]"):].lstrip()
    add_marked(p, text, size)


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


def row_flag(row, tag):
    trPr = row._tr.get_or_add_trPr()
    el = OxmlElement(tag)
    el.set(qn("w:val"), "true")
    trPr.append(el)


def page_number_footer(section):
    p = section.footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    set_font(p.add_run("PP-FedData · IEEE NICE-TEAS ASIA 2026 · presentation script (EN / VI) · page "), 9, color=MUTED)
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


def check_alignment():
    for k in range(1, 22):
        en, vi = NOTES[k].split("\n"), VI[k].split("\n")
        assert len(en) == len(vi), f"slide {k}: {len(en)} EN lines vs {len(vi)} VI lines"
        assert en[0] == vi[0], f"slide {k}: timing differs"
        for a, b in zip(en[1:], vi[1:]):
            assert a.startswith("[CLICK]") == b.startswith("[CLICK]"), f"slide {k}: click order differs"
            assert a.count("**") % 2 == 0 and b.count("**") % 2 == 0, f"slide {k}: unbalanced ** marks"


# ---------------------------------------------------------------- document
def build():
    check_alignment()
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

    para(doc, "PRESENTATION SCRIPT · KỊCH BẢN THUYẾT TRÌNH · IEEE NICE-TEAS ASIA 2026", 11, bold=True, color=MAROON, after=2)
    para(doc, TITLES[1], 20, bold=True, color=NAVY, after=4)
    total = sum(seconds(NOTES[k]) for k in range(1, 22))
    para(doc, f"Presenter: Nam-Khanh Nguyen · 21 slides · about {total // 60} minutes · Hanoi, 02–04/12/2026", 12,
         italic=True, color=MUTED, after=10)

    para(doc, "How to use · Cách dùng", 13, bold=True, color=NAVY, after=3)
    for en, vi in [
        ("Each row pairs one English segment with its Vietnamese meaning. ▶ CLICK = press once to reveal the next element.",
         "Mỗi hàng ghép một đoạn tiếng Anh với nghĩa tiếng Việt. ▶ CLICK = bấm một lần để hiện phần tiếp theo."),
        ("Bold words are the keywords: learn them first, then build each sentence around them.",
         "Chữ in đậm là từ khóa: học thuộc từ khóa trước, rồi nói thành câu quanh chúng."),
        ("Present in English; the English text is the same as the speaker notes in PPFedData_Slides.pptx.",
         "Thuyết trình bằng tiếng Anh; phần tiếng Anh giống hệt speaker notes trong PPFedData_Slides.pptx."),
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
        shade(c, "E6EEF7")
        set_font(c.paragraphs[0].add_run(h), 10.5, bold=True, color=NAVY)
    for k in range(1, 22):
        row = t.add_row().cells
        for c, v in zip(row, [str(k), "Title slide" if k == 1 else TITLES[k], SECTIONS[k], f"{seconds(NOTES[k])} s"]):
            set_font(c.paragraphs[0].add_run(v), 10)
    row = t.add_row().cells
    set_font(row[1].paragraphs[0].add_run("Total · Tổng"), 10, bold=True)
    set_font(row[3].paragraphs[0].add_run(f"{total // 60} min {total % 60:02d} s"), 10, bold=True)
    for r in t.rows:
        for c, w in zip(r.cells, widths):
            c.width = w

    for k in range(1, 22):
        en_lines, vi_lines = NOTES[k].split("\n"), VI[k].split("\n")
        para(doc, f"SLIDE {k:02d} / 21 · {SECTIONS[k].upper()} · ~{seconds(NOTES[k])} s", 10, bold=True, color=MAROON,
             before=10, after=1, keep=True)
        para(doc, TITLES[k], 14, bold=True, color=NAVY, after=4, keep=True)
        tbl = doc.add_table(rows=1, cols=2)
        borders(tbl)
        for c, h in zip(tbl.rows[0].cells, ["English (spoken)", "Tiếng Việt (ý nghĩa)"]):
            shade(c, "EEF3F8")
            set_font(c.paragraphs[0].add_run(h), 10, bold=True, color=NAVY)
        row_flag(tbl.rows[0], "w:tblHeader")
        for a, b in zip(en_lines[1:], vi_lines[1:]):
            r = tbl.add_row()
            row_flag(r, "w:cantSplit")
            add_segment(r.cells[0], a)
            add_segment(r.cells[1], b)
            shade(r.cells[1], "F7F9FC")
        for r in tbl.rows:
            r.cells[0].width = r.cells[1].width = width // 2
    for tbl in doc.tables:                       # compact cells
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
