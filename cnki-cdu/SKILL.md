---
name: cnki-cdu
description: |
  成都大学（CDU）学生的知网（CNKI）文献一站式技能：用学校登录态检索、
  下载论文 PDF，拿不到 PDF 就截图兜底；书籍则下载封面；最后按参考文献
  分门别类归档（图书类/中文论文/外文论文/摘要截图）并生成资料清单。
  默认只用本地文件夹管理资料；仅当用户明确提到 Zotero 时，才把文件挂到 Zotero 条目。
  使用场景：
  (1) 用户说“知网下载 / CNKI 检索 / 查论文 / 下载这篇论文 / 成都大学知网 / 成大知网”
  (2) 需要按题名批量检索并保存 PDF，或给电脑里一堆文献资料分类整理
  (3) 需要书籍封面、付费英文文献的摘要页截图
  (4) 用户明确要求把 PDF / 封面 / 截图挂到 Zotero 条目（本地 Zotero API）
---

# CNKI-CDU：知网检索下载与参考文献资料整理（成都大学）

> 面向成都大学同学：用学校的知网权限，把你毕设/论文需要的引用资料
> （论文 PDF、书籍封面、拿不到的摘要截图）下载下来，并按类别整理好。
>
> **资料默认保存在本地新建的 `参考文献资料/` 文件夹里管理。除非用户明确说
> “用 Zotero / 挂到 Zotero”，否则不要主动使用 Zotero。**

## 同学需要做的一次性准备（重要，请先带用户完成）

本技能依赖 **Kimi 浏览器扩展**（原名 Kimi WebBridge）控制你日常用的
Edge / Chrome，所以第一件事是把它装好、连上。

1. **安装 Kimi 浏览器扩展（Edge / Chrome）——让 AI 自动装**
   运行下面的命令（AI 可直接执行，不需要同学自己找安装包）：

   ```bash
   uvx --from cnki-mcp python ~/.claude/skills/cnki-cdu/scripts/cnki_cdu.py install-extension
   ```

   它会：
   1. **自动运行 Kimi 官方安装脚本**（macOS/Linux：`curl -fsSL
      https://cdn.kimi.com/webbridge/install.sh | bash`；Windows：`irm
      https://cdn.kimi.com/webbridge/install.ps1 | iex`），装好本地桥接服务和
      AI 技能；
   2. 检查连接状态；若浏览器扩展还没装，按系统默认浏览器打开扩展商店——
      **Edge 优先**（国内可直接访问，无需代理），其次 Chrome；
      默认浏览器不是 Edge/Chrome（Safari、Firefox 等）时会提示并建议换 Edge，
      换好后运行 `install-extension --browser edge` 直接打开商店。
   页面上点「获取 / 添加到浏览器」即完成扩展安装；装好后运行 `doctor` 确认
   「已连接」。只想打开商店可加 `--store-only`；只看命令不执行可加 `--dry-run`。

2. **用成都大学身份登录知网**
   学校入口页：<https://lib.cdu.edu.cn/info/1055/1254.htm>
   - 校内（校园网 IP）：访问 <https://www.cnki.net/>，若弹登录窗点「IP登录」。
   - 校外：在入口页点「CARSI 点击登录」，用统一身份认证登录；
     或在本技能里运行 `login` 命令，在弹出的浏览器里完成认证。
   登录成功的标志是知网页面显示「成都大学」。

3. **下载方式（默认走真实浏览器，无需 Playwright）**
   `download` / `batch` 默认通过 Kimi 扩展，在你日常用的 Edge/Chrome 里
   点击「PDF下载」（用 CDP 可信点击，绕过浏览器的自动下载拦截），下载完成后
   脚本自动把文件从浏览器下载目录移动到资料文件夹。
   只有扩展不可用时才退回 Playwright（`~/.cnki-cdu/profile`；校外首次先运行
   `login`）。所以**同学正常使用只需要 Kimi 扩展，不需要装 Playwright**。

4. **自检**
   ```bash
   uvx --from cnki-mcp python ~/.claude/skills/cnki-cdu/scripts/cnki_cdu.py doctor
   ```
   想要连知网登录态一起检查，加 `--deep`（会用浏览器打开知网检查，约 10 秒；
   优先走 Kimi 扩展，扩展不可用时才启动无头浏览器）。
   面向同学的详细图文步骤见 `references/onboarding.md`。

> **平台适配**：macOS / Windows / Linux 均可用。Windows 路径写成
> `%USERPROFILE%\.claude\skills\cnki-cdu\...`，`python3` 用 `python` 代替；
> 默认浏览器检测分别为 LaunchServices（macOS）、注册表（Windows）、
> xdg-settings（Linux）。脚本会自动处理 Windows 非法文件名与 UTF-8 控制台输出。

## 命令速查

统一用 `uvx --from cnki-mcp python <脚本>` 运行（免安装依赖；本机装了
Playwright 时也可直接 `python3`）。脚本位置：
`~/.claude/skills/cnki-cdu/scripts/cnki_cdu.py`

