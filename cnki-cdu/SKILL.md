---
name: cnki-cdu
description: >
  Retrieves and files CNKI (知网) literature for Chengdu University
  (CDU / 成都大学 / 成大) students: institutional search, PDF download,
  abstract screenshots when a PDF is unavailable, book covers, and local
  folder archival with 资料清单. Use when the user mentions 知网, CNKI,
  成大知网, 成都大学知网, 查论文, 下载论文, 参考文献, 书封, or 摘要截图.
  Do not use for Sci-Hub or other unauthorized sources, non-CDU accounts,
  citation-only formatting, or a web chatbot that cannot run local commands.
  Prefer the user's daily Edge/Chrome via Kimi Browser Extension; Playwright
  is a fallback. Attach files to Zotero only when the user explicitly asks.
license: MIT
compatibility: >
  Requires a local agent that can run shell commands (Claude Code, Cursor,
  Codex, Kimi Code, or OpenCode). Search, PDF download, and screenshots need
  either the Kimi Browser Extension (preferred; uses daily Edge/Chrome login)
  or Playwright with a local profile. organize, and usually cover, need only
  Python 3.
metadata:
  author: userAlex110
  version: "1.1"
---

# CNKI-CDU：知网检索下载与参考文献资料整理（成都大学）

用成都大学的知网权限，把论文所需资料（PDF、书封、摘要截图）下载到本地
`参考文献资料/`，并生成 `资料清单.md`。

**除非用户明确说「用 Zotero / 挂到 Zotero」，否则只用本地文件夹，不要主动调用 Zotero。**

## 前置条件（先分清「技能」和「浏览器后端」）

只把本技能安装到客户端，还不能检索或下载知网 PDF。脚本不会调用 Cursor / Claude Code 的内置浏览器。

| 任务 | 最低要求 |
|---|---|
| `organize`，以及多数 `cover` | Python 3 |
| `search` / `download` / `batch` / `shot` | Kimi 浏览器扩展（推荐）或 Playwright |

- **推荐后端：** Kimi 浏览器扩展（原 Kimi WebBridge）控制同学日常 Edge / Chrome，直接复用已有知网登录态。
- **备选后端：** Playwright 持久化配置 `~/.cnki-cdu/profile`。这是另一套浏览器，必须在这套配置里单独 `login`（或校内 IP 直连）。
- 不要使用 `uvx --from cnki-mcp` 来跑本脚本：那是另一个第三方项目，只是碰巧依赖 Playwright。Kimi 主路径用 `python3`；Playwright 兜底用 `uvx --with playwright python <脚本>`。

## 第一次使用（按这个顺序）

1. **先安装本技能**（若尚未安装）：运行仓库根目录的 `install.sh` / `install.ps1`，或把 `cnki-cdu/` 复制到客户端技能目录。详见 `references/onboarding.md`。脚本路径常见为 `~/.claude/skills/cnki-cdu/scripts/cnki_cdu.py`、`~/.cursor/skills/cnki-cdu/scripts/cnki_cdu.py` 或 `~/.agents/skills/cnki-cdu/scripts/cnki_cdu.py`。Windows 把 `~` 写成 `%USERPROFILE%`，`python3` 写成 `python`。
2. **自检：** `python3 <脚本> doctor`。扩展未连接但 Playwright 已就绪时，自检应视为「可走兜底」，不要强迫安装扩展。加 `--deep` 会检查知网是否显示「成都大学」（优先走已连接的扩展）。
3. **若要检索/下载且扩展未连接：** 运行 `python3 <脚本> install-extension`。它会执行 Kimi 官方安装脚本（macOS/Linux：`curl -fsSL https://cdn.kimi.com/webbridge/install.sh | bash`；Windows：`irm https://cdn.kimi.com/webbridge/install.ps1 | iex`），必要时打开扩展商店（**优先 Edge**）。也可用 `--dry-run`、`--store-only`、`--browser edge|chrome`。
4. **在同一套后端里登录知网。** 学校入口：<https://lib.cdu.edu.cn/info/1055/1254.htm>
   - 走 Kimi：在日常 Edge/Chrome 登录。校内打开 <https://www.cnki.net/> 点「IP登录」；校外走 CARSI。运行 `login` 时，若扩展已连接，应打开日常浏览器而不是 Playwright 窗口。
   - 走 Playwright：必须运行 `login`，在弹出的 Playwright 窗口完成认证。登录态只存在 `~/.cnki-cdu/profile`，不会写回日常浏览器。
   页面显示「成都大学」即成功。

