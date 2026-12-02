#!/usr/bin/env bash
# 把本仓库里的技能安装到本机 AI 客户端的个人技能目录。
# 用法：
#   bash install.sh
#   bash install.sh auto|all|claude|cursor|agents|opencode
#   SKILLS_DIR=/path/to/skills bash install.sh
#   bash install.sh --dry-run
set -euo pipefail

ROOT="$(cd "$(dirname "$0")" && pwd)"
TO="auto"
DEST="${SKILLS_DIR:-${CLAUDE_SKILLS_DIR:-}}"
DRY_RUN=0

for arg in "$@"; do
  case "$arg" in
    --dry-run) DRY_RUN=1 ;;
    auto|all|claude|cursor|agents|opencode) TO="$arg" ;;
    *)
      echo "未知参数：$arg" >&2
      echo "用法：bash install.sh [auto|all|claude|cursor|agents|opencode] [--dry-run]" >&2
      exit 1
      ;;
  esac
done

has_cmd() { command -v "$1" >/dev/null 2>&1; }

DEST_CLAUDE="$HOME/.claude/skills"
DEST_CURSOR="$HOME/.cursor/skills"
DEST_AGENTS="$HOME/.agents/skills"
DEST_OPENCODE="$HOME/.config/opencode/skills"

targets=()
add_target() {
  local t="$1"
  local existing
  for existing in "${targets[@]+"${targets[@]}"}"; do
    [ "$existing" = "$t" ] && return 0
  done
  targets+=("$t")
}

if [ -n "$DEST" ]; then
  targets=("$DEST")
else
  case "$TO" in
    auto)
      if [ -d "$HOME/.claude" ] || has_cmd claude; then
        add_target "$DEST_CLAUDE"
      fi
      if [ -d "$HOME/.cursor" ] || has_cmd cursor || has_cmd cursor-agent; then
        add_target "$DEST_CURSOR"
        add_target "$DEST_AGENTS"
      fi
      if [ -d "$HOME/.agents" ] || [ -d "$HOME/.codex" ] || has_cmd codex; then
        add_target "$DEST_AGENTS"
      fi
      if [ -d "$HOME/.config/opencode" ] || has_cmd opencode; then
        add_target "$DEST_OPENCODE"
      fi
      if [ "${#targets[@]}" -eq 0 ]; then
        add_target "$DEST_AGENTS"
        add_target "$DEST_CLAUDE"
      fi
      ;;
    all)
      targets=("$DEST_CLAUDE" "$DEST_CURSOR" "$DEST_AGENTS" "$DEST_OPENCODE")
      ;;
    claude) targets=("$DEST_CLAUDE") ;;
    cursor) targets=("$DEST_CURSOR") ;;
    agents) targets=("$DEST_AGENTS") ;;
    opencode) targets=("$DEST_OPENCODE") ;;
  esac
fi

skills=()
for dir in "$ROOT"/*/; do
  [ -f "$dir/SKILL.md" ] || continue
  skills+=("$dir")
done

if [ "${#skills[@]}" -eq 0 ]; then
  echo "没有找到技能（子文件夹需要包含 SKILL.md）。"
  exit 1
fi

installed=0
for target_root in "${targets[@]}"; do
  if [ "$DRY_RUN" -eq 1 ]; then
    echo "[dry-run] 目标目录：$target_root"
  else
    mkdir -p "$target_root"
  fi
  for src in "${skills[@]}"; do
    name="$(basename "$src")"
    target="$target_root/$name"
    if [ "$DRY_RUN" -eq 1 ]; then
      echo "[dry-run] $name -> $target"
    else
      rm -rf "$target"
      cp -R "$src" "$target"
      find "$target" -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
      find "$target" -type f \( -name .DS_Store -o -name '*.pyc' -o -name '*.pyo' \) -delete
      echo "[OK] installed: $name -> $target"
    fi
    installed=$((installed + 1))
  done
done

if [ "$DRY_RUN" -eq 1 ]; then
  echo "预览完成。去掉 --dry-run 即可安装。"
else
  echo "已安装 $installed 个技能副本。请重新打开对应的 AI 客户端后生效。"
  echo "接下来在客户端里说：「按 cnki-cdu 帮我跑一次 doctor」。检索/下载还需要 Kimi 扩展或 Playwright，详见技能内 references/onboarding.md。"
fi
