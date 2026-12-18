---
name: fnt-shopee-tiktokshop-openapi-sync
description: >-
  Kích hoạt khi: Nhà bán hàng đa kênh (Omnichannel) cần gom đơn hàng từ Shopee, TikTok Shop về một hệ thống OMS/ERP duy nhất để xử lý và trừ kho chung. Thiết kế hệ thống kết nối Shopee Open Platform (v2) và TikTok Shop Partner Center API để kéo đơn hàng, đẩy tồn kho đa kênh thời gian thực, xử lý OAuth2 Token và đối soát doanh thu/phí sàn. Đầu ra: OAuth2 Token Manager tự động gia hạn cho nhiều shop Shopee và TikTok Shop.
---

# Đồng bộ đơn hàng, tồn kho và đối soát sàn qua Shopee & TikTok Shop OpenAPI

> **Nhóm chuyên môn:** Tích hợp Web/App & Fintech Việt Nam | **Repository:** `vbc-official/fnt-shopee-tiktokshop-openapi-sync`

## 1. Khi nào kích hoạt
- Nhà bán hàng đa kênh (Omnichannel) cần gom đơn hàng từ Shopee, TikTok Shop về một hệ thống OMS/ERP duy nhất để xử lý và trừ kho chung.
- Cần đồng bộ tồn kho tự động từ kho tổng lên nhiều gian hàng sàn TMĐT để tránh bán lố (overselling) khi có flash sale.
- Cần tự động hóa đối soát tiền sàn về (escrow/settlement) với giá trị đơn hàng và các loại phí sàn, phí vận chuyển.

## 2. Căn cứ pháp lý & Chuẩn nghiệp vụ
- Đặc tả Shopee Open Platform API v2: ký HMAC-SHA256 chuỗi partner_id + api_path + timestamp + access_token + shop_id.
- Đặc tả TikTok Shop OpenAPI (202309+): ký HMAC-SHA256 toàn bộ query params đã sắp xếp + path + body với app_secret.
- Quy định về thời hạn xác nhận đơn (RTS - Ready to Ship) và tỷ lệ hủy đơn/trễ hạn của các sàn TMĐT.

## 3. Dữ liệu đầu vào cần thu thập
| Thông tin cần có | Mô tả & Yêu cầu cụ thể |
| :--- | :--- |
| **Thông tin ứng dụng Partner** | Partner ID / App Key và Partner Key / App Secret đã được duyệt trên Shopee Open Platform & TikTok Shop Partner Center. |
| **Bảng ánh xạ SKU đa kênh** | Liên kết giữa SKU kho nội bộ và cặp (item_id, model_id / sku_id) trên từng shop của từng sàn. |
| **Kho lưu OAuth Token theo Shop** | Lưu trữ access_token, refresh_token, expire_in và shop_id/shop_cipher cho từng gian hàng. |
| **Cơ chế Webhook & Polling dự phòng** | Endpoint nhận push notification từ sàn và job polling bổ sung mỗi 5-15 phút. |

## 4. Quy trình thực hiện từng bước
### Bước 1: Xây dựng luồng ủy quyền OAuth2 và gia hạn Token tự động
  - Triển khai luồng kết nối gian hàng (Authorization URL -> Callback code -> đổi Access Token & Refresh Token).
  - Tạo scheduler tự động refresh token trước khi hết hạn (Shopee access_token sống 4 giờ, refresh_token sống 30 ngày; TikTok Shop tương tự) có cơ chế khóa tránh trùng.

### Bước 2: Tiếp nhận Webhook và đồng bộ đơn hàng (Hybrid Push + Pull)
  - Lắng nghe webhook thay đổi trạng thái đơn (Order Status Update) từ Shopee và TikTok Shop, xác minh chữ ký header trước khi xử lý.
  - Chạy kèm job polling get_order_list theo khoảng thời gian cập nhật (update_time_from/to) mỗi 10 phút để bù các webhook bị rớt.

### Bước 3: Chuẩn hóa trạng thái đơn và giữ chỗ tồn kho (Inventory Reservation)
  - Ánh xạ trạng thái sàn (UNPAID, READY_TO_SHIP, PROCESSED, SHIPPED, COMPLETED, CANCELLED, IN_CANCEL) về máy trạng thái đơn nội bộ.
  - Ngay khi đơn chuyển sang trạng thái chờ xác nhận/đóng gói, thực hiện giữ chỗ tồn kho (reserve stock) và đẩy tồn kho khả dụng mới sang các sàn khác.

### Bước 4: Đồng bộ tồn kho đa kênh có chống Rate Limit
  - Gom nhóm thay đổi tồn kho (debounce/batching) trong khoảng 2-5 giây để tránh spam API cập nhật tồn kho của sàn khi có nhiều đơn nổ cùng lúc.
  - Áp dụng hàng đợi có giới hạn tốc độ (rate limiter) và cơ chế tồn kho an toàn (safety stock) để giảm rủi ro âm kho.

### Bước 5: Kéo dữ liệu đối soát tài chính (Escrow / Settlement)
  - Với các đơn đã hoàn thành, gọi API get_escrow_detail (Shopee) hoặc get_order_settlements (TikTok Shop) để lấy chi tiết giá bán, trợ giá sàn, phí cố định, phí thanh toán, phí PiShip/Freeship.
  - Đối chiếu số tiền thực nhận về ví sàn với công nợ dự kiến trên hệ thống kế toán nội bộ.

## 5. Công thức & Quy tắc kiểm soát
- Tồn kho khả dụng đẩy lên sàn = Tồn kho vật lý - Hàng đang giữ chỗ (Reserved) - Tồn kho đệm an toàn (Safety Stock).
- Chữ ký Shopee v2: base_string = partner_id + path + timestamp + access_token + shop_id; sign = HMAC-SHA256(partner_key, base_string).hex().
- Chữ ký TikTok Shop: nối app_secret + path + sorted(query params) + raw_body + app_secret rồi băm HMAC-SHA256 bằng app_secret.

## 6. Lỗi thường gặp & Checklist nghiệm thu
### Lỗi thực tế cần tránh
- [!] Chỉ dựa vào Webhook của sàn mà không có job Polling dự phòng, dẫn đến sót đơn hàng khi webhook sàn bị trễ hoặc lỗi mạng.
- [!] Quên refresh token định kỳ khi shop không có đơn hàng trong vài tuần làm hết hạn luôn refresh_token (30 ngày), buộc chủ shop phải đăng nhập lại.
- [!] Cập nhật tồn kho trực tiếp từ sự kiện trừ kho mà không dùng debounce/queue gây vượt ngưỡng Rate Limit của sàn khi chạy Flash Sale.

### Checklist đầu ra bắt buộc
- [ ] OAuth2 Token Manager tự động gia hạn cho nhiều shop Shopee và TikTok Shop.
- [ ] Bộ Adapter đồng bộ đơn hàng (Webhook + Polling fallback) và ánh xạ SKU.
- [ ] Inventory Sync Worker có debounce và rate-limiting chống vượt ngưỡng API sàn.
- [ ] Module kéo chi tiết đối soát (Escrow/Settlement) phục vụ kế toán.
