#!/usr/bin/env python3
"""Python runner and input validator for fnt-shopee-tiktokshop-openapi-sync."""

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List

SKILL_SPEC: Dict[str, Any] = json.loads(r"""{
  "id": "413",
  "slug": "fnt-shopee-tiktokshop-openapi-sync",
  "title": "Đồng bộ đơn hàng, tồn kho và đối soát sàn qua Shopee & TikTok Shop OpenAPI",
  "description": "Thiết kế hệ thống kết nối Shopee Open Platform (v2) và TikTok Shop Partner Center API để kéo đơn hàng, đẩy tồn kho đa kênh thời gian thực, xử lý OAuth2 Token và đối soát doanh thu/phí sàn.",
  "category": "Tích hợp Web/App & Fintech Việt Nam",
  "language": "vi",
  "nd30Compliant": false,
  "inputsRequired": [
    {
      "field": "Thông tin ứng dụng Partner",
      "detail": "Partner ID / App Key và Partner Key / App Secret đã được duyệt trên Shopee Open Platform & TikTok Shop Partner Center."
    },
    {
      "field": "Bảng ánh xạ SKU đa kênh",
      "detail": "Liên kết giữa SKU kho nội bộ và cặp (item_id, model_id / sku_id) trên từng shop của từng sàn."
    },
    {
      "field": "Kho lưu OAuth Token theo Shop",
      "detail": "Lưu trữ access_token, refresh_token, expire_in và shop_id/shop_cipher cho từng gian hàng."
    },
    {
      "field": "Cơ chế Webhook & Polling dự phòng",
      "detail": "Endpoint nhận push notification từ sàn và job polling bổ sung mỗi 5-15 phút."
    }
  ],
  "workflowSteps": [
    {
      "stepTitle": "Xây dựng luồng ủy quyền OAuth2 và gia hạn Token tự động",
      "actions": [
        "Triển khai luồng kết nối gian hàng (Authorization URL -> Callback code -> đổi Access Token & Refresh Token).",
        "Tạo scheduler tự động refresh token trước khi hết hạn (Shopee access_token sống 4 giờ, refresh_token sống 30 ngày; TikTok Shop tương tự) có cơ chế khóa tránh trùng."
      ]
    },
    {
      "stepTitle": "Tiếp nhận Webhook và đồng bộ đơn hàng (Hybrid Push + Pull)",
      "actions": [
        "Lắng nghe webhook thay đổi trạng thái đơn (Order Status Update) từ Shopee và TikTok Shop, xác minh chữ ký header trước khi xử lý.",
        "Chạy kèm job polling get_order_list theo khoảng thời gian cập nhật (update_time_from/to) mỗi 10 phút để bù các webhook bị rớt."
      ]
    },
    {
      "stepTitle": "Chuẩn hóa trạng thái đơn và giữ chỗ tồn kho (Inventory Reservation)",
      "actions": [
        "Ánh xạ trạng thái sàn (UNPAID, READY_TO_SHIP, PROCESSED, SHIPPED, COMPLETED, CANCELLED, IN_CANCEL) về máy trạng thái đơn nội bộ.",
        "Ngay khi đơn chuyển sang trạng thái chờ xác nhận/đóng gói, thực hiện giữ chỗ tồn kho (reserve stock) và đẩy tồn kho khả dụng mới sang các sàn khác."
      ]
    },
    {
      "stepTitle": "Đồng bộ tồn kho đa kênh có chống Rate Limit",
      "actions": [
        "Gom nhóm thay đổi tồn kho (debounce/batching) trong khoảng 2-5 giây để tránh spam API cập nhật tồn kho của sàn khi có nhiều đơn nổ cùng lúc.",
        "Áp dụng hàng đợi có giới hạn tốc độ (rate limiter) và cơ chế tồn kho an toàn (safety stock) để giảm rủi ro âm kho."
      ]
    },
    {
      "stepTitle": "Kéo dữ liệu đối soát tài chính (Escrow / Settlement)",
      "actions": [
        "Với các đơn đã hoàn thành, gọi API get_escrow_detail (Shopee) hoặc get_order_settlements (TikTok Shop) để lấy chi tiết giá bán, trợ giá sàn, phí cố định, phí thanh toán, phí PiShip/Freeship.",
        "Đối chiếu số tiền thực nhận về ví sàn với công nợ dự kiến trên hệ thống kế toán nội bộ."
      ]
    }
  ],
  "rules": [
    "Tồn kho khả dụng đẩy lên sàn = Tồn kho vật lý - Hàng đang giữ chỗ (Reserved) - Tồn kho đệm an toàn (Safety Stock).",
    "Chữ ký Shopee v2: base_string = partner_id + path + timestamp + access_token + shop_id; sign = HMAC-SHA256(partner_key, base_string).hex().",
    "Chữ ký TikTok Shop: nối app_secret + path + sorted(query params) + raw_body + app_secret rồi băm HMAC-SHA256 bằng app_secret."
  ],
  "pitfalls": [
    "Chỉ dựa vào Webhook của sàn mà không có job Polling dự phòng, dẫn đến sót đơn hàng khi webhook sàn bị trễ hoặc lỗi mạng.",
    "Quên refresh token định kỳ khi shop không có đơn hàng trong vài tuần làm hết hạn luôn refresh_token (30 ngày), buộc chủ shop phải đăng nhập lại.",
    "Cập nhật tồn kho trực tiếp từ sự kiện trừ kho mà không dùng debounce/queue gây vượt ngưỡng Rate Limit của sàn khi chạy Flash Sale."
  ],
  "checklist": [
    "OAuth2 Token Manager tự động gia hạn cho nhiều shop Shopee và TikTok Shop.",
    "Bộ Adapter đồng bộ đơn hàng (Webhook + Polling fallback) và ánh xạ SKU.",
    "Inventory Sync Worker có debounce và rate-limiting chống vượt ngưỡng API sàn.",
    "Module kéo chi tiết đối soát (Escrow/Settlement) phục vụ kế toán."
  ]
}""")


