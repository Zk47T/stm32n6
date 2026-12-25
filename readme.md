# TnK · Main Board STM32N657 cho camera AI công nghiệp

**Rev 1 · Đã có sơ đồ nguyên lý và mô hình ba bo để duyệt. Chưa phát hành để gia công.**

[Yêu cầu theo slide V1.2](design/requirements.md) · [Sơ đồ PDF 14 trang](design/schematic/TNK-Rev1.pdf) · [Dự án KiCad](design/schematic/TNK-Rev1.kicad_pro) · [Bảng chân J4–J10](design/schematic/interfaces.csv) · [Kết quả kiểm tra](design/schematic/review.txt)

[![Cụm bo xếp ngang với bốn vít xuyên suốt và ống kính hướng lên](img/bench.png)](img/)

[Cấu tạo và trình tự lắp](design/transverse/README.md) · [Bản vẽ A3](design/transverse/TNK-Rev1-transverse.pdf) · [STEP](design/transverse/TNK-Rev1-transverse.step) · [Blender](design/transverse/transverse.blend) · [Main trên KiCad](design/transverse/TNK-Rev1-transverse.kicad_pcb) · [Thư mục ảnh](img/)

**Hướng lắp Rev 1.** Ba bo 70 × 46 × 1,6 mm đặt vuông góc với trục ống kính. Nhìn từ trước ra sau là cụm quang học, Main, Safety, Power rồi đến khoang đấu dây và tấm sau. Bốn vít M2 × 45 xuyên qua cụm, dùng ống đệm 12 mm để giữ khoảng cách. Ba bo chiếm 28,8 mm chiều sâu, tính cả cụm quang học là 42,4 mm. Hai cặp đầu nối Hirose FX23L ghép từng cặp bo kề nhau. Dây 5 V đi vòng qua cạnh phải của Safety để cấp thẳng cho Main.

**Đối chiếu V1.2.** Slide 1 cho kích thước ngoài 100 × 60 × 120 mm. Mô hình tạm dùng thành ống dày 2 mm và dành chỗ cho ba cổng M12 theo slide 2. Hình ở slide 1 chỉ có hai cổng. Cần duyệt số cổng, dung sai, cáp, gioăng, tản nhiệt và bản vẽ của hai bo còn lại trước khi chốt cơ khí.

| Thứ tự lắp và vị trí ống đệm | Cụm bo khi kéo tấm sau ra để bảo trì |
|:---:|:---:|
| [![Cụm bo tách rời theo trục vít](img/exploded.png)](design/transverse/assembly.svg) | [![Cụm bo kéo ra khỏi thân máy](img/withdrawn.png)](design/transverse/travel.txt) |

**Điều kiện công nghiệp chưa đạt.** Với mục tiêu vận hành từ −20 đến +80 °C, cần xác nhận đúng module camera được giao. Arducam B0568 trong hình tham khảo và PHY RTL8211F-CG đều có dải nhiệt hẹp hơn yêu cầu. Chưa có thử nghiệm nhiệt khi đóng kín, IP67, EMC, sốc và rung. Xem [đối chiếu camera thương mại, linh kiện và yêu cầu EU/EEA](design/transverse/industrial.md) và [bảng thử nghiệm, người phụ trách và bằng chứng cần thu](design/transverse/qualification.csv).

**An toàn.** Safety quản lý hai cặp OSSD, EDM và bốn đầu vào. Mục tiêu dưới 100 µs chỉ tính khâu báo sự kiện. NPU có thể bỏ sót người khi hệ thống vẫn gửi tín hiệu định kỳ. Cần biện pháp bảo vệ độc lập. Không dùng mẫu này để bảo vệ người vận hành máy.

**Bảo trì.** Ngắt nguồn và cáp ngoài, đỡ giá rồi kéo tấm sau ra 100 mm. [Cắm J2 từ cạnh trên](img/service.png). Đầu USB mẫu cách mép ống 13,87 mm. Kiểm tra bằng đầu cắm và dây thực tế. Tiếp xúc J7/J8 bằng đồ gá trước khi lắp cụm quang học.

**Trạng thái PCB.** [Bản bố trí Main sáu lớp](design/transverse/board-checks.txt) có 73 vị trí kể cả bốn lỗ, 89 net chọn lọc, 179 pad đã gán và 90 kết nối chưa đi dây. Còn thiếu nhiều linh kiện và chân hàn. Hai bo Safety và Power mới có kích thước, lỗ vít và vùng dành cho đầu nối. Chưa xuất Gerber. [Phương án dọc thân máy đã lưu](design/longitudinal/README.md) · [Đối chiếu sơ đồ với PCB ban đầu](design/schematic/placement-gaps.csv)

**Rà soát sơ đồ.** Đã kiểm tra 14 trang, 289 linh kiện kể cả 7 vị trí DNP và 264 chân MCU. ERC không báo lỗi hay cảnh báo. Trang 13 bổ sung D8–D10 để bảo vệ VBUS và hai đường CC. U8 đang chọn chế độ 0,5 A. Cần kiểm tra nhiệt, dòng khởi động và độ ổn định của nguồn 1,8 V với tổng điện dung danh định 36,1 µF trước khi cho phép sản xuất. [Chi tiết đối chiếu và các điểm còn mở](design/schematic/README.md).

## Bố trí Main ban đầu để đối chiếu

Các hình 76 × 62 mm bên dưới và [phương án xếp ngang cũ](design/stack/README.md) chỉ dùng làm tài liệu tham khảo. Bo này không thể dựng đứng trong thân ống cao 60 mm.

