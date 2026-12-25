# TnK · Main Board STM32N657 cho camera AI công nghiệp

**Rev 1 · Đã có sơ đồ nguyên lý và mô hình ba bo để duyệt. Chưa phát hành để gia công.**

[Yêu cầu theo slide V1.2](design/requirements.md) · [Sơ đồ PDF 14 trang](design/schematic/TNK-Rev1.pdf) · [Dự án KiCad](design/schematic/TNK-Rev1.kicad_pro) · [Bảng chân J4–J10](design/schematic/interfaces.csv) · [Kết quả kiểm tra](design/schematic/review.txt)

[![Main ở trên, Safety và Power đặt cạnh nhau ở dưới](design/stack/system.png)](design/stack/interfaces.png)

[Bản vẽ lắp ráp A3](design/stack/TNK-Rev1-stack.pdf) · [Mô hình cụm máy Blender](design/stack/system.blend) · [Hình chiếu KiCad](design/stack/TNK-Rev1-stack.kicad_pcb) · [Cổng sau và dây nối](design/stack/interfaces.png)

**Bố trí dự kiến.** Main nằm phía trên Safety 57 × 66 mm và Power 28 × 66 mm. Cả hai bo dưới và chân cắm đang dùng kích thước, vị trí và sơ đồ chân tạm. J9 nhận 5 V qua dây có khóa. J10 nối trực tiếp tới Safety bằng SPI5 và STOP_REQ tới ngắt riêng. Safety đảm nhiệm hai cặp OSSD, EDM và bốn đầu vào. J4 đưa bốn cặp MDI tới cụm M12 có biến áp cách ly. Cụm Ethernet đã dời sang trái. Không cần tháo cụm này khi dùng J2 theo phương án mới.

**Bảo trì USB-C.** [Xem hình 3D](design/stack/service.png) · [Bản vẽ kiểm tra khe hở](design/stack/usb-service.svg). Ngắt nguồn, mở nắp trên, hạ đầu cắm có dây đi lên rồi trượt 8 mm về phía Main. Giữ nguyên mặt sau, J4 và dây Safety. Thân đầu cắm thử rộng 11,5 mm, cao 6 mm và sâu 14 mm, cách bo Ethernet 2,25 mm và cách vùng đầu cắm J10 ít nhất 0,775 mm theo mô hình. Đầu cắm rộng 14 mm vẫn lấn sang vùng J10. Cần thử đầu cắm thực tế và kiểm tra dung sai trước khi chốt vỏ. USB chỉ dùng để bảo trì, nguồn vận hành vẫn qua J9.

**Các điểm cần xác nhận.** Slide 1 minh họa hai cổng M12, slide 2 yêu cầu ba cổng. Mô hình tạm theo slide 2. Phương án một USB-C bỏ probe STLINK-V3EC tích hợp cần được duyệt. Chưa chốt cách ly giữa hai bo, trạng thái an toàn khi mất nguồn, watchdog và mạch bảo vệ. Mục tiêu dưới 100 µs áp dụng cho báo sự kiện, chưa có số đo thời gian dừng máy.

[Bố trí thử theo 44 đường tín hiệu](design/schematic/placement/TNK-Rev1-buses.kicad_pcb) · [So sánh vị trí điện trở](design/schematic/placement/README.md) · [Đối chiếu sơ đồ và PCB cũ](design/schematic/placement-gaps.csv)

Bản thử mới có 89 net chọn lọc, 179 pad được gán và 90 kết nối chưa đi dây. PCB cũ bên dưới vẫn dùng để so sánh cơ khí. Chưa đồng bộ footprint toàn bộ sơ đồ. Không dùng hai bản này để xuất Gerber.

**Rà soát sơ đồ.** Đã kiểm tra 14 trang, 289 linh kiện kể cả 7 vị trí DNP và 264 chân MCU. ERC không báo lỗi hay cảnh báo. Trang 13 bổ sung D8–D10 để bảo vệ VBUS và hai đường CC. U8 đang chọn chế độ 0,5 A. Cần kiểm tra nhiệt, dòng khởi động và độ ổn định của nguồn 1,8 V với tổng điện dung danh định 36,1 µF trước khi cho phép sản xuất. [Chi tiết đối chiếu và các điểm còn mở](design/schematic/README.md).

## Bố trí Main ban đầu

Bo 76 × 62 × 1,6 mm, sáu lớp đồng. Khi vận hành, Main nhận 5 V qua J9 từ Power Board. Chỉ lắp một USB-C nội bộ ở J2 để nạp và khôi phục. Vỏ không cần khoét lỗ USB.

[Mở PCB bằng KiCad 10](design/TNK-Rev1.kicad_pcb) · [Bản vẽ 5 trang](design/TNK-Rev1-review.pdf) · [Mô hình Blender](design/TNK-Rev1.blend) · [Tọa độ và trạng thái lắp](design/placement.csv) · [Giao diện nguồn và debug](design/rev1-review/README.md)

