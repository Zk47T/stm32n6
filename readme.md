# TnK · Main Board STM32N657 cho camera AI công nghiệp

**Rev 1 · Bố trí hướng tới sản phẩm, chưa phát hành để gia công.** Bo 76 × 62 × 1,6 mm, sáu lớp đồng. Khi vận hành, Main nhận 5 V qua J9 từ Power Board. Chỉ lắp một USB-C nội bộ ở J2 để nạp và khôi phục. Vỏ không cần khoét lỗ USB.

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

Bo gồm 448 vị trí linh kiện và nhóm pad, bốn lỗ bắt vít và hai lỗ định vị. CSV có thêm tám dòng mô tả vùng chân giữ vỏ USB. Các trạng thái **FIT** (dự kiến lắp), **DNP** (để trống) và **PAD** (tiếp điểm) dùng để duyệt bố trí. Chưa có netlist, đường mạch hoặc bộ footprint hoàn chỉnh. Cần xác nhận hai rãnh mạ của J9, dòng điện và sụt áp khi nóng, dung sai đồ gá và khoảng hở cáp với bo nguồn và vỏ.

Chạy từ thư mục gốc với Python 3 và KiCad 10. Bước đọc lại PCB cần module Python `pcbnew`.

```sh
python3 design/check_placement.py
python3 design/check_pcb.py
kicad-cli pcb drc --exit-code-violations -o /tmp/tnk-rev1-drc.txt design/TNK-Rev1.kicad_pcb
```

[Kiểm tra khoảng hở](design/placement-check.txt) · [Phân tích kỹ thuật và lựa chọn sáu lớp](design/README.md) · [Khảo sát fanout X0](design/escape/escape.svg) · [67 đường tín hiệu trên STM32N6570-DK](design/route-study/README.md)
