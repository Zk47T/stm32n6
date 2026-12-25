# TnK · Main Board STM32N657 cho camera AI công nghiệp

**Rev 1 · Đã có sơ đồ nguyên lý và mô hình ba bo để duyệt. Chưa phát hành để gia công.**

[Yêu cầu theo slide V1.2](design/requirements.md) · [Sơ đồ PDF 14 trang](design/schematic/TNK-Rev1.pdf) · [Dự án KiCad](design/schematic/TNK-Rev1.kicad_pro) · [Bảng chân J4–J10](design/schematic/interfaces.csv) · [Kết quả kiểm tra](design/schematic/review.txt)

[![Cụm ba bo trượt ra cùng tấm sau theo trục ống kính](img/tube.png)](img/cassette.png)

[Ba bo và cụm quang học](design/longitudinal/README.md) · [Bản vẽ A3](design/longitudinal/TNK-Rev1-cartridge.pdf) · [Blender](design/longitudinal/cassette.blend) · [Main 70 × 46 mm trong KiCad](design/longitudinal/TNK-Rev1-longitudinal.kicad_pcb) · [Kiểm tra hành trình](design/longitudinal/travel.txt)

[Thư mục ảnh thiết kế](img/) · [So sánh hai hướng lắp](img/orientation.svg) · [Đánh giá cho EU/EEA](design/longitudinal/approval.md)

**Đề xuất cho bản thử EU/EEA.** Giữ ba bo 70 × 46 mm chạy dọc thân máy. Xoay ngang vẫn vừa lòng ống nếu chỉ tính PCB. Với cách đi dây hiện tại, dây J10 lấn vào thành ống 4,75 mm. Dịch cả cụm 7 mm khắc phục được điểm này, nhưng đường thẳng từ Main đến cụm Ethernet và camera vẫn bị chắn. Cần thử cáp thật, lối thoát nhiệt và EMC trên máy lắp kín. Chưa xác định chức năng bảo vệ người. Không dùng mẫu thử để bảo đảm an toàn cho người vận hành máy.

**Hướng lắp Rev 1.** Ba bo Safety, Main và Power dựng đứng, song song với trục ống kính và trượt cùng nhau theo chiều sâu 120 mm. Main ở giữa để nối thẳng tới hai bo bên cạnh. Cụm quang học, cụm Ethernet, ba bo và tấm sau cùng di chuyển. Khung trước và thân ống giữ nguyên vị trí.

**Đối chiếu tài liệu.** Hình tách cụm ở slide 1 ghi ba phần vỏ gồm khung trước, thân dạng ống và tấm sau. Kích thước ngoài là 100 × 60 × 120 mm. Slide 2 phân chia chức năng điện giữa ba bo. Nhóm đã chọn hướng trượt dọc. Kích thước tạm 70 × 46 × 1,6 mm mỗi bo, thứ tự ba bo và vị trí đầu nối vẫn cần duyệt. Slide 1 vẽ hai cổng M12, slide 2 yêu cầu ba. Bản thử dành chỗ cho ba cổng.

| Cụm bo nhìn từ phía ống kính | Mặt linh kiện của Main khi ẩn hai bo bên |
|:---:|:---:|
| [![Cả ba bo trên cùng giá trượt](img/cassette.png)](design/longitudinal/plan.svg) | [![Main với Ethernet bên trái và camera bên phải](img/main.png)](design/longitudinal/board.csv) |

**Bảo trì.** [Xem USB-C sau khi kéo cụm bo ra](img/usb.png) · [Bản vẽ lối cắm](design/longitudinal/service.svg). Ngắt nguồn và cáp ngoài, đỡ giá trượt rồi kéo tấm sau ra 80 mm. Cắm J2 từ cạnh trên. Cụm Ethernet và dây Safety vẫn gắn trên giá. J2 chỉ dùng để bảo trì, nguồn chạy qua J9. Trong mô hình, đầu USB cách mép ống 30 mm, còn mép khe thẻ cách 9,6 mm. Phải thử với đầu cắm, ray và gioăng thực tế.

**Điểm cần duyệt.** Khoảng hở danh định nhỏ nhất giữa giá trượt và thân ống là 1 mm. Khoảng cách từ miệng J4 và J5 đến bo đối diện lần lượt là 6,30 và 4,07 mm trước khi trừ đầu nối. Cần kiểm tra cáp, chốt và tiếp xúc tản nhiệt. Safety đảm nhiệm hai cặp OSSD, EDM và bốn đầu vào. Chưa chốt cách ly, watchdog và phản ứng khi mất nguồn. Mục tiêu dưới 100 µs áp dụng cho báo sự kiện. Phương án bỏ probe STLINK-V3EC tích hợp vẫn cần duyệt.

**Trạng thái PCB.** [Bản thử mới](design/longitudinal/board-checks.txt) có 69 vị trí, 89 net chọn lọc, 179 pad đã gán và 90 kết nối chưa đi dây. Diện tích Main giảm 31,7% so với bản 76 × 62 mm. Cần bố trí phần còn lại của mạch và đồng bộ footprint trước khi đánh giá khả năng đi dây. Chưa xuất Gerber. [So sánh vị trí điện trở trên bo ban đầu](design/schematic/placement/README.md) · [Đối chiếu sơ đồ và PCB ban đầu](design/schematic/placement-gaps.csv)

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
| **J9 · Nguồn** | 24 V → Power Board → cáp có khóa → 5 V vào Main. Dự kiến dùng Harwin G125-MS10605L1P với ba tiếp điểm 5 V và ba tiếp điểm hồi. Khi thử riêng, ngắt Power rồi cắm nguồn bàn 5 V có giới hạn dòng vào cùng J9. Không ghép song song hai nguồn. |
| **J10 · Safety** | Đầu JST GH 12 chân hướng ra cạnh sau, trên mặt Main hướng về Safety. SPI và STOP_REQ đi riêng tới Safety. Power cấp riêng cho Safety. Cần chốt mức logic, cách ly, hướng cáp và khoảng hở khi tháo thẻ. |
| **J2 · USB-C** | USB1 HS của STM32N6 dùng cho dịch vụ nội bộ. VBUS chỉ dùng để phát hiện kết nối. Giữ J2 đến khi thử thành công cả nạp bộ nhớ NOR và khôi phục sau khi khóa debug. |
| **J7, J8 · Đồ gá** | [14 pad tiếp xúc](design/fixture.csv) cho SWD, NRST, BOOT0/1, UART và chân dự phòng. H5, H6 định vị đồ gá. VTref chỉ để đo mức điện áp. Sơ đồ chân riêng, chưa chốt để sản xuất. |
| **J1, U5, D3, SW1–SW3** | Để trống cổng USB-C của ST-LINK, khối probe, LED debug và các nút. Vẫn giữ vị trí cho bản kiểm thử. Cần xác nhận thay đổi so với yêu cầu ST-LINK tích hợp trong V1.2 và đối chiếu 67 linh kiện thụ động tạm xếp vào nhóm này với sơ đồ nguyên lý. |
| **J4 · Ethernet** | STM32N657X0H3Q → RGMII → PHY Gigabit trên Main → bốn cặp MDI qua flex ngắn 100 Ω → biến áp tại cụm M12 X-coded. Đường mạng đi riêng, không qua bo nguồn. |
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
