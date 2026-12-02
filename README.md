# CNKI-CDU

给**成都大学（CDU）同学**用的 Agent Skill：用学校的知网权限检索、下载论文 PDF；
拿不到 PDF 就截摘要页；书籍下载封面；最后按类别整理到本地 `参考文献资料/`，并生成 `资料清单.md`。

公开仓库地址：[`userAlex110/cnki-cdu`](https://github.com/userAlex110/cnki-cdu)（原名 `ai-skills`，旧链接会自动跳转）。直接把链接发给同学即可。

> **先装技能，再按需补浏览器后端。**
> 只把技能装进 Claude Code / Cursor / Codex / Kimi Code / OpenCode，还不能直接下知网 PDF。
> 检索、下载、截图需要一个「带着成大登录态的浏览器后端」：
>
> 1. **推荐：** Kimi 浏览器扩展（原 Kimi WebBridge）——用你日常 Edge / Chrome 里已经登录的知网身份；
> 2. **备选：** Playwright 独立配置（需要另做一次 `login`）。
>
> `organize`（整理已有文件）和多数 `cover`（豆瓣书封）只需要 Python 3，不必装扩展。

## 快速安装

```bash
git clone https://github.com/userAlex110/cnki-cdu.git
bash cnki-cdu/install.sh        # macOS / Linux；自动识别本机客户端
```

```powershell
# Windows PowerShell
git clone https://github.com/userAlex110/cnki-cdu.git
.\cnki-cdu\install.ps1
```

脚本会按本机已安装的客户端，把 `cnki-cdu` 复制到相应技能目录
（Claude Code：`~/.claude/skills/`；Cursor：`~/.cursor/skills/`；
Codex / 多客户端通用：`~/.agents/skills/`；OpenCode：`~/.config/opencode/skills/`）。
装好后重新打开客户端。

自定义目录：`bash install.sh --dest /your/skills/dir`，或看 `bash install.sh --help`。

## 第一次使用（约 5 分钟）

1. 装好技能后，在 AI 里说：「按 cnki-cdu 帮我做一次自检」。
2. 若自检提示没有浏览器后端：让 AI 运行 `install-extension`（推荐），
   或按 `references/onboarding.md` 安装 Playwright 兜底。
3. 在**同一套浏览器**里用成大身份登录知网（校内 IP 登录 / 校外 CARSI）。
4. 再说：「帮我检索……，下载前几篇，再整理好。」

面向同学的逐步说明见 [`cnki-cdu/references/onboarding.md`](cnki-cdu/references/onboarding.md)。
技能正文见 [`cnki-cdu/SKILL.md`](cnki-cdu/SKILL.md)。

## 你的电脑需要什么

- 能在本机**执行命令**的 AI 客户端（网页版纯聊天不行）；
- Python 3（整理和书封够用）；
- 检索 / 下载 / 截图时：Edge 或 Chrome + Kimi 扩展，**或** Playwright；
- 成都大学统一身份认证账号。

不需要、也不应再使用 `uvx --from cnki-mcp`：那是另一个第三方项目，只是碰巧依赖 Playwright。
Kimi 主路径直接 `python3` 即可；Playwright 兜底用 `uvx --with playwright`。

## 常见问题

- **一定要装 Kimi 浏览器插件吗？** 不是绝对必须，但最省事。它能复用你日常浏览器的知网登录态。
  不想装扩展时，改用 Playwright 并先运行 `login`。只整理本地文件则两者都不需要。
- **Cursor / Claude Code 自带浏览器够不够？** 不够直接替代。本技能的脚本只对接
  Kimi 本地服务（`127.0.0.1:10086`）或 Playwright，不会调用客户端内置浏览器。
  Cursor 内置浏览器还是工作区隔离的 Cookie，默认没有你日常 Chrome 里的知网登录态。
- **下载提示未登录 / 没有 PDF 按钮：** 校内用校园网打开 `cnki.net`，弹窗点「IP登录」；
  校外走 CARSI。登录必须发生在当前后端使用的那套浏览器里。
- **装扩展时打不开 Chrome 商店：** 优先用 Edge，国内可直接访问加载项商店。
- **资料存在哪：** 当前目录下的 `参考文献资料/`，按
  `01_图书类 / 02_中文论文 / 03_外文论文 / 04_摘要截图` 归档，并生成 `资料清单.md`。

## 目录结构

```
cnki-cdu/
├── cnki-cdu/          # 本技能
│   ├── SKILL.md       # 技能主文件（AI 读这个）
│   ├── README.md      # 技能说明
│   ├── references/    # 同学准备指引 / 使用指导 / 技术细节
│   └── scripts/       # 检索、下载、封面、截图、归档脚本
├── install.sh
├── install.ps1
└── LICENSE
```

## 使用须知

学校订购资源仅供本人学习科研使用，请勿共享账号、批量导出或公开传播；
请遵守知网与学校的使用规定。本仓库只提供工具，不托管任何受版权保护的文献。

## License

MIT（见 [LICENSE](LICENSE)）。
