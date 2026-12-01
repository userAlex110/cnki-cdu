# 把本仓库里的每个技能安装到 Claude Code 的个人技能目录（Windows）。
# 用法：.\install.ps1        （或设置 $env:CLAUDE_SKILLS_DIR 自定义目标目录）
$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$Dest = if ($env:CLAUDE_SKILLS_DIR) { $env:CLAUDE_SKILLS_DIR } else { Join-Path $env:USERPROFILE ".claude\skills" }
New-Item -ItemType Directory -Force -Path $Dest | Out-Null

$installed = 0
Get-ChildItem -Path $Root -Directory | ForEach-Object {
    $skillMd = Join-Path $_.FullName "SKILL.md"
    if (Test-Path $skillMd) {
        $target = Join-Path $Dest $_.Name
        if (Test-Path $target) { Remove-Item -Recurse -Force $target }
        Copy-Item -Recurse -Force $_.FullName $target
        Write-Host "[OK] installed: $($_.Name) -> $target"
        $installed++
    }
}

if ($installed -eq 0) {
    Write-Host "没有找到技能（子文件夹需要包含 SKILL.md）。"
    exit 1
}
Write-Host "已安装 $installed 个技能。重新打开 Claude Code 后生效。"