## 命令速查

```bash
python3 <脚本> doctor [--deep]
python3 <脚本> install-extension [--dry-run] [--store-only] [--browser edge|chrome]
python3 <脚本> login
python3 <脚本> search "两轮自平衡 模糊控制" --limit 10
python3 <脚本> download "<知网文章URL>"
python3 <脚本> batch "两轮自平衡 模糊控制" --limit 3
python3 <脚本> cover "自动控制原理 胡寿松"
python3 <脚本> shot "<摘要页URL>" --name "作者_年份_题名"
python3 <脚本> organize [--root <目录>] [--dry-run]
python3 <脚本> selftest
# 仅当用户明确要求 Zotero 时：
python3 <技能目录>/scripts/zotero_attach.py --parent <条目key> --file <本地文件> --title "Full Text PDF"
```

`search --playwright`、`batch --playwright` 可强制走 Playwright。两个后端都不可用时，应给出安装扩展或 Playwright 的明确错误，不要只抛导入失败。

## 推荐工作流程

1. 确认需求：下论文、找书封，还是整理已有资料？先跑 `doctor`。
2. 检索：`search` 把题名/作者/期刊/年份/URL 交给用户挑选。批量一次 ≤10 篇，间隔 ≥2 秒。
3. 下载：`download` 或 `batch`。失败时先检查登录是否发生在当前后端使用的浏览器；无权限则改 `shot`。
4. 书封：`cover "书名 作者"`。中文书优先豆瓣 JSON 接口，一般不用浏览器。
5. 归档：`organize` 整理到 `01_图书类 / 02_中文论文 / 03_外文论文 / 04_摘要截图`，并生成 `资料清单.md`。未指定目录时，在当前工作目录新建 `参考文献资料/`。
6. 仅当用户明确要求时，才用 `zotero_attach.py`（见 `references/workflow.md`）。
7. 交付时挑 2–3 条文献使用建议，内容见 `references/usage-guide.md`。

## 归档结构

```
参考文献资料/
├── 01_图书类/        # 封面_书名_作者.jpg
├── 02_中文论文/      # 中文 PDF
├── 03_外文论文/      # 外文 PDF
├── 04_摘要截图/      # 截图_*.png
└── 资料清单.md
```

`organize`：PDF 文件名含中文 → 02，纯英文 → 03；图片名含「封面/cover」→ 01，其余图片 → 04；无法判定的保持原位并列出。

## 已知边界与合规

- 只走学校订购、OA、作者/机构仓库等授权渠道；不要用 Sci-Hub 等非授权来源。
- 学校账号仅供本人使用；不要帮他人批量拉取，也不要公开分享登录态。
- 不要高频抓取；每次批量建议 ≤10 篇，间隔 2 秒以上。
- 知网 PDF 依赖文章页的「PDF下载」按钮（期刊 `#pdfDown`，硕博 `a.cajDown` 中的「PDF下载」）；无权限页没有可用按钮。不要点 CAJ。
- 外文出版社处理见 `references/workflow.md`。

## 参考文件

| 文件 | 内容 |
|---|---|
| [references/onboarding.md](references/onboarding.md) | 同学版准备指引（先装技能，再选后端、登录、自检） |
| [references/workflow.md](references/workflow.md) | 选择器、下载机制、封面/截图、Zotero、外文出版社 |
| [references/usage-guide.md](references/usage-guide.md) | 文献到手之后：怎么读、怎么引、怎么管 |
