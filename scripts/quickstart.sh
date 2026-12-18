#!/usr/bin/env bash
set -euo pipefail

SKILL_ID="413"
SKILL_SLUG="fnt-shopee-tiktokshop-openapi-sync"
REPO_URL="https://github.com/vbc-official/fnt-shopee-tiktokshop-openapi-sync.git"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

show_help() {
  cat <<EOF
Usage: bash scripts/quickstart.sh [--info | --inputs | --checklist | --template FILE | --validate FILE | --install DIR]
Skill: [${SKILL_ID}] ${SKILL_SLUG}
EOF
}

show_info() {
  printf 'Skill ID: %s\n' "${SKILL_ID}"
  printf 'Slug:     %s\n' "${SKILL_SLUG}"
  printf 'Repo:     %s\n' "${REPO_URL}"
}

show_inputs() {
  printf 'Required inputs for %s:\n' "${SKILL_SLUG}"
  printf '  - %s: %s\n' "Thông tin ứng dụng Partner" "Partner ID / App Key và Partner Key / App Secret đã được duyệt trên Shopee Open Platform & TikTok Shop Partner Center."
  printf '  - %s: %s\n' "Bảng ánh xạ SKU đa kênh" "Liên kết giữa SKU kho nội bộ và cặp (item_id, model_id / sku_id) trên từng shop của từng sàn."
  printf '  - %s: %s\n' "Kho lưu OAuth Token theo Shop" "Lưu trữ access_token, refresh_token, expire_in và shop_id/shop_cipher cho từng gian hàng."
  printf '  - %s: %s\n' "Cơ chế Webhook & Polling dự phòng" "Endpoint nhận push notification từ sàn và job polling bổ sung mỗi 5-15 phút."
}

show_checklist() {
  printf 'Verification checklist for %s:\n' "${SKILL_SLUG}"
  printf '%s\n' "1. [ ] OAuth2 Token Manager tự động gia hạn cho nhiều shop Shopee và TikTok Shop."
  printf '%s\n' "2. [ ] Bộ Adapter đồng bộ đơn hàng (Webhook + Polling fallback) và ánh xạ SKU."
  printf '%s\n' "3. [ ] Inventory Sync Worker có debounce và rate-limiting chống vượt ngưỡng API sàn."
  printf '%s\n' "4. [ ] Module kéo chi tiết đối soát (Escrow/Settlement) phục vụ kế toán."
}

MODE="${1:---info}"
case "${MODE}" in
  --help|-h) show_help ;;
  --info) show_info ;;
  --inputs) show_inputs ;;
  --checklist) show_checklist ;;
  --template)
    OUT_FILE="${2:-input-template.json}"
    if command -v python >/dev/null 2>&1; then python "${SCRIPT_DIR}/run_skill.py" --template "${OUT_FILE}"; else node "${SCRIPT_DIR}/validate_skill.js" --template "${OUT_FILE}"; fi
    ;;
  --validate)
    IN_FILE="${2:?Missing input JSON file path}"
    if command -v python >/dev/null 2>&1; then python "${SCRIPT_DIR}/run_skill.py" --validate "${IN_FILE}"; else node "${SCRIPT_DIR}/validate_skill.js" --validate "${IN_FILE}"; fi
    ;;
  --install)
    TARGET_DIR="${2:-.agents/skills/${SKILL_SLUG}}"
    git clone "${REPO_URL}" "${TARGET_DIR}"
    ;;
  *)
    show_help
    exit 1
    ;;
esac
