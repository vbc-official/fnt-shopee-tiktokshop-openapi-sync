import fs from "node:fs";
import path from "node:path";

export interface SkillInputSpec {
  field: string;
  detail: string;
}

export interface WorkflowStepSpec {
  stepTitle: string;
  actions: string[];
}

export interface SkillSpecification {
  id: string;
  slug: string;
  title: string;
  description: string;
  category: string;
  language: string;
  inputsRequired: SkillInputSpec[];
  workflowSteps: WorkflowStepSpec[];
  rules: string[];
  pitfalls: string[];
  checklist: string[];
}

export interface ValidationSummary {
  slug: string;
  ready: boolean;
  readinessPercent: number;
  presentFields: string[];
  missingFields: string[];
}

export const SKILL_SPEC: SkillSpecification = {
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
};

export function createInputTemplate(): Record<string, string> {
  const template: Record<string, string> = {};
  for (const item of SKILL_SPEC.inputsRequired) {
    template[item.field] = "";
  }
  return template;
}

export function validateSkillInput(payload: Record<string, unknown>): ValidationSummary {
  const presentFields: string[] = [];
  const missingFields: string[] = [];
  for (const item of SKILL_SPEC.inputsRequired) {
    const raw = payload[item.field];
    const hasValue = raw !== undefined && raw !== null && String(raw).trim().length > 0;
    if (hasValue) presentFields.push(item.field);
    else missingFields.push(item.field);
  }
  const total = SKILL_SPEC.inputsRequired.length;
  const readinessPercent = total > 0 ? Math.round((presentFields.length / total) * 1000) / 10 : 100;
  return { slug: SKILL_SPEC.slug, ready: missingFields.length === 0, readinessPercent, presentFields, missingFields };
}

function runCli(): void {
  const args = process.argv.slice(2);
  if (args.includes("--checklist")) {
    console.log(SKILL_SPEC.checklist.map((item, idx) => `${idx + 1}. [ ] ${item}`).join("\n"));
    return;
  }
  const tplIdx = args.indexOf("--template");
  if (tplIdx !== -1 && args[tplIdx + 1]) {
    const outPath = path.resolve(args[tplIdx + 1]);
    fs.writeFileSync(outPath, JSON.stringify(createInputTemplate(), null, 2) + "\n", "utf8");
    console.log("Wrote template:", outPath);
    return;
  }
  const valIdx = args.indexOf("--validate");
  if (valIdx !== -1 && args[valIdx + 1]) {
    const parsed = JSON.parse(fs.readFileSync(path.resolve(args[valIdx + 1]), "utf8")) as Record<string, unknown>;
    const result = validateSkillInput(parsed);
    console.log(JSON.stringify(result, null, 2));
    if (!result.ready) process.exitCode = 2;
    return;
  }
  console.log(JSON.stringify({
    id: SKILL_SPEC.id,
    slug: SKILL_SPEC.slug,
    title: SKILL_SPEC.title,
    category: SKILL_SPEC.category,
    inputs: SKILL_SPEC.inputsRequired.map((x) => x.field),
  }, null, 2));
}

if (process.argv[1] && process.argv[1].endsWith("skill_runner.ts")) {
  runCli();
}
