# 把本仓库里的技能安装到本机 AI 客户端的个人技能目录（Windows）。
# 用法：
#   .\install.ps1
#   .\install.ps1 -To auto|all|claude|cursor|agents|opencode
#   .\install.ps1 -Dest C:\path\to\skills
#   .\install.ps1 -DryRun
[CmdletBinding()]
param(
    [ValidateSet("auto", "all", "claude", "cursor", "agents", "opencode")]
    [string]$To = "auto",
    [string]$Dest = "",
    [switch]$DryRun
)

$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
if (-not $Dest) {
    if ($env:SKILLS_DIR) { $Dest = $env:SKILLS_DIR }
    elseif ($env:CLAUDE_SKILLS_DIR) { $Dest = $env:CLAUDE_SKILLS_DIR }
}

function Test-HasCommand([string]$Name) {
    return [bool](Get-Command $Name -ErrorAction SilentlyContinue)
}

$DestClaude = Join-Path $env:USERPROFILE ".claude\skills"
$DestCursor = Join-Path $env:USERPROFILE ".cursor\skills"
$DestAgents = Join-Path $env:USERPROFILE ".agents\skills"
$DestOpenCode = Join-Path $env:USERPROFILE ".config\opencode\skills"

function Get-AutoTargets {
    $out = New-Object System.Collections.Generic.List[string]
    if ((Test-Path (Join-Path $env:USERPROFILE ".claude")) -or (Test-HasCommand "claude")) {
        [void]$out.Add($DestClaude)
    }
    $hasCursor = (Test-Path (Join-Path $env:USERPROFILE ".cursor")) -or (Test-HasCommand "cursor") -or (Test-HasCommand "cursor-agent")
    if ($hasCursor) {
        [void]$out.Add($DestCursor)
        if (-not $out.Contains($DestAgents)) { [void]$out.Add($DestAgents) }
    }
    if ((Test-Path (Join-Path $env:USERPROFILE ".agents")) -or (Test-Path (Join-Path $env:USERPROFILE ".codex")) -or (Test-HasCommand "codex")) {
        if (-not $out.Contains($DestAgents)) { [void]$out.Add($DestAgents) }
    }
    if ((Test-Path (Join-Path $env:USERPROFILE ".config\opencode")) -or (Test-HasCommand "opencode")) {
        [void]$out.Add($DestOpenCode)
    }
    if ($out.Count -eq 0) {
        [void]$out.Add($DestAgents)
        [void]$out.Add($DestClaude)
    }
    return $out
}

if ($Dest) {
    $targets = @($Dest)
} else {
    switch ($To) {
        "auto" { $targets = @(Get-AutoTargets) }
        "all" { $targets = @($DestClaude, $DestCursor, $DestAgents, $DestOpenCode) }
        "claude" { $targets = @($DestClaude) }
        "cursor" { $targets = @($DestCursor) }
        "agents" { $targets = @($DestAgents) }
        "opencode" { $targets = @($DestOpenCode) }
    }
}

$skills = @()
Get-ChildItem -Path $Root -Directory | ForEach-Object {
    if (Test-Path (Join-Path $_.FullName "SKILL.md")) {
        $skills += $_.FullName
    }
}

if ($skills.Count -eq 0) {
    Write-Host "没有找到技能（子文件夹需要包含 SKILL.md）。"
    exit 1
}

$installed = 0
foreach ($targetRoot in $targets) {
    if ($DryRun) {
        Write-Host "[dry-run] 目标目录：$targetRoot"
    } else {
        New-Item -ItemType Directory -Force -Path $targetRoot | Out-Null
    }
    foreach ($src in $skills) {
        $name = Split-Path -Leaf $src
        $target = Join-Path $targetRoot $name
        if ($DryRun) {
            Write-Host "[dry-run] $name -> $target"
        } else {
            if (Test-Path $target) { Remove-Item -Recurse -Force $target }
            Copy-Item -Recurse -Force $src $target
            Get-ChildItem -Path $target -Recurse -Force -ErrorAction SilentlyContinue |
                Where-Object { $_.Name -eq "__pycache__" -or $_.Name -eq ".DS_Store" -or $_.Extension -eq ".pyc" } |
                ForEach-Object { Remove-Item -Recurse -Force $_.FullName -ErrorAction SilentlyContinue }
            Write-Host "[OK] installed: $name -> $target"
        }
        $installed++
    }
}

if ($DryRun) {
    Write-Host "预览完成。去掉 -DryRun 即可安装。"
} else {
    Write-Host "已安装 $installed 个技能副本。请重新打开对应的 AI 客户端后生效。"
    Write-Host "接下来在客户端里说：「按 cnki-cdu 帮我跑一次 doctor」。检索/下载还需要 Kimi 扩展或 Playwright，详见技能内 references/onboarding.md。"
}
