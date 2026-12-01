# AI Skills 合集

一组可以直接交给 AI 使用的技能（Agent Skills）。第一个技能是 **cnki-cdu**：
用成都大学（CDU）账号在知网检索、下载论文；书籍下载封面；拿不到 PDF 就截图
兜底；最后按类别整理到本地文件夹。

> **把本仓库链接发给你的 AI，说一句：**
>
> 「请阅读 cnki-cdu/SKILL.md，按它的说明帮我从知网下载论文。」
>
> AI 会带你装好浏览器扩展、登录知网、检索下载并归档。

## 技能列表

| 技能 | 说明 | 适用场景 |
|---|---|---|
| [cnki-cdu](cnki-cdu/) | 成都大学知网检索/下载 + 书籍封面 + 截图兜底 + 资料归档 | 毕设/论文需要批量下载参考文献 |

## 你的电脑需要什么

- 一个能在你电脑上**执行命令**的 AI Agent：Claude Code、Codex、Cursor、
  Kimi Code 等（网页版聊天机器人无法安装扩展和运行脚本）；
- Edge 或 Chrome 浏览器（Kimi 扩展支持）；
- 成都大学统一身份认证账号。

首次使用时，AI 会自动运行 Kimi 官方安装脚本，并引导安装浏览器扩展。

## 安装（Claude Code）

```bash
git clone https://github.com/userAlex110/ai-skills.git
bash ai-skills/install.sh        # macOS / Linux
```

```powershell
# Windows PowerShell
git clone https://github.com/userAlex110/ai-skills.git
.\ai-skills\install.ps1
```

脚本会把每个技能复制到 `~/.claude/skills/`（Windows 为
`%USERPROFILE%\.claude\skills\`）。重启 Claude Code 即生效。

## 使用（任何 AI）

1. 把仓库链接发给 AI：`https://github.com/userAlex110/ai-skills`
2. 说：

   > 请阅读仓库里的 cnki-cdu/SKILL.md，按它的说明帮我下载论文。

AI 会照 SKILL.md 执行：安装 Kimi 浏览器扩展 → 登录知网 → 检索/下载/整理。
如果 AI 不能访问外网，也可以直接把 `cnki-cdu/SKILL.md` 的内容粘贴给它。

## 目录结构

```
ai-skills/
├── cnki-cdu/          # 知网检索下载技能
│   ├── SKILL.md       # 技能主文件（AI 读这个）
│   ├── README.md      # 技能说明
│   ├── references/    # 同学准备指引 / 使用指导 / 技术细节
│   └── scripts/       # 检索、下载、封面、截图、归档脚本
├── install.sh
└── install.ps1
```

## 常见问题

- **下载提示未登录 / 没有 PDF 按钮**：校内用校园网打开 `cnki.net`，
  弹窗点「IP登录」；校外走 CARSI 统一认证（技能里有 `login` 命令）。
- **装扩展时打不开 Chrome 商店**：优先用 Edge——Edge 加载项商店国内可直接
  访问，无需代理。
- **一定要装 Playwright 吗**：不需要。默认走你日常浏览器的登录态下载，
  Playwright 只是扩展失效时的兜底。
- **资料存在哪**：当前目录下的 `参考文献资料/`，按
  `01_图书类 / 02_中文论文 / 03_外文论文 / 04_摘要截图` 归档，
  并生成 `资料清单.md`。

## 使用须知

学校订购资源仅供本人学习科研使用，请勿共享账号、批量导出或公开传播；
请遵守知网与学校的使用规定。本仓库只提供工具，不托管任何受版权保护的文献。

## License

MIT（见 [LICENSE](LICENSE)）。
