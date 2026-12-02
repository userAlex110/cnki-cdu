#!/usr/bin/env bash
# 把本仓库里的技能安装到本机 AI 客户端的个人技能目录。
# 兼容 macOS 自带的 Bash 3.2。
# 用法：
#   bash install.sh
#   bash install.sh --to auto|all|claude|cursor|agents|opencode
#   bash install.sh --dest /custom/path
#   bash install.sh --dry-run
#   bash install.sh --help
# --dest 或环境变量 SKILLS_DIR / CLAUDE_SKILLS_DIR 表示只安装到一个自定义目录。
set -euo pipefail

ROOT="$(cd "$(dirname "$0")" && pwd)"
TO="auto"
DEST_OVERRIDE=""
DRY_RUN=0

usage() {
  cat <<'USAGE'
用法：bash install.sh [选项]

  --to auto        默认。检测到哪些客户端就装到哪些目录；
                   一个都没检测到时，安装到 ~/.agents/skills 和 ~/.claude/skills
  --to all         安装到 Claude / Cursor / agents / OpenCode 四个目录
  --to claude      只装到 ~/.claude/skills
  --to cursor      只装到 ~/.cursor/skills
  --to agents      只装到 ~/.agents/skills（Cursor 双界面、Codex、OpenCode 都能读）
  --to opencode    只装到 ~/.config/opencode/skills
  --dest DIR       只装到指定目录（也可用 SKILLS_DIR 或 CLAUDE_SKILLS_DIR）
  --dry-run        只打印目标路径，不复制
  -h, --help       显示本说明
USAGE
}

while [ $# -gt 0 ]; do
  case "$1" in
    --to)
      if [ $# -lt 2 ]; then echo "缺少 --to 的参数" >&2; exit 2; fi
      TO="$2"; shift 2 ;;
    --dest)
      if [ $# -lt 2 ]; then echo "缺少 --dest 的参数" >&2; exit 2; fi
      DEST_OVERRIDE="$2"; shift 2 ;;
    --dry-run) DRY_RUN=1; shift ;;
    -h|--help) usage; exit 0 ;;
    *) echo "未知参数：$1" >&2; usage >&2; exit 2 ;;
  esac
done

if [ -z "$DEST_OVERRIDE" ]; then
  DEST_OVERRIDE="${SKILLS_DIR:-}"
  if [ -z "$DEST_OVERRIDE" ]; then
    DEST_OVERRIDE="${CLAUDE_SKILLS_DIR:-}"
  fi
fi

has_cmd() { command -v "$1" >/dev/null 2>&1; }

dest_claude="$HOME/.claude/skills"
dest_cursor="$HOME/.cursor/skills"
dest_agents="$HOME/.agents/skills"
dest_opencode="$HOME/.config/opencode/skills"

# 换行分隔的目标列表（兼容 Bash 3.2，不用 mapfile）
TARGETS=""

add_target() {
  _d="$1"
  case $'\n'"$TARGETS" in
    *$'\n'"$_d"$'\n'*) return 0 ;;
  esac
  TARGETS="${TARGETS}${_d}"$'\n'
}

if [ -n "$DEST_OVERRIDE" ]; then
  add_target "$DEST_OVERRIDE"
else
  case "$TO" in
    auto)
      if [ -d "$HOME/.claude" ] || has_cmd claude; then
        add_target "$dest_claude"
      fi
      _has_cursor=0
      if [ -d "$HOME/.cursor" ] || has_cmd cursor || has_cmd cursor-agent; then
        _has_cursor=1
        add_target "$dest_cursor"
        add_target "$dest_agents"
      fi
      if [ -d "$HOME/.agents" ] || [ -d "$HOME/.codex" ] || has_cmd codex; then
        add_target "$dest_agents"
      fi
      if [ -d "$HOME/.config/opencode" ] || has_cmd opencode; then
        add_target "$dest_opencode"
      fi
      if [ -z "$TARGETS" ]; then
        add_target "$dest_agents"
        add_target "$dest_claude"
      fi
      ;;
    all)
      add_target "$dest_claude"
      add_target "$dest_cursor"
      add_target "$dest_agents"
      add_target "$dest_opencode"
      ;;
    claude) add_target "$dest_claude" ;;
    cursor) add_target "$dest_cursor" ;;
    agents) add_target "$dest_agents" ;;
    opencode) add_target "$dest_opencode" ;;
    *) echo "未知的 --to 值：$TO（可用 auto|all|claude|cursor|agents|opencode）" >&2; exit 2 ;;
  esac
fi

installed=0
found_skill=0

# 按行遍历（路径里可能有空格）
_old_ifs="$IFS"
IFS=$'\n'
for dest in $TARGETS; do
  [ -n "$dest" ] || continue
  case "$dest" in
    "~/"*) dest="$HOME/${dest#~/}" ;;
  esac
  if [ "$DRY_RUN" -eq 1 ]; then
    echo "[dry-run] 目标目录：$dest"
  else
    mkdir -p "$dest"
  fi
  for dir in "$ROOT"/*/; do
    [ -f "$dir/SKILL.md" ] || continue
    found_skill=1
    name="$(basename "$dir")"
    target="$dest/$name"
    if [ "$DRY_RUN" -eq 1 ]; then
      echo "[dry-run] $name -> $target"
    else
      rm -rf "$target"
      cp -R "$dir" "$target"
      # 不把缓存文件带进技能目录
      find "$target" -type d -name "__pycache__" -prune -exec rm -rf {} + 2>/dev/null || true
      find "$target" \( -name "*.pyc" -o -name ".DS_Store" \) -delete 2>/dev/null || true
      echo "[OK] installed: $name -> $target"
    fi
    installed=$((installed + 1))
  done
done
IFS="$_old_ifs"

if [ "$found_skill" -eq 0 ]; then
  echo "没有找到技能（子文件夹需要包含 SKILL.md）。" >&2
  exit 1
fi

if [ "$DRY_RUN" -eq 1 ]; then
  echo "预览完成。去掉 --dry-run 即可安装。"
else
  echo "已安装 $installed 个技能副本。请重新打开对应的 AI 客户端后生效。"
  echo "接下来在客户端里说：「按 cnki-cdu 帮我跑一次 doctor」。检索/下载还需要 Kimi 扩展或 Playwright，详见技能内 references/onboarding.md。"
fi
