<#
.SYNOPSIS
PowerShell runner for standalone skill repository fnt-shopee-tiktokshop-openapi-sync.
#>
[CmdletBinding()]
param(
    [ValidateSet('Info', 'Checklist', 'Template', 'Validate', 'InstallLocal')]
    [string]$Mode = 'Info',
    [string]$Path = '',
    [string]$TargetDir = '.agents/skills/fnt-shopee-tiktokshop-openapi-sync'
)

$ErrorActionPreference = 'Stop'
$SkillId = '413'
$SkillSlug = 'fnt-shopee-tiktokshop-openapi-sync'
$RepoUrl = 'https://github.com/vbc-official/fnt-shopee-tiktokshop-openapi-sync.git'

$RequiredInputs = @(
    @{ Field = 'Thông tin ứng dụng Partner'; Detail = 'Partner ID / App Key và Partner Key / App Secret đã được duyệt trên Shopee Open Platform & TikTok Shop Partner Center.' },
    @{ Field = 'Bảng ánh xạ SKU đa kênh'; Detail = 'Liên kết giữa SKU kho nội bộ và cặp (item_id, model_id / sku_id) trên từng shop của từng sàn.' },
    @{ Field = 'Kho lưu OAuth Token theo Shop'; Detail = 'Lưu trữ access_token, refresh_token, expire_in và shop_id/shop_cipher cho từng gian hàng.' },
    @{ Field = 'Cơ chế Webhook & Polling dự phòng'; Detail = 'Endpoint nhận push notification từ sàn và job polling bổ sung mỗi 5-15 phút.' }
)
$Checklist = @(
    'OAuth2 Token Manager tự động gia hạn cho nhiều shop Shopee và TikTok Shop.',
    'Bộ Adapter đồng bộ đơn hàng (Webhook + Polling fallback) và ánh xạ SKU.',
    'Inventory Sync Worker có debounce và rate-limiting chống vượt ngưỡng API sàn.',
    'Module kéo chi tiết đối soát (Escrow/Settlement) phục vụ kế toán.'
)

switch ($Mode) {
    'Info' {
        [PSCustomObject]@{
            Id = $SkillId
            Slug = $SkillSlug
            Title = 'Đồng bộ đơn hàng, tồn kho và đối soát sàn qua Shopee & TikTok Shop OpenAPI'
            Category = 'Tích hợp Web/App & Fintech Việt Nam'
            RequiredInputs = $RequiredInputs.Count
            ChecklistItems = $Checklist.Count
            CloneCommand = "git clone $RepoUrl $TargetDir"
        } | Format-List
    }
    'Checklist' {
        for ($i = 0; $i -lt $Checklist.Count; $i++) {
            Write-Output ("{0}. [ ] {1}" -f ($i + 1), $Checklist[$i])
        }
    }
    'Template' {
        $outPath = if ($Path) { $Path } else { "$SkillSlug-input.json" }
        $tpl = [ordered]@{}
        foreach ($item in $RequiredInputs) { $tpl[$item.Field] = '' }
        $tpl | ConvertTo-Json -Depth 4 | Set-Content -Path $outPath -Encoding UTF8
        Write-Output "Created template at $outPath"
    }
    'Validate' {
        if (-not $Path -or -not (Test-Path $Path)) { throw "Provide an existing JSON file via -Path." }
        $payload = Get-Content -Path $Path -Raw -Encoding UTF8 | ConvertFrom-Json
        $missing = @()
        $present = @()
        foreach ($item in $RequiredInputs) {
            $f = $item.Field
            $val = $payload.$f
            if ($null -eq $val -or [string]::IsNullOrWhiteSpace([string]$val)) { $missing += $f } else { $present += $f }
        }
        [PSCustomObject]@{ Skill = $SkillSlug; Ready = ($missing.Count -eq 0); Present = $present; Missing = $missing } | ConvertTo-Json -Depth 4
        if ($missing.Count -gt 0) { exit 2 }
    }
    'InstallLocal' {
        git clone $RepoUrl $TargetDir
    }
}