def build_template() -> Dict[str, str]:
    """Create starter JSON keyed by every required field."""
    return {item["field"]: "" for item in SKILL_SPEC["inputsRequired"]}


def validate_payload(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Validate input JSON against required fields."""
    missing: List[str] = []
    present: List[str] = []
    for item in SKILL_SPEC["inputsRequired"]:
        field = item["field"]
        val = payload.get(field)
        if val is None or (isinstance(val, str) and not val.strip()):
            missing.append(field)
        else:
            present.append(field)
    total = len(SKILL_SPEC["inputsRequired"])
    score = round((len(present) / total) * 100, 1) if total else 100.0
    return {
        "skill": SKILL_SPEC["slug"],
        "ready": len(missing) == 0,
        "readinessPercent": score,
        "presentFields": present,
        "missingFields": missing,
    }


def render_runbook(payload: Dict[str, Any]) -> str:
    """Render structured Markdown runbook from supplied inputs."""
    lines = [
        f"# Runbook: [{SKILL_SPEC['id']}] {SKILL_SPEC['title']}",
        f"- Category: {SKILL_SPEC['category']}",
        "",
        "## Provided Inputs",
    ]
    for item in SKILL_SPEC["inputsRequired"]:
        field = item["field"]
        lines.append(f"- **{field}**: {payload.get(field, '<missing>')}")
    lines.append("")
    lines.append("## Workflow Steps")
    for idx, step in enumerate(SKILL_SPEC["workflowSteps"], start=1):
        lines.append(f"{idx}. **{step['stepTitle']}**")
        for act in step["actions"]:
            lines.append(f"   - {act}")
    lines.append("")
    lines.append("## Checklist")
    for chk in SKILL_SPEC["checklist"]:
        lines.append(f"- [ ] {chk}")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=f"Runner for {SKILL_SPEC['slug']}")
    parser.add_argument("--info", action="store_true")
    parser.add_argument("--checklist", action="store_true")
    parser.add_argument("--template", metavar="FILE")
    parser.add_argument("--validate", metavar="FILE")
    parser.add_argument("--runbook", metavar="FILE")
    args = parser.parse_args()

    if args.template:
        out_path = Path(args.template)
        out_path.write_text(json.dumps(build_template(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"Wrote starter input template to {out_path}")
        return 0
    if args.validate:
        data = json.loads(Path(args.validate).read_text(encoding="utf-8"))
        report = validate_payload(data)
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return 0 if report["ready"] else 2
    if args.runbook:
        data = json.loads(Path(args.runbook).read_text(encoding="utf-8"))
        print(render_runbook(data))
        return 0
    if args.checklist:
        for idx, chk in enumerate(SKILL_SPEC["checklist"], start=1):
            print(f"{idx}. [ ] {chk}")
        return 0

    print(json.dumps({
        "id": SKILL_SPEC["id"],
        "slug": SKILL_SPEC["slug"],
        "title": SKILL_SPEC["title"],
        "category": SKILL_SPEC["category"],
        "requiredInputCount": len(SKILL_SPEC["inputsRequired"]),
        "workflowStepCount": len(SKILL_SPEC["workflowSteps"]),
    }, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