```bash
# 装扩展（自动跑官方安装脚本；没连上再打开商店）/ 自检 / 登录
... cnki_cdu.py install-extension [--dry-run] [--store-only] [--browser edge|chrome]
... cnki_cdu.py doctor [--deep]
... cnki_cdu.py login

# 检索（输出 JSON：title/authors/source/date/url）
... cnki_cdu.py search "两轮自平衡 模糊控制" --limit 10

# 下载单篇 / 批量下载（默认存到 ./参考文献资料/02_中文论文）
... cnki_cdu.py download "<知网文章URL>"
... cnki_cdu.py batch "两轮自平衡 模糊控制" --limit 3

# 书籍封面（豆瓣，免登录；默认存到 ./参考文献资料/01_图书类）
... cnki_cdu.py cover "自动控制原理 胡寿松"

# PDF 拿不到时截图兜底（默认存到 ./参考文献资料/04_摘要截图）
... cnki_cdu.py shot "<摘要页URL>" --name "作者_年份_题名"

# 按类别归档 + 生成资料清单.md（默认整理 ./参考文献资料）
... cnki_cdu.py organize [--root <目录>] [--dry-run]

# 把 PDF / 封面 / 截图挂到 Zotero 条目（仅当用户明确要求时；本地 API，自动授权）
... zotero_attach.py --parent <Zotero条目key> --file <本地文件> --title "Full Text PDF"
```

检索默认走 Kimi 扩展；扩展没连上时会自动退回 Playwright。`search --playwright`、
`batch --playwright` 可强制走 Playwright。

## 推荐工作流程（AI 执行）

1. **确认需求**：用户是要下论文、找书封、还是整理已有资料？先跑 `doctor`
   快速确认环境（扩展是否连上、Playwright 是否可用）。扩展没装/没连上时，
   先运行 `install-extension` 带用户装好（自动识别默认浏览器、打开商店）。
2. **检索**：`search` 拿到题名/作者/期刊/年份/URL，把结果给用户挑选。
   批量时一次 ≤10 篇，间隔 ≥2 秒，不要高频抓取。
3. **下载**：`download` 或 `batch`。文件名默认取知网建议名（通常是「题名_作者.pdf」）。
   失败时按错误提示处理：校内 IP / 校外 CARSI 登录，或该文献不在订购范围。
4. **PDF 拿不到**：对摘要页/出版社页面运行 `shot`，保存 PNG 作为兜底；
   英文付费文献可优先保留 DOI 链接。
5. **书**：用 `cover "书名 作者"` 下载封面；中文书优先豆瓣，图片自动取最大尺寸。
6. **归档**：运行 `organize`，文件会进入
   `01_图书类 / 02_中文论文 / 03_外文论文 / 04_摘要截图`，并生成 `资料清单.md`。
   若用户还没指定存放位置，直接在当前工作目录新建 `参考文献资料/` 作为资料库；
   之后新增的文献继续 `organize` 进同一个文件夹。
7. **（可选，仅当用户明确要求）Zotero**：用户主动提到 Zotero 时，才用
   `zotero_attach.py` 把文件挂到对应条目（详见 `references/workflow.md` 的
   「Zotero 附件」一节）。用户没提，就用本地文件夹管理，不要建议或主动调用 Zotero。
8. **交付时给指导**：检索/下载完成后，主动向用户提供简短的文献使用建议
   （怎么读、怎么引、怎么和参考文献对应），内容见 `references/usage-guide.md`。

## 归档结构

```
参考文献资料/
├── 01_图书类/        # 书籍封面（封面_书名_作者.jpg）
├── 02_中文论文/      # 知网下载的中文论文 PDF
├── 03_外文论文/      # 外文论文 PDF
├── 04_摘要截图/      # 拿不到 PDF 时的摘要页截图（截图_*.png）
└── 资料清单.md       # organize 自动生成，按类别列出全部文件
```

`organize` 的判定规则：PDF 文件名含中文 → 02；纯英文 → 03；
图片名含「封面/cover」→ 01，其余图片 → 04；无法判定的文件保持原位并列出。

## 已知边界与合规

- 只走**学校订购、OA、作者/机构仓库**等授权渠道；不要用 Sci-Hub 等非授权来源。
- 学校账号仅供本人使用；不要帮他人批量拉取，也不要公开分享登录态。
- 不要高频批量抓取；每次批量建议 ≤10 篇，间隔 2 秒以上。
- 知网 PDF 下载依赖文章页的下载按钮（期刊页是 `#pdfDown`，硕博论文页是
  `a.cajDown` 里的「PDF下载」）；无权限/付费页没有可用按钮。
- 下载用你日常浏览器的登录态；脚本只点「PDF下载」，不处理 CAJ 格式。
- 外文出版社（Springer/Elsevier/IEEE 等）的处理见 `references/workflow.md`。

## 参考文件

| 文件 | 内容 |
|---|---|
| `references/onboarding.md` | 给 CDU 同学的一步步准备指引（装扩展、登录、自检） |
| `references/workflow.md` | 选择器、下载机制、封面/截图策略、Zotero 上传格式、外文出版社 |
| `references/usage-guide.md` | 文献到手之后：怎么读、怎么引、怎么管（交付时的指导内容） |
