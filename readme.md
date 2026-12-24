# TnK · Main Board STM32N657 cho camera AI công nghiệp

**A0 · Bố trí linh kiện, chưa phát hành để gia công.** Mở [TNK-A0.kicad_pcb](design/TNK-A0.kicad_pcb) bằng KiCad 10 để chỉnh vị trí trực tiếp. Mẫu thử dùng PCB 76 × 62 × 1,6 mm, sáu lớp đồng và bốn lỗ Ø2,7 mm. Cần kiểm tra lại với vỏ, bo nguồn và bo an toàn trước khi chốt kích thước.

[Thư mục thiết kế](design/) · [Bản vẽ có chú thích](design/TNK-A0-review.pdf) · [Mô hình Blender](design/TNK-A0.blend) · [Tọa độ linh kiện](design/placement.csv) · [Phân tích kỹ thuật](design/README.md)

| Mặt trên | Mặt dưới, lật trái sang phải |
|:---:|:---:|
| [![Mặt trên với đầu Ethernet ở góc trên trái và cáp camera ở cạnh dưới](design/top.png)](design/top.png) | [![Mặt dưới với đầu 5 V, đầu Safety và nguồn cục bộ](design/bottom.png)](design/bottom.png) |

Cạnh trên của cả hai ảnh hướng về các cổng M12 phía sau. Cạnh dưới hướng về ống kính. Xem [góc nghiêng](design/angle.png) hoặc mở [views.html](design/views.html) trong trình duyệt sau khi tải thư mục về máy để so sánh hai phương án Ethernet.

## Mở và chỉnh bố trí

- Bật **F.Fab** và **B.Fab** để xem thân linh kiện và các vùng tiếp điểm. Chọn từng footprint và nhấn `M` để di chuyển. Dùng **F.CrtYd** và **B.CrtYd** để xem giới hạn diện tích đã dành cho mỗi vị trí.
- Có 448 vị trí hoặc nhóm linh kiện và bốn lỗ bắt vít. Tệp CSV thêm tám dòng cho chân giữ vỏ USB-C ở mặt dưới. Tọa độ tính bằng mm từ góc trên bên trái khi nhìn từ trên xuống, X sang phải, Y về phía camera.
- U1–U5 và CC1–CC10 có pad thử. Các vị trí khác dùng hình bao để bố trí. Bo chưa có netlist, đi dây hay footprint sản xuất đầy đủ. Khi sửa trong KiCad, cần cập nhật riêng CSV và mô hình 3D.

## Phân chia giao tiếp

| Đầu nối | Chức năng dự kiến |
|---|---|
| J4 · Ethernet | STM32N657X0H3Q → RGMII → PHY Gigabit trên Main → bốn cặp MDI qua flex ngắn 100 Ω → biến áp tại cụm M12 X-coded. Đường mạng đi riêng, không qua Power Board. |
| J5 và J6 · Quang học | Cáp CSI-2 22 chân cho camera và cảm biến, đầu LED riêng. Cần đối chiếu chân và nguồn của module IMX335 thực tế. |
| J9 · Power | Nhận 5 V và đường hồi từ bo nguồn 24 V. Main giữ các nguồn cục bộ cho MCU và ngoại vi. |
| J10 · Safety | SPI và tín hiệu STOP_REQ riêng đến bo an toàn. Sơ đồ chân, mức điện áp và phương án cách ly còn mở. |
| J1, J2, J3, J7 và J8 · Dịch vụ | USB-C cho debug, USB-C HS, microSD, SWD và UART. |

Cụm Ethernet chỉ cần một bộ biến áp. Nếu không xác nhận được chiều dài và chất lượng flex, [phương án đặt biến áp trên Main](design/magnetics-on-main.png) dùng bốn cặp dây xoắn tới M12 thụ động. Cả hai phương án đều cần kiểm tra nhiễu, cơ khí và tín hiệu trên mẫu thật.

## Kiểm tra

Chạy từ thư mục gốc với Python 3 và KiCad CLI 10.

```sh
python3 design/check_placement.py
kicad-cli pcb drc --exit-code-violations -o /tmp/tnk-a0-drc.txt design/TNK-A0.kicad_pcb
```

[Kiểm tra khoảng hở](design/placement-check.txt) dùng hình bao và một số vùng pad đã đối chiếu. [Khảo sát fanout X0](design/escape/escape.svg) và [phân tích 67 đường tín hiệu trên STM32N6570-DK](design/route-study/README.md) giải thích lựa chọn sáu lớp. Kết quả DRC ở bước bố trí chưa xác nhận kết nối điện, chất lượng tín hiệu hoặc khả năng sản xuất.