| Mặt trên | Mặt dưới, lật trái sang phải |
|:---:|:---:|
| [![Mặt trên với USB-C nội bộ, vùng ST-LINK để trống và cụm pad cho đồ gá](design/top.png)](design/top.png) | [![Mặt dưới với J9 nhận 5 V bên trái và J10 hướng ra cạnh sau](design/bottom.png)](design/bottom.png) |

Cạnh trên của ảnh hướng về các cổng M12. Cạnh dưới hướng về ống kính. Xem [góc nghiêng](design/angle.png) hoặc tải thư mục về máy và mở [views.html](design/views.html) để chọn từng đầu nối. Có thể đối chiếu với [bản A0 trong lịch sử Git](https://github.com/Zk47T/stm32n6/tree/4921233e9d813221f08f31940d7865a806c85ce1/design).

## Giao tiếp trên Rev 1

| Vị trí | Chức năng và yêu cầu phối hợp |
|---|---|
| **J9 · Nguồn** | 24 V → Power Board → cáp có khóa → 5 V vào Main. Dự kiến dùng Harwin G125-MS10605L1P với ba tiếp điểm 5 V và ba tiếp điểm hồi. Khi thử riêng, ngắt Power rồi cắm nguồn bàn 5 V có giới hạn dòng vào cùng J9. Không ghép song song hai nguồn. |
| **J10 · Safety** | Đầu JST GH 12 chân hướng ra cạnh sau, dưới khe microSD. SPI và STOP_REQ đi riêng tới Safety. Power cấp riêng cho Safety. Cần chốt mức logic, cách ly, hướng cáp và khoảng hở khi tháo thẻ. |
| **J2 · USB-C** | USB1 HS của STM32N6 dùng cho dịch vụ nội bộ. VBUS chỉ dùng để phát hiện kết nối. Giữ J2 đến khi thử thành công cả nạp bộ nhớ NOR và khôi phục sau khi khóa debug. |
| **J7, J8 · Đồ gá** | [14 pad tiếp xúc](design/fixture.csv) cho SWD, NRST, BOOT0/1, UART và chân dự phòng. H5, H6 định vị đồ gá. VTref chỉ để đo mức điện áp. Sơ đồ chân riêng, chưa chốt để sản xuất. |
| **J1, U5, D3, SW1–SW3** | Để trống cổng USB-C của ST-LINK, khối probe, LED debug và các nút. Vẫn giữ vị trí cho bản kiểm thử. Cần xác nhận thay đổi so với yêu cầu ST-LINK tích hợp trong V1.2 và đối chiếu 67 linh kiện thụ động tạm xếp vào nhóm này với sơ đồ nguyên lý. |
| **J4 · Ethernet** | STM32N657X0H3Q → RGMII → PHY Gigabit trên Main → bốn cặp MDI qua flex ngắn 100 Ω → biến áp tại cụm M12 X-coded. Đường mạng đi riêng, không qua bo nguồn. |
| **J3, J5, J6** | microSD, CSI-2 22 chân và đầu LED riêng. Đối chiếu chân và nguồn của module IMX335 thực tế. |

## Mở và kiểm tra

Trong KiCad, bật **F.Fab / B.Fab** để xem thân linh kiện, **F.CrtYd / B.CrtYd** để xem vùng chiếm chỗ và **Dwgs.User** để xem lối ra cáp, vùng cắm J9 và đồ gá. Chọn footprint và nhấn `M` để di chuyển. Tọa độ tính từ góc trên bên trái khi nhìn từ trên, X sang phải, Y về phía camera. Sửa PCB không tự cập nhật CSV, hình hay PDF.

Bo gồm 448 vị trí linh kiện và nhóm pad, bốn lỗ bắt vít và hai lỗ định vị. CSV có thêm tám dòng mô tả vùng chân giữ vỏ USB. Các trạng thái **FIT** (dự kiến lắp), **DNP** (để trống) và **PAD** (tiếp điểm) dùng để duyệt bố trí. Bản bố trí ban đầu chưa gán net cho pad và chưa đi dây. Cần xác nhận hai rãnh mạ của J9, dòng điện và sụt áp khi nóng, dung sai đồ gá và khoảng hở cáp với bo nguồn và vỏ.

Chạy từ thư mục gốc với Python 3 và KiCad 10. Bước đọc lại PCB cần module Python `pcbnew`.

```sh
python3 design/check_placement.py
python3 design/check_pcb.py
kicad-cli pcb drc --exit-code-violations -o /tmp/tnk-rev1-drc.txt design/TNK-Rev1.kicad_pcb
```

[Kiểm tra khoảng hở](design/placement-check.txt) · [Phân tích kỹ thuật và lựa chọn sáu lớp](design/README.md) · [Khảo sát fanout X0](design/escape/escape.svg) · [67 đường tín hiệu trên STM32N6570-DK](design/route-study/README.md)