Bo 76 × 62 × 1,6 mm, sáu lớp đồng. Khi vận hành, Main nhận 5 V qua J9 từ Power Board. Chỉ lắp một USB-C nội bộ ở J2 để nạp và khôi phục. Vỏ không cần khoét lỗ USB.

[Mở PCB bằng KiCad 10](design/TNK-Rev1.kicad_pcb) · [Bản vẽ 5 trang](design/TNK-Rev1-review.pdf) · [Mô hình Blender](design/TNK-Rev1.blend) · [Tọa độ và trạng thái lắp](design/placement.csv) · [Giao diện nguồn và debug](design/rev1-review/README.md)

| Mặt trên | Mặt dưới, lật trái sang phải |
|:---:|:---:|
| [![Mặt trên với USB-C nội bộ, vùng ST-LINK để trống và cụm pad cho đồ gá](design/top.png)](design/top.png) | [![Mặt dưới với J9 nhận 5 V bên trái và J10 hướng ra cạnh sau](design/bottom.png)](design/bottom.png) |

Cạnh trên của ảnh hướng về các cổng M12. Cạnh dưới hướng về ống kính. Xem [góc nghiêng](design/angle.png) hoặc tải thư mục về máy và mở [views.html](design/views.html) để chọn từng đầu nối. Có thể đối chiếu với [bản A0 trong lịch sử Git](https://github.com/Zk47T/stm32n6/tree/4921233e9d813221f08f31940d7865a806c85ce1/design).

## Giao tiếp trên Rev 1

| Vị trí | Chức năng và yêu cầu phối hợp |
|---|---|
| **J9 · Nguồn** | 24 V → Power → P9 → dây có khóa → J9 trên Main. Đầu SMT vuông góc 2 × 3 dự kiến có ba tiếp điểm 5 V và ba tiếp điểm hồi. Chưa chốt mã linh kiện. Khi thử riêng, ngắt Power rồi cắm nguồn bàn 5 V có giới hạn dòng vào J9. |
| **J10 · Safety** | FX23L 12 mm nối trực tiếp Main với SJ10 trên Safety cho SPI5 và STOP_REQ. Cặp PP1–PS1 cấp nguồn riêng từ Power cho Safety. Cần chốt mức điện áp, cách ly và trạng thái khi mất nguồn. |
| **J2 · USB-C** | USB1 HS của STM32N6 dùng cho dịch vụ nội bộ. VBUS chỉ dùng để phát hiện kết nối. Giữ J2 đến khi thử thành công cả nạp bộ nhớ NOR và khôi phục sau khi khóa debug. |
| **J7, J8 · Đồ gá** | 14 pad cho SWD, NRST, BOOT0/1, UART và chân dự phòng. VTref chỉ để đo điện áp. Kiểm tra lại [sơ đồ chân](design/schematic/interfaces.csv), cách định vị và lực ép theo bo mới. |
| **J1, U5, D3, SW1–SW3** | Dự kiến bỏ cổng USB-C của ST-LINK, khối probe, LED debug và các nút trên bản sản phẩm. Cần duyệt thay đổi so với yêu cầu STLINK-V3EC tích hợp của V1.2. |
| **J4 · Ethernet** | RGMII và PHY Gigabit trên Main. Ưu tiên thử [phương án STEP có biến áp sát Main](design/transverse/TNK-Rev1-short-MDI.step) với bốn cặp MDI qua flex 100 Ω dài 13,52 mm, sau đó đi dây xoắn đôi tới M12 thụ động. [So sánh hai phương án](design/transverse/ethernet.svg). Cả hai đều đi riêng, không qua bo nguồn. |
| **J3, J5, J6** | microSD, CSI-2 22 chân và đầu LED riêng. Đối chiếu chân và nguồn của module IMX335 thực tế. |

## Mở và kiểm tra bản Main 76 × 62 mm ban đầu

Trong KiCad, bật **F.Fab / B.Fab** để xem thân linh kiện, **F.CrtYd / B.CrtYd** để xem vùng chiếm chỗ và **Dwgs.User** để xem lối ra cáp, vùng cắm J9 và đồ gá. Chọn footprint và nhấn `M` để di chuyển. Tọa độ tính từ góc trên bên trái khi nhìn từ trên, X sang phải, Y về phía camera. Sửa PCB không tự cập nhật CSV, hình hay PDF.

Bo gồm 448 vị trí linh kiện và nhóm pad, bốn lỗ bắt vít và hai lỗ định vị. CSV có thêm tám dòng mô tả vùng chân giữ vỏ USB. Các trạng thái **FIT** (dự kiến lắp), **DNP** (để trống) và **PAD** (tiếp điểm) dùng để duyệt bố trí. Bản bố trí ban đầu chưa gán net cho pad và chưa đi dây. Cần xác nhận hai rãnh mạ của J9, dòng điện và sụt áp khi nóng, dung sai đồ gá và khoảng hở cáp với bo nguồn và vỏ.

Chạy từ thư mục gốc với Python 3 và KiCad 10. Bước đọc lại PCB cần module Python `pcbnew`.

```sh
python3 design/check_placement.py
python3 design/check_pcb.py
kicad-cli pcb drc --exit-code-violations -o /tmp/tnk-rev1-drc.txt design/TNK-Rev1.kicad_pcb
```

[Kiểm tra khoảng hở](design/placement-check.txt) · [Phân tích kỹ thuật và lựa chọn sáu lớp](design/README.md) · [Khảo sát fanout X0](design/escape/escape.svg) · [67 đường tín hiệu trên STM32N6570-DK](design/route-study/README.md)
