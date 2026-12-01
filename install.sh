#!/usr/bin/env bash
# 把本仓库里的每个技能安装到 Claude Code 的个人技能目录。
# 用法：bash install.sh            （或设置 CLAUDE_SKILLS_DIR 自定义目标目录）
set -euo pipefail

ROOT="$(cd "$(dirname "$0")" && pwd)"
DEST="${CLAUDE_SKILLS_DIR:-$HOME/.claude/skills}"
mkdir -p "$DEST"

installed=0
for dir in "$ROOT"/*/; do
  [ -f "$dir/SKILL.md" ] || continue
  name="$(basename "$dir")"
  rm -rf "$DEST/$name"
  cp -R "$dir" "$DEST/$name"
  echo "[OK] installed: $name -> $DEST/$name"
  installed=$((installed + 1))
done

if [ "$installed" -eq 0 ]; then
  echo "没有找到技能（子文件夹需要包含 SKILL.md）。"
  exit 1
fi
echo "已安装 $installed 个技能。重新打开 Claude Code 后生效。"
